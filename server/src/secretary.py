"""The secretary. When I skip a task, it argues once, with a true reason from my own plan.
Then I decide, and it does what I say. Nothing in this file needs the AI."""
from datetime import datetime, time, timedelta
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from src import memory, planner
from src.models import Block
from src.schemas import Answer
from src.turn import Turn

SHORT = 15  # minutes. Beginning is the hard part, so it asks for a small beginning
EVENING = time(22)  # later than this doesn't count as free time

SHORTER, KEEP = "15 minutes now", "Okay, I’ll do it"
ANYWAY, URGENT, DROP = "Skip it anyway", "Something urgent came up", "It’s not important anymore"

# Other ways to say the same. Everything else goes to Claude.
YES = {"yes", "yeah", "ok", "okay", "fine", "fine 15 minutes", "you're right", "i'll do it", "okay i'll do it", "let's do it"}
LESS = {"15 minutes now", "15 minutes", "just 15 minutes", "okay 15 minutes", "yes 15 minutes"}
BACK = {"undo", "undo that", "undo it", "take that back"}
NO = {"skip it anyway", "skip anyway", "skip", "skip it", "no", "no skip it", "nope", "i'm sure", "still skip it"}
UNIMPORTANT = {"it's not important anymore", "not important anymore", "it's no longer important", "no longer important", "not important"}
SOMETHING_URGENT = {"something urgent came up", "something urgent", "something came up", "it's urgent"}


async def push_back(session: AsyncSession, turn: Turn, block_id: UUID) -> str:
    """Skips the task, so my word counts even if I say nothing more. Then it argues."""
    now = await planner.local_now(session, turn.user_id)
    plans = await planner.days_between(session, turn.user_id, now.date() - timedelta(days=7), now.date())
    found = next(((p, b) for p in plans for b in p.blocks if b.id == block_id), None)
    if found is None:
        return "That task isn’t in your plan anymore."
    plan, block = found
    if block.status == "done":
        return f"{block.title} is already done."
    if block.status != "skip":
        await planner.save_answer(session, turn.user_id, Answer(
            id=uuid4(), block_id=block.id, action="skip", at=planner.after_presses(block, now)))
        planner.mark_changed(session, turn)

    over = plan.day != now.date() or block.end <= now.time()
    if over or block.pinned or block.category == "break":
        return f"{block.title} is skipped. Its time is free again."

    fixed = await memory.fixed_times(session, turn.user_id, plan.day)
    why = reason(now, plan, block, [p for p in plans if p.day < plan.day], fixed)
    small = block.start <= now.time() and left(now, block) > SHORT
    turn.about = block.id
    turn.choices = [SHORTER if small else KEEP, ANYWAY, URGENT, DROP]
    offer = f"How about just {SHORT} minutes now?" if small else "Do it after all?"
    return f"{block.title} is skipped. But are you sure? {why} {offer}"


def left(now: datetime, block) -> int:
    return block.end.hour * 60 + block.end.minute - now.hour * 60 - now.minute


def reason(now: datetime, plan, block, past, fixed) -> str:
    """The strongest true reason. A made-up one would cost my trust."""
    title = block.title.casefold()
    before = [(p.day, b.status) for p in reversed(past) for b in p.blocks if b.title.casefold() == title]
    skipped = [day for day, status in before if status == "skip"]
    if len(skipped) > 1:
        return f"You already skipped it {len(skipped)} times in the last week."
    if skipped:
        yesterday = skipped[0] == now.date() - timedelta(days=1)
        return f"You skipped it {'yesterday' if yesterday else f'on {skipped[0]:%A}'} too."

    in_a_row = next((i for i, (_, status) in enumerate(before) if status != "done"), len(before))
    if in_a_row > 1:
        return f"You did it the last {in_a_row} times. Don’t stop now."

    need = planner.length(block)
    others = [b for b in plan.blocks if b.id != block.id and not b.status]
    if not has_room(max(now.time(), block.end), [*others, *fixed], need):
        return f"You have no other {need} free minutes today."
    done = sum(b.status == "done" for b in plan.blocks)
    if done > 1:
        return f"You finished {done} tasks today, and this would be one more."
    return f"It is only {need} minutes." if need <= 60 else "You put it in your plan for a reason."


def has_room(begin: time, taken, minutes: int) -> bool:
    """Is there a gap of this length before the evening ends?"""
    minute = lambda t: t.hour * 60 + t.minute
    free_from = minute(begin)
    for b in sorted(taken, key=lambda b: b.start):
        if minute(min(b.start, EVENING)) - free_from >= minutes:
            return True
        free_from = max(free_from, minute(b.end))
    return minute(EVENING) - free_from >= minutes


async def settle(session: AsyncSession, turn: Turn, words: str) -> str | None:
    """My answer to its argument. None means: I used my own words, so Claude has to read them."""
    block = await session.get(Block, turn.just_skipped)
    known = LESS | YES | BACK | NO | UNIMPORTANT | SOMETHING_URGENT
    if words not in known:
        return None
    if block is None or block.deleted_at:
        return "That task isn’t in your plan anymore."

    if words in SOMETHING_URGENT:
        turn.about = block.id  # we still talk about the same task
        return "Okay, that comes first. What is it, and how long does it take?"
    if words in UNIMPORTANT:
        await planner.hide_block(session, turn.user_id, block.id)
        return f"Then it goes. I took {block.title} out of your plan. Say undo if you want it back."
    if words in NO:
        return f"You’re the boss. {block.title} stays skipped, and {block.start:%H:%M} to {block.end:%H:%M} is free."

    now = await planner.local_now(session, turn.user_id)
    begun = block.start <= now.time()
    # A plain yes means what I was offered: the short version if the task has begun, else all of it.
    short = words in LESS or words in YES and begun and not 0 < left(now, block) <= SHORT
    result = await planner.reopen_block(session, turn.user_id, block.id, SHORT if short else None)
    return f"Good. {result['title']} is yours until {result['end']}." if begun or short \
        else f"Good. {result['title']} stays at {result['start']}."
