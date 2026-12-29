"""How the data is stored: one class for each table."""
from datetime import date, datetime, time
from typing import Annotated
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB, ExcludeConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

RandomId = Annotated[UUID, mapped_column(primary_key=True, default=uuid4)]
UserId = Annotated[UUID, mapped_column(ForeignKey("users.id"))]


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class User(Base):
    __tablename__ = "users"

    id: Mapped[RandomId]
    name: Mapped[str]
    timezone: Mapped[str]


class ApiToken(Base):
    __tablename__ = "api_tokens"
    __table_args__ = (CheckConstraint("kind in ('agent', 'device')", name="kind_is_known"),)

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UserId]
    kind: Mapped[str]
    last_used_at: Mapped[datetime | None]
    expires_at: Mapped[datetime] = mapped_column(server_default=text("now() + interval '1 year'"))
    revoked_at: Mapped[datetime | None]


class Schedule(Base):
    __tablename__ = "schedules"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    day: Mapped[date]
    version: Mapped[int] = mapped_column(default=1, server_default="1")

    # The day's visible tasks, in order.
    blocks: Mapped[list["Block"]] = relationship(
        primaryjoin="and_(Schedule.id == Block.schedule_id, Block.deleted_at.is_(None))",
        order_by="Block.start", viewonly=True)


class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="end_after_start"),
        # Finds a day's tasks fast, and allows one visible task per start time.
        # Deferred: checked at the end of a change, so two tasks can swap places.
        ExcludeConstraint(("schedule_id", "="), ("start_time", "="), using="btree",
                          where=text("deleted_at is null"), name="blocks_by_schedule",
                          deferrable=True, initially="DEFERRED"),
    )

    id: Mapped[RandomId]
    schedule_id: Mapped[UUID] = mapped_column(ForeignKey("schedules.id"))
    start: Mapped[time] = mapped_column("start_time")
    end: Mapped[time] = mapped_column("end_time")
    title: Mapped[str]
    category: Mapped[str]
    notes: Mapped[str | None]
    deleted_at: Mapped[datetime | None]

    presses: Mapped[list["ProgressLog"]] = relationship(viewonly=True)

    @property
    def status(self) -> str | None:
        """The newest Done or Skip. None means: not answered yet."""
        final = [p for p in self.presses if p.action != "snooze"]
        return max(final, key=lambda p: p.at).action if final else None


class PlanChange(Base):
    """How a day looked before a change, so the change can be undone."""
    __tablename__ = "plan_changes"
    __table_args__ = (Index("changes_by_user", "user_id", "made_at"),)

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    schedule_id: Mapped[UUID] = mapped_column(ForeignKey("schedules.id"))
    what: Mapped[str]
    before: Mapped[list] = mapped_column(JSONB)
    made_at: Mapped[datetime] = mapped_column(server_default=func.now())
    undone_at: Mapped[datetime | None]


class ProgressLog(Base):
    __tablename__ = "progress_log"
    __table_args__ = (
        CheckConstraint("action in ('done', 'snooze', 'skip')", name="action_is_known"),
        Index("progress_by_block", "block_id", "at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)  # the phone makes it
    user_id: Mapped[UserId]
    block_id: Mapped[UUID] = mapped_column(ForeignKey("blocks.id"))
    action: Mapped[str]
    at: Mapped[datetime]


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (Index("notes_by_user", "user_id", "created_at"),)

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    body: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
