# DayGoof server

Python: FastAPI for the phone (`/v1`), the MCP SDK for Claude (`/mcp`), SQLAlchemy and Alembic for Postgres.

## Run the tests

They need an empty throwaway Postgres database with the extension `pgvector`. **Every table in it is dropped.**

    pip install -r requirements-dev.txt
    export EMBED_MODEL=path/to/all-MiniLM-L6-v2   # the Dockerfile shows where to download it
    TEST_DATABASE_URL=postgresql://localhost/daygoof_test python -m pytest

## Run the evals

The evals ask the real Claude 63 things and check the plan afterwards. They use my Claude plan, so I start them by hand. Results: [evals/RESULTS.md](evals/RESULTS.md).

    EVAL_DATABASE_URL=postgresql://localhost/daygoof_eval python -m evals.run
    EVAL_DATABASE_URL=postgresql://localhost/daygoof_eval python -m evals.search   # needs no Claude

## Run it online, on Render

Free, and always on. The guide with moving pictures: [docs/setup/online.md](../docs/setup/online.md). In short: get a key with `claude setup-token`, make a free database at Neon, then open [the deploy link](https://render.com/deploy?repo=https://github.com/Space-Fighter/What-to-do-now/tree/main-qs4tsk) and paste both. Open the server's address to connect the phone.

- `render.yaml` describes the setup, `render/start.py` starts the server and the runner in one container.
- A push that changes the server starts a new build.
- To change a key, change `DEVICE_KEY` or `AGENT_KEY` in Render. The old one stops working at the next start.
- It ran in Docker with Render's limits (512 MB, a tenth of a processor), but not yet at Render itself. Render neither offers nor forbids the ping that keeps it awake. `STAY_AWAKE=no` turns it off.

## Open it for customers

Customers sign in with Google, Apple or an email code, and their messages use Claude's paid API. Steps for each account: [docs/setup/customers.md](../docs/setup/customers.md).

## Run it on my own PC

The guide with moving pictures: [docs/setup/pc.md](../docs/setup/pc.md).

Free, and nothing is open to the internet. The app reaches the server only while the PC is on and awake. Alarms ring anyway, because the phone has its own copy of the plan.

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and open it.
2. Install [Tailscale](https://tailscale.com/download) on the PC **and** on the phone, and sign in with the same account on both. It connects only my own devices, and gives the PC an `https` address. Android refuses anything else.
3. In this folder: `python setup_pc.py "Sam" Asia/Kolkata`. It asks for the key that `claude setup-token` prints, and then does the rest.
4. Scan the code that it shows with the phone.

With my own domain instead of Tailscale: `python setup_pc.py "Sam" Asia/Kolkata daygoof.com`. It asks for the key of a Cloudflare Tunnel. Guide: [docs/setup/domain.md](../docs/setup/domain.md).

After changing the code, run it again. My plan is in the Docker volume `db_data`: `docker compose down` keeps it, **`docker compose down -v` deletes it**. To close the address: `tailscale serve reset`.

## Run it on the Oracle machine

Not tried yet: these steps are the plan.

1. Point a name such as `your-name.duckdns.org` at the machine, and open ports 80 and 443.
2. Copy `.env.example` to `.env` and fill it in. For the assistant, run `claude setup-token` on my own computer: it signs in with my Claude plan and prints a key. **Never set `ANTHROPIC_API_KEY`**, or every message costs extra.
3. Start everything: `docker compose up -d --build`
4. Create the tables: `docker compose exec server alembic upgrade head`
5. Make my two keys: `docker compose exec server python -m scripts.create_tokens "Sam" Asia/Kolkata`
6. Check it: `https://your-name.duckdns.org/ready` should answer `{"ok":true}`. `/health` checks only the program, `/ready` also checks the database.

## Keys

A key works for one year. To replace one, because it is old or somebody saw it: `docker compose exec server python -m scripts.replace_key "Sam" device` (or `agent`). The old one stops working within a minute.

## Logs

`docker compose logs server` shows one line of JSON for each request. Its `request` number is also in the reply, as `X-Request-ID`. Titles, notes, messages and keys are never logged. A line with `"event": "chat"` shows for each message the model, the tools, the tokens and the time of each step.
