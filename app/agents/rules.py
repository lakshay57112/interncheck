"""Rule-based readers for offer text. They run on every check, with or without an AI key.

Running these next to the AI is also a safety net: if a scammer hides instructions that
fool the AI into missing the fee, the rules still see "pay ₹2,999".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..text_utils import extract_amounts, sentences, strip_invisible

_NEGATION = re.compile(
    r"\b(no|never|not|without|zero|don'?t|do not|won'?t|will not|doesn'?t|does not|nahi|nahin|na|free of)\b"
    r"|free of (?:cost|charge)|koi bhi",
    re.IGNORECASE,
)
_STRONG_FEE = re.compile(
    r"\b(?:registration|security|training|certificat(?:e|ion)|processing|onboarding|enrol+ment|joining|"
    r"verification|kit|lms|course|program+e|admission|application|documentation|id[\s-]?card|"
    r"background[\s-]?verification|bgv|insurance|laptop|slot|seat|confirmation|booking|internship|"
    r"refundable|mentorship|placement|access)\s*(?:fee|fees|charges?|amount|cost|deposit|money|premium)\b"
    r"|\b(?:must|should|needs? to|has to|have to|is to)\s+be\s+paid\b"
    r"|\d[\d,]*\s*(?:rupaye|rupees|rs\.?|/-)?\s*(?:lagenge|lagega|lagte|dene honge|dena hoga|bharne honge|bharna hoga)\b"
    r"|\b(?:payment|pay)\s+(?:upi|gpay|phonepe|paytm)\s+(?:par|pe|se)\s+(?:karein|karo|kare|kijiye|karna)\b"
    r"|\brefundable\b"
    r"|\b(?:security|caution)\s+deposit\b"
    r"|\b(?:pay|deposit|transfer|send)\s+(?:a\s+|the\s+|an\s+)?(?:₹|rs\.?|inr)\s*\d"
    r"|\b(?:pay|deposit|transfer|send)\s+(?:a\s+|the\s+|an\s+)?(?:nominal\s+|small\s+|one[\s-]time\s+)?"
    r"(?:amount|fee|fees|charges?|payment)\b"
    r"|\b(?:make|making|complete|completing|do)\s+(?:the\s+|a\s+|your\s+)?(?:required\s+|small\s+|one[\s-]time\s+)?payment\b"
    r"|\b(?:fees?|shulk|paise|payment|amount)\s+(?:jama|bhar|pay|transfer)\s*(?:kar|karna|karein|karo|kare|de|dena|den)\b"
    r"|(?:₹|rs\.?)\s*\d[\d,]*\s*(?:jama|pay|bhar)\b"
    r"|\bfees?\s+(?:of|is|are|will be)\s+(?:₹|rs\.?|inr)?\s*\d",
    re.IGNORECASE,
)
_GENERIC_PAY = re.compile(r"\b(pay|payment|deposit|transfer|gpay|google pay|phonepe|paytm|upi)\b", re.IGNORECASE)
_INCOME = re.compile(
    r"\b(stipend|salary|ctc|remuneration|package|earn|earning|we will pay you|you will (?:get|receive|be paid)|"
    r"per month|/month|monthly|p\.?m\.?)\b",
    re.IGNORECASE,
)
_NO_FEE = re.compile(
    r"\b(?:no|zero)\s+(?:registration\s+|joining\s+|hidden\s+)?(?:fee|fees|charges?|payment)\b"
    r"|\b(?:never|do not|don'?t|will not|won'?t)\s+(?:ask|charge|request|collect)(?:s|es)?\b[^.\n]{0,40}"
    r"(?:fee|fees|money|payment|charges?)"
    r"|\bfree of (?:cost|charge)\b|\bcompletely free\b"
    r"|\bdo not (?:pay|make any payment)\b",
    re.IGNORECASE,
)
_STIPEND = re.compile(
    r"(?:stipend|salary|ctc|remuneration)[^.\n]{0,40}?(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(k\b|lpa|lakh)?",
    re.IGNORECASE,
)
_INTERVIEW = re.compile(
    r"\b(interview|technical round|hr round|assessment|coding test|aptitude test|assignment round|"
    r"screening call|test round|online test|case study round)s?\b",
    re.IGNORECASE,
)
_NO_INTERVIEW = re.compile(
    r"\b(?:no|without(?:\s+any)?)\s+(?:interview|test|exam|selection process)s?\b"
    r"|\bdirect(?:ly)?\s+(?:selection|selected|joining|offer)\b|\bselected\s+(?:directly|without)\b"
    r"|\bbina\s+interview\b|\binterview\s+(?:is\s+)?not\s+required\b",
    re.IGNORECASE,
)
_URGENCY = re.compile(
    r"\bwithin\s+\d+\s*(?:hours?|hrs?|days?|minutes?|mins?)\b|\btoday only\b|\blast date (?:is )?today\b"
    r"|\bonly\s+\d+\s+(?:seats?|slots?|positions?|spots?)\s+(?:are\s+)?(?:left|remaining)\b|\blimited (?:seats?|slots?)\b"
    r"|\bhurry\b|\burgent(?:ly)?\b|\bimmediately\b|\basap\b|\bjaldi\b|\baaj hi\b|\bbefore (?:tonight|midnight)\b"
    r"|\b(?:offer|seat|slot)s?\s+(?:will\s+)?(?:expire|lapse|be cancelled|be given to someone else)",
    re.IGNORECASE,
)
_WHATSAPP_ONLY = re.compile(
    r"(?:contact|message|reply|ping|connect|text|reach)\s+(?:us\s+|me\s+|hr\s+)?(?:only\s+)?(?:on|via|through)\s+"
    r"(?:whatsapp|telegram)|\b(?:whatsapp|telegram)\s+only\b|\bonly\s+(?:on|via)\s+(?:whatsapp|telegram)\b"
    r"|\bjoin\s+(?:our\s+|the\s+)?telegram\b|\bt\.me/|\bwa\.me/|\bchat\.whatsapp\.com",
    re.IGNORECASE,
)
_GUARANTEE = re.compile(
    r"\b(?:guaranteed?|100\s?%|assured|pakki)\s+(?:job|placement|ppo|pre[\s-]placement|offer|selection|"
    r"certificate|internship)\b|\b(?:job|placement|ppo)\s+guarantee(?:d)?\b",
    re.IGNORECASE,
)
DISGUISE_TERMS = ["refundable", "training", "kit", "certificate", "certification", "lms", "verification",
                  "onboarding", "laptop", "insurance", "id card", "background verification", "bgv",
                  "security deposit", "processing", "documentation", "mentorship", "slot", "seat", "registration"]


@dataclass
class FeeResult:
    requested: bool = False
    amount: int | None = None
    term: str | None = None
    quote: str | None = None
    no_fee_stated: bool = False
    no_fee_quote: str | None = None


def _negated(sentence: str, start: int) -> bool:
    window = sentence[max(0, start - 45):start]
    return bool(_NEGATION.search(window))


def _nearest_fee_amount(sentence: str, pos: int) -> int | None:
    best, best_dist = None, 10 ** 9
    for amount, s, e in extract_amounts(sentence):
        before = sentence[max(0, s - 30):s]
        after = sentence[e:e + 15]
        if _INCOME.search(before) or re.search(r"^\s*(?:/\s*month|per month|p\.?m\b|monthly)", after, re.I):
            continue
        dist = abs(s - pos)
        if dist < best_dist:
            best, best_dist = amount, dist
    return best


def detect_fee(text: str) -> FeeResult:
    out = FeeResult()
    text = strip_invisible(text)
    for sent in sentences(text):
        no_fee = _NO_FEE.search(sent)
        if no_fee and not out.no_fee_stated:
            out.no_fee_stated, out.no_fee_quote = True, sent[:220]
        for m in _STRONG_FEE.finditer(sent):
            if _negated(sent, m.start()) or (no_fee and no_fee.start() <= m.start() <= no_fee.end() + 5):
                continue
            # "earn a certificate" style mentions without any money word are not fees
            amount = _nearest_fee_amount(sent, m.start())
            phrase = m.group(0).lower()
            is_money_word = re.search(r"fee|charge|deposit|amount|cost|money|pay|transfer|jama|bhar|₹|rs|inr|\d",
                                      phrase)
            if not is_money_word and amount is None:
                continue
            if phrase == "refundable" and amount is None and not _GENERIC_PAY.search(sent):
                continue
            out.requested = True
            out.quote = out.quote or sent[:220]
            if amount and not out.amount:
                out.amount = amount
            if not out.term:
                out.term = next((t for t in DISGUISE_TERMS if t in phrase), None) or next(
                    (t for t in DISGUISE_TERMS if t in sent.lower()), None)
        if not out.requested and _GENERIC_PAY.search(sent) and not _INCOME.search(sent):
            m = _GENERIC_PAY.search(sent)
            amount = _nearest_fee_amount(sent, m.start())
            if amount and not _negated(sent, m.start()) and not no_fee:
                out.requested, out.amount, out.quote = True, amount, sent[:220]
                out.term = next((t for t in DISGUISE_TERMS if t in sent.lower()), None)
    if out.requested:
        out.no_fee_stated = False
    return out


def detect_stipend(text: str) -> int | None:
    best = None
    for m in _STIPEND.finditer(strip_invisible(text)):
        try:
            value = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        unit = (m.group(2) or "").lower()
        if unit == "k":
            value *= 1000
        elif unit in {"lpa", "lakh"}:
            value = value * 100000 / 12
        if 500 <= value <= 1_000_000:
            best = max(best or 0, int(value))
    return best


def _first(regex: re.Pattern, text: str) -> str | None:
    m = regex.search(strip_invisible(text))
    if not m:
        return None
    for sent in sentences(text):
        if m.group(0).lower() in sent.lower():
            return sent[:220]
    return m.group(0)


def detect_interview(text: str) -> str | None:
    for sent in sentences(strip_invisible(text)):
        m = _INTERVIEW.search(sent)
        if m and not _negated(sent, m.start()) and not _NO_INTERVIEW.search(sent):
            return sent[:220]
    return None


def detect_no_interview(text: str) -> str | None:
    return _first(_NO_INTERVIEW, text)


def detect_urgency(text: str) -> str | None:
    return _first(_URGENCY, text)


def detect_whatsapp_only(text: str) -> str | None:
    return _first(_WHATSAPP_ONLY, text)


def detect_guarantee(text: str) -> str | None:
    return _first(_GUARANTEE, text)


@dataclass
class RuleReading:
    fee: FeeResult = field(default_factory=FeeResult)
    stipend: int | None = None
    interview_quote: str | None = None
    no_interview_quote: str | None = None
    urgency_quote: str | None = None
    whatsapp_quote: str | None = None
    guarantee_quote: str | None = None


def read_rules(text: str) -> RuleReading:
    return RuleReading(
        fee=detect_fee(text),
        stipend=detect_stipend(text),
        interview_quote=detect_interview(text),
        no_interview_quote=detect_no_interview(text),
        urgency_quote=detect_urgency(text),
        whatsapp_quote=detect_whatsapp_only(text),
        guarantee_quote=detect_guarantee(text),
    )
