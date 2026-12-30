"""My phone's calendar, such as Google Calendar. The phone reads and writes it, this server only has a copy.

So DayGoof needs no Google password and no key: the phone already has my permission.
A change by the assistant is saved here as a wish. The phone carries it out and says so.
"""
from datetime import date, time
from uuid import UUID

from sqlalchemy import delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import CalendarEvent
from src.schemas import CalendarIn, PlanError


async def take_copy(session: AsyncSession, user_id, new: CalendarIn) -> list[dict]:
    """Makes the copy equal to the phone's calendar. Answers what the phone still has to change there."""
    if new.done:
        await session.execute(update(CalendarEvent).values(wish=None)
                              .where(CalendarEvent.user_id == user_id, CalendarEvent.id.in_(new.done)))
    events = {e.phone_id: e for e in new.events}
    await session.execute(delete(CalendarEvent).where(
        CalendarEvent.user_id == user_id, CalendarEvent.phone_id.not_in(events)))
    if events:
        line = insert(CalendarEvent).values([{"user_id": user_id} | e.model_dump() for e in events.values()])
        await session.execute(line.on_conflict_do_update(
            index_elements=["user_id", "phone_id"],
            set_={k: line.excluded[k] for k in ("title", "day", "start_time", "end_time", "can_change")},
            where=CalendarEvent.wish.is_(None)))  # an open wish is newer than what the phone knows
    wishes = await session.scalars(
        select(CalendarEvent).where(CalendarEvent.user_id == user_id, CalendarEvent.wish.is_not(None)))
    return [{"id": str(w.id), "phone_id": w.phone_id, "wish": w.wish, "day": f"{w.day}",
             "start": f"{w.start:%H:%M}", "end": f"{w.end:%H:%M}"} for w in wishes]


async def events_between(session: AsyncSession, user_id, first: date, last: date):
    return (await session.scalars(
        select(CalendarEvent)
        .where(CalendarEvent.user_id == user_id, CalendarEvent.day.between(first, last),
               or_(CalendarEvent.wish.is_(None), CalendarEvent.wish != "delete"))
        .order_by(CalendarEvent.day, CalendarEvent.start))).all()


async def change(session: AsyncSession, user_id, event_id: UUID, remove: bool,
                 day: date | None, start: time | None, end: time | None) -> dict:
    event = await session.scalar(select(CalendarEvent).where(
        CalendarEvent.id == event_id, CalendarEvent.user_id == user_id).with_for_update())
    if event is None:
        raise PlanError("There is no such event in the calendar.")
    if not event.can_change:
        raise PlanError(f"{event.title} repeats, or belongs to somebody else. I have to change it in the calendar app.")
    event.wish = "delete" if remove else "move"
    if not remove:
        event.day, event.start, event.end = day or event.day, start or event.start, end or event.end
        if event.end <= event.start:
            raise PlanError("The end must be after the start. Send both times.")
    return {"title": event.title, "date": f"{event.day}", "start": f"{event.start:%H:%M}", "end": f"{event.end:%H:%M}",
            "removed": remove, "next": "The phone changes the calendar in a moment."}


async def forget_all(session: AsyncSession, user_id):
    await session.execute(delete(CalendarEvent).where(CalendarEvent.user_id == user_id))
