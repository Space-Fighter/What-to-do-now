"""The front door. /mcp is for Claude, /v1 is for the phone."""
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src import planner
from src.auth import require_token
from src.db import Session, engine
from src.schemas import Answer, Day
from src.tools import current_user, mcp

claude_door = mcp.streamable_http_app(
    stateless_http=True, json_response=True, host="0.0.0.0")


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield
    await engine.dispose()


app = FastAPI(title="DayPilot", lifespan=lifespan)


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
        try:
            user_id = await require_token(
                request.headers.get("Authorization"), "agent")
        except HTTPException as e:
            return await refused(request, e)
        current_user.set(user_id)
    return await call_next(request)


@app.get("/health")
async def health():
    return {"ok": True}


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
    answers: list[Answer],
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


app.mount("/", claude_door)
