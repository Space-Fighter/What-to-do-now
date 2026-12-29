"""Adds me as a user and prints my two secret keys. They are shown only once.

    python -m scripts.create_tokens "Sam" Asia/Kolkata
"""
import asyncio
import secrets
import sys
from zoneinfo import ZoneInfo

import segno

from src.auth import scramble
from src.db import Session, engine
from src.models import ApiToken, User


async def create_tokens(name, timezone):
    ZoneInfo(timezone)  # stops here if the name is misspelled
    keys = {kind: secrets.token_urlsafe(32) for kind in ("agent", "device")}
    async with Session.begin() as session:
        me = User(name=name, timezone=timezone)
        session.add(me)
        await session.flush()  # now the database knows me, so the keys can point to me
        for kind, key in keys.items():
            session.add(ApiToken(token_hash=scramble(key), user_id=me.id, kind=kind))
    await engine.dispose()
    return keys


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    keys = asyncio.run(create_tokens(sys.argv[1], sys.argv[2]))
    print("Scan this with the phone's camera to copy the device key:")
    segno.make(keys["device"], micro=False).terminal()
    print("For Claude   (agent key): ", keys["agent"])
    print("For my phone (device key):", keys["device"])
