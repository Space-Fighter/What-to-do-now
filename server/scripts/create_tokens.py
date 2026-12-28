"""Adds me as a user and prints my two secret keys. They are shown only once.

    python -m scripts.create_tokens "Sam" Asia/Kolkata
"""
import asyncio
import hashlib
import secrets
import sys
from zoneinfo import ZoneInfo

from src import db


async def create_tokens(name, timezone):
    ZoneInfo(timezone)  # stops here if the name is misspelled
    keys = {kind: secrets.token_urlsafe(32) for kind in ("agent", "device")}
    async with await db.open_pool() as pool:
        async with pool.acquire() as conn, conn.transaction():
            user_id = await conn.fetchval(
                "insert into users (name, timezone) values ($1, $2) returning id",
                name, timezone)
            for kind, key in keys.items():
                await conn.execute(
                    "insert into api_tokens (token_hash, user_id, kind) values ($1, $2, $3)",
                    hashlib.sha256(key.encode()).hexdigest(), user_id, kind)
    return keys


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    keys = asyncio.run(create_tokens(sys.argv[1], sys.argv[2]))
    print("For Claude   (agent key): ", keys["agent"])
    print("For my phone (device key):", keys["device"])
