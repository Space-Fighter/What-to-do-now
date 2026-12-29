"""The rules. Both doors, /mcp and /v1, use these functions."""
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from src.models import ApiToken, Block, Note, PlanChange, ProgressLog, Schedule, User
from src.schemas import Answer, BlockChanges, BlockIn, BlockOut

# Loads the tasks of all the days, together with their presses, in one extra query.
WITH_BLOCKS = selectinload(Schedule.blocks).joinedload(Block.presses)


class PlanError(ToolError):
    """A broken rule, explained in words that Claude can act on.

    It has to be a ToolError: the MCP library hides the text of any other error.
    """


# ------------------------------------------------------------ the rules
def find_overlap(blocks):
    in_order = sorted(blocks, key=lambda b: b.start)

    for before, current in zip(in_order, in_order[1:]):
        if current.start < before.end:
            return before, current
    return None


def check_overlap(blocks):
    if clash := find_overlap(blocks):
        before, current = clash
        raise PlanError(f"{current.start:%H:%M} {current.title} overlaps "
                        f"{before.start:%H:%M} {before.title}")


def check_free(open_blocks, answered):
    """A finished or skipped task gives its time back. Only its start time stays its own."""
    check_overlap(open_blocks)
    taken = {b.start: b for b in answered}
    for b in open_blocks:
        if b.start in taken:
            raise PlanError(f"{b.start:%H:%M} is the start of {taken[b.start].title}, which is "
                            "already answered. Start at least one minute later.")


async def local_now(session: AsyncSession, user_id):
    user = await session.get_one(User, user_id)
    return datetime.now(ZoneInfo(user.timezone))


def starts_soon(now: datetime, day: date, blocks):
    """A warning if the phone may not hear about a task in time."""
    for b in blocks:
        start = datetime.combine(day, b.start, now.tzinfo)
        if now <= start <= now + timedelta(minutes=20):
            return (f"{b.start:%H:%M} {b.title} starts very soon. "
                    "Ask the user to open the app, so the phone gets it in time.")
    return None


def as_json(block):
    return BlockOut.model_validate(block).model_dump(mode="json")


# ------------------------------------------------------------ for Claude
async def read_schedule(session: AsyncSession, user_id, day: date | None = None):
    newest = (select(Note.body)
              .where(Note.user_id == user_id)
              .order_by(Note.created_at.desc())
              .limit(5))
    seen = (select(func.max(ApiToken.last_used_at))
            .where(ApiToken.user_id == user_id, ApiToken.kind == "device"))
    # Three answers in one trip to the database.
    timezone, notes, seen = (await session.execute(
        select(User.timezone, func.array(newest.scalar_subquery()), seen.scalar_subquery())
        .where(User.id == user_id))).one()

    now = datetime.now(ZoneInfo(timezone))
    day = day or now.date()
    plan = await session.scalar(
        select(Schedule)
        .where(Schedule.user_id == user_id, Schedule.day == day)
        .options(WITH_BLOCKS))

    return {
        "date": day.isoformat(),
        "now": f"{now:%Y-%m-%d %H:%M}",
        "version": plan.version if plan else 0,
        "phone_last_seen": f"{seen.astimezone(now.tzinfo):%Y-%m-%d %H:%M}" if seen else None,
        "blocks": [as_json(b) for b in plan.blocks] if plan else [],
        "notes": notes,
    }


async def save_schedule(session: AsyncSession, user_id, day: date, blocks: list[BlockIn],
                        expected_version: int):
    """Replaces a day, but only if nobody changed it since it was read."""
    plan = await session.scalar(
        insert(Schedule)
        .values(user_id=user_id, day=day)
        .on_conflict_do_update(
            index_elements=["user_id", "day"],
            set_={"version": Schedule.version + 1},
            where=Schedule.version == expected_version)
        .returning(Schedule)
        .options(WITH_BLOCKS))
    if plan is None or plan.version != expected_version + 1:
        raise PlanError("This day was changed after you read it, so nothing was saved. "
                        "Call get_schedule again, and plan from its new version.")

    remember(session, plan, "a new plan for the day")
    old = {b.start: b for b in plan.blocks}
    answered = [b for b in plan.blocks if b.status]
    kept = {(b.start, b.title) for b in answered}
    new = [b for b in blocks if (b.start, b.title) not in kept]
    check_free(new, answered)

    starts = {b.start for b in answered + new}
    for start, block in old.items():
        if start not in starts:
            block.deleted_at = func.now()

    for b in new:
        if b.start in old:
            change(old[b.start], b.model_dump())
        else:
            session.add(Block(schedule_id=plan.id, **b.model_dump()))

    saved = {"date": day.isoformat(), "version": plan.version}
    if warning := starts_soon(await local_now(session, user_id), day, new):
        saved["warning"] = warning
    return saved


