"""Which AI answers a message, what that costs, and when to stop."""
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
    # From price lists of others, 30 December 2026: ai.google.dev was out of reach. Cached tokens count
    # as fresh ones here, so a customer's day can only cost less than this says.
    "gemini-3.5-flash-lite": Price(0.30, 0.30, 0.30, 2.50),
}


class Spent(Exception):
    """No room left. The text is meant for the customer."""


def paid() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def gemini() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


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


async def way(session: AsyncSession, turn) -> tuple[str, int]:
    """Who thinks about this message, and how much it may cost.

    "runner": my own subscription, for me alone. "claude" and "gemini": an API that I pay for.
    "phone": the free model on the customer's own phone.
    """
    if paid():
        return "claude", await room(session, turn.user_id)
    if not await is_customer(session, turn.user_id):
        return "runner", 0
    if gemini() and await session.scalar(select(User.plus).where(User.id == turn.user_id)):
        try:
            return "gemini", await room(session, turn.user_id)
        except Spent:
            if not turn.can_think:
                raise
    if turn.can_think:
        return "phone", 0
    raise Spent("I need my free brain on your phone for that. You can load it in Settings. ")


async def room(session: AsyncSession, user_id) -> int:
    """How much this customer may still spend today."""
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
