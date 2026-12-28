"""Who is calling?"""
import hashlib

from fastapi import HTTPException


async def require_token(pool, header: str | None, kind: str) -> str:
    token = (header or "").removeprefix("Bearer ")

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    user_id = await pool.fetchval(
        """
        update api_tokens set last_used_at = now()
        where token_hash = $1
          and kind = $2
          and revoked_at is null
        returning user_id
        """,
        token_hash, kind)

    if user_id is None:
        raise HTTPException(401, "Token not accepted")
    return user_id
