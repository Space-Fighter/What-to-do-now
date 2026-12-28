"""The connection to Postgres."""
import os

from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def make_engine():
    url = make_url(os.environ["DATABASE_URL"])
    encrypted = url.query.get("sslmode", "disable") != "disable"

    return create_async_engine(
        url.set(drivername="postgresql+asyncpg", query={}),
        pool_size=5,
        pool_pre_ping=True,
        connect_args={"ssl": encrypted},
    )


engine = make_engine()
Session = async_sessionmaker(engine, expire_on_commit=False)
