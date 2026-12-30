"""The rules. Both doors, /mcp and /v1, use these functions."""
from datetime import date, datetime, time, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from sqlalchemy import delete, event, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from src import memory
from src.db import Session
from src.models import ApiToken, Block, Document, PlanChange, ProgressLog, Schedule, User
from src.schemas import Answer, BlockChanges, BlockIn, BlockOut, PlanError
from src.turn import current_turn

# Loads the tasks of all the days, together with their presses, in one extra query.
BIG_REMOVAL = 3  # open tasks in one chat message
WITH_BLOCKS = selectinload(Schedule.blocks).joinedload(Block.presses)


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


def clock(timezone: str) -> datetime:
    """The time now, where I live. Tests replace this one function to stop the clock."""
    return datetime.now(ZoneInfo(timezone))


async def local_now(session: AsyncSession, user_id):
    user = await session.get_one(User, user_id)
    return clock(user.timezone)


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
    newest = (select(Document.body)
              .where(Document.user_id == user_id, Document.kind == "note",
                     Document.deleted_at.is_(None))
              .order_by(Document.created_at.desc())
              .limit(5))
    seen = (select(func.max(ApiToken.last_used_at))
            .where(ApiToken.user_id == user_id, ApiToken.kind == "device"))
    # Three answers in one trip to the database.
    timezone, notes, seen = (await session.execute(
        select(User.timezone, func.array(newest.scalar_subquery()), seen.scalar_subquery())
        .where(User.id == user_id))).one()

    now = clock(timezone)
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
        "fixed_times": [memory.fixed_as_json(f)
                        for f in await memory.fixed_times(session, user_id, day)],
        "facts": await memory.read_facts(session, user_id),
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
    memory.check_fixed(new, await memory.fixed_times(session, user_id, day))

    starts = {b.start for b in answered + new}
    gone = [block for start, block in old.items() if start not in starts]
    wanted = {(b.start, b.end, b.title) for b in new}
    for b in plan.blocks:
        if b.pinned and not b.status and (b.start, b.end, b.title) not in wanted:
            raise PlanError(f"{b.start:%H:%M} {b.title} is pinned, so the new plan must keep it as it is. "
                            "If I asked for that, use delete_block or update_block for it.")
    titles = {b.title for b in new}
    ask_before_removing([b for b in plan.blocks if not b.status and b.title not in titles])
    for block in gone:
        block.deleted_at = func.now()

    for b in new:
        if b.start in old:
            keep = old[b.start].pinned and old[b.start].title == b.title
            change(old[b.start], b.model_dump() | {"pinned": b.pinned or keep})
        else:
            session.add(Block(schedule_id=plan.id, **b.model_dump()))

    saved = {"date": day.isoformat(), "version": plan.version}
    if warning := starts_soon(await local_now(session, user_id), day, new):
        saved["warning"] = warning
    return saved


class Trial(Exception):
    """Ends a transaction on purpose, so nothing of it is saved."""


async def show_schedule(turn, day: date, blocks: list[BlockIn], expected_version: int):
    """Checks a new plan with all the rules, but saves nothing. I see it first, and decide."""
    before = len(turn.removed)
    try:
        async with Session.begin() as session:
            saved = await save_schedule(session, turn.user_id, day, blocks, expected_version)
            raise Trial
    except Trial:
        del turn.removed[before:]
    new = {"date": day.isoformat(), "version": expected_version,
           "blocks": [b.model_dump(mode="json") for b in sorted(blocks, key=lambda b: b.start)]}
    turn.plan = sorted([d for d in turn.plan if d["date"] != new["date"]] + [new], key=lambda d: d["date"])
    return {"date": new["date"], "saved": False, "next": "I see this plan now, and nothing is saved until I accept it. "
            "Don't read it out. Say in one sentence what is special about it, and ask whether I want it."
            } | ({"warning": saved["warning"]} if "warning" in saved else {})


async def use_plan(turn, plan: list[dict]) -> str | None:
    """I accepted it. All days are saved, or none. None means: my days have changed since, so it needs a new plan."""
    turn.said_yes = True  # I saw what goes away
    try:
        async with Session.begin() as session:
            for d in plan:
                await save_schedule(session, turn.user_id, date.fromisoformat(d["date"]),
                                    [BlockIn.model_validate(b) for b in d["blocks"]], d["version"])
    except PlanError:
        turn.said_yes = False
        return None
    first = plan[0]["blocks"][0]
    days = "Your plan is" if len(plan) == 1 else f"All {len(plan)} days are"
    return f"Done. {days} saved. It begins with {first['title']} at {first['start']}."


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
    if not block.status:
        memory.check_fixed([checked], await memory.fixed_times(session, user_id, plan.day))

    change(block, checked.model_dump())

    result = as_json(block)
    if warning := starts_soon(await local_now(session, user_id), plan.day, [block]):
        result["warning"] = warning
    return result


