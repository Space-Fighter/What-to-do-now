"""Asks the real Claude all cases, and compares the plan in the database with the wanted one.

    EVAL_DATABASE_URL=postgresql://localhost/daygoof_eval python -m evals.run [--quick haiku:low] [--only move]

It uses my Claude plan, so it is started by hand. Every table in that database is dropped first.
"""
import argparse
import asyncio
import json
import os
import re
import secrets
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

os.environ["DATABASE_URL"] = os.environ["EVAL_DATABASE_URL"]
os.environ["RUNNER_KEY"] = secrets.token_hex(16)
os.environ.setdefault("AT_ONCE", "6")
PORT, RUNNER_PORT = 8123, 9123
os.environ["RUNNER_URL"] = f"http://127.0.0.1:{RUNNER_PORT}"
os.environ["MCP_URL"] = f"http://127.0.0.1:{PORT}/mcp"
sys.path.insert(0, str(Path(__file__).parents[2] / "runner"))

import app as runner  # noqa: E402
import uvicorn  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from evals.cases import CASES, DAY, TODAY, After, Case  # noqa: E402
from src import chat, main, memory, planner  # noqa: E402
from src.db import Session  # noqa: E402
from src.models import Base, Block, Document, Fact, Schedule, Trace, User  # noqa: E402
from src.schemas import Answer, CommitmentIn  # noqa: E402

UGLY = re.compile(r"\*\*|^#|^[-•] |[0-9a-f]{8}-[0-9a-f]{4}|</?\w+>", re.M)  # can't be read aloud
MOST_WORDS = 80


def standing_clock(timezone="Asia/Kolkata"):
    return datetime(2030, 1, 15, 12, 0, tzinfo=ZoneInfo(timezone))


async def prepare(case: Case):
    async with Session.begin() as session:
        me = User(name="Eval", timezone="Asia/Kolkata")
        session.add(me)
        await session.flush()
        day = Schedule(user_id=me.id, day=planner.date.fromisoformat(TODAY), version=1)
        session.add(day)
        await session.flush()
        blocks = [Block(schedule_id=day.id, title=t, category="other", pinned=t == case.pinned,
                        start=planner.time.fromisoformat(a), end=planner.time.fromisoformat(b))
                  for t, (a, b) in DAY.items()]
        session.add_all(blocks)
        await session.flush()
        await planner.save_answer(session, me.id, Answer(
            id=uuid4(), block_id=blocks[0].id, action="done", at=standing_clock()))
        session.add_all(Fact(user_id=me.id, body=f) for f in case.facts)
        await memory.save_commitments(session, me.id, [CommitmentIn.model_validate(f) for f in case.fixed])
        for n in case.notes:
            await memory.save_text(session, me.id, "note", n)
        for title, body in case.files.items():
            await memory.save_text(session, me.id, "file", body, title)
        return me.id


async def find(user_id, title):
    async with Session.begin() as session:
        return await session.scalar(select(Block.id).join(Schedule, Schedule.id == Block.schedule_id)
                                    .where(Schedule.user_id == user_id, Block.title == title))


async def look(user_id, last) -> After:
    async with Session.begin() as session:
        days = (await session.scalars(select(Schedule).where(Schedule.user_id == user_id)
                                      .options(planner.WITH_BLOCKS))).all()
        known = json.loads(json.dumps(await memory.read_all(session, user_id), default=str))
        notes = (await session.scalars(select(Document.body).where(Document.user_id == user_id))).all()
    return After(
        days={f"{d.day}": {b.title: (f"{b.start:%H:%M}", f"{b.end:%H:%M}") for b in d.blocks} for d in days if d.blocks},
        status={b.title: b.status for d in days if f"{d.day}" == TODAY for b in d.blocks},
        facts=[f["fact"] for f in known["facts"]], fixed=known["fixed_times"], notes=list(notes),
        reply=last["text"], needs_yes=last.get("needs_yes", False),
        questions=last.get("questions", []), shown=last.get("plan", []))