def change(block: Block, values: dict):
    for name, value in values.items():
        setattr(block, name, value)


async def open_day_of(session: AsyncSession, user_id, block_id: UUID):
    """Finds a task of mine. Raises the version of its day, which also locks the day."""
    day_id = await session.scalar(
        update(Schedule)
        .where(Schedule.user_id == user_id,
               Schedule.id == Block.schedule_id,
               Block.id == block_id, Block.deleted_at.is_(None))
        .values(version=Schedule.version + 1)
        .returning(Schedule.id)
        .execution_options(synchronize_session=False))
    if day_id is None:
        raise PlanError("There is no such block. Call get_schedule for the current ids.")
    plan = await session.get_one(Schedule, day_id, options=[WITH_BLOCKS])
    return plan, next(b for b in plan.blocks if b.id == block_id)


async def change_block(session: AsyncSession, user_id, block_id: UUID, changes: BlockChanges):
    plan, block = await open_day_of(session, user_id, block_id)
    try:
        checked = BlockIn.model_validate(
            as_json(block) | changes.model_dump(exclude_unset=True, mode="json"))
    except ValidationError as e:
        raise PlanError(e.errors()[0]["msg"]) from e
    remember(session, plan, f"a change to {block.title}")
    others = [b for b in plan.blocks if b is not block]
    answered = [b for b in others if b.status]
    still_open = [b for b in others if not b.status]
    (answered if block.status else still_open).append(checked)
    check_free(still_open, answered)

    change(block, checked.model_dump())

    result = as_json(block)
    if warning := starts_soon(await local_now(session, user_id), plan.day, [block]):
        result["warning"] = warning
    return result


async def hide_block(session: AsyncSession, user_id, block_id: UUID):
    plan, block = await open_day_of(session, user_id, block_id)
    remember(session, plan, f"taking out {block.title}")
    block.deleted_at = func.now()
    return {"deleted": str(block_id)}


def remember(session: AsyncSession, plan: Schedule, what: str):
    """Keeps a copy of the day, just before it changes."""
    session.add(PlanChange(user_id=plan.user_id, schedule_id=plan.id, what=what,
                           before=[as_json(b) for b in plan.blocks]))


def later(t: time, minutes: int) -> time:
    """The time so many minutes later, or earlier. It must stay within the day."""
    moved = datetime.combine(date(2000, 1, 1), t) + timedelta(minutes=minutes)
    if moved.date() != date(2000, 1, 1):
        raise PlanError(f"{t:%H:%M} moved by {minutes} minutes would leave the day. "
                        "Move fewer tasks, or put the last ones on another day.")
    return moved.time()


def length(block) -> int:
    in_minutes = lambda t: t.hour * 60 + t.minute
    return in_minutes(block.end) - in_minutes(block.start)


def move(plan: Schedule, places: dict[Block, tuple[time, time]]):
    """Gives tasks new times, all at once. Checks the whole day first."""
    was = {b: f"{b.start:%H:%M}" for b in places}
    for block, (start, end) in places.items():
        block.start, block.end = start, end
    check_free([b for b in plan.blocks if not b.status], [b for b in plan.blocks if b.status])
    return [{"title": b.title, "was": was[b], "start": f"{b.start:%H:%M}", "end": f"{b.end:%H:%M}"}
            for b in sorted(places, key=lambda b: b.start)]


async def shift_blocks(session: AsyncSession, user_id, day: date | None, minutes: int,
                       starting_from: time | None):
    now = await local_now(session, user_id)
    day = day or now.date()
    is_today = day == now.date()

    plan = await session.scalar(
        update(Schedule)
        .where(Schedule.user_id == user_id, Schedule.day == day)
        .values(version=Schedule.version + 1)
        .returning(Schedule)
        .options(WITH_BLOCKS)
        .execution_options(synchronize_session=False))
    moving = [b for b in plan.blocks if not b.status
              and (starting_from is None or b.start >= starting_from)
              and not (is_today and b.end <= now.time())] if plan else []
    if not moving:
        raise PlanError("There is no open task to move.")

    remember(session, plan, f"moving tasks by {minutes} minutes")
    places = {b: (later(b.start, minutes), later(b.end, minutes)) for b in moving}
    if is_today and minutes < 0 and min(places.values())[0] < now.time():
        raise PlanError(f"It is already {now:%H:%M}, and a task would start before that.")
    result = {"date": day.isoformat(), "moved": move(plan, places)}
    if warning := starts_soon(now, day, moving):
        result["warning"] = warning
    return result


