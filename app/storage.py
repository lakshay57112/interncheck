"""Cache and community reports. SQLite by default; set DATABASE_URL to a Postgres URL (e.g. Supabase) to keep data across deploys.

Reports never store the raw phone number, UPI ID or email: only a salted hash, so we can count
"reported 3 times" without keeping anyone's contact details.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import time
from functools import lru_cache
from typing import Any

from sqlalchemy import Column, Float, Integer, MetaData, String, Table, Text, create_engine, func, select
from sqlalchemy.dialects import postgresql, sqlite

from .config import get_settings

log = logging.getLogger("interncheck.storage")
metadata = MetaData()

cache_table = Table(
    "cache",
    metadata,
    Column("key", String(128), primary_key=True),
    Column("value", Text, nullable=False),
    Column("expires_at", Float, nullable=False),
)

reports_table = Table(
    "reports",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("entity_type", String(16), nullable=False),
    Column("entity_hash", String(64), nullable=False, index=True),
    Column("amount_inr", Integer, nullable=True),
    Column("created_at", Float, nullable=False),
)


# One row per different offer, so checking the same message twice counts once. No offer text, only a salted hash.
checks_table = Table(
    "checks",
    metadata,
    Column("offer_hash", String(64), primary_key=True),
    Column("level", String(8), nullable=False),
    Column("was_right", Integer, nullable=True),  # the student's answer: 1 yes, 0 no, empty if not asked or skipped
    Column("created_at", Float, nullable=False),
)


@lru_cache
def engine():
    url = get_settings().database_url
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    eng = create_engine(url, **kwargs)
    metadata.create_all(eng)
    return eng


def _upsert(conn, key: str, value: str, expires_at: float) -> None:
    dialect = conn.dialect.name
    if dialect == "postgresql":
        stmt = postgresql.insert(cache_table).values(key=key, value=value, expires_at=expires_at)
        stmt = stmt.on_conflict_do_update(index_elements=["key"], set_={"value": value, "expires_at": expires_at})
    else:
        stmt = sqlite.insert(cache_table).values(key=key, value=value, expires_at=expires_at)
        stmt = stmt.on_conflict_do_update(index_elements=["key"], set_={"value": value, "expires_at": expires_at})
    conn.execute(stmt)


def _cache_get_sync(key: str) -> Any | None:
    with engine().begin() as conn:
        row = conn.execute(select(cache_table.c.value, cache_table.c.expires_at).where(cache_table.c.key == key)).first()
    if not row or row.expires_at < time.time():
        return None
    return json.loads(row.value)


def _cache_set_sync(key: str, value: Any, ttl: float) -> None:
    with engine().begin() as conn:
        _upsert(conn, key, json.dumps(value, ensure_ascii=False, default=str), time.time() + ttl)


def cache_key(*parts: Any) -> str:
    raw = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


async def cache_get(key: str) -> Any | None:
    try:
        return await asyncio.to_thread(_cache_get_sync, key)
    except Exception:  # cache must never break a check
        return None


async def cache_set(key: str, value: Any, ttl: float = 86400) -> None:
    try:
        await asyncio.to_thread(_cache_set_sync, key, value, ttl)
    except Exception:
        pass


# ---- Community reports ----------------------------------------------------------


def entity_hash(entity_type: str, value: str) -> str:
    salt = get_settings().report_salt
    normalized = value.strip().lower()
    return hashlib.sha256(f"{salt}|{entity_type}|{normalized}".encode()).hexdigest()


def _add_report_sync(entities: list[tuple[str, str]], amount: int | None) -> int:
    now = time.time()
    rows = [
        {"entity_type": t, "entity_hash": entity_hash(t, v), "amount_inr": amount, "created_at": now}
        for t, v in entities
        if v
    ]
    if not rows:
        return 0
    with engine().begin() as conn:
        conn.execute(reports_table.insert(), rows)
    return len(rows)


def _count_reports_sync(entities: list[tuple[str, str]]) -> dict[str, int]:
    out: dict[str, int] = {}
    with engine().begin() as conn:
        for t, v in entities:
            if not v:
                continue
            n = conn.execute(
                select(func.count()).select_from(reports_table).where(reports_table.c.entity_hash == entity_hash(t, v))
            ).scalar_one()
            if n:
                out[f"{t}:{v}"] = int(n)
    return out


async def add_report(entities: list[tuple[str, str]], amount: int | None) -> int:
    return await asyncio.to_thread(_add_report_sync, entities, amount)


async def count_reports(entities: list[tuple[str, str]]) -> dict[str, int]:
    try:
        return await asyncio.to_thread(_count_reports_sync, entities)
    except Exception:
        return {}


def offer_hash(facts: dict) -> str:
    return entity_hash("offer", json.dumps(facts, sort_keys=True, ensure_ascii=False, default=str))


def _record_check_sync(facts: dict, level: str) -> None:
    key = offer_hash(facts)
    with engine().begin() as conn:
        insert = (postgresql if conn.dialect.name == "postgresql" else sqlite).insert(checks_table)
        conn.execute(insert.values(offer_hash=key, level=level, created_at=time.time())
                     .on_conflict_do_update(index_elements=["offer_hash"], set_={"level": level}))


async def record_check(facts: dict | None, level: str | None) -> None:
    """Count a finished check. Counting must never break a check."""
    if not facts or not level:
        return
    try:
        await asyncio.to_thread(_record_check_sync, facts, level)
    except Exception:
        log.warning("Could not count a check", exc_info=True)


def _add_feedback_sync(facts: dict, was_right: bool) -> bool:
    with engine().begin() as conn:
        done = conn.execute(checks_table.update().where(checks_table.c.offer_hash == offer_hash(facts))
                            .values(was_right=int(was_right)))
    return done.rowcount > 0


async def add_feedback(facts: dict, was_right: bool) -> bool:
    """Save the student's answer for this offer. A second answer replaces the first."""
    return await asyncio.to_thread(_add_feedback_sync, facts, was_right)


def _stats_sync() -> dict[str, int]:
    c = checks_table.c
    with engine().begin() as conn:
        levels = dict(conn.execute(select(c.level, func.count()).group_by(c.level)).all())
        answers = dict(conn.execute(select(c.was_right, func.count()).where(c.was_right.is_not(None)).group_by(c.was_right)).all())
    return {"offers_checked": sum(levels.values()), "high": levels.get("high", 0), "medium": levels.get("medium", 0),
            "low": levels.get("low", 0), "feedback_right": answers.get(1, 0), "feedback_wrong": answers.get(0, 0)}


async def stats() -> dict[str, int]:
    return await asyncio.to_thread(_stats_sync)


def report_token(facts: dict) -> str:
    """Signed token proving these facts came from a real check on this server."""
    payload = json.dumps(facts, sort_keys=True, ensure_ascii=False, default=str)
    return hmac.new(get_settings().report_salt.encode(), payload.encode(), hashlib.sha256).hexdigest()


def valid_report_token(facts: dict, token: str) -> bool:
    return bool(token) and hmac.compare_digest(report_token(facts), token)
