"""Makes a new key and prints it once. The old keys of that kind stop working within a minute.

    python -m scripts.replace_key "Sam" device https://daygoof.example.org

With the server's address, a device key comes with the code that connects the phone.
"""
import asyncio
import secrets
import sys

from sqlalchemy import func, select, update

from scripts.create_tokens import show_device_key
from src.auth import scramble
from src.db import Session, engine
from src.models import ApiToken, User


async def replace_key(name, kind):
    key = secrets.token_urlsafe(32)
    async with Session.begin() as session:
        me = (await session.scalars(select(User.id).where(User.name == name))).one()
        await session.execute(
            update(ApiToken)
            .where(ApiToken.user_id == me, ApiToken.kind == kind, ApiToken.revoked_at.is_(None))
            .values(revoked_at=func.now()))
        session.add(ApiToken(token_hash=scramble(key), user_id=me, kind=kind))
    await engine.dispose()
    return key


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    key = asyncio.run(replace_key(*sys.argv[1:3]))
    if sys.argv[2] == "device":
        show_device_key(key, *sys.argv[3:])
    else:
        print("The new key:", key)
