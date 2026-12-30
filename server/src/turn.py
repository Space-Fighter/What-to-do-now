"""One message of the app's chat, while it is being worked on."""
import secrets
import time
from contextvars import ContextVar
from dataclasses import dataclass, field
from uuid import UUID


@dataclass
class Turn:
    user_id: UUID
    message_id: UUID
    can_think: bool = False  # the phone has a model of its own
    said_yes: bool = False   # I just confirmed a big removal
    needs_yes: bool = False  # the server refused one, so the answer is a question
    changed: bool = False    # the plan looks different now
    just_skipped: UUID | None = None  # my last answer was about this skipped task
    offered: list[dict] = field(default_factory=list)  # the plan that I saw before and haven't accepted
    about: UUID | None = None  # and this answer still is
    choices: list[str] = field(default_factory=list)  # answers that I can tap
    questions: list[dict] = field(default_factory=list)  # cards that ask me something
    plan: list[dict] = field(default_factory=list)  # days that it wants to plan. Nothing of it is saved yet
    removed: list[str] = field(default_factory=list)  # titles of open tasks it took out or skipped, or wanted to
    presses: list[UUID] = field(default_factory=list)  # each Done and Skip that it saved


# Set while a tool runs for the app's chat. None means: Claude's own app is calling.
current_turn: ContextVar[Turn | None] = ContextVar("current_turn", default=None)

# Keys for one message only. The runner gets such a key, never one of my real ones.
# They are kept in memory, so this works as long as there is one server program.
_passes: dict[str, tuple[Turn, float]] = {}


def issue_pass(turn: Turn, seconds: float) -> str:
    key = "turn_" + secrets.token_urlsafe(32)
    _passes[key] = turn, time.monotonic() + seconds
    return key


def turn_of(key: str) -> Turn | None:
    turn, until = _passes.get(key, (None, 0))
    return turn if time.monotonic() < until else None


def end_pass(key: str):
    _passes.pop(key, None)
