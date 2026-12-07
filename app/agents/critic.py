"""Critic agent: checks the explanation before the student sees it.

Every point must cite real evidence. Points that cite nothing, cite made-up IDs, add links or phone numbers that
aren't in the evidence, or call a company a scam as a fact are dropped and replaced from the rule-based template.
"""
from __future__ import annotations

import re

from ..schemas import Evidence, ExplanationPoint, Verdict
from .judge import template_explanation

_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_PHONE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
_ACCUSATION = re.compile(r"\b(?:is|are)\s+(?:definitely\s+|certainly\s+|clearly\s+)?(?:a\s+)?(?:scam|fraud|fraudulent|criminals?)\b",
                         re.IGNORECASE)
_GENERIC_OK = re.compile(r"genuine internships never|never pay|don'?t pay|do not pay", re.IGNORECASE)


def review(verdict: Verdict, evidence: list[Evidence], raw_text: str) -> tuple[Verdict, list[str]]:
    known_ids = {e.id for e in evidence}
    allowed_blob = " ".join(f"{e.detail} {e.quote or ''} {e.url or ''}" for e in evidence) + " " + raw_text
    kept: list[ExplanationPoint] = []
    notes: list[str] = []
    for point in verdict.explanation:
        ids = [i for i in point.evidence_ids if i in known_ids]
        if point.evidence_ids and not ids:
            notes.append("Dropped a point that cited evidence that doesn't exist")
            continue
        if not ids and not _GENERIC_OK.search(point.text):
            notes.append("Dropped a point with no evidence")
            continue
        if any(u not in allowed_blob for u in _URL.findall(point.text)):
            notes.append("Dropped a point with a link not found in the evidence")
            continue
        if any(p not in allowed_blob for p in _PHONE.findall(point.text)):
            notes.append("Dropped a point with a phone number not found in the evidence")
            continue
        if _ACCUSATION.search(point.text):
            notes.append("Dropped a point that stated an accusation as fact")
            continue
        kept.append(ExplanationPoint(text=point.text.strip(), evidence_ids=ids))
    if len(kept) < 2:
        kept = template_explanation(verdict.signals, verdict.trust_signals, verdict.level)
        if verdict.explanation:
            notes.append("Used the rule-based explanation instead")
    verdict.explanation = kept[:6]
    return verdict, notes
