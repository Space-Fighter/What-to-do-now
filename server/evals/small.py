"""The same cases as run.py, with a small model such as the phone could run. llama-server must be running.

    EVAL_DATABASE_URL=... SMALL_URL=http://127.0.0.1:8090 python -m evals.small [--only move]
"""
import argparse
import asyncio
import json
import os
import sys

import httpx

from evals import run
from src import gateway, small, tools
from src.turn import current_turn


async def ask_small(job):
    turn = current_turn.get()
    tools.current_user.set(turn.user_id)
    context, text = small.unpack(job.prompt)
    if turn.said_yes:
        text, context["conversation"] = small.before_yes(context, text), context["conversation"][:-2]
    body = {"messages": [{"role": "system", "content": small.RULES}, {"role": "user", "content": small.see(context, text)}],
            "temperature": 0, "max_tokens": 700, "chat_template_kwargs": {"enable_thinking": False}, "cache_prompt": True,
            "grammar": small.answer_form(list(small.names(context["today"]["blocks"])))}
    try:
        async with httpx.AsyncClient(timeout=300, trust_env=False) as http:
            reply = await http.post(os.environ["SMALL_URL"] + "/v1/chat/completions", json=body)
    except httpx.HTTPError as e:
        raise gateway.ModelDown(type(e).__name__) from e
    if reply.status_code != 200:
        raise gateway.ModelDown(reply.text[:300])
    said = reply.json()
    raw = said["choices"][0]["message"]["content"]
    if os.environ.get("SHOW"):
        print("   ", text[:70], "->", raw, file=sys.stderr)
    try:
        answer = json.loads(raw)
    except ValueError as e:
        raise gateway.ModelDown("cut off") from e
    yield "result", gateway.Result(await small.carry_out(turn, context, text, answer), 1, {
        "in": said["usage"]["prompt_tokens"], "out": said["usage"]["completion_tokens"],
        "cached": said.get("timings", {}).get("cache_n", 0)})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--only")
    p.add_argument("--at-once", type=int, default=1)
    options = p.parse_args()
    options.quick = options.planning = "small:low"
    options.times = 1
    gateway.run = ask_small
    run.PORT, run.RUNNER_PORT = (int(os.environ["SMALL_URL"].rsplit(":", 1)[1]) + n for n in (100, 200))  # several models at once
    asyncio.run(run.main_(options))
