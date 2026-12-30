"""Turns the paid version on or off for one customer, until the app can take payments:

    docker compose run --rm -T server python -m src.plus someone@example.com on
"""
import asyncio
import sys

from sqlalchemy import update

from src.db import Session
from src.models import User


async def main(email: str, plus: bool):
    async with Session.begin() as session:
        found = (await session.execute(update(User).where(User.email == email).values(plus=plus))).rowcount
    print(f"{email}: {'on' if plus else 'off'}" if found else "No customer has this address.")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("on", "off"):
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2] == "on"))
