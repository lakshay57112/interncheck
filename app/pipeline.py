"""The InternCheck agent graph (LangGraph).

    intake ─┬─ forensics ─────┐
            ├─ patterns ──────┤
            ├─ domain ────────┤
            ├─ registry ──────┼─ judge ─ critic ─ actions
            ├─ reputation ────┤
            ├─ impersonation ─┤
            └─ community ─────┘

Investigators run in parallel. Each one streams progress events, has its own timeout, and can never
crash the check: a failure becomes "couldn't check", never "safe".
"""
from __future__ import annotations

import asyncio
import json
import logging
import operator
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, AsyncIterator, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from .agents import actions, community, critic, domain, forensics, impersonation, intake, judge, patterns, registry, reputation
from .agents.base import Context
from .config import get_settings
from .llm import LLM
from .net import UnsafeURL, safe_fetch_text
from .schemas import CheckResult, OfferFacts, Verdict
from .storage import report_token

log = logging.getLogger("interncheck.pipeline")
SAMPLES = Path(__file__).parent / "data" / "samples.json"

INVESTIGATORS = {
    "forensics": (forensics.run, forensics.TITLE, "Reading the message for red flags"),
    "patterns": (patterns.run, patterns.TITLE, "Comparing with known scam patterns"),
    "domain": (domain.run, domain.TITLE, "Checking the website and email domain"),
    "registry": (registry.run, registry.TITLE, "Looking for the company in MCA records"),
    "reputation": (reputation.run, reputation.TITLE, "Searching Reddit, Quora and review sites"),
    "impersonation": (impersonation.run, impersonation.TITLE, "Checking for a borrowed brand name"),
    "community": (community.run, community.TITLE, "Checking reports from other students"),
}


@dataclass
class CheckRequest:
    text: str = ""
    url: str = ""
    files: list[tuple[bytes, str, str]] = field(default_factory=list)  # (data, mime, filename)
    lang: str = "en"
    sample_id: Optional[str] = None
    live: bool = False  # for samples: run real checks instead of recorded demo data


class State(TypedDict, total=False):
    facts: dict
    results: Annotated[list[dict], operator.add]
    verdict: dict


@lru_cache
def samples() -> list[dict]:
    return json.loads(SAMPLES.read_text(encoding="utf-8"))


def sample_by_id(sample_id: str) -> Optional[dict]:
    return next((s for s in samples() if s["id"] == sample_id), None)


def _ctx(config: dict) -> Context:
    return config["configurable"]["ctx"]


async def intake_node(state: State, config) -> dict:
    ctx = _ctx(config)
    ctx.emit({"type": "step", "agent": "intake", "title": "Intake", "status": "running",
              "message": "Pulling out company, contacts, fee and stipend"})
    facts = await intake.run_intake(ctx)
    ctx.emit({"type": "facts", "facts": facts.model_dump()})
    who = facts.company_name or "unknown company"
    money = "asks for money" if facts.fee_requested else "no fee found"
    ctx.emit({"type": "step", "agent": "intake", "status": "ok", "message": f"{who}: {money}"})
    for name, (_, title, running) in INVESTIGATORS.items():
        ctx.emit({"type": "step", "agent": name, "title": title, "status": "queued", "message": running})
    return {"facts": facts.model_dump()}


def make_investigator(name: str):
    fn, title, running = INVESTIGATORS[name]

    async def node(state: State, config) -> dict:
        ctx = _ctx(config)
        facts = OfferFacts(**state["facts"])
        ctx.emit({"type": "step", "agent": name, "title": title, "status": "running", "message": running + "…"})
        fixture = ctx.fixtures.get(name)
        if fixture is not None:
            await asyncio.sleep(0.35 + 0.15 * list(INVESTIGATORS).index(name))  # keep the demo timeline readable
            result = CheckResult(**fixture)
            result.simulated = True
            for e in result.evidence:
                e.simulated = True
        else:
            try:
                result = await asyncio.wait_for(fn(facts, ctx), timeout=ctx.settings.agent_timeout)
            except asyncio.TimeoutError:
                result = CheckResult(agent=name, title=title, status="error", summary="Timed out")
            except Exception:
                log.exception("%s failed", name)
                result = CheckResult(agent=name, title=title, status="error", summary="Check failed")
        ctx.emit({"type": "step", "agent": name, "status": result.status, "message": result.summary,
                  "flags": [f.code for f in result.findings], "simulated": result.simulated})
        return {"results": [result.model_dump()]}

    return node


async def judge_node(state: State, config) -> dict:
    ctx = _ctx(config)
    ctx.emit({"type": "step", "agent": "judge", "title": "Judge", "status": "running", "message": "Scoring the evidence…"})
    facts = OfferFacts(**state["facts"])
    results = [CheckResult(**r) for r in state["results"]]
    order = list(INVESTIGATORS)
    results.sort(key=lambda r: order.index(r.agent) if r.agent in order else 99)
    verdict = await judge.run_judge(ctx, facts, results)
    ctx.emit({"type": "step", "agent": "judge", "status": "ok", "message": f"Risk score {verdict.score}/100"})
    return {"verdict": verdict.model_dump()}


