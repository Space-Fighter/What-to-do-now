"""The doors for customers: signing in, signing out, and leaving for good."""
import json
import secrets
from typing import Annotated, Literal
from urllib.parse import parse_qs, quote
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import delete, func, select, update

from src import signin, usage
from src.auth import forget_keys, require_token, scramble
from src.db import Session
from src.models import ApiToken, Base, Block, EmailCode, Schedule, Usage, User
from src.planner import local_now
from src.schemas import CodeIn, EmailIn, FinishIn, Zone

router = APIRouter()
Way = Literal["google", "apple"]


def callback(request: Request, way: str) -> str:
    return f"{str(request.base_url).rstrip('/')}/v1/auth/{way}/callback"


def back_to_app(**facts) -> RedirectResponse:
    """The phone's browser follows this address, and the phone opens the app with it."""
    where = "&".join(f"{name}={quote(value, safe='')}" for name, value in facts.items())
    return RedirectResponse(f"{signin.APP}?{where}", 302, {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.get("/v1/auth/ways")
async def ways():
    return signin.ways()


@router.get("/v1/auth/{way}/start")
async def start(request: Request, way: Way,
                challenge: Annotated[str, Query(pattern=r"^[\w-]{43}$")], timezone: Zone):
    try:
        return RedirectResponse(await signin.begin(way, challenge, timezone, callback(request, way)), 302)
    except signin.SignInError as e:
        raise HTTPException(404, str(e)) from e


@router.api_route("/v1/auth/{way}/callback", methods=["GET", "POST"], include_in_schema=False)
async def come_back(request: Request, way: Way):
    """Google comes back with an address, Apple with a form. Then it goes straight on to the app."""
    if request.method == "POST":
        body = await request.body()
        given = {k: v[0] for k, v in parse_qs(body[:20_000].decode(errors="replace")).items()}
    else:
        given = dict(request.query_params)
    if "code" not in given or "state" not in given:
        return back_to_app(error="stopped")  # the customer pressed Cancel
    try:
        code = await signin.come_back(given["state"], given["code"], apple_name(given.get("user")), callback(request, way))
        return back_to_app(code=code)
    except signin.SignInError as e:
        return back_to_app(error=str(e))


def apple_name(text: str | None) -> str | None:
    """Apple tells the name only the very first time, next to the signed statement."""
    try:
        name = json.loads(text or "{}").get("name") or {}
        return " ".join(str(name[part]) for part in ("firstName", "lastName") if name.get(part)) or None
    except (ValueError, AttributeError):
        return None


@router.post("/v1/auth/finish")
async def finish(given: FinishIn):
    try:
        return {"key": await signin.finish(given.code, given.verifier)}
    except signin.SignInError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/v1/auth/email")
async def send_code(given: EmailIn):
    try:
        await signin.send_code(given.email)
    except signin.SignInError as e:
        raise HTTPException(429, str(e)) from e
    return {"sent": True}


@router.post("/v1/auth/email/check")
async def check_code(given: CodeIn):
    try:
        return {"key": await signin.check_code(given.email, given.code, given.timezone)}
    except signin.SignInError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/v1/auth/sign-out")
async def sign_out(authorization: Annotated[str | None, Header()] = None):
    """Ends this phone's key. Other phones stay signed in."""
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        await session.execute(update(ApiToken).where(ApiToken.token_hash == scramble(authorization.removeprefix("Bearer ")))
                              .values(revoked_at=func.now()))
    forget_keys(user_id)
    return {"signed_out": True}


@router.get("/v1/account")
async def account(authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        me = await session.get_one(User, user_id)
        today = (await local_now(session, user_id)).date()
        spent = await session.scalar(select(Usage.micros).where(Usage.user_id == user_id, Usage.day == today)) or 0
        customer = await usage.is_customer(session, user_id)
        plus = usage.gemini() and me.plus and customer
        thinks = usage.paid() or plus or not customer
        claude = await session.scalar(select(ApiToken).where(*claude_keys(user_id)).order_by(ApiToken.expires_at.desc()).limit(1))
    most = usage.limit("DAILY_DOLLARS_EACH", "0.15")
    return {"id": me.id, "name": me.name, "email": me.email, "timezone": me.timezone,
            "thinks": thinks,  # does the server think? If not, the phone needs a model of its own
            "plus": plus,
            "claude": {"last_used": claude.last_used_at} if claude else None,
            "used_today": min(100, round(100 * spent / most)) if (usage.paid() or plus) and most else None}


def claude_keys(user_id: UUID):
    """The keys that open /mcp for this customer and still work."""
    return (ApiToken.user_id == user_id, ApiToken.kind == "agent",
            ApiToken.revoked_at.is_(None), ApiToken.expires_at > func.now())


async def end_claude_keys(session, user_id: UUID):
    await session.execute(update(ApiToken).where(*claude_keys(user_id)).values(revoked_at=func.now()))


@router.post("/v1/claude-key")
async def claude_key(request: Request, authorization: Annotated[str | None, Header()] = None):
    """The customer's own Claude, or another AI that speaks MCP, uses this key for their plan.
    It is shown once, because only its fingerprint is kept. The one before it stops."""
    user_id = await require_token(authorization, "device")
    key = secrets.token_urlsafe(32)
    async with Session.begin() as session:
        await session.execute(select(User.id).where(User.id == user_id).with_for_update())  # two taps, one key
        await end_claude_keys(session, user_id)
        session.add(ApiToken(token_hash=scramble(key), user_id=user_id, kind="agent"))
    forget_keys(user_id)
    return JSONResponse({"address": f"{str(request.base_url).rstrip('/')}/mcp", "key": key}, headers={"Cache-Control": "no-store"})


@router.delete("/v1/claude-key")
async def disconnect_claude(authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        await end_claude_keys(session, user_id)
    forget_keys(user_id)
    return {"disconnected": True}


@router.delete("/v1/account")
async def leave(authorization: Annotated[str | None, Header()] = None):
    """Deletes the customer and everything about them, at once and for good."""
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        await delete_everything(session, user_id)
    forget_keys(user_id)
    return {"deleted": True}


async def delete_everything(session, user_id: UUID):
    """Goes through every table that knows the customer, so a new table can't be forgotten."""
    email = await session.scalar(select(User.email).where(User.id == user_id))
    await session.execute(delete(EmailCode).where(EmailCode.email == email))
    for table in reversed(Base.metadata.sorted_tables):  # first what points at others
        if table is Block.__table__:
            days = select(Schedule.id).where(Schedule.user_id == user_id)
            await session.execute(delete(table).where(table.c.schedule_id.in_(days)))
        elif "user_id" in table.c:
            await session.execute(delete(table).where(table.c.user_id == user_id))
    await session.execute(delete(User).where(User.id == user_id))
