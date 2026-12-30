"""Who is calling?"""
import hashlib
import time
from urllib.parse import quote
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, update

from src.db import Session
from src.limits import Limit
from src.models import ApiToken

# A key that was right a moment ago isn't looked up again. So a read doesn't cost
# a write each time. The price: a revoked key still works for up to a minute.
REMEMBER_SECONDS = 60
checked: dict[tuple[str, str], tuple[UUID, float]] = {}

by_key = Limit(per_minute=120, burst=60)


def scramble(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def connect_link(address: str, key: str) -> str:
    """What the QR code says: the server's own page, with the key behind the #."""
    return f"{address.rstrip('/')}/connect#{quote(key, safe='')}"


async def require_token(header: str | None, kind: str) -> UUID:
    key = scramble((header or "").removeprefix("Bearer ")), kind

    user_id, until = checked.get(key, (None, 0))
    if time.monotonic() >= until:
        checked.pop(key, None)
        user_id = await look_up(*key)
        if user_id is None:
            raise HTTPException(401, "Token not accepted")
        checked[key] = user_id, time.monotonic() + REMEMBER_SECONDS

    if not by_key.take(key):
        raise HTTPException(429, "Too many requests. Try again in a minute")
    return user_id


def forget_keys(user_id: UUID):
    """After signing out or deleting the account, the keys must stop at once."""
    for key in [key for key, (owner, _) in checked.items() if owner == user_id]:
        del checked[key]


async def look_up(token_hash: str, kind: str) -> UUID | None:
    """Finds the owner of a valid key, and writes down that the key was used."""
    async with Session.begin() as session:
        return await session.scalar(
            update(ApiToken)
            .where(ApiToken.token_hash == token_hash,
                   ApiToken.kind == kind,
                   ApiToken.revoked_at.is_(None),
                   ApiToken.expires_at > func.now())
            .values(last_used_at=func.now())
            .returning(ApiToken.user_id))
