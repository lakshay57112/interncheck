"""Known brands and their official domains, used to catch offers that borrow a big name."""
from __future__ import annotations

import difflib
import json
import re
from functools import lru_cache
from pathlib import Path

from .text_utils import registrable_domain, strip_invisible

DATA = Path(__file__).parent / "data" / "known_brands.json"

# Mentions of products or platforms that are not a claim to *be* that company
_NOT_A_CLAIM = re.compile(
    r"\b(?:google\s+(?:forms?|meet|drive|pay|docs|sheets?|classroom|maps?|chrome)|microsoft\s+(?:teams|word|excel|"
    r"office|forms)|amazon\s+(?:pay|gift|vouchers?|prime)|hdfc\s+(?:card|account)|icici\s+(?:card|account)|"
    r"(?:on|via|through|from)\s+(?:your\s+)?(?:linkedin|internshala|naukri|unstop)\s+(?:profile|account|app))\b",
    re.IGNORECASE,
)


@lru_cache
def brands() -> list[dict]:
    return json.loads(DATA.read_text(encoding="utf-8"))


def _alias_pattern(alias: str) -> str:
    return r"(?<![\w&])" + re.escape(alias) + r"(?![\w&])"


def find_brand_by_name(name: str | None) -> dict | None:
    if not name:
        return None
    n = name.strip().lower()
    for b in brands():
        for alias in b["aliases"] + [b["name"]]:
            a = alias.lower()
            if n == a or re.search(_alias_pattern(a), n):
                return b
    return None


def find_brand_claim(text: str) -> tuple[dict, str] | None:
    """Find a brand the text *claims* to represent, ignoring product mentions like 'Google Form'."""
    text = _NOT_A_CLAIM.sub(" ", strip_invisible(text))
    for b in brands():
        for alias in sorted(b["aliases"], key=len, reverse=True):
            a = _alias_pattern(alias)
            claim = re.search(
                rf"(?:from|at|with|join|joining|on behalf of|partner(?:ed)? with|associated with|in collaboration with|"
                rf"hiring for|recruit(?:ing|ment) for|selected (?:for|in|by)|offer from|team)\s+(?:the\s+)?{a}"
                rf"|{a}\s+(?:is hiring|hr\b|team|careers|recruitment|internship|offer letter|pvt|private|limited|ltd|"
                rf"india|technologies|digital|campus)",
                text,
                re.IGNORECASE,
            )
            if claim:
                return b, claim.group(0)
    return None


def is_official(domain: str | None, brand: dict) -> bool:
    d = registrable_domain(domain)
    return bool(d) and d in {registrable_domain(x) for x in brand["domains"]}


def looks_like(domain: str | None, brand: dict) -> bool:
    """True for domains that imitate the brand, e.g. infosys-careers.co.in or inf0sys.com."""
    d = registrable_domain(domain)
    if not d or is_official(d, brand):
        return False
    label = re.sub(r"[^a-z0-9]", "", d.split(".")[0])
    tokens = {re.sub(r"[^a-z0-9]", "", a.lower()) for a in brand["aliases"] + [brand["name"]]}
    tokens = {t for t in tokens if len(t) >= 3}
    if any(t in label for t in tokens if len(t) >= 4) or any(label.startswith(t) for t in tokens):
        return True
    for official in brand["domains"]:
        olabel = official.split(".")[0]
        if difflib.SequenceMatcher(None, label, olabel).ratio() >= 0.8:
            return True
    return False
