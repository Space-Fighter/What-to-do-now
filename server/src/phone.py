"""The free way: a small AI model on the customer's own phone does the thinking.

The phone holds the line of /v1/chat open. We send it what to read, and it hands in what its model
wrote at /v1/chat/{id}/thought. The commands are then carried out here, with all the usual rules.
"""
import asyncio
import time
from collections.abc import AsyncIterator
from uuid import UUID

from src import small, tools
from src.gateway import Job, ModelDown, Result
from src.turn import current_turn, turn_of

# Kept in memory, like the passes in turn.py: there is one server program.
_waiting: dict[UUID, tuple[UUID, asyncio.Future]] = {}


def hand_in(user_id: UUID, message_id: UUID, answer: str | None) -> bool:
    whose, future = _waiting.get(message_id, (None, None))
    if whose != user_id or future.done():
        return False
    future.set_result(answer)
    return True


async def run(job: Job) -> AsyncIterator[tuple[str, object]]:
    turn = turn_of(job.key)
    current_turn.set(turn)
    tools.current_user.set(turn.user_id)
    context, text = small.unpack(job.prompt)
    if turn.said_yes:  # my message from before is carried out, this time without asking
        text, context["conversation"] = small.before_yes(context, text), context["conversation"][:-2]
    future = asyncio.get_running_loop().create_future()
    _waiting[turn.message_id] = turn.user_id, future
    try:
        yield "think", {"system": small.RULES, "prompt": small.see(context, text),
                        "form": small.answer_form(list(small.names(context["today"]["blocks"])))}
        until = time.monotonic() + job.seconds
        while not future.done():
            if time.monotonic() > until:
                raise ModelDown("the phone was too slow")
            await asyncio.wait([future], timeout=15)
            yield "still", None  # Cloudflare cuts a line that is silent for 100 seconds
        answer = future.result()
    finally:
        _waiting.pop(turn.message_id, None)
    try:
        wish = small.Wish.model_validate_json(answer or "")
    except ValueError as e:
        raise ModelDown("the phone's model wrote nothing useful") from e
    yield "result", Result(await small.carry_out(turn, context, text, wish.model_dump()), 1)
