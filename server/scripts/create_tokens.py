"""Adds me as a user and prints my two secret keys. They are shown only once.

    python -m scripts.create_tokens "Sam" Asia/Kolkata https://daygoof.example.org

With the server's address, the code on the screen connects the phone. Without it, it only holds the key.
"""
import asyncio
import secrets
import sys
from zoneinfo import ZoneInfo

import segno

from src.auth import connect_link, scramble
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


def show_device_key(key, address=None):
    """The code for the phone's camera, and the key itself."""
    print("Scan this with the phone's camera to connect the app:" if address
          else "Scan this with the phone's camera to copy the device key:")
    segno.make(connect_link(address, key) if address else key, micro=False).terminal(compact=True)
    print()  # the code ends without a new line
    print("For my phone (device key):", key)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    keys = asyncio.run(create_tokens(*sys.argv[1:3]))
    print("For Claude   (agent key): ", keys["agent"])
    show_device_key(keys["device"], *sys.argv[3:])
