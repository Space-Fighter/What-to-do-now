"""The front door. /mcp is for Claude, /v1 is for the phone."""
import asyncio
import io
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID
from uuid import uuid4

import segno
from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import Field
from sqlalchemy import text

from src import accounts, calendar_copy, chat, memory, phone, planner
from src.auth import connect_link, require_token
from src.db import Session, engine
from src.limits import Limit
from src.logs import log, note, request_id
from src.schemas import Answer, CalendarIn, ChatIn, CommitmentIn, Day, MemoryIn, PlanError, ThoughtIn
from src.tools import current_user, mcp
from src.turn import current_turn, turn_of

claude_door = mcp.streamable_http_app(
    stateless_http=True, json_response=True, host="0.0.0.0")


@asynccontextmanager
async def lifespan(app):
    background = asyncio.create_task(memory.worker.run())
    async with mcp.session_manager.run():
        yield
    background.cancel()
    await engine.dispose()


app = FastAPI(title="DayGoof", lifespan=lifespan)
app.include_router(accounts.router)

# For callers without a key too, so nobody can try out keys quickly.
by_address = Limit(per_minute=300, burst=150)
chats = Limit(per_minute=10, burst=10)

# Render and Cloudflare write the caller's real address in a header of their own.
ADDRESS_HEADER = os.environ.get("ADDRESS_HEADER", "")
CONNECT_PAGE = Path(__file__).with_name("connect.html")


def error(status, code, message):
    return JSONResponse({"error": {"code": code, "message": message}}, status)


@app.exception_handler(HTTPException)
async def refused(request, e):
    return error(e.status_code, "refused", e.detail)


@app.exception_handler(RequestValidationError)
async def bad_data(request, e):
    first = e.errors()[0]
    where = ".".join(str(part) for part in first["loc"])
    return error(400, "bad_data", f"{where}: {first['msg']}")


@app.middleware("http")
async def guard_claude_door(request: Request, call_next):
    if request.url.path == "/mcp":
        header = request.headers.get("Authorization")
        if turn := turn_of((header or "").removeprefix("Bearer ")):
            current_turn.set(turn)  # the app's own assistant, for one message
            current_user.set(turn.user_id)
            return await call_next(request)
        try:
            current_user.set(await require_token(header, "agent"))
        except HTTPException as e:
            return await refused(request, e)
    return await call_next(request)


# Added last, so it runs first.
@app.middleware("http")
async def watch(request: Request, call_next):
    """Numbers each request, limits it, measures it and writes one line about it."""
    number = uuid4().hex[:12]
    request_id.set(number)
    began = time.perf_counter()
    address = request.headers.get(ADDRESS_HEADER) if ADDRESS_HEADER else None
    address = address or (request.client.host if request.client else "unknown")
    try:
        if by_address.take(address):
            reply = await call_next(request)
        else:
            reply = error(429, "refused", "Too many requests. Try again in a minute")
    except Exception:
        log.exception("crash")
        reply = error(500, "crash", f"Something went wrong. Request {number}")
    reply.headers["X-Request-ID"] = number
    note("request", method=request.method, path=request.url.path, status=reply.status_code,
         ms=round(1000 * (time.perf_counter() - began), 1))
    return reply


@app.get("/health")
async def health():
    """The program runs."""
    return {"ok": True}


@app.get("/ready")
async def ready():
    """The program runs and reaches the database. This also wakes a sleeping database."""
    try:
        async with engine.connect() as connection:
            await connection.execute(text("select 1"))
    except Exception:
        log.exception("database not reached")
        return error(503, "not_ready", "The database can't be reached")
    return {"ok": True}


def plain_page(name: str) -> FileResponse:
    """A page that only shows text: no scripts, and nothing from elsewhere."""
    return FileResponse(Path(__file__).with_name(name), headers={
        "Cache-Control": "public, max-age=300", "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"})


@app.get("/", include_in_schema=False)
async def home_page():
    return plain_page("home.html")


@app.get("/privacy", include_in_schema=False)
async def privacy_page():
    """Google and the app stores want this address before customers may sign in."""
    return plain_page("privacy.html")


