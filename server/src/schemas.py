"""What travels in and out. Anything else is refused at the door."""
from datetime import date, datetime, time
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field,
                      PlainSerializer, WithJsonSchema, model_validator)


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


class BlockIn(BaseModel):
    start: Time
    end: Time
    title: str = Field(min_length=1, max_length=120)
    category: Category
    notes: str | None = Field(default=None, max_length=500)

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


class BlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    start: Time
    end: Time
    title: str
    category: str
    notes: str | None
    status: str | None


class Answer(BaseModel):
    """One button press from the phone."""
    id: UUID
    block_id: UUID
    action: Literal["done", "snooze", "skip"]
    at: AwareDatetime
