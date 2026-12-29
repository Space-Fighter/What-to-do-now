# DayPilot server

Python: FastAPI for the phone (`/v1`), the MCP SDK for Claude (`/mcp`), SQLAlchemy and Alembic for Postgres.

## Run the tests

They need an empty throwaway Postgres database. **Every table in it is dropped.**

    pip install -r requirements-dev.txt
    TEST_DATABASE_URL=postgresql://localhost/daypilot_test python -m pytest

## Run it on the Oracle machine

Not tried yet: these steps are the plan.

1. Point a name such as `your-name.duckdns.org` at the machine, and open ports 80 and 443.
2. Copy `.env.example` to `.env` and fill it in.
3. Start everything: `docker compose up -d --build`
4. Create the tables: `docker compose exec server alembic upgrade head`
5. Make my two keys: `docker compose exec server python -m scripts.create_tokens "Sam" Asia/Kolkata`
6. Check it: `https://your-name.duckdns.org/ready` should answer `{"ok":true}`. `/health` checks only the program, `/ready` also checks the database.

## Keys

A key works for one year. To replace one, because it is old or somebody saw it: `docker compose exec server python -m scripts.replace_key "Sam" device` (or `agent`). The old one stops working within a minute.

## Logs

`docker compose logs server` shows one line of JSON for each request. Its `request` number is also in the reply, as `X-Request-ID`. Titles, notes and keys are never logged.