async def add_blocks(session: AsyncSession, user_id, day: date, new: list[BlockIn]):
    """Adds tasks to a day and leaves the others alone."""
    plan = await session.scalar(
        insert(Schedule)
        .values(user_id=user_id, day=day)
        .on_conflict_do_update(index_elements=["user_id", "day"], set_={"version": Schedule.version + 1})
        .returning(Schedule)
        .options(WITH_BLOCKS))
    check_free([*(b for b in plan.blocks if not b.status), *new], [b for b in plan.blocks if b.status])
    memory.check_fixed(new, await memory.fixed_times(session, user_id, day))
    remember(session, plan, f"adding {', '.join(b.title for b in new)}")
    rows = [Block(schedule_id=plan.id, **b.model_dump()) for b in new]
    session.add_all(rows)
    await session.flush()
    result = {"added": [{"id": str(b.id), "title": b.title, "start": f"{b.start:%H:%M}"} for b in rows]}
    if warning := starts_soon(await local_now(session, user_id), day, new):
        result["warning"] = warning
    return result


def after_presses(block: Block, now: datetime) -> datetime:
    """The newest press counts, and the phone's clock may be ahead of mine. So mine comes after all of them."""
    return max([now, *(p.at + timedelta(milliseconds=1) for p in block.presses)])


async def reopen_block(session: AsyncSession, user_id, block_id: UUID, minutes: int | None = None):
    """Takes back a done or a skip. With minutes, the task ends that many minutes from now,
    or earlier if the next one starts."""
    plan, block = await open_day_of(session, user_id, block_id)
    now = await local_now(session, user_id)
    others = [b for b in plan.blocks if b is not block]
    still_open = [b for b in others if not b.status]
    start, end = block.start, block.end
    if minutes:
        if plan.day != now.date():
            raise PlanError(f"{block.title} was on another day. Tell me when you want to do it.")
        this_minute = now.time().replace(second=0, microsecond=0)
        start = min(start, this_minute) if this_minute < end else this_minute
        coming = [b.start for b in still_open if b.start >= this_minute]
        end = min([later(this_minute, minutes), *coming])
        if end <= this_minute:
            raise PlanError("The next task starts now, so there is no time left. Tell me when you want to do it.")

    remember(session, plan, f"a change to {block.title}")
    block.start, block.end = start, end
    check_free([*still_open, block], [b for b in others if b.status])
    session.add(ProgressLog(id=uuid4(), user_id=user_id, block_id=block.id, action="reopen",
                            at=after_presses(block, now)))
    return {"id": str(block.id), "title": block.title, "status": None,
            "start": f"{start:%H:%M}", "end": f"{end:%H:%M}"}


async def hide_block(session: AsyncSession, user_id, block_id: UUID):
    plan, block = await open_day_of(session, user_id, block_id)
    if not block.status:
        ask_before_removing([block])
    remember(session, plan, f"taking out {block.title}")
    block.deleted_at = func.now()
    return {"deleted": str(block_id)}


async def ask_before_skipping(session: AsyncSession, user_id, block_id: UUID):
    """Skipping many tasks clears the day just like removing them."""
    block = await session.scalar(
        select(Block).join(Schedule, Schedule.id == Block.schedule_id)
        .where(Block.id == block_id, Block.deleted_at.is_(None), Schedule.user_id == user_id)
        .options(joinedload(Block.presses)))
    if block and not block.status:
        ask_before_removing([block])


def ask_before_removing(tasks):
    """In the app's chat, the server itself makes sure that I said yes before one message
    removes or skips three open tasks or more, all at once or one by one. When it has to ask,
    chat.py takes back everything that the message changed."""
    turn = current_turn.get()
    if turn is None or turn.said_yes:
        return
    turn.removed += [b.title for b in tasks]
    if tasks and len(turn.removed) >= BIG_REMOVAL:
        turn.needs_yes = True
        raise PlanError(f"This would remove {', '.join(turn.removed)}. Nothing is changed yet: "
                        "every task that this message removed or skipped is back in the plan. Stop here, name every task "
                        "that would go, those too, and ask me whether I really want that.")


def mark_changed(session: AsyncSession, turn):
    """Tells the chat that the plan changed, but only once it is really saved."""
    if turn:
        event.listen(session.sync_session, "after_commit",
                     lambda _: setattr(turn, "changed", True), once=True)


