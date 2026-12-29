"""Measures the search: how often is the right piece among the first five (recall@5),
and how far up is it (MRR: 1 for the first place, 1/2 for the second, and so on)?

    EVAL_DATABASE_URL=postgresql://localhost/daypilot_eval python -m evals.search

It needs no Claude, so it also runs in GitHub Actions, inside the tests.
"""
import asyncio
import os
import time
from datetime import date

from evals.search_cases import FILES, NOTES, QUESTIONS

WAYS = {"meaning": {"by_words": False}, "words": {"by_meaning": False}, "both": {}}


async def measure():
    from src import memory
    from src.db import Session
    from src.models import User

    async with Session.begin() as session:
        me = User(name="Search eval", timezone="Asia/Kolkata")
        session.add(me)
        await session.flush()
        for n in NOTES:
            await memory.save_text(session, me.id, "note", n)
        for title, body in FILES.items():
            await memory.save_text(session, me.id, "file", body, title)
        user_id = me.id
    await memory.fill_embeddings()

    results = {}
    for way, options in WAYS.items():
        points, found, missed, began = 0.0, 0, [], time.perf_counter()
        for question, words in QUESTIONS:
            async with Session.begin() as session:
                rows = await memory.search(session, user_id, question, date(2030, 1, 15), limit=5, **options)
            place = next((i for i, r in enumerate(rows, 1) if words in r["text"]), None)
            found += place is not None
            points += 1 / place if place else 0
            if not place:
                missed.append(question)
        results[way] = {"recall@5": found / len(QUESTIONS), "mrr": points / len(QUESTIONS), "missed": missed,
                        "ms": 1000 * (time.perf_counter() - began) / len(QUESTIONS)}
    return results


async def main():
    from sqlalchemy import text

    from src.db import engine
    from src.models import Base

    async with engine.begin() as c:
        await c.execute(text("create extension if not exists vector"))
        await c.execute(text("create extension if not exists btree_gist"))
        await c.run_sync(Base.metadata.drop_all)
        await c.run_sync(Base.metadata.create_all)
    for way, r in (await measure()).items():
        print(f"{way:8} recall@5 {r['recall@5']:.2f}  MRR {r['mrr']:.2f}  {r['ms']:.0f} ms each   missed: {r['missed']}")


if __name__ == "__main__":
    os.environ["DATABASE_URL"] = os.environ["EVAL_DATABASE_URL"]
    asyncio.run(main())
