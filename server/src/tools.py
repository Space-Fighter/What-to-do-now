"""The nine tools Claude can see. The text in quotes under each name is what Claude reads."""
from contextvars import ContextVar
from typing import Annotated, Literal
from uuid import UUID

from mcp.server import MCPServer
from pydantic import Field

from src import planner
from src.db import Session
from src.schemas import BlockChanges, BlockIn, Day, Time

mcp = MCPServer("daypilot")

# Whose plan is this? The front door fills it in for each request.
current_user: ContextVar[UUID] = ContextVar("current_user")


@mcp.tool()
async def get_schedule(date: Day | Literal["today"] = "today") -> dict:
    """Read one day's plan: its tasks with ids and status, my newest notes,
    the time now, and when my phone last synced. Call this before any change."""
    async with Session.begin() as session:
        return await planner.read_schedule(
            session, current_user.get(), None if date == "today" else date)


@mcp.tool()
async def set_schedule(
    date: Day,
    blocks: Annotated[list[BlockIn], Field(max_length=40)],
    expected_version: Annotated[int, Field(ge=0)],
) -> dict:
    """Replace the plan for one day. Call get_schedule first, and send
    its version as expected_version: if the day changed since, nothing is saved.
    Blocks already done or skipped are kept, but their time is free
    again: a new task may use it from now on. Times are HH:MM and must
    not overlap. Split a task that passes midnight into two days."""
    async with Session.begin() as session:
        return await planner.save_schedule(
            session, current_user.get(), date, blocks, expected_version)


@mcp.tool()
async def update_block(id: UUID, fields: BlockChanges) -> dict:
    """Change one task. Send only the fields that should change."""
    async with Session.begin() as session:
        return await planner.change_block(session, current_user.get(), id, fields)


@mcp.tool()
async def delete_block(id: UUID) -> dict:
    """Take one task out of the plan."""
    async with Session.begin() as session:
        return await planner.hide_block(session, current_user.get(), id)


@mcp.tool()
async def shift_tasks(
    minutes: Annotated[int, Field(ge=-720, le=720)],
    date: Day | Literal["today"] = "today",
    starting_from: Time | None = None,
) -> dict:
    """Move open tasks later, or earlier with a negative number. The server
    does the sums. Without starting_from, it moves every open task of the day
    that isn't over yet. Use this when I am late, or want everything moved."""
    async with Session.begin() as session:
        return await planner.shift_blocks(
            session, current_user.get(), None if date == "today" else date,
            minutes, starting_from)


@mcp.tool()
async def swap_tasks(one: UUID, other: UUID) -> dict:
    """Let two open tasks of one day change places. Each keeps its length."""
    async with Session.begin() as session:
        return await planner.swap_blocks(session, current_user.get(), one, other)


@mcp.tool()
async def undo_last_change() -> dict:
    """Take back the last change to the plan. Call it again to go back further."""
    async with Session.begin() as session:
        return await planner.undo_change(session, current_user.get())


@mcp.tool()
async def get_progress(
    from_: Annotated[Day, Field(alias="from")], to: Day,
) -> list[dict]:
    """What I finished, skipped, snoozed or ignored between two dates
    (at most 92 days). Call this when I ask how a day went."""
    async with Session.begin() as session:
        return await planner.read_progress(session, current_user.get(), from_, to)


@mcp.tool()
async def add_note(text: Annotated[str, Field(min_length=1, max_length=1000)]) -> dict:
    """Remember something about me that matters for later plans,
    such as being ill, or why I skipped a task. get_schedule returns the newest five."""
    async with Session.begin() as session:
        return await planner.save_note(session, current_user.get(), text)
