"""The rules and the SQL. Both doors, /mcp and /v1, use these functions."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError

from src.schemas import Answer, Block, BlockChanges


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
        raise PlanError(f"{current.start} {current.title} overlaps "
                        f"{before.start} {before.title}")


async def local_now(db, user_id):
    zone = await db.fetchval("select timezone from users where id = $1", user_id)
    return datetime.now(ZoneInfo(zone))


def starts_soon(now, day, blocks):
    """A warning if the phone may not hear about a task in time."""
    if day != now.date().isoformat():
        return None
    soon = (now + timedelta(minutes=20)).strftime("%H:%M")
    if soon < now.strftime("%H:%M"):  # 20 minutes from now is tomorrow
        soon = "23:59"
    late = [b for b in blocks if now.strftime("%H:%M") <= b.start <= soon]
    if late:
        return (f"{late[0].start} {late[0].title} starts very soon. "
                "Ask the user to open the app, so the phone gets it in time.")


# ------------------------------------------------------------ for Claude
BLOCKS = """
    select b.id, b.start_time as start, b.end_time as "end", b.title,
           b.category, b.notes, last.action as status
    from blocks b
    left join lateral (
      select action from progress_log p
      where p.block_id = b.id and p.action in ('done', 'skip')
      order by p.at desc limit 1
    ) last on true
    where b.schedule_id = $1 and b.deleted_at is null
    order by b.start_time"""


async def read_schedule(pool, user_id, day="today"):
    now = await local_now(pool, user_id)
    if day == "today":
        day = now.date().isoformat()

    plan = await pool.fetchrow(
        "select id, version from schedules where user_id = $1 and day = $2",
        user_id, day)
    blocks = await pool.fetch(BLOCKS, plan["id"]) if plan else []
    notes = await pool.fetch(
        """
        select body from notes
        where user_id = $1
        order by created_at desc limit 5
        """, user_id)
    seen = await pool.fetchval(
        "select max(last_used_at) from api_tokens where user_id = $1 and kind = 'device'",
        user_id)

    return {
        "date": day,
        "now": now.strftime("%Y-%m-%d %H:%M"),
        "version": plan["version"] if plan else 0,
        "phone_last_seen": seen.astimezone(now.tzinfo).strftime("%Y-%m-%d %H:%M") if seen else None,
        "blocks": [dict(b) for b in blocks],
        "notes": [n["body"] for n in notes],
    }


async def save_schedule(pool, user_id, day, blocks: list[Block]):
    async with pool.acquire() as db, db.transaction():
        plan = await db.fetchrow(
            """
            insert into schedules (user_id, day) values ($1, $2)
            on conflict (user_id, day)
              do update set version = schedules.version + 1
            returning id, version
            """, user_id, day)

        answered = [Block(**b) for b in await db.fetch(BLOCKS, plan["id"])
                    if b["status"]]
        finished = {(b.start, b.title) for b in answered}
        new = [b for b in blocks if (b.start, b.title) not in finished]
        check_overlap(answered + new)

        await db.execute(
            """
            update blocks set deleted_at = now()
            where schedule_id = $1 and deleted_at is null
              and start_time <> all($2::time[])
            """, plan["id"], [b.start for b in answered + new])

        await db.executemany(
            """
            insert into blocks
              (schedule_id, start_time, end_time, title, category, notes)
            values ($1, $2, $3, $4, $5, $6)
            on conflict (schedule_id, start_time) where deleted_at is null
              do update set end_time = excluded.end_time, title = excluded.title,
                category = excluded.category, notes = excluded.notes
            """,
            [(plan["id"], b.start, b.end, b.title, b.category, b.notes)
             for b in new])

        now = await local_now(db, user_id)
        saved = {"date": day, "version": plan["version"]}
        if warning := starts_soon(now, day, new):
            saved["warning"] = warning
        return saved


async def lock_day_of(db, user_id, block_id):
    """Raises the version of the day that holds this block, and locks the day."""
    plan = await db.fetchrow(
        """
        update schedules s set version = version + 1
        from blocks b
        where b.id = $1 and b.deleted_at is null
          and s.id = b.schedule_id and s.user_id = $2
        returning s.id, s.day
        """, block_id, user_id)
    if plan is None:
        raise PlanError("There is no such block. Call get_schedule for the current ids.")
    return plan


async def change_block(pool, user_id, block_id, changes: BlockChanges):
    async with pool.acquire() as db, db.transaction():
        plan = await lock_day_of(db, user_id, block_id)
        rows = {b["id"]: b for b in await db.fetch(BLOCKS, plan["id"])}

        try:
            block = Block(**{**rows[block_id], **changes.model_dump(exclude_unset=True)})
        except ValidationError as e:
            raise PlanError(e.errors()[0]["msg"]) from e
        others = [Block(**b) for id, b in rows.items() if id != block_id]
        check_overlap([block, *others])

        await db.execute(
            """
            update blocks set start_time = $2, end_time = $3,
              title = $4, category = $5, notes = $6
            where id = $1
            """,
            block_id, block.start, block.end,
            block.title, block.category, block.notes)

        result = {"id": block_id, **block.model_dump()}
        now = await local_now(db, user_id)
        if warning := starts_soon(now, plan["day"], [block]):
            result["warning"] = warning
        return result


async def hide_block(pool, user_id, block_id):
    async with pool.acquire() as db, db.transaction():
        await lock_day_of(db, user_id, block_id)
        await db.execute(
            "update blocks set deleted_at = now() where id = $1", block_id)
    return {"deleted": block_id}


async def read_progress(pool, user_id, first, last):
    if not 0 <= (date.fromisoformat(last) - date.fromisoformat(first)).days < 92:
        raise PlanError("Ask for 1 to 92 days, with the earlier date first.")
    rows = await pool.fetch(
        """
        select s.day, b.title, b.category, last.action as status,
          (select count(*) from progress_log p
           where p.block_id = b.id and p.action = 'snooze') as snoozed
        from schedules s
        join blocks b on b.schedule_id = s.id and b.deleted_at is null
        left join lateral (
          select action from progress_log p
          where p.block_id = b.id and p.action in ('done', 'skip')
          order by p.at desc limit 1
        ) last on true
        where s.user_id = $1 and s.day between $2 and $3
        order by s.day, b.start_time
        """, user_id, first, last)
    return [{**r, "status": r["status"] or "no_answer"} for r in rows]


async def save_note(pool, user_id, text):
    await pool.execute(
        "insert into notes (user_id, body) values ($1, $2)", user_id, text)
    return {"saved": True}


# ------------------------------------------------------------ for the phone
async def read_sync(pool, user_id, first, days=7):
    last = (date.fromisoformat(first) + timedelta(days=days - 1)).isoformat()
    plans = await pool.fetch(
        """
        select id, day, version from schedules
        where user_id = $1 and day between $2 and $3
        order by day
        """, user_id, first, last)

    etag = '"' + ",".join(f"{p['day']}:{p['version']}" for p in plans) + '"'
    result = []
    for p in plans:
        blocks = await pool.fetch(BLOCKS, p["id"])
        result.append({"day": p["day"], "version": p["version"],
                       "blocks": [dict(b) for b in blocks]})
    return etag, result


async def save_answer(pool, user_id, a: Answer):
    await pool.execute(
        """
        insert into progress_log (id, user_id, block_id, action, at)
        select $1, $2, b.id, $4, $5
        from blocks b join schedules s on s.id = b.schedule_id
        where b.id = $3 and s.user_id = $2
        on conflict (id) do nothing
        """, a.id, user_id, a.block_id, a.action, a.at)


async def read_history(pool, user_id, days):
    today = (await local_now(pool, user_id)).date()
    rows = await pool.fetch(
        """
        select s.day, count(*) as total,
          count(*) filter (where last.action = 'done') as done
        from schedules s
        join blocks b on b.schedule_id = s.id and b.deleted_at is null
        left join lateral (
          select action from progress_log p
          where p.block_id = b.id and p.action in ('done', 'skip')
          order by p.at desc limit 1
        ) last on true
        where s.user_id = $1 and b.category <> 'break'
          and s.day between $2 and $3
        group by s.day
        order by s.day desc
        """, user_id, (today - timedelta(days=days - 1)).isoformat(), today.isoformat())
    return [{**r, "percent_done": round(100 * r["done"] / r["total"])} for r in rows]
