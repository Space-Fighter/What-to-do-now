"""Signing in with Google, Apple or a code by email. In the end the phone gets a device key.

Google and Apple: phone -> /start -> their page -> /callback -> phone -> /finish.
Their page opens in the phone's browser, so neither the app nor this server ever sees a password.
"""
import asyncio
import base64
import hashlib
import hmac
import os
import secrets
import time
from dataclasses import dataclass, field
from urllib.parse import urlencode
from uuid import UUID

import httpx
import jwt
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import scramble
from src.db import Session
from src.limits import Limit
from src.logs import log
from src.models import ApiToken, EmailCode, Identity, SignIn, User
from src.usage import paid

APP = "daygoof://signed-in"
MAIL_SERVICE = "https://api.resend.com/emails"
MINUTES = 10
TRIES = 5


class SignInError(Exception):
    """The sign-in failed. The text is meant for the customer."""


OUT_OF_DATE = "This sign-in is too old. Please start again."


@dataclass
class Provider:
    issuers: list[str]
    page: str      # where the customer signs in
    exchange: str  # where the server turns the provider's code into a signed statement
    scope: str
    keys: jwt.PyJWKClient  # the provider's public keys: they prove who signed. Kept for a while
    extra: dict = field(default_factory=dict)


PROVIDERS = {
    "google": Provider(
        ["https://accounts.google.com", "accounts.google.com"],
        "https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token",
        "openid email profile", jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs"),
        {"prompt": "select_account"}),
    "apple": Provider(
        ["https://appleid.apple.com"],
        "https://appleid.apple.com/auth/authorize", "https://appleid.apple.com/auth/token",
        "name email", jwt.PyJWKClient("https://appleid.apple.com/auth/keys"),
        {"response_mode": "form_post"}),  # Apple's rule when we ask for the name
}
NEEDS = {
    "google": ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
    "apple": ("APPLE_CLIENT_ID", "APPLE_TEAM_ID", "APPLE_KEY_ID", "APPLE_PRIVATE_KEY"),
    "email": ("RESEND_API_KEY", "EMAIL_FROM"),
}
codes_per_address = Limit(per_minute=5 / 60, burst=5)  # five emails, then one every twelve minutes


def ways() -> dict[str, bool]:
    """Which ways this server is set up for. The app shows only these buttons.
    Without a paid key there are none: my own subscription must not work for customers."""
    return {way: paid() and all(os.environ.get(name) for name in names) for way, names in NEEDS.items()}


def need(way: str):
    if not ways().get(way):
        raise SignInError("This way to sign in isn't available.")


def fingerprint(verifier: str) -> str:
    """The PKCE sum (S256): everybody may see the result, only the phone knows what went in."""
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


# ------------------------------------------------------------ Google and Apple
async def begin(way: str, challenge: str, timezone: str, callback: str) -> str:
    """Writes the sign-in down and gives the address of the provider's page."""
    need(way)
    provider, state, nonce = PROVIDERS[way], secrets.token_urlsafe(32), secrets.token_urlsafe(16)
    async with Session.begin() as session:
        await session.execute(delete(SignIn).where(SignIn.started_at < func.now() - func.make_interval(0, 0, 0, 0, 1)))
        session.add(SignIn(state_hash=scramble(state), provider=way, challenge=challenge, nonce=nonce, timezone=timezone))
    return f"{provider.page}?" + urlencode({
        "client_id": os.environ[NEEDS[way][0]], "redirect_uri": callback, "response_type": "code",
        "scope": provider.scope, "state": state, "nonce": nonce, **provider.extra})


def fresh(started):
    return started > func.now() - func.make_interval(0, 0, 0, 0, 0, MINUTES)


async def come_back(state: str, code: str, name: str | None, callback: str) -> str:
    """The provider sent the customer back. Gives a code that only the right phone can use, once."""
    async with Session.begin() as session:
        under_way = await session.scalar(
            select(SignIn).where(SignIn.state_hash == scramble(state), SignIn.code_hash.is_(None), fresh(SignIn.started_at)))
    if not under_way:
        raise SignInError(OUT_OF_DATE)
    who = await ask_provider(under_way.provider, code, under_way.nonce, callback)

    ours = secrets.token_urlsafe(32)
    async with Session.begin() as session:
        user_id = await find_or_add(session, under_way.timezone, name or who.get("name"), trusted_email(who),
                                    under_way.provider, who["sub"])
        kept = await session.scalar(
            update(SignIn).where(SignIn.state_hash == scramble(state), SignIn.code_hash.is_(None))
            .values(user_id=user_id, code_hash=scramble(ours)).returning(SignIn.state_hash))
        if not kept:
            raise SignInError(OUT_OF_DATE)
    return ours


async def ask_provider(way: str, code: str, nonce: str, callback: str) -> dict:
    """Trades the code for a signed statement about the customer, and checks every part of it."""
    provider, client = PROVIDERS[way], os.environ[NEEDS[way][0]]
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            reply = await http.post(provider.exchange, data={
                "grant_type": "authorization_code", "code": code, "redirect_uri": callback,
                "client_id": client, "client_secret": client_secret(way)})
        reply.raise_for_status()
        statement = reply.json()["id_token"]
        key = await asyncio.to_thread(provider.keys.get_signing_key_from_jwt, statement)
        who = jwt.decode(statement, key.key, algorithms=["RS256"], audience=client, issuer=provider.issuers,
                         leeway=30, options={"require": ["exp", "iat", "sub"]})
    except (httpx.HTTPError, jwt.PyJWTError, KeyError, ValueError) as e:
        log.warning(f"sign-in: {way} not accepted: {type(e).__name__}")
        raise SignInError("The sign-in didn't work. Please try again.") from e
    if not hmac.compare_digest(who.get("nonce", ""), nonce):
        raise SignInError("The sign-in didn't work. Please try again.")
    return who | {"provider": way}


