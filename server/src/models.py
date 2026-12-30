"""How the data is stored: one class for each table."""
from datetime import date, datetime, time
from typing import Annotated
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, CheckConstraint, Computed, DateTime, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, ExcludeConstraint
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
    email: Mapped[str | None] = mapped_column(unique=True)  # only an address that surely belongs to this person
    plus: Mapped[bool] = mapped_column(server_default="false")  # pays, so Gemini answers instead of the phone
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Identity(Base):
    """One way a customer signs in with Google or Apple. The subject never changes, an email address can."""
    __tablename__ = "identities"
    __table_args__ = (Index("identities_by_user", "user_id"),)

    provider: Mapped[str] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UserId]


class SignIn(Base):
    """A sign-in with Google or Apple that is under way. It lives for ten minutes."""
    __tablename__ = "sign_ins"

    state_hash: Mapped[str] = mapped_column(primary_key=True)
    provider: Mapped[str]
    challenge: Mapped[str]  # only the phone that began has the secret that fits
    nonce: Mapped[str]
    timezone: Mapped[str]
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    code_hash: Mapped[str | None] = mapped_column(unique=True)


class EmailCode(Base):
    """The newest six digits sent to an address. They work for ten minutes and five tries."""
    __tablename__ = "email_codes"

    email: Mapped[str] = mapped_column(primary_key=True)
    code_hash: Mapped[str]
    tries: Mapped[int] = mapped_column(server_default="0")
    sent_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Usage(Base):
    """What one customer's messages cost on one day, in millionths of a dollar."""
    __tablename__ = "usage"
    __table_args__ = (Index("usage_by_day", "day"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    day: Mapped[date] = mapped_column(primary_key=True)
    messages: Mapped[int]
    micros: Mapped[int] = mapped_column(BigInteger)


class ApiToken(Base):
    __tablename__ = "api_tokens"
    __table_args__ = (CheckConstraint("kind in ('agent', 'device')", name="kind_is_known"),
                      Index("tokens_by_user", "user_id"))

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
    pinned: Mapped[bool] = mapped_column(server_default="false")  # an appointment: stays where it is
    deleted_at: Mapped[datetime | None]

    presses: Mapped[list["ProgressLog"]] = relationship(viewonly=True)

    @property
    def status(self) -> str | None:
        """The newest Done or Skip. None means: not answered yet, or opened again."""
        final = [p for p in self.presses if p.action != "snooze"]
        newest = max(final, key=lambda p: p.at).action if final else None
        return None if newest == "reopen" else newest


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
    message_id: Mapped[UUID | None]  # the chat message that asked for it
    undone_at: Mapped[datetime | None]


class ProgressLog(Base):
    __tablename__ = "progress_log"
    __table_args__ = (
        CheckConstraint("action in ('done', 'snooze', 'skip', 'reopen')", name="action_is_known"),
        Index("progress_by_block", "block_id", "at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)  # the phone makes it
    user_id: Mapped[UserId]
    block_id: Mapped[UUID] = mapped_column(ForeignKey("blocks.id"))
    action: Mapped[str]
    at: Mapped[datetime]


class Fact(Base):
    """Something about me that matters every day. All of them are in every prompt."""
    __tablename__ = "facts"
    __table_args__ = (Index("facts_by_user", "user_id", "created_at"),)

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    body: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    replaced_at: Mapped[datetime | None]


class Commitment(Base):
    """A fixed time of each week, such as a class. It keeps the time free, but doesn't ring."""
    __tablename__ = "commitments"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="fixed_end_after_start"),
        CheckConstraint("weekday between 1 and 7", name="weekday_exists"),
        Index("commitments_by_user", "user_id"),
    )

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    title: Mapped[str]
    weekday: Mapped[int]  # 1 is Monday
    start: Mapped[time] = mapped_column("start_time")
    end: Mapped[time] = mapped_column("end_time")
    first_day: Mapped[date | None]
    last_day: Mapped[date | None]
    deleted_at: Mapped[datetime | None]


class CalendarEvent(Base):
    """One event of the calendar on my phone, such as Google Calendar. It keeps its time free like a class.
    The phone sends all events of the next weeks, so this is only a copy."""
    __tablename__ = "calendar_events"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="event_end_after_start"),
        CheckConstraint("wish in ('move', 'delete')", name="wish_is_known"),
        UniqueConstraint("user_id", "phone_id", name="one_copy_of_each_event"),
        Index("calendar_by_day", "user_id", "day"),
    )

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    phone_id: Mapped[str]  # what the phone calls it
    title: Mapped[str]
    day: Mapped[date]
    start: Mapped[time] = mapped_column("start_time")
    end: Mapped[time] = mapped_column("end_time")
    can_change: Mapped[bool]
    wish: Mapped[str | None]  # the assistant changed it here, and the phone hasn't done it in the calendar yet


