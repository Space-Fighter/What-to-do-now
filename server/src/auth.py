"""Who is calling?"""
import hashlib
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, update

from src.db import Session
from src.models import ApiToken


def scramble(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def require_token(header: str | None, kind: str) -> UUID:
    token = (header or "").removeprefix("Bearer ")

    async with Session.begin() as session:
        user_id = await session.scalar(
            update(ApiToken)
            .where(ApiToken.token_hash == scramble(token),
                   ApiToken.kind == kind,
                   ApiToken.revoked_at.is_(None))
            .values(last_used_at=func.now())
            .returning(ApiToken.user_id))

    if user_id is None:
        raise HTTPException(401, "Token not accepted")
    return user_id
