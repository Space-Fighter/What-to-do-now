"""What correct data looks like. Anything else is refused at the door."""
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, model_validator


def real_date(text: str) -> str:
    date.fromisoformat(text)  # refuses 2026-02-30
    return text


def real_id(text: str) -> str:
    return str(UUID(text))


Time = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
Day = Annotated[str, Field(pattern=r"^\d{4}-\d\d-\d\d$"), AfterValidator(real_date)]
Id = Annotated[str, AfterValidator(real_id)]

Category = Literal["github_project", "leetcode", "contest",
                   "striver_dsa", "college", "break", "other"]


class Block(BaseModel):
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


class Answer(BaseModel):
    """One button press from the phone."""
    id: Id
    block_id: Id
    action: Literal["done", "snooze", "skip"]
    at: AwareDatetime