async def critic_node(state: State, config) -> dict:
    ctx = _ctx(config)
    ctx.emit({"type": "step", "agent": "critic", "title": "Critic", "status": "running",
              "message": "Checking every claim has evidence…"})
    verdict = Verdict(**state["verdict"])
    evidence = [e for r in state["results"] for e in CheckResult(**r).evidence]
    verdict, notes = critic.review(verdict, evidence, ctx.raw_text)
    msg = f"{len(notes)} fix(es) made" if notes else "All claims backed by evidence"
    ctx.emit({"type": "step", "agent": "critic", "status": "ok", "message": msg})
    return {"verdict": verdict.model_dump()}


async def actions_node(state: State, config) -> dict:
    ctx = _ctx(config)
    verdict = Verdict(**state["verdict"])
    verdict.drafts = actions.build_drafts(OfferFacts(**state["facts"]), verdict)
    ctx.emit({"type": "step", "agent": "actions", "title": "Next steps", "status": "ok", "message": "Drafts ready"})
    return {"verdict": verdict.model_dump()}


@lru_cache
def graph():
    g = StateGraph(State)
    g.add_node("intake", intake_node)
    for name in INVESTIGATORS:
        g.add_node(name, make_investigator(name))
        g.add_edge("intake", name)
    g.add_node("judge", judge_node)
    g.add_node("critic", critic_node)
    g.add_node("actions", actions_node)
    g.add_edge(START, "intake")
    g.add_edge(list(INVESTIGATORS), "judge")
    g.add_edge("judge", "critic")
    g.add_edge("critic", "actions")
    g.add_edge("actions", END)
    return g.compile()


async def _prepare(req: CheckRequest, ctx: Context) -> AsyncIterator[dict]:
    """Collect text from the pasted message, job link, PDFs and images."""
    parts = [req.text.strip()] if req.text.strip() else []
    if req.sample_id:
        sample = sample_by_id(req.sample_id)
        if sample:
            parts = [sample["text"]]
            if ctx.settings.demo_fixtures and not req.live:
                ctx.fixtures = sample.get("fixtures", {})
    if req.url.strip():
        yield {"type": "step", "agent": "intake", "title": "Intake", "status": "running", "message": "Reading the job link…"}
        try:
            parts.append(await safe_fetch_text(req.url.strip()))
        except (UnsafeURL, Exception) as exc:
            yield {"type": "notice", "message": f"Couldn't read the link: {exc}"}
    for data, mime, filename in req.files:
        if mime == "application/pdf" or filename.lower().endswith(".pdf"):
            text = _pdf_text(data)
            if text.strip():
                parts.append(text)
            else:
                ctx.images.append((data, "application/pdf"))  # scanned PDF: let Gemini read it
        elif mime.startswith("image/"):
            ctx.images.append((data, mime))
    ctx.raw_text = "\n\n".join(p for p in parts if p)


def _pdf_text(data: bytes) -> str:
    try:
        import io

        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages[:10])
    except Exception:
        return ""


def new_context(req: CheckRequest) -> Context:
    settings = get_settings()
    return Context(settings=settings, llm=LLM(settings), lang=req.lang, sample_id=req.sample_id,
                   live=not settings.offline)


async def stream_check(req: CheckRequest) -> AsyncIterator[dict]:
    """Run a check and yield UI events. The last event is {'type': 'verdict', ...} or {'type': 'error', ...}."""
    ctx = new_context(req)
    async for event in _prepare(req, ctx):
        yield event
    if not ctx.raw_text.strip() and not ctx.images:
        yield {"type": "error", "message": "Paste the offer text, upload a screenshot/PDF, or add a job link."}
        return
    if ctx.images and not ctx.llm.available:
        yield {"type": "notice", "message": "Reading screenshots needs a Gemini API key. Checking the text only."}
        if not ctx.raw_text.strip():
            yield {"type": "error", "message": "Add a GEMINI_API_KEY to read screenshots, or paste the text instead."}
            return
    if ctx.fixtures:
        yield {"type": "notice", "message": "Demo sample: website, registry and reputation results are simulated for a "
                                            "fictional company. Paste a real offer for live checks."}
    final: dict[str, Any] = {}
    try:
        async for mode, chunk in graph().astream({"results": []}, config={"configurable": {"ctx": ctx}},
                                                 stream_mode=["custom", "values"]):
            if mode == "custom":
                yield chunk
            else:
                final = chunk
    except Exception:
        log.exception("Check failed")
        yield {"type": "error", "message": "Something went wrong while checking. Please try again."}
        return
    yield {"type": "verdict", "verdict": final.get("verdict"), "facts": final.get("facts"),
           "results": final.get("results", []), "simulated": bool(ctx.fixtures),
           "report_token": report_token(final["facts"]) if final.get("facts") else None}


async def run_check(req: CheckRequest) -> dict:
    """Non-streaming version (API, Telegram bot, evaluation)."""
    last: dict = {}
    notices = []
    async for event in stream_check(req):
        if event["type"] in {"verdict", "error"}:
            last = event
        elif event["type"] == "notice":
            notices.append(event["message"])
    last["notices"] = notices
    return last
