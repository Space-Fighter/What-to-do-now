"""For hosts without a terminal, such as Render: makes me and my two keys from the settings.

Runs at every start. If a key in the settings is new, it takes the place of the old one.

    OWNER_NAME=Sam OWNER_TIMEZONE=Asia/Kolkata DEVICE_KEY=... AGENT_KEY=... python -m scripts.first_start
"""
import asyncio
import os
import sys
from zoneinfo import ZoneInfo

from sqlalchemy import exists, func, select, update

from src.auth import scramble
from src.db import Session, engine
from src.models import ApiToken, Identity, User

SHORTEST = 32


async def first_start(name, timezone, keys):
    ZoneInfo(timezone)  # stops here if the name is misspelled
    if any(len(key) < SHORTEST for key in keys.values()):
        sys.exit(f"DEVICE_KEY and AGENT_KEY need at least {SHORTEST} characters.")
    async with Session.begin() as session:
        me = await session.scalar(select(User).where(
            # A customer may have my name. Customers have an address, or an identity at Google or Apple.
            User.name == name, User.email.is_(None), ~exists().where(Identity.user_id == User.id)))
        if me is None:
            me = User(name=name, timezone=timezone)
            session.add(me)
            await session.flush()
        me.timezone = timezone
        for kind, key in keys.items():
            if await session.scalar(select(ApiToken.user_id).where(ApiToken.token_hash == scramble(key))):
                continue
            await session.execute(
                update(ApiToken)
                .where(ApiToken.user_id == me.id, ApiToken.kind == kind, ApiToken.revoked_at.is_(None))
                .values(revoked_at=func.now()))
            session.add(ApiToken(token_hash=scramble(key), user_id=me.id, kind=kind))
    await engine.dispose()


if __name__ == "__main__":
    try:
        settings = [os.environ[name] for name in ("OWNER_NAME", "OWNER_TIMEZONE", "DEVICE_KEY", "AGENT_KEY")]
    except KeyError as missing:
        sys.exit(f"The setting {missing} is missing.")
    asyncio.run(first_start(settings[0], settings[1], {"device": settings[2], "agent": settings[3]}))