def remember(session: AsyncSession, plan: Schedule, what: str):
    """Keeps a copy of the day, just before it changes."""
    turn = current_turn.get()
    mark_changed(session, turn)
    session.add(PlanChange(user_id=plan.user_id, schedule_id=plan.id, what=what,
                           message_id=turn.message_id if turn else None,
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


def move(plan: Schedule, places: dict[Block, tuple[time, time]], fixed):
    """Gives tasks new times, all at once. Checks the whole day first."""
    was = {b: f"{b.start:%H:%M}" for b in places}
    for block, (start, end) in places.items():
        block.start, block.end = start, end
    check_free([b for b in plan.blocks if not b.status], [b for b in plan.blocks if b.status])
    memory.check_fixed(places, fixed)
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
    fixed = await memory.fixed_times(session, user_id, day)
    moving = [b for b in plan.blocks if not b.status and not b.pinned
              and not any(memory.is_same(b, f) for f in fixed)
              and (starting_from is None or b.start >= starting_from)
              and not (is_today and b.end <= now.time())] if plan else []
    if not moving:
        raise PlanError("There is no open task to move.")

    remember(session, plan, f"moving tasks by {minutes} minutes")
    places = {b: (later(b.start, minutes), later(b.end, minutes)) for b in moving}
    if is_today and minutes < 0 and min(places.values())[0] < now.time():
        raise PlanError(f"It is already {now:%H:%M}, and a task would start before that.")
    result = {"date": day.isoformat(), "moved": move(plan, places, fixed)}
    if warning := starts_soon(now, day, moving):
        result["warning"] = warning
    return result


async def swap_blocks(session: AsyncSession, user_id, one: UUID, other: UUID):
    """Two tasks change places. Each keeps its length, and the tasks between them make room."""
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
    places = {second: (begin, later(begin, length(second))),
              first: (later(finish, -length(first)), finish)}
    room = length(second) - length(first)
    for b in plan.blocks:
        if first.end <= b.start and b.end <= second.start and not b.status and not b.pinned:
            places[b] = later(b.start, room), later(b.end, room)
    moved = move(plan, places,
                 await memory.fixed_times(session, user_id, plan.day))
    result = {"date": plan.day.isoformat(), "moved": moved}
    if warning := starts_soon(await local_now(session, user_id), plan.day, [first, second]):
        result["warning"] = warning
    return result


async def undo_change(session: AsyncSession, user_id, message_id: UUID | None = None):
    """Takes back the last change, or the last of one chat message.
    If one message made several changes, it takes back all of them."""
    only = [PlanChange.message_id == message_id] if message_id else []
    last = await session.scalar(
        select(PlanChange)
        .where(PlanChange.user_id == user_id, PlanChange.undone_at.is_(None), *only)
        .order_by(PlanChange.made_at.desc())
        .limit(1)
        .with_for_update())
    if last is None:
        raise PlanError("There is nothing to undo.")
    changes = [last] if last.message_id is None else (await session.scalars(
        select(PlanChange)
        .where(PlanChange.user_id == user_id, PlanChange.message_id == last.message_id,
               PlanChange.undone_at.is_(None))
        .order_by(PlanChange.made_at.desc()))).all()

    # From new to old, so for each day the oldest copy stays in the end.
    oldest = {c.schedule_id: c.before for c in changes}
    days = [await put_back(session, day_id, before) for day_id, before in oldest.items()]
    for c in changes:
        c.undone_at = func.now()
    return {"dates": sorted(days), "undone": " and ".join(c.what for c in reversed(changes))}


async def take_back(session: AsyncSession, turn):
    """Takes back everything that one chat message did: its Done and Skip, and its changes."""
    blocks = (await session.scalars(
        delete(ProgressLog).where(ProgressLog.id.in_(turn.presses), ProgressLog.user_id == turn.user_id)
        .returning(ProgressLog.block_id))).all()
    await session.execute(
        update(Schedule).where(Schedule.id.in_(select(Block.schedule_id).where(Block.id.in_(blocks))))
        .values(version=Schedule.version + 1).execution_options(synchronize_session=False))
    if await session.scalar(select(PlanChange.id).where(PlanChange.message_id == turn.message_id).limit(1)):
        await undo_change(session, turn.user_id, turn.message_id)


async def put_back(session: AsyncSession, day_id: UUID, copy: list[dict]) -> str:
    """Makes a day look like the copy again. Answers that I gave since then stay."""
    plan = await session.scalar(
        update(Schedule)
        .where(Schedule.id == day_id)
        .values(version=Schedule.version + 1)
        .returning(Schedule)
        .options(WITH_BLOCKS)
        .execution_options(synchronize_session=False))
    before = {UUID(b["id"]): BlockIn.model_validate(b) for b in copy}
    rows = await session.scalars(
        select(Block)
        .where(Block.id.in_([*before, *(b.id for b in plan.blocks)]))
        .options(joinedload(Block.presses)))
    known = {b.id: b for b in rows.unique()}

    answered = [b for b in known.values() if b.status and (b.deleted_at is None or b.id in before)]
    reopened = {i: values for i, values in before.items() if not known[i].status}
    check_free(list(reopened.values()), answered)
    for block in known.values():
        if block.id in reopened:
            change(block, reopened[block.id].model_dump())
        if block.id in before:
            block.deleted_at = None
        elif not block.status:
            block.deleted_at = func.now()
    mark_changed(session, current_turn.get())
    return plan.day.isoformat()


async def taken_times(session: AsyncSession, user_id, first: date, last: date):
    """What can't move on each day of a period: fixed times and pinned tasks."""
    if not first <= last <= first + timedelta(days=62):
        raise PlanError("Ask for at most 62 days, the first one first.")
    fixed = await memory.fixed_times_between(session, user_id, first, last)
    taken = {f"{d}": [memory.fixed_as_json(f) for f in found] for d, found in fixed.items()}
    for plan in await days_between(session, user_id, first, last):
        for b in plan.blocks:
            if b.pinned:
                taken.setdefault(f"{plan.day}", []).append(memory.fixed_as_json(b))
    return taken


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
