"""The agent loop for customers: this server talks to Claude's API itself, with a key we pay for.

Claude answers or asks for tools. We run the tools, send back what they said, and ask again.
"""
import asyncio
import json
from collections.abc import AsyncIterator
from functools import cache

import anthropic
from mcp.server.mcpserver.exceptions import ToolError

from src import usage
from src.db import Session
from src.gateway import Job, LimitReached, ModelDown, Result
from src.tools import current_user, mcp
from src.turn import turn_of

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-6"}
MOST_WORDS = 16_000  # tokens in one reply, thinking included. A whole week fits
KEEP = {"type": "ephemeral"}


@cache
def client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(max_retries=2)  # reads ANTHROPIC_API_KEY


async def tool_list() -> list[dict]:
    """The same tools that Claude sees at /mcp. Always in the same order, or the cache would miss."""
    return [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in sorted(await mcp.list_tools(), key=lambda t: t.name)]


async def run(job: Job) -> AsyncIterator[tuple[str, object]]:
    """Gives the same events as the runner, so chat.py can't tell the difference."""
    turn, model = turn_of(job.key), MODELS[job.model]
    current_user.set(turn.user_id)
    tools, total = await tool_list(), {"in": 0, "cached": 0, "out": 0}
    talk = [{"role": "user", "content": job.prompt}]
    try:
        async with asyncio.timeout(job.seconds):
            for step in range(1, job.max_steps + 1):
                async with client().messages.stream(
                    model=model, max_tokens=MOST_WORDS, tools=tools, messages=talk,
                    output_config={"effort": job.effort},
                    # Two marks: the tools and rules are the same for every customer, so they share
                    # that part of the cache. The second mark moves along with this one talk.
                    system=[{"type": "text", "text": job.system, "cache_control": KEEP}], cache_control=KEEP,
                ) as stream:
                    used = None
                    try:
                        async for event in stream:
                            if event.type == "message_start":
                                used = event.message.usage
                            elif event.type == "content_block_start" and event.content_block.type == "tool_use":
                                yield "restart", None
                                yield "tool", event.content_block.name
                            elif event.type == "text":
                                yield "text", event.text
                        reply = await stream.get_final_message()
                        used = reply.usage
                    finally:  # a call that broke off in the middle costs money too
                        if used:
                            total["in"] += used.input_tokens + (used.cache_creation_input_tokens or 0)
                            total["cached"] += used.cache_read_input_tokens or 0
                            total["out"] += used.output_tokens
                            price = usage.cost(model, used)
                            job.room -= price
                            async with Session.begin() as session:
                                await usage.add(session, turn.user_id, price, messages=1 if step == 1 else 0)

                if reply.stop_reason == "end_turn":
                    text = "".join(b.text for b in reply.content if b.type == "text").strip()
                    if not text:
                        raise ModelDown("empty answer")
                    yield "result", Result(text, step, total)
                    return
                # Cut off or refused: such a reply can hold half a tool call, which must not run.
                if reply.stop_reason != "tool_use":
                    raise ModelDown(f"stopped: {reply.stop_reason}")
                if job.room <= 0:
                    raise LimitReached("the day's allowance ended in the middle")
                # The whole reply goes back unchanged, with its thinking.
                talk += [{"role": "assistant", "content": reply.content},
                         {"role": "user", "content": [await use(b) for b in reply.content if b.type == "tool_use"]}]
                if turn.questions:  # I have to answer first, so another call would be wasted
                    yield "result", Result("", step, total)
                    return
            raise ModelDown("too many steps")
    except TimeoutError as e:
        raise ModelDown("too slow") from e
    except anthropic.APIStatusError as e:
        raise ModelDown(f"api said {e.status_code}") from e
    except anthropic.APIConnectionError as e:
        raise ModelDown("api not reached") from e


async def use(call) -> dict:
    """Runs one tool. A refusal goes back to Claude in words, so that it can correct itself."""
    try:
        result = await mcp.call_tool(call.name, call.input)
        text, failed = "".join(c.text for c in result.content), result.is_error
    except ToolError as e:
        text, failed = str(e), True
    return {"type": "tool_result", "tool_use_id": call.id, "content": text or json.dumps("ok"), "is_error": bool(failed)}