@app.get("/connect", include_in_schema=False)
async def connect_page():
    """A page that hands the address and the key to the app. The key never leaves the browser in a
    link: it stands behind the #, and browsers don't send that part."""
    return FileResponse(CONNECT_PAGE, headers={
        "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                                   "img-src blob:; connect-src 'self'; base-uri 'none'; form-action 'none'"})


@app.get("/v1/connect-code")
async def connect_code(request: Request, authorization: Annotated[str | None, Header()] = None):
    """The QR code for the phone, as a picture. Only for somebody who already has the key."""
    await require_token(authorization, "device")
    key = authorization.removeprefix("Bearer ")
    picture = io.BytesIO()
    segno.make(connect_link(str(request.base_url), key), micro=False).save(picture, kind="svg", scale=8, border=3, light="#fff")
    return Response(picture.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.get("/v1/sync")
async def sync(
    first: Annotated[Day, Query(alias="from")],
    authorization: Annotated[str | None, Header()] = None,
    if_none_match: Annotated[str | None, Header()] = None,
):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        etag, days = await planner.read_sync(session, user_id, first)

    if if_none_match == etag:
        return Response(status_code=304)
    return JSONResponse({"days": days}, headers={"ETag": etag})


@app.post("/v1/progress")
async def progress(
    answers: Annotated[list[Answer], Field(max_length=1000)],
    authorization: Annotated[str | None, Header()] = None,
):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        for answer in answers:
            await planner.save_answer(session, user_id, answer)
    return [answer.id for answer in answers]


@app.get("/v1/history")
async def history(
    days: Annotated[int, Query(ge=1, le=366)] = 90,
    authorization: Annotated[str | None, Header()] = None,
):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        return await planner.read_history(session, user_id, days)


@app.post("/v1/chat")
async def talk(
    message: ChatIn,
    authorization: Annotated[str | None, Header()] = None,
):
    """Answers with a stream of events, one JSON object each, until "done" or "failed"."""
    user_id = await require_token(authorization, "device")
    if not chats.take(user_id):
        raise HTTPException(429, "Too many messages. Try again in a minute")
    events = chat.talk(user_id, message.id, message.text, message.skip, message.can_think)
    try:
        first = await anext(events)
    except PlanError as e:
        raise HTTPException(409, str(e)) from e

    async def stream():
        yield f"data: {json.dumps(first)}\n\n"
        async for event in events:
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store"})


@app.post("/v1/chat/{message_id}/thought")
async def thought(message_id: UUID, it: ThoughtIn, authorization: Annotated[str | None, Header()] = None):
    """The phone's own model has thought about a message. /v1/chat is waiting for this and goes on."""
    user_id = await require_token(authorization, "device")
    if not phone.hand_in(user_id, message_id, it.answer):
        raise HTTPException(404, "Nobody is waiting for this")
    return {"ok": True}


@app.get("/v1/chat")
async def old_messages(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    authorization: Annotated[str | None, Header()] = None,
):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        return await chat.read_chat(session, user_id, limit)


@app.get("/v1/memory")
async def everything_remembered(authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        return await memory.read_all(session, user_id)


@app.post("/v1/memory")
async def remember(new: MemoryIn, authorization: Annotated[str | None, Header()] = None):
    """Saves a fact or a text that I typed or photographed, without the assistant."""
    user_id = await require_token(authorization, "device")
    try:
        async with Session.begin() as session:
            if new.kind == "fact":
                return await memory.save_fact(session, user_id, new.text, None)
            saved = await memory.save_text(session, user_id, "file", new.text, new.title)
    except PlanError as e:
        raise HTTPException(409, str(e)) from e
    memory.worker.wake()
    return {"id": str(saved.id)}


@app.get("/v1/memory/{thing}")
async def whole_text(thing: UUID, authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    try:
        async with Session.begin() as session:
            return await memory.read_text(session, user_id, thing)
    except PlanError as e:
        raise HTTPException(404, str(e)) from e


@app.post("/v1/fixed-times")
async def timetable(
    times: Annotated[list[CommitmentIn], Field(min_length=1, max_length=100)],
    authorization: Annotated[str | None, Header()] = None,
):
    """A timetable that I photographed and checked."""
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        return await memory.add_timetable(session, user_id, times)


@app.put("/v1/calendar")
async def calendar(new: CalendarIn, authorization: Annotated[str | None, Header()] = None):
    """The phone sends its calendar and gets the changes that it should make there."""
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        return {"wishes": await calendar_copy.take_copy(session, user_id, new)}


@app.delete("/v1/calendar")
async def calendar_off(authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    async with Session.begin() as session:
        await calendar_copy.forget_all(session, user_id)
    return {"forgotten": True}


@app.delete("/v1/memory/{thing}")
async def forget(thing: UUID, authorization: Annotated[str | None, Header()] = None):
    user_id = await require_token(authorization, "device")
    try:
        async with Session.begin() as session:
            return await memory.forget(session, user_id, thing)
    except PlanError as e:
        raise HTTPException(404, str(e)) from e


app.mount("/", claude_door)