class Document(Base):
    """A text I sent or said: a note, a timetable, a syllabus."""
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("kind in ('note', 'file')", name="document_kind_is_known"),
        Index("documents_by_user", "user_id", "kind", "created_at"),
    )

    id: Mapped[RandomId]
    user_id: Mapped[UserId]
    kind: Mapped[str]
    title: Mapped[str | None]
    body: Mapped[str]
    last_day: Mapped[date | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    deleted_at: Mapped[datetime | None]


class Chunk(Base):
    """One piece of a document, ready to be searched by meaning and by words."""
    __tablename__ = "chunks"
    __table_args__ = (
        Index("chunks_by_user", "user_id"),
        Index("chunks_by_words", "words", postgresql_using="gin"),
        Index("chunks_to_embed", "id", postgresql_where=text("embedding is null")),
    )

    id: Mapped[RandomId]
    document_id: Mapped[UUID] = mapped_column(ForeignKey("documents.id"))
    user_id: Mapped[UserId]
    position: Mapped[int]
    body: Mapped[str]
    embedding: Mapped[list[float] | None] = mapped_column(Vector(384))
    words: Mapped[str] = mapped_column(TSVECTOR, Computed("to_tsvector('english', body)", persisted=True))


class Message(Base):
    """One message of the chat inside the app: mine, or an answer to it."""
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role in ('me', 'assistant')", name="role_is_known"),
        Index("messages_by_user", "user_id", "at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)  # for my messages, the phone makes it
    user_id: Mapped[UserId]
    role: Mapped[str]
    body: Mapped[str]
    reply_to: Mapped[UUID | None] = mapped_column(ForeignKey("messages.id"), unique=True)
    needs_yes: Mapped[bool] = mapped_column(server_default="false")
    changed: Mapped[bool] = mapped_column(server_default="false")
    about: Mapped[UUID | None]  # the task that I skipped, while we still talk about it
    choices: Mapped[list] = mapped_column(JSONB, server_default="[]")  # answers that I can tap
    questions: Mapped[list] = mapped_column(JSONB, server_default="[]")  # cards, each with its own answers
    plan: Mapped[list] = mapped_column(JSONB, server_default="[]")  # days that I haven't accepted yet
    at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())


class Trace(Base):
    """What the assistant did for one message, how long it took, and what it used."""
    __tablename__ = "traces"
    __table_args__ = (Index("traces_by_time", "at"),)

    message_id: Mapped[UUID] = mapped_column(ForeignKey("messages.id"), primary_key=True)
    user_id: Mapped[UserId]
    route: Mapped[str]
    model: Mapped[str | None]
    steps: Mapped[int]
    tools: Mapped[list] = mapped_column(JSONB)
    tokens: Mapped[dict] = mapped_column(JSONB)
    ms: Mapped[dict] = mapped_column(JSONB)
    error: Mapped[str | None]
    at: Mapped[datetime] = mapped_column(server_default=func.now())
