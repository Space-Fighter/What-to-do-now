"""The way to the AI model. chat.py knows only this file, so the model behind it can change."""
import json
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

import httpx


@dataclass
class Job:
    model: str
    system: str
    prompt: str
    key: str        # opens /mcp for this one message
    max_steps: int
    seconds: float
    effort: str = "low"
    way: str = "runner"  # who thinks: runner, claude, gemini or phone. See usage.way
    room: int = 0   # what this message may cost, in millionths of a dollar. Only for the paid API


@dataclass
class Result:
    text: str = ""
    steps: int = 0
    tokens: dict = field(default_factory=dict)


class ModelDown(Exception):
    """The model can't answer now. The text says why, for the log."""


class LimitReached(ModelDown):
    """My subscription, or a customer's day, has no room left for now."""


def run(job: Job) -> AsyncIterator[tuple[str, object]]:
    """Runs the agent loop. Gives ("tool", name), ("text", piece),
    ("restart", None) when the text so far was not the answer yet, and ("result", Result).

    The runner uses my own subscription. That is allowed for me alone, never for customers.
    """
    from src import claude, gemini, phone  # here, because they need this file too
    return {"runner": ask_runner, "claude": claude.run, "gemini": gemini.run, "phone": phone.run}[job.way](job)


async def ask_runner(job: Job) -> AsyncIterator[tuple[str, object]]:
    address = os.environ.get("RUNNER_URL", "http://runner:9000")
    headers = {"Authorization": f"Bearer {os.environ['RUNNER_KEY']}"}
    body = {"model": job.model, "system": job.system, "prompt": job.prompt,
            "key": job.key, "max_steps": job.max_steps, "seconds": job.seconds, "effort": job.effort}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(job.seconds + 5, connect=3), trust_env=False) as http:
            async with http.stream("POST", f"{address}/run", json=body, headers=headers) as reply:
                if reply.status_code != 200:
                    raise ModelDown(f"runner said {reply.status_code}")
                async for line in reply.aiter_lines():
                    for event in read(json.loads(line)):
                        yield event
    except httpx.HTTPError as e:
        raise ModelDown(f"runner not reached: {type(e).__name__}") from e


def read(event: dict):
    """Translates one line of Claude Code's output. Everything else in it is ignored."""
    match event:
        case {"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": name}}}:
            yield "restart", None
            yield "tool", name.removeprefix("mcp__daygoof__")
        case {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}}}:
            yield "text", text
        case {"type": "result"}:
            text = event.get("result") or ""
            if event.get("is_error"):
                limited = event.get("api_error_status") == 429 or "limit" in text.lower()
                raise (LimitReached if limited else ModelDown)(text[:200] or event.get("subtype", "error"))
            used = event.get("usage", {})
            yield "result", Result(text, event.get("num_turns", 0), {
                "in": used.get("input_tokens", 0) + used.get("cache_creation_input_tokens", 0),
                "cached": used.get("cache_read_input_tokens", 0),
                "out": used.get("output_tokens", 0)})
        case {"type": "runner_error", "why": why}:
            raise ModelDown(why)
