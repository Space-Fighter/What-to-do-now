"""The connection to Postgres."""
import os

import asyncpg

pool: asyncpg.Pool


async def use_plain_text(conn):
    """Dates, times and ids travel as text, such as 2026-12-28 and 09:00."""
    for kind, read in [("date", str), ("uuid", str), ("time", lambda t: t[:5])]:
        await conn.set_type_codec(kind, schema="pg_catalog",
                                  encoder=str, decoder=read, format="text")


async def open_pool():
    global pool
    pool = await asyncpg.create_pool(
        os.environ["DATABASE_URL"],
        min_size=0,
        max_size=5,
        max_inactive_connection_lifetime=240,
        init=use_plain_text,
    )
    return pool
