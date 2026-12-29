"""Runs Claude Code for the server: one message in, a stream of JSON lines out.

This is a program of its own because it holds my Claude sign-in. It has no database key,
Claude gets no shell, no files and no web here, and only our server can reach it.
"""
import asyncio
import hmac
import json
import os
import tempfile

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="DayPilot runner", docs_url=None, openapi_url=None)
at_once = asyncio.Semaphore(int(os.environ.get("AT_ONCE", "2")))

MCP = json.dumps({"mcpServers": {"daypilot": {
    "type": "http", "url": os.environ.get("MCP_URL", "http://server:8000/mcp"),
    "headers": {"Authorization": "Bearer ${DAYPILOT_TURN}"}}}})


class Job(BaseModel):
    model: str = Field(pattern=r"^[a-z0-9-]+$")
    system: str
    prompt: str
    key: str
    effort: str = Field("low", pattern="^(low|medium|high)$")
    max_steps: int = Field(ge=1, le=30)
    seconds: float = Field(gt=0, le=300)


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/run")
async def run(job: Job, authorization: str = Header("")):
    if not hmac.compare_digest(authorization.encode(), f"Bearer {os.environ['RUNNER_KEY']}".encode()):
        raise HTTPException(401)
    return StreamingResponse(lines(job), media_type="application/x-ndjson")


async def lines(job: Job):
    # The keys travel in the environment, because other programs can read a command line.
    env = {k: v for k, v in os.environ.items() if k != "RUNNER_KEY"} | {"DAYPILOT_TURN": job.key}
    async with at_once:
        with tempfile.TemporaryDirectory() as empty:
            claude = await asyncio.create_subprocess_exec(
                "claude", "--print", "--model", job.model, "--effort", job.effort, "--system-prompt", job.system,
                "--tools", "", "--mcp-config", MCP, "--strict-mcp-config",
                "--allowedTools", "mcp__daypilot__*", "--max-turns", str(job.max_steps),
                "--output-format", "stream-json", "--include-partial-messages", "--verbose",
                "--no-session-persistence",
                cwd=empty, env=env, limit=4 * 1024 * 1024,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
            try:
                async with asyncio.timeout(job.seconds):
                    claude.stdin.write(job.prompt.encode())
                    await claude.stdin.drain()
                    claude.stdin.close()
                    finished = False
                    async for line in claude.stdout:
                        if wanted(line):
                            finished = finished or b'"type":"result"' in line
                            yield line
                        if finished:
                            return
                yield error("Claude Code stopped without an answer")
            except TimeoutError:
                yield error("too slow")
            finally:
                if claude.returncode is None:
                    claude.kill()
                await claude.wait()


def wanted(line: bytes) -> bool:
    return b'"type":"stream_event"' in line or b'"type":"result"' in line


def error(why: str) -> bytes:
    return json.dumps({"type": "runner_error", "why": why}).encode() + b"\n"
