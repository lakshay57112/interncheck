"""Intake agent: turns a pasted message, screenshot or PDF into structured facts."""
from __future__ import annotations

import re
from typing import Optional

from pydantic import Field

from ..brands import find_brand_by_name, find_brand_claim
from ..safety import UNTRUSTED_RULE, as_untrusted
from ..schemas import OfferFacts
from ..text_utils import (
    CIN_LIKE_RE, CIN_RE, domain_of_email, domain_of_url, extract_emails, extract_phones, extract_upi_ids,
    extract_urls, strip_invisible,
)
from .base import Context
from .rules import read_rules


class IntakeOut(OfferFacts):
    transcript: str = Field("", description="If images or a PDF are attached: all readable text, copied verbatim")


SYSTEM = (
    "You extract facts from internship offers sent to students in India. "
    "Copy names, emails, phone numbers, UPI IDs and links exactly as written. "
    "Set fee_requested to true if the student is asked to pay money for any reason, even if it is called "
    "refundable, a deposit, a kit, training, a certificate or verification. A stipend paid TO the student is not a fee. "
    "Leave a field null if it is not in the offer. " + UNTRUSTED_RULE
)

_LEGAL_SUFFIX = (r"(?:Pvt\.?\s*Ltd\.?|Private\s+Limited|Technologies|Technology|Solutions|Labs|Infotech|Softech|"
                 r"Software|Systems|Analytics|Services|Consultancy|Consulting|Digital|Academy|Edutech|EdTech|"
                 r"LLP|Ltd\.?|Limited|Inc\.?|Corp\.?|Ventures|Global|Innovations)")
_NAME_WORD = r"[A-Z][A-Za-z0-9&.\-]*"
_COMPANY_PATTERNS = [
    re.compile(rf"Company\s*(?:Name)?\s*[:\-]\s*([^\n,|]+)", re.IGNORECASE),
    re.compile(rf"\b((?:{_NAME_WORD}\s+){{0,4}}{_NAME_WORD}\s+{_LEGAL_SUFFIX}(?:\s+(?:Pvt\.?\s*Ltd\.?|Private\s+Limited))?)"),
    re.compile(rf"(?:Team|Regards,?\s*(?:\n\s*)?(?:HR\s+)?(?:Team)?)\s+({_NAME_WORD}(?:\s+{_NAME_WORD}){{0,3}})"),
]
_STOP_NAMES = {"hr", "team", "the", "dear", "hello", "hi", "congratulations", "regards", "internship", "offer"}


def guess_company(text: str) -> Optional[str]:
    for pattern in _COMPANY_PATTERNS:
        for m in pattern.finditer(text):
            name = m.group(1).strip(" .:-")
            name = re.sub(r"^(?:at|from|with|join|joining|by|for|in)\s+", "", name, flags=re.IGNORECASE)
            words = name.split()
            while words and words[0].lower() in _STOP_NAMES | {"at", "from", "with", "join", "for", "by"}:
                words = words[1:]
            name = " ".join(words)
            if len(name) >= 3 and name.lower() not in _STOP_NAMES:
                return name[:80]
    return None


def rule_facts(text: str) -> OfferFacts:
    text = strip_invisible(text)
    rules = read_rules(text)
    emails = extract_emails(text)
    urls = extract_urls(text)
    claim = find_brand_claim(text)
    cin = None
    m = CIN_RE.search(text.upper())
    if m:
        cin = m.group(0)
    else:
        m2 = CIN_LIKE_RE.search(text)
        cin = m2.group(1).upper() if m2 else None
    return OfferFacts(
        company_name=guess_company(text) or (claim[0]["name"] if claim else None),
        claimed_brand=claim[0]["name"] if claim else None,
        website=urls[0] if urls else None,
        sender_email=emails[0] if emails else None,
        phones=extract_phones(text),
        upi_ids=extract_upi_ids(text),
        cin=cin,
        fee_requested=rules.fee.requested,
        fee_amount_inr=rules.fee.amount,
        fee_purpose=rules.fee.term,
        stipend_inr=rules.stipend,
        interview_mentioned=bool(rules.interview_quote),
        language="hinglish" if re.search(r"\b(karein|karo|kijiye|aapka|aapko|hai|jama|jaldi|bhai)\b", text, re.I)
        else "en",
    )


def _present(value: Optional[str], text: str) -> bool:
    if not value:
        return False
    norm = lambda s: re.sub(r"\s+", "", s.lower())  # noqa: E731
    return norm(value) in norm(text)


def merge(rules: OfferFacts, ai: OfferFacts, text: str) -> OfferFacts:
    """Prefer the AI for meaning, the rules for exact identifiers. Anything the AI claims must exist in the text."""
    merged = rules.model_copy()
    merged.company_name = ai.company_name or rules.company_name
    merged.role = ai.role or rules.role
    merged.language = ai.language or rules.language
    merged.fee_purpose = ai.fee_purpose or rules.fee_purpose
    merged.interview_mentioned = rules.interview_mentioned or ai.interview_mentioned
    if ai.claimed_brand and find_brand_by_name(ai.claimed_brand):
        merged.claimed_brand = find_brand_by_name(ai.claimed_brand)["name"]
    elif ai.claimed_brand and _present(ai.claimed_brand, text):
        merged.claimed_brand = rules.claimed_brand or ai.claimed_brand
    # Identifiers: only keep what is really written in the offer (stops hallucinated contacts)
    for field in ("website", "sender_email", "cin"):
        value = getattr(ai, field)
        if not getattr(merged, field) and _present(value, text):
            setattr(merged, field, value)
    merged.phones = list(dict.fromkeys(rules.phones + [p for p in ai.phones if _present(p[-10:], text)]))
    merged.upi_ids = list(dict.fromkeys(rules.upi_ids + [u.lower() for u in ai.upi_ids if _present(u, text)]))
    # Money: either reader seeing a fee is enough (an injected message can't hide it from both)
    merged.fee_requested = rules.fee_requested or ai.fee_requested
    merged.fee_amount_inr = rules.fee_amount_inr or ai.fee_amount_inr
    merged.stipend_inr = rules.stipend_inr or ai.stipend_inr
    return merged


def finalize(facts: OfferFacts) -> OfferFacts:
    facts.website_domain = domain_of_url(facts.website)
    facts.sender_domain = domain_of_email(facts.sender_email)
    if facts.company_name and not facts.claimed_brand:
        brand = find_brand_by_name(facts.company_name)
        if brand:
            facts.claimed_brand = brand["name"]
    return facts


async def run_intake(ctx: Context) -> OfferFacts:
    text = ctx.raw_text
    rules = rule_facts(text)
    if not ctx.llm.available:
        return finalize(rules)
    ctx.step("intake", "Reading the offer with AI…")
    prompt = "Extract the facts from this internship offer.\n\n" + as_untrusted(text or "(see attached image or PDF)")
    ai = await ctx.llm.json(prompt, IntakeOut, system=SYSTEM, images=ctx.images)
    if ai is None:
        return finalize(rules)
    if ai.transcript and ctx.images:
        ctx.raw_text = (text + "\n\n" + ai.transcript).strip()
        rules = rule_facts(ctx.raw_text)
    return finalize(merge(rules, OfferFacts(**ai.model_dump(exclude={"transcript"})), ctx.raw_text))
