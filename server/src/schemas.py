"""What travels in and out. Anything else is refused at the door."""
from datetime import date, datetime, time
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import available_timezones

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import (AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field,
                      PlainSerializer, StringConstraints, WithJsonSchema, model_validator)


class PlanError(ToolError):
    """A broken rule, explained in words that Claude can act on.

    It has to be a ToolError: the MCP library hides the text of any other error.
    """


def read_clock(value):
    if isinstance(value, str):
        return datetime.strptime(value, "%H:%M").time()
    return value


# Outside it is text, such as 09:00. Inside it is a real time.
Time = Annotated[
    time,
    BeforeValidator(read_clock),
    PlainSerializer(lambda t: t.strftime("%H:%M"), when_used="json"),
    WithJsonSchema({"type": "string", "description": "HH:MM, like 09:00"}),
]
Day = date

Category = Literal["github_project", "leetcode", "contest",
                   "striver_dsa", "college", "break", "other"]


def known_zone(name: str) -> str:
    if name not in available_timezones():
        raise ValueError("unknown time zone")
    return name


Zone = Annotated[str, AfterValidator(known_zone)]
# Only the shape. Whether the address exists shows when the code arrives.
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254,
                                         pattern=r"^[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[^@\s,;<>\"]+$")]


class EmailIn(BaseModel):
    email: Email


class CodeIn(EmailIn):
    code: str = Field(pattern=r"^\d{6}$")
    timezone: Zone


class FinishIn(BaseModel):
    code: str = Field(max_length=100)
    verifier: str = Field(min_length=43, max_length=128)


class BlockIn(BaseModel):
    start: Time
    end: Time
    title: str = Field(min_length=1, max_length=120)
    category: Category
    notes: str | None = Field(default=None, max_length=500)
    pinned: bool = Field(default=False, description="true for an appointment or an exam: "
                         "it rings like every task, but moving other tasks leaves it where it is")

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self


class BlockChanges(BaseModel):
    """Only the fields that should change."""
    start: Time | None = None
    end: Time | None = None
    title: str | None = Field(default=None, min_length=1, max_length=120)
    category: Category | None = None
    notes: str | None = Field(default=None, max_length=500)
    pinned: bool | None = None


class BlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    start: Time
    end: Time
    title: str
    category: str
    notes: str | None
    pinned: bool
    status: str | None


class CommitmentIn(BaseModel):
    """A time of each week that I can't move, such as a class."""
    title: str = Field(min_length=1, max_length=120)
    weekday: int = Field(ge=1, le=7, description="1 is Monday, 7 is Sunday")
    start: Time
    end: Time
    first_day: Day | None = Field(default=None, description="when it begins, if I said so")
    last_day: Day | None = Field(default=None, description="when it ends, if I said so")

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self


Choice = Annotated[str, Field(min_length=1, max_length=40)]


class EventIn(BaseModel):
    """One event of the phone's calendar."""
    phone_id: str = Field(min_length=1, max_length=200)
    title: str = Field(max_length=300)
    day: Day
    start: Time
    end: Time
    can_change: bool = False

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end <= self.start:
            raise ValueError("end must be after start")
        return self


class CalendarIn(BaseModel):
    """All events of the next weeks, and which wishes the phone has carried out."""
    events: list[EventIn] = Field(max_length=1000)
    done: list[UUID] = Field(default=[], max_length=1000)


class MemoryIn(BaseModel):
    """Something that I save by hand: a fact for every day, or a longer text."""
    kind: Literal["fact", "file"]
    text: str = Field(min_length=1, max_length=50_000)
    title: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def facts_are_short(self):
        if self.kind == "fact" and len(self.text) > 200:
            raise ValueError("a fact has at most 200 letters")
        return self


class Question(BaseModel):
    """One card. I can tap a choice, or say something else."""
    question: str = Field(min_length=1, max_length=120, description="short, as you would say it aloud")
    choices: list[Choice] = Field(min_length=2, max_length=4, description="the most likely answers, the best one first")


class ChatIn(BaseModel):
    """One message to the assistant. The phone makes the id, so sending it twice does no harm."""
    id: UUID
    text: str = Field(min_length=1, max_length=20_000)
    skip: UUID | None = None  # I pressed Skip on this task
    can_think: bool = False  # this phone has an AI model of its own


class ThoughtIn(BaseModel):
    """What the model on the phone wrote. None: it couldn't."""
    answer: str | None = Field(default=None, max_length=20_000)


class Answer(BaseModel):
    """One button press from the phone."""
    id: UUID
    block_id: UUID
    action: Literal["done", "snooze", "skip"]
    at: AwareDatetime