async def ask(case: Case, places: asyncio.Semaphore):
    async with places:
        user_id = await prepare(case)
        for text_ in case.says:
            pressed = text_.startswith("SKIP ") and await find(user_id, text_[5:])
            async for event in chat.talk(user_id, uuid4(), text_, pressed or None):
                last = event
        after = await look(user_id, last)
        async with Session.begin() as session:
            traces = (await session.scalars(select(Trace).where(Trace.user_id == user_id).order_by(Trace.at))).all()
    try:
        right = case.check(after)
    except Exception as e:
        right, after.reply = False, f"{after.reply} [the check failed: {e!r}]"
    speakable = not UGLY.search(after.reply) and len(after.reply.split()) <= MOST_WORDS
    return case, right, speakable, after, traces


async def main_(options):
    planner.clock = standing_clock
    chat.QUICK["model"], chat.QUICK["effort"] = options.quick.split(":")
    chat.PLANNING["model"], chat.PLANNING["effort"] = options.planning.split(":")
    async with planner_engine().begin() as c:
        await c.execute(text("create extension if not exists vector"))
        await c.execute(text("create extension if not exists btree_gist"))
        await c.run_sync(Base.metadata.drop_all)
        await c.run_sync(Base.metadata.create_all)

    servers = [uvicorn.Server(uvicorn.Config(a, port=p, log_level="error", access_log=False))
               for a, p in ((main.app, PORT), (runner.app, RUNNER_PORT))]
    running = [asyncio.create_task(s.serve()) for s in servers]
    while not all(s.started for s in servers):
        await asyncio.sleep(0.05)
    main.by_address.take = lambda who: True

    cases = [c for c in CASES if options.only in (None, c.group)]
    began, places = time.monotonic(), asyncio.Semaphore(options.at_once)
    results = await asyncio.gather(*(ask(c, places) for c in cases for _ in range(options.times)))
    report(results, options, time.monotonic() - began)
    for s in servers:
        s.should_exit = True
    await asyncio.gather(*running)


def planner_engine():
    from src.db import engine
    return engine


def report(results, options, seconds):
    for case, right, speakable, after, traces in results:
        if not (right and speakable):
            print(f"\n{'WRONG' if not right else 'NOT FOR SPEAKING'} [{case.group}{', held out' if case.held_out else ''}] {case.says}\n"
                  f"  reply:  {after.reply}\n  tools:  {[t.tools for t in traces]} {[t.error for t in traces if t.error] or ''}")
            if not right:
                print(f"  days:   {after.days}\n  facts:  {after.facts}  fixed: {after.fixed}  yes?: {after.needs_yes}")
    share = lambda rows: f"{sum(r[1] for r in rows)}/{len(rows)}"
    print(f"\nquick={options.quick} planning={options.planning}, {seconds:.0f} s")
    print(f"right plan: {share(results)}, tuning {share([r for r in results if not r[0].held_out])}, "
          f"held out {share([r for r in results if r[0].held_out])}, speakable {sum(r[2] for r in results)}/{len(results)}")
    print("by group:  ", ", ".join(f"{g} {share([r for r in results if r[0].group == g])}" for g in dict.fromkeys(r[0].group for r in results)))
    for route in ("shortcut", "quick", "planning"):
        rows = [t for r in results for t in r[4] if t.route == route]
        if rows:
            times = sorted(t.ms["total"] - t.ms["waited"] for t in rows)
            mean = lambda k: round(statistics.mean(t.tokens.get(k, 0) for t in rows))
            print(f"{route:9} {len(rows):3} messages, half under {statistics.median(times) / 1000:.1f} s, 95% under "
                  f"{times[int(0.95 * (len(times) - 1))] / 1000:.1f} s, steps {statistics.mean(t.steps for t in rows):.1f}, "
                  f"tokens in {mean('in')} cached {mean('cached')} out {mean('out')}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--quick", default="haiku:low", help="model:effort for small changes")
    p.add_argument("--planning", default="sonnet:low", help="model:effort for planning")
    p.add_argument("--only", help="one group of cases")
    p.add_argument("--times", type=int, default=1)
    p.add_argument("--at-once", type=int, default=6)
    asyncio.run(main_(p.parse_args()))
