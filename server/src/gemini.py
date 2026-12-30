"""The agent loop for customers who pay: Google's Gemini, with a key that I pay for.

Written against Google's own description of the API (generativelanguage.googleapis.com/$discovery/rest, v1beta).
"""
import asyncio
import json
import os
from collections.abc import AsyncIterator
from types import SimpleNamespace

import httpx

from src import claude, usage
from src.db import Session
from src.gateway import Job, LimitReached, ModelDown, Result
from src.tools import current_user
from src.turn import turn_of

MODEL = "gemini-3.5-flash-lite"
ADDRESS = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:streamGenerateContent?alt=sse"
MOST_WORDS = 16_000  # tokens in one reply, thinking included


def flat(form, parts=None):
    """Puts each part of a form where it is used, because Gemini reads "$ref" only in some places."""
    if isinstance(form, list):
        return [flat(f, parts) for f in form]
    if not isinstance(form, dict):
        return form
    parts = form.get("$defs", parts)
    if "$ref" in form:
        return flat(parts[form["$ref"].rsplit("/", 1)[1]], parts)
    return {k: flat(v, parts) for k, v in form.items() if k != "$defs"}


async def run(job: Job) -> AsyncIterator[tuple[str, object]]:
    """Gives the same events as the runner, so chat.py can't tell the difference."""
    turn = turn_of(job.key)
    current_user.set(turn.user_id)
    total = {"in": 0, "cached": 0, "out": 0}
    talk = [{"role": "user", "parts": [{"text": job.prompt}]}]
    body = {
        "systemInstruction": {"parts": [{"text": job.system}]},
        "tools": [{"functionDeclarations": [
            {"name": t["name"], "description": t["description"], "parametersJsonSchema": flat(t["input_schema"])}
            for t in await claude.tool_list()]}],
        "generationConfig": {"maxOutputTokens": MOST_WORDS,
                             "thinkingConfig": {"thinkingLevel": "MEDIUM" if job.model == "sonnet" else "LOW"}},
        "store": False,  # Google keeps no log of it for me
    }
    try:
        async with asyncio.timeout(job.seconds), httpx.AsyncClient(timeout=httpx.Timeout(job.seconds, connect=5)) as http:
            for step in range(1, job.max_steps + 1):
                parts, used, why = [], {}, None
                try:
                    async with http.stream("POST", ADDRESS, json=body | {"contents": talk},
                                           headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}) as reply:
                        if reply.status_code != 200:
                            raise ModelDown(f"gemini said {reply.status_code}")
                        async for line in reply.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            piece = json.loads(line[5:])
                            used = piece.get("usageMetadata") or used
                            for candidate in piece.get("candidates", [])[:1]:
                                why = candidate.get("finishReason") or why
                                for part in candidate.get("content", {}).get("parts", []):
                                    parts.append(part)
                                    if call := part.get("functionCall"):
                                        yield "restart", None
                                        yield "tool", call["name"]
                                    elif part.get("text") and not part.get("thought"):
                                        yield "text", part["text"]
                finally:  # a call that broke off in the middle costs money too
                    if used:
                        await count(job, turn, used, total, first=step == 1)

                if why != "STOP":  # cut off or refused: such a reply can hold half a wish, which must not run
                    raise ModelDown(f"stopped: {why}")
                calls = [p["functionCall"] for p in parts if "functionCall" in p]
                if not calls:
                    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
                    if not text:
                        raise ModelDown("empty answer")
                    yield "result", Result(text, step, total)
                    return
                if job.room <= 0:
                    raise LimitReached("the day's allowance ended in the middle")
                # The whole reply goes back unchanged, with the signatures of its thoughts.
                talk += [{"role": "model", "parts": parts}, {"role": "user", "parts": [await use(c) for c in calls]}]
                if turn.questions:  # I have to answer first, so another call would be wasted
                    yield "result", Result("", step, total)
                    return
            raise ModelDown("too many steps")
    except TimeoutError as e:
        raise ModelDown("too slow") from e
    except httpx.HTTPError as e:
        raise ModelDown(f"gemini not reached: {type(e).__name__}") from e


async def count(job: Job, turn, used: dict, total: dict, first: bool):
    cached = used.get("cachedContentTokenCount", 0)
    fresh = used.get("promptTokenCount", 0) - cached
    out = used.get("candidatesTokenCount", 0) + used.get("thoughtsTokenCount", 0)  # thinking costs like writing
    total["in"], total["cached"], total["out"] = total["in"] + fresh, total["cached"] + cached, total["out"] + out
    price = usage.cost(MODEL, SimpleNamespace(input_tokens=fresh, cache_creation_input_tokens=0,
                                              cache_read_input_tokens=cached, output_tokens=out))
    job.room -= price
    async with Session.begin() as session:
        await usage.add(session, turn.user_id, price, messages=1 if first else 0)


async def use(call: dict) -> dict:
    said = await claude.use(SimpleNamespace(name=call["name"], input=call.get("args") or {}, id=call.get("id")))
    answer = {"name": call["name"], "response": {"error" if said["is_error"] else "output": said["content"]}}
    return {"functionResponse": answer | ({"id": call["id"]} if call.get("id") else {})}
