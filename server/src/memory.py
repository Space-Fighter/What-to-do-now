"""What DayGoof knows about me: facts, fixed times, and a searchable store of texts (RAG)."""
import asyncio
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import Text, and_, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession

from src import calendar_copy
from src.db import Session
from src.embed import embed
from src.logs import log, note
from src.models import CalendarEvent, Chunk, Commitment, Document, Fact
from src.schemas import CommitmentIn, PlanError

MOST_FACTS = 20      # facts are in every prompt, so they must stay few
WORDS_PER_CHUNK = 120
RRF = 60             # the usual constant of Reciprocal Rank Fusion
CANDIDATES = 20      # how many each of the two searches may propose
CLOSE_ENOUGH = 0.25  # less similar than this is not about the same thing


# ------------------------------------------------------------ facts: always in the prompt
async def read_facts(session: AsyncSession, user_id):
    rows = await session.scalars(
        select(Fact).where(Fact.user_id == user_id, Fact.replaced_at.is_(None))
        .order_by(Fact.created_at))
    return [{"id": str(f.id), "fact": f.body} for f in rows]


async def save_fact(session: AsyncSession, user_id, text: str, replaces: UUID | None):
    if replaces:
        found = await session.scalar(
            update(Fact)
            .where(Fact.id == replaces, Fact.user_id == user_id, Fact.replaced_at.is_(None))
            .values(replaced_at=func.now()).returning(Fact.id))
        if not found:
            raise PlanError("There is no such fact to replace.")
    if len(await read_facts(session, user_id)) >= MOST_FACTS:
        raise PlanError(f"There are {MOST_FACTS} everyday facts already. Replace one, "
                        "or save this with add_note, where search finds it.")
    fact = Fact(user_id=user_id, body=text)
    session.add(fact)
    await session.flush()
    return {"id": str(fact.id), "fact": text}


# ------------------------------------------------------------ fixed times: exact, by date
async def fixed_times(session: AsyncSession, user_id, day: date):
    return (await fixed_times_between(session, user_id, day, day)).get(day, [])


async def fixed_times_between(session: AsyncSession, user_id, first: date, last: date):
    """What can't move on several days: my weekly times and the events of my calendar.
    {day: [fixed time, ...]}. Days without any are left out."""
    rows = (await session.scalars(
        select(Commitment).where(Commitment.user_id == user_id, Commitment.deleted_at.is_(None))
        .order_by(Commitment.start))).all()
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    events = await calendar_copy.events_between(session, user_id, first, last)
    of_day = lambda d: [f for f in rows if falls_on(f, d)] + [e for e in events if e.day == d]
    return {d: sorted(found, key=lambda f: f.start) for d in days if (found := of_day(d))}


def falls_on(fixed: Commitment, day: date) -> bool:
    return (fixed.weekday == day.isoweekday()
            and (fixed.first_day or day) <= day <= (fixed.last_day or day))


def fixed_as_json(f: Commitment | CalendarEvent) -> dict:
    return {"id": str(f.id), "title": f.title, "start": f"{f.start:%H:%M}", "end": f"{f.end:%H:%M}"} | (
        {"from_calendar": True} if isinstance(f, CalendarEvent) else {})


def is_same(task, fixed) -> bool:
    """A task called "DBMS lab" is the fixed time "DBMS lab" itself, not a clash with it."""
    one, other = task.title.casefold(), fixed.title.casefold()
    return one in other or other in one


def check_fixed(tasks, fixed):
    for t in tasks:
        for f in fixed:
            if t.start < f.end and f.start < t.end and not is_same(t, f):
                raise PlanError(f"{t.start:%H:%M} {t.title} overlaps the fixed time "
                                f"{f.start:%H:%M} to {f.end:%H:%M} {f.title}")


async def save_commitments(session: AsyncSession, user_id, new: list[CommitmentIn]):
    rows = [Commitment(user_id=user_id, **c.model_dump()) for c in new]
    session.add_all(rows)
    await session.flush()
    return [{"id": str(r.id), "title": r.title} for r in rows]


async def add_timetable(session: AsyncSession, user_id, new: list[CommitmentIn]):
    """The same timetable twice does no harm: what is there already isn't saved again."""
    rows = await session.scalars(select(Commitment).where(
        Commitment.user_id == user_id, Commitment.deleted_at.is_(None)))
    same = lambda c: (c.title.casefold(), c.weekday, c.start, c.end)
    known, fresh = {same(r) for r in rows}, []
    for c in new:
        if same(c) not in known:
            known.add(same(c))
            fresh.append(c)
    return await save_commitments(session, user_id, fresh)


# ------------------------------------------------------------ texts: saving
def split(text: str) -> list[str]:
    """Cuts a text into pieces of about 120 words, between lines if possible.

    The last line is repeated in the next piece, so nothing loses its beginning.
    """
    lines = []
    for line in filter(None, (l.strip() for l in text.splitlines())):
        words = line.split()
        lines += [" ".join(words[i:i + WORDS_PER_CHUNK]) for i in range(0, len(words), WORDS_PER_CHUNK)]

    pieces, now = [], []
    for line in lines:
        if now and len(" ".join([*now, line]).split()) > WORDS_PER_CHUNK:
            pieces.append("\n".join(now))
            last = now[-1]
            fits = len(last.split()) + len(line.split()) <= WORDS_PER_CHUNK
            now = [last] if len(now) > 1 and fits else []
        now.append(line)
    return pieces + ["\n".join(now)] if now else pieces


