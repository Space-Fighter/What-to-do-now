"""The six tools Claude can see. The text in quotes under each name is what Claude reads."""
from contextvars import ContextVar
from typing import Annotated, Literal

from mcp.server import MCPServer
from pydantic import Field

from src import db, planner
from src.schemas import Block, BlockChanges, Day, Id

mcp = MCPServer("daypilot")

# Whose plan is this? The front door fills it in for each request.
current_user: ContextVar[str] = ContextVar("current_user")


@mcp.tool()
async def get_schedule(date: Day | Literal["today"] = "today") -> dict:
    """Read one day's plan: its tasks with ids and status, my newest notes,
    the time now, and when my phone last synced. Call this before any change."""
    return await planner.read_schedule(db.pool, current_user.get(), date)


@mcp.tool()
async def set_schedule(
    date: Day,
    blocks: Annotated[list[Block], Field(max_length=40)],
) -> dict:
    """Replace the plan for one day. Call get_schedule first.
    Blocks already answered are kept. Times are HH:MM and must not overlap.
    Split a task that passes midnight into two days."""
    return await planner.save_schedule(
        db.pool, current_user.get(), date, blocks)


@mcp.tool()
async def update_block(id: Id, fields: BlockChanges) -> dict:
    """Change one task. Send only the fields that should change."""
    return await planner.change_block(db.pool, current_user.get(), id, fields)


@mcp.tool()
async def delete_block(id: Id) -> dict:
    """Take one task out of the plan."""
    return await planner.hide_block(db.pool, current_user.get(), id)


@mcp.tool()
async def get_progress(
    from_: Annotated[Day, Field(alias="from")], to: Day,
) -> list[dict]:
    """What I finished, skipped, snoozed or ignored between two dates
    (at most 92 days). Call this when I ask how a day went."""
    return await planner.read_progress(db.pool, current_user.get(), from_, to)


@mcp.tool()
async def add_note(text: Annotated[str, Field(min_length=1, max_length=1000)]) -> dict:
    """Remember something about me that matters for later plans,
    such as being ill. get_schedule returns the newest five."""
    return await planner.save_note(db.pool, current_user.get(), text)
