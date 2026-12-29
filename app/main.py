"""InternCheck web app: API + live streaming checks + Telegram webhook."""
from __future__ import annotations

import json
import logging
import time
from contextlib import asynccontextmanager
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import telegram
from .agents.community import report_entities
from .config import get_settings
from .pipeline import CheckRequest, run_check, samples, stream_check
from .schemas import OfferFacts
from .storage import add_feedback, add_report, engine, record_check, stats, valid_report_token

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("interncheck")
STATIC = Path(__file__).parent / "static"
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp", "image/heic", "image/heif", "application/pdf"}



@asynccontextmanager
async def lifespan(_: FastAPI):
    engine()  # create tables
    s = get_settings()
    log.info("InternCheck ready | AI: %s | search: ddgs%s | offline=%s",
             "gemini" if s.gemini_api_key else ("groq" if s.groq_api_key else "rules only"),
             " + tavily" if s.tavily_api_key else "", s.offline)
    yield


app = FastAPI(title="InternCheck", description="AI investigator for internship fee scams", version="1.0.0",
              lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")

_hits: dict[str, deque] = defaultdict(deque)


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def rate_limited(request: Request) -> bool:
    """Simple per-IP limit so a public demo can't burn the free API quotas."""
    limit = get_settings().rate_limit_per_10min
    if limit <= 0:
        return False
    now, window = time.time(), _hits[_client_ip(request)]
    while window and now - window[0] > 600:
        window.popleft()
    if len(window) >= limit:
        return True
    window.append(now)
    return False


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
async def health() -> dict:
    s = get_settings()
    return {"ok": True, "ai": bool(s.has_llm), "tavily": bool(s.tavily_api_key), "offline": s.offline}


@app.get("/api/samples")
async def list_samples() -> list[dict]:
    return [{"id": x["id"], "label": x["label"], "emoji": x.get("emoji", ""), "text": x["text"]} for x in samples()]


async def _build_request(text: str, url: str, lang: str, sample_id: Optional[str], live: bool,
                         files: list[UploadFile]) -> CheckRequest:
    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    loaded = []
    for f in files[:4]:
        if not f or not f.filename:
            continue
        mime = (f.content_type or "").lower()
        if mime not in ALLOWED_TYPES and not f.filename.lower().endswith(".pdf"):
            raise HTTPException(415, f"{f.filename}: upload a PNG, JPG, WEBP, HEIC image or a PDF")
        data = await f.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(413, f"{f.filename} is larger than {get_settings().max_upload_mb} MB")
        loaded.append((data, mime, f.filename))
    if len(text) > 20000:
        text = text[:20000]
    return CheckRequest(text=text, url=url, lang=lang, sample_id=sample_id or None, live=live, files=loaded)


async def _count(event: dict) -> None:
    if event.get("type") == "verdict" and not event.get("simulated"):  # the built-in samples are not real offers
        await record_check(event.get("facts"), (event.get("verdict") or {}).get("level"))


@app.get("/api/stats")
async def get_stats() -> dict:
    """How many different offers were checked, and what students said about the results."""
    return await stats()


@app.post("/api/check")
async def check_stream(
    request: Request,
    text: str = Form(""),
    url: str = Form(""),
    lang: str = Form("en"),
    sample_id: str = Form(""),
    live: bool = Form(False),
    files: Optional[list[UploadFile]] = File(None),
):
    """Run a check and stream progress as Server-Sent Events."""
    if rate_limited(request):
        raise HTTPException(429, "Too many checks from your network. Please wait a few minutes.")
    req = await _build_request(text, url, lang, sample_id, live, files or [])

    async def events():
        async for event in stream_check(req):
            await _count(event)
            yield f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/check/json")
async def check_json(
    request: Request,
    text: str = Form(""),
    url: str = Form(""),
    lang: str = Form("en"),
    sample_id: str = Form(""),
    live: bool = Form(False),
    files: Optional[list[UploadFile]] = File(None),
):
    """Same check, one JSON response (handy for scripts and other apps)."""
    if rate_limited(request):
        raise HTTPException(429, "Too many checks from your network. Please wait a few minutes.")
    req = await _build_request(text, url, lang, sample_id, live, files or [])
    result = await run_check(req)
    await _count(result)
    return JSONResponse(result)


class ReportIn(BaseModel):
    facts: OfferFacts
    report_token: str = ""
    amount_paid_inr: Optional[int] = None


@app.post("/api/report")
async def report(body: ReportIn, request: Request) -> dict:
    if rate_limited(request):
        raise HTTPException(429, "Too many requests. Please wait a few minutes.")
    if not valid_report_token(body.facts.model_dump(), body.report_token):
        raise HTTPException(403, "Run a check first, then report it from the results page.")
    entities = report_entities(body.facts)
    if not entities:
        raise HTTPException(400, "Nothing to report: no company, website, email, phone or UPI ID found.")
    saved = await add_report(entities, body.amount_paid_inr)
    return {"ok": True, "saved": saved,
            "message": "Thanks. Other students who check this offer will now see your report."}


class FeedbackIn(BaseModel):
    facts: OfferFacts
    report_token: str = ""
    was_right: bool


@app.post("/api/feedback")
async def feedback(body: FeedbackIn, request: Request) -> dict:
    if rate_limited(request):
        raise HTTPException(429, "Too many requests. Please wait a few minutes.")
    facts = body.facts.model_dump()
    if not valid_report_token(facts, body.report_token):
        raise HTTPException(403, "Run a check first, then answer from the results page.")
    if not await add_feedback(facts, body.was_right):
        raise HTTPException(404, "This check was not counted, so there is nothing to answer.")
    return {"ok": True}


@app.post("/telegram/webhook")
async def telegram_webhook(request: Request, background: BackgroundTasks) -> dict:
    settings = get_settings()
    if not settings.telegram_bot_token:
        raise HTTPException(404, "Telegram bot not configured")
    secret = request.headers.get("x-telegram-bot-api-secret-token", "")
    if settings.telegram_webhook_secret and secret != settings.telegram_webhook_secret:
        raise HTTPException(403, "Bad secret")
    update = await request.json()
    background.add_task(telegram.handle_update, update)
    return {"ok": True}