async def save_text(session: AsyncSession, user_id, kind: str, body: str,
                    title: str | None = None, last_day: date | None = None):
    """The pieces are saved without their numbers. fill_embeddings() adds those.

    So saving is quick, and a crash can't lose work: a piece without numbers is the to-do list.
    """
    document = Document(user_id=user_id, kind=kind, title=title, body=body, last_day=last_day)
    session.add(document)
    await session.flush()
    session.add_all(Chunk(document_id=document.id, user_id=user_id, position=i, body=piece)
                    for i, piece in enumerate(split(body)))
    return document


async def fill_embeddings(batch: int = 32) -> int:
    """Gives numbers to pieces that have none yet. Several workers never take the same piece."""
    total = 0
    while True:
        async with Session.begin() as session:
            rows = (await session.execute(
                select(Chunk, Document.title)
                .join(Document, Document.id == Chunk.document_id)
                .where(Chunk.embedding.is_(None))
                .limit(batch)
                .with_for_update(of=Chunk, skip_locked=True))).all()
            if not rows:
                return total
            texts = [f"{title}: {c.body}" if title else c.body for c, title in rows]
            numbers = await asyncio.to_thread(embed, texts)
            for (chunk, _), n in zip(rows, numbers):
                chunk.embedding = n
            total += len(rows)


class Worker:
    """Fills in embeddings in the background. It sleeps until somebody calls wake(),
    so it doesn't keep a sleeping database awake."""

    def __init__(self):
        self.work = asyncio.Event()

    def wake(self):
        self.work.set()

    async def run(self):
        self.work.set()  # maybe something was left over from before a restart
        while True:
            await self.work.wait()
            self.work.clear()
            try:
                if done := await fill_embeddings():
                    note("embedded", chunks=done)
            except Exception:
                log.exception("embedding failed")
                await asyncio.sleep(60)
                self.work.set()


worker = Worker()


# ------------------------------------------------------------ texts: searching
async def search(session: AsyncSession, user_id, question: str, today: date, limit: int = 4,
                 by_meaning: bool = True, by_words: bool = True):
    """Hybrid search. Each search makes its own ranking, and RRF joins the two:
    a piece gets 1 / (60 + its place) from each list, and the highest sums win."""
    mine = and_(Chunk.user_id == user_id, Document.deleted_at.is_(None),
                or_(Document.last_day.is_(None), Document.last_day >= today))
    base = select(Chunk.id).join(Document, Document.id == Chunk.document_id).where(mine)
    rankings = []

    if by_meaning:
        numbers = (await asyncio.to_thread(embed, [question]))[0]
        distance = Chunk.embedding.cosine_distance(numbers)
        rankings.append(base.where(Chunk.embedding.is_not(None), distance < 1 - CLOSE_ENOUGH)
                        .order_by(distance).limit(CANDIDATES))
    if by_words:
        # Any of the words may match, not all of them.
        words = cast(func.replace(cast(func.plainto_tsquery("english", question), Text), "&", "|"), TSQUERY)
        rankings.append(base.where(Chunk.words.op("@@")(words))
                        .order_by(func.ts_rank_cd(Chunk.words, words).desc(), Chunk.id).limit(CANDIDATES))

    points: dict[UUID, float] = {}
    for ranking in rankings:
        for place, chunk_id in enumerate(await session.scalars(ranking), 1):
            points[chunk_id] = points.get(chunk_id, 0) + 1 / (RRF + place)
    best = sorted(points, key=points.get, reverse=True)[:limit]

    rows = (await session.execute(
        select(Chunk, Document).join(Document, Document.id == Chunk.document_id)
        .where(Chunk.id.in_(best)))).all()
    rows.sort(key=lambda r: best.index(r.Chunk.id))
    return [{"text": c.body, "from": d.title or d.kind, "saved": f"{d.created_at:%Y-%m-%d}",
             "id": str(d.id)} for c, d in rows]


# ------------------------------------------------------------ seeing and forgetting
async def read_all(session: AsyncSession, user_id):
    """Everything DayGoof remembers, so that I can check it and delete what is wrong."""
    fixed = await session.scalars(
        select(Commitment).where(Commitment.user_id == user_id, Commitment.deleted_at.is_(None))
        .order_by(Commitment.weekday, Commitment.start))
    texts = await session.execute(
        select(Document.id, Document.kind, Document.title, func.left(Document.body, 200).label("begins"),
               Document.last_day, Document.created_at)
        .where(Document.user_id == user_id, Document.deleted_at.is_(None))
        .order_by(Document.created_at.desc()).limit(200))
    return {
        "facts": await read_facts(session, user_id),
        "fixed_times": [fixed_as_json(f) | {
            "weekday": f.weekday, "first_day": f.first_day, "last_day": f.last_day} for f in fixed],
        "texts": [dict(t._mapping) for t in texts],
    }


async def read_text(session: AsyncSession, user_id, document: UUID) -> dict:
    found = await session.scalar(select(Document).where(
        Document.id == document, Document.user_id == user_id, Document.deleted_at.is_(None)))
    if found is None:
        raise PlanError("There is no such memory.")
    return {"id": str(found.id), "kind": found.kind, "title": found.title, "text": found.body,
            "last_day": found.last_day, "created_at": found.created_at}


async def forget(session: AsyncSession, user_id, thing: UUID):
    """Takes a fact, a fixed time or a text out of use."""
    for table, column in ((Fact, "replaced_at"), (Commitment, "deleted_at"), (Document, "deleted_at")):
        found = await session.scalar(
            update(table)
            .where(table.id == thing, table.user_id == user_id, getattr(table, column).is_(None))
            .values({column: func.now()}).returning(table.id))
        if found:
            return {"forgotten": str(thing)}
    raise PlanError("There is no such memory.")