async def swap_blocks(session: AsyncSession, user_id, one: UUID, other: UUID):
    """Two tasks change places. Each keeps its length."""
    if one == other:
        raise PlanError("Choose two different tasks.")
    plan, first = await open_day_of(session, user_id, one)
    second = next((b for b in plan.blocks if b.id == other), None)
    if second is None:
        raise PlanError("Both tasks must be on the same day.")
    if first.status or second.status:
        raise PlanError("A task that is done or skipped can't be moved.")
    if second.start < first.start:
        first, second = second, first

    remember(session, plan, f"swapping {first.title} and {second.title}")
    begin, finish = first.start, second.end
    moved = move(plan, {second: (begin, later(begin, length(second))),
                        first: (later(finish, -length(first)), finish)})
    result = {"date": plan.day.isoformat(), "moved": moved}
    if warning := starts_soon(await local_now(session, user_id), plan.day, [first, second]):
        result["warning"] = warning
    return result


async def undo_change(session: AsyncSession, user_id):
    """Puts a day back as it was before the last change. Answers that I gave since then stay."""
    last = await session.scalar(
        select(PlanChange)
        .where(PlanChange.user_id == user_id, PlanChange.undone_at.is_(None))
        .order_by(PlanChange.made_at.desc())
        .limit(1)
        .with_for_update())
    if last is None:
        raise PlanError("There is nothing to undo.")
    last.undone_at = func.now()

    plan = await session.scalar(
        update(Schedule)
        .where(Schedule.id == last.schedule_id)
        .values(version=Schedule.version + 1)
        .returning(Schedule)
        .options(WITH_BLOCKS)
        .execution_options(synchronize_session=False))
    before = {UUID(b["id"]): BlockIn.model_validate(b) for b in last.before}
    rows = await session.scalars(
        select(Block)
        .where(Block.id.in_([*before, *(b.id for b in plan.blocks)]))
        .options(joinedload(Block.presses)))
    known = {b.id: b for b in rows.unique()}

    answered = [b for b in known.values() if b.status and b.deleted_at is None]
    reopened = {i: values for i, values in before.items() if not known[i].status}
    check_free(list(reopened.values()), answered)
    for block in known.values():
        if block.id in reopened:
            change(block, reopened[block.id].model_dump())
        if not block.status:
            block.deleted_at = None if block.id in before else func.now()
    return {"date": plan.day.isoformat(), "undone": last.what}


async def days_between(session: AsyncSession, user_id, first: date, last: date):
    return (await session.scalars(
        select(Schedule)
        .where(Schedule.user_id == user_id,
               Schedule.day.between(first, last))
        .order_by(Schedule.day)
        .options(WITH_BLOCKS))).all()


async def read_progress(session: AsyncSession, user_id, first: date, last: date):
    if not 0 <= (last - first).days < 92:
        raise PlanError("Ask for 1 to 92 days, with the earlier date first.")

    plans = await days_between(session, user_id, first, last)
    return [{
        "day": plan.day.isoformat(),
        "title": block.title,
        "category": block.category,
        "status": block.status or "no_answer",
        "snoozed": sum(p.action == "snooze" for p in block.presses),
    } for plan in plans for block in plan.blocks]


async def save_note(session: AsyncSession, user_id, text: str):
    session.add(Note(user_id=user_id, body=text))
    return {"saved": True}


# ------------------------------------------------------------ for the phone
async def read_sync(session: AsyncSession, user_id, first: date):
    plans = await days_between(session, user_id, first, first + timedelta(days=6))

    etag = '"' + ",".join(f"{p.day}:{p.version}" for p in plans) + '"'
    days = [{"day": p.day.isoformat(), "version": p.version,
             "blocks": [as_json(b) for b in p.blocks]} for p in plans]
    return etag, days


async def save_answer(session: AsyncSession, user_id, a: Answer):
    day_id = await session.scalar(
        select(Block.schedule_id)
        .join(Schedule, Schedule.id == Block.schedule_id)
        .where(Block.id == a.block_id, Schedule.user_id == user_id))
    if day_id is None:
        return
    is_new = await session.scalar(
        insert(ProgressLog)
        .values(user_id=user_id, **a.model_dump())
        .on_conflict_do_nothing(index_elements=["id"])
        .returning(ProgressLog.id))
    if is_new and a.action != "snooze":
        # The day looks different now, so its version must say so.
        await session.execute(
            update(Schedule).where(Schedule.id == day_id)
            .values(version=Schedule.version + 1)
            .execution_options(synchronize_session=False))


async def read_history(session: AsyncSession, user_id, days: int):
    today = (await local_now(session, user_id)).date()
    plans = await days_between(session, user_id, today - timedelta(days=days - 1), today)

    result = []
    for plan in reversed(plans):
        work = [b for b in plan.blocks if b.category != "break"]
        done = sum(b.status == "done" for b in work)
        if work:
            result.append({"day": plan.day.isoformat(), "total": len(work), "done": done,
                           "percent_done": round(100 * done / len(work))})
    return result
