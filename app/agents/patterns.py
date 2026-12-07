"""Scam-pattern agent: compares the offer against a library of known internship-scam templates.

Uses Gemini embeddings when a key is set. Otherwise a small built-in TF-IDF index, which needs no
extra packages and fits easily in Render's free 512 MB.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from ..llm import cosine
from ..schemas import CheckResult, Finding, OfferFacts
from ..storage import cache_get, cache_key, cache_set
from .base import Context, EvidenceBook

AGENT, TITLE = "patterns", "Known scam patterns"
DATA = Path(__file__).resolve().parent.parent / "data" / "scam_patterns.json"

# Thresholds were tuned on eval/dataset.jsonl. Without a fee in the offer we need a much closer match.
TFIDF_MATCH, TFIDF_MATCH_NO_FEE = 0.22, 0.45
EMBED_MATCH, EMBED_MATCH_NO_FEE = 0.80, 0.90

_STOP = set("""a an the and or to of for in on at by with from is are be been your you we our us this that it as
will can please kindly dear hi hello regards team thank thanks shall has have had do does i me my am""".split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zऀ-ॿ0-9]+", text.lower())
    words = [w for w in words if w not in _STOP and len(w) > 1 and not w.isdigit()]
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


@lru_cache
def patterns() -> list[dict]:
    return json.loads(DATA.read_text(encoding="utf-8"))


class TfidfIndex:
    def __init__(self, docs: list[str]):
        self.tokens = [Counter(tokenize(d)) for d in docs]
        df = Counter(t for doc in self.tokens for t in doc)
        n = len(docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vectors = [self._vec(doc) for doc in self.tokens]

    def _vec(self, counts: Counter) -> dict[str, float]:
        vec = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in counts.items() if t in self.idf}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def query(self, text: str) -> list[tuple[int, float]]:
        q = self._vec(Counter(tokenize(text)))
        scores = [(i, sum(q.get(t, 0) * w for t, w in v.items())) for i, v in enumerate(self.vectors)]
        return sorted(scores, key=lambda x: x[1], reverse=True)


@lru_cache
def tfidf_index() -> TfidfIndex:
    return TfidfIndex([f"{p['title']}. {p['text']}" for p in patterns()])


async def _embedding_matches(ctx: Context, text: str) -> list[tuple[int, float]] | None:
    docs = [f"{p['title']}. {p['text']}" for p in patterns()]
    key = cache_key("pattern-embeddings", ctx.settings.gemini_embed_model, docs)
    vectors = await cache_get(key)
    if vectors is None:
        vectors = await ctx.llm.embed(docs)
        if vectors is None:
            return None
        await cache_set(key, vectors, ttl=30 * 86400)
    q = await ctx.llm.embed([text[:4000]])
    if not q:
        return None
    scores = [(i, cosine(q[0], v)) for i, v in enumerate(vectors)]
    return sorted(scores, key=lambda x: x[1], reverse=True)


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("PAT", AGENT)
    text = ctx.raw_text
    method = "tfidf"
    matches = None
    if ctx.settings.gemini_api_key and ctx.online:
        ctx.step(AGENT, "Comparing with known scam patterns (embeddings)…")
        matches = await _embedding_matches(ctx, text)
        method = "embeddings" if matches else "tfidf"
    if matches is None:
        matches = tfidf_index().query(text)
    hi, hi_no_fee = (EMBED_MATCH, EMBED_MATCH_NO_FEE) if method == "embeddings" else (TFIDF_MATCH, TFIDF_MATCH_NO_FEE)
    threshold = hi if facts.fee_requested else hi_no_fee
    top = [(patterns()[i], s) for i, s in matches[:3]]
    findings = []
    best, score = top[0]
    if score >= threshold:
        eid = ev.add(f"Similar to: {best['title']}", f"{round(score * 100)}% similar ({method}). {best.get('note', '')}".strip())
        findings.append(Finding(code="KNOWN_PATTERN", evidence_ids=[eid], params={"pattern": best["title"]}))
        summary = f"Matches “{best['title']}”"
    else:
        summary = "No close match with known scam patterns"
    return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items,
                       data={"method": method, "top": [{"title": p["title"], "score": round(s, 3)} for p, s in top]})
