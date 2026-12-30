"""What the messages cost, and when to stop. Used only with the paid API."""
import math
import os
from dataclasses import dataclass

from sqlalchemy import exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src import planner
from src.models import Identity, Usage, User


@dataclass(frozen=True)
class Price:
    """Dollars for a million tokens. That is the same number as millionths of a dollar for one token."""
    fresh: float
    written: float  # put into the cache
    cached: float   # read from the cache
    out: float


# From platform.claude.com, December 2026. A new model needs a line here, or it isn't used.
PRICES = {
    "claude-haiku-5-5": Price(0.10, 0.125, 0.01, 0.50),
    "claude-sonnet-5-6": Price(2.00, 2.50, 0.10, 10.00),
}


class Spent(Exception):
    """No room left. The text is meant for the customer."""


def paid() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def limit(name: str, dollars: str) -> int:
    return round(float(os.environ.get(name, dollars)) * 1_000_000)


def cost(model: str, used) -> int:
    """The price of one call, in millionths of a dollar, rounded up."""
    price = PRICES[model]
    return math.ceil(used.input_tokens * price.fresh + (used.cache_creation_input_tokens or 0) * price.written
                     + (used.cache_read_input_tokens or 0) * price.cached + used.output_tokens * price.out)


async def is_customer(session: AsyncSession, user_id) -> bool:
    """Everybody who signed in. I alone came in with a key that a script made."""
    customer = or_(User.email.is_not(None), exists().where(Identity.user_id == User.id))
    return bool(await session.scalar(select(User.id).where(User.id == user_id, customer)))


async def room(session: AsyncSession, user_id) -> int:
    """How much this customer may still spend today. I alone, on my own subscription, have no limit here."""
    if not paid():
        if await is_customer(session, user_id):  # my subscription is for me alone, so customers bring their own
            raise Spent("Ask your own Claude for that: open the Claude app and tell it there. "
                        "If it isn't connected yet, open Settings, Your Claude. ")
        return 0
    today = (await planner.local_now(session, user_id)).date()
    everybody = await session.scalar(
        select(func.coalesce(func.sum(Usage.micros), 0)).where(Usage.day >= today.replace(day=1)))
    if everybody >= limit("MONTHLY_DOLLARS", "20"):
        raise Spent("I'm taking a break from thinking until next month. ")
    mine = await session.scalar(select(Usage.micros).where(Usage.user_id == user_id, Usage.day == today)) or 0
    left = limit("DAILY_DOLLARS_EACH", "0.15") - mine
    if left <= 0:
        raise Spent("You've used up today's thinking. I'm back tomorrow. ")
    return left


async def add(session: AsyncSession, user_id, micros: int, messages: int = 0):
    today = (await planner.local_now(session, user_id)).date()
    line = insert(Usage).values(user_id=user_id, day=today, messages=messages, micros=micros)
    await session.execute(line.on_conflict_do_update(
        index_elements=["user_id", "day"],
        set_={"messages": Usage.messages + line.excluded.messages, "micros": Usage.micros + line.excluded.micros}))
