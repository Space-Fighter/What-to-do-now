"""What all tests share: one running server on a real, empty Postgres.

TEST_DATABASE_URL must name a throwaway database: every table in it is dropped.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.exit("set TEST_DATABASE_URL to a throwaway database", returncode=1)
os.environ["DATABASE_URL"] = URL

from scripts.create_tokens import create_tokens  # noqa: E402
from src import auth, main  # noqa: E402


@pytest.fixture(scope="session")
def world():
    def psql(*args):
        subprocess.run(["psql", URL, "-qv", "ON_ERROR_STOP=1", *args], check=True, capture_output=True)
    psql("-c", "drop schema public cascade; create schema public")
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True, cwd=Path(__file__).parents[1])
    me = asyncio.run(create_tokens("Sam", "Asia/Kolkata"))
    other = asyncio.run(create_tokens("Someone else", "Europe/Paris"))
    # The real address, because the MCP library may refuse hosts it doesn't know.
    with TestClient(main.app, base_url="https://daypilot.example.org") as http:
        yield http, me, other


@pytest.fixture(autouse=True)
def full_buckets():
    """The tests are faster than any person, so each one starts with full buckets."""
    auth.by_key.buckets.clear()
    main.by_address.buckets.clear()
    main.chats.buckets.clear()