def client_secret(way: str) -> str:
    """Google gave us a password. Apple wants a new one each time, signed with our private key."""
    if way == "google":
        return os.environ["GOOGLE_CLIENT_SECRET"]
    now = int(time.time())
    return jwt.encode({"iss": os.environ["APPLE_TEAM_ID"], "sub": os.environ["APPLE_CLIENT_ID"],
                       "aud": "https://appleid.apple.com", "iat": now, "exp": now + 300},
                      os.environ["APPLE_PRIVATE_KEY"].replace("\\n", "\n"),
                      algorithm="ES256", headers={"kid": os.environ["APPLE_KEY_ID"]})


def trusted_email(who: dict) -> str | None:
    """An address joins accounts only if the provider itself runs it. Google also signs in people
    with foreign addresses, and those can belong to somebody else by now."""
    email = (who.get("email") or "").lower()
    if not email or str(who.get("email_verified")).lower() != "true":
        return None
    if who["provider"] == "google" and not (email.endswith("@gmail.com") or who.get("hd")):
        return None
    return email


async def finish(code: str, verifier: str) -> str:
    """The phone shows our code and the secret it began with. The code is used up either way."""
    async with Session.begin() as session:
        under_way = await session.scalar(
            delete(SignIn).where(SignIn.code_hash == scramble(code), fresh(SignIn.started_at)).returning(SignIn))
        if under_way and hmac.compare_digest(fingerprint(verifier), under_way.challenge):
            return new_key(session, under_way.user_id)
    raise SignInError(OUT_OF_DATE)


# ------------------------------------------------------------ email
async def send_code(email: str):
    """Sends six digits. It says the same for old and new customers, so nobody can find out who is one."""
    need("email")
    if not codes_per_address.take(email):
        raise SignInError("I sent several codes already. Please wait a few minutes.")
    digits = f"{secrets.randbelow(1_000_000):06}"
    fields = {"code_hash": scramble(email + digits), "tries": 0, "sent_at": func.now()}
    async with Session.begin() as session:
        await session.execute(insert(EmailCode).values(email=email, **fields)
                              .on_conflict_do_update(index_elements=["email"], set_=fields))
    try:
        # Over https, because free hosts often block the ports for sending mail directly.
        async with httpx.AsyncClient(timeout=10) as http:
            reply = await http.post(MAIL_SERVICE,
                                    headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"},
                                    json={"from": os.environ["EMAIL_FROM"], "to": [email],
                                          "subject": f"{digits} is your DayGoof code",
                                          "text": f"Your code is {digits}. It works for {MINUTES} minutes.\n\n"
                                                  "You didn't ask for it? Then ignore this email, and never tell anybody the code."})
        reply.raise_for_status()
    except httpx.HTTPError as e:
        log.warning(f"sign-in: email not sent: {type(e).__name__}")
        raise SignInError("The email couldn't be sent. Please try again.") from e


async def check_code(email: str, digits: str, timezone: str) -> str:
    need("email")
    async with Session.begin() as session:  # the try counts, even if the digits are wrong
        wanted = await session.scalar(
            update(EmailCode).where(EmailCode.email == email, EmailCode.tries < TRIES, fresh(EmailCode.sent_at))
            .values(tries=EmailCode.tries + 1).returning(EmailCode.code_hash))
    if not wanted or not hmac.compare_digest(wanted, scramble(email + digits)):
        raise SignInError("That code isn't right, or it is too old.")
    async with Session.begin() as session:
        if not await session.scalar(delete(EmailCode).where(EmailCode.email == email, EmailCode.code_hash == wanted)
                                    .returning(EmailCode.email)):
            raise SignInError(OUT_OF_DATE)  # somebody else used it a moment ago
        return new_key(session, await find_or_add(session, timezone, None, email))


# ------------------------------------------------------------ the account
async def find_or_add(session: AsyncSession, timezone: str, name: str | None, email: str | None,
                      way: str | None = None, subject: str | None = None) -> UUID:
    """The same person gets the same account: first by the provider's number, then by the address."""
    if way:
        # Two sign-ins of one person at the same moment take turns here.
        await session.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"{way}:{subject}"))))
        known = await session.scalar(
            select(Identity.user_id).where(Identity.provider == way, Identity.subject == subject))
        if known:
            return known
    name = (name or (email or "").split("@")[0] or "Friend")[:80]
    if email:
        await session.execute(insert(User).values(name=name, timezone=timezone, email=email)
                              .on_conflict_do_nothing(index_elements=["email"]))
        user_id = await session.scalar(select(User.id).where(User.email == email))
    else:
        user_id = await session.scalar(insert(User).values(name=name, timezone=timezone).returning(User.id))
    if way:
        session.add(Identity(provider=way, subject=subject, user_id=user_id))
    return user_id


def new_key(session: AsyncSession, user_id: UUID) -> str:
    key = secrets.token_urlsafe(32)
    session.add(ApiToken(token_hash=scramble(key), user_id=user_id, kind="device"))
    return key
