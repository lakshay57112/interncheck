"""Cache and community reports. SQLite by default; set DATABASE_URL to a Postgres URL (e.g. Supabase) to keep data across deploys.

Reports never store the raw phone number, UPI ID or email: only a salted hash, so we can count
"reported 3 times" without keeping anyone's contact details.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import time
from functools import lru_cache
from typing import Any

from sqlalchemy import Column, Float, Integer, MetaData, String, Table, Text, create_engine, func, select
from sqlalchemy.dialects import postgresql, sqlite

from .config import get_settings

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


def report_token(facts: dict) -> str:
    """Signed token proving these facts came from a real check on this server."""
    payload = json.dumps(facts, sort_keys=True, ensure_ascii=False, default=str)
    return hmac.new(get_settings().report_salt.encode(), payload.encode(), hashlib.sha256).hexdigest()


def valid_report_token(facts: dict, token: str) -> bool:
    return bool(token) and hmac.compare_digest(report_token(facts), token)
