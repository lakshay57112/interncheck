"""Small text helpers: pulling emails, domains, phones, UPI IDs and amounts out of messy offers."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

FREE_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.in", "yahoo.co.in", "ymail.com",
    "outlook.com", "outlook.in", "hotmail.com", "live.com", "msn.com", "rediffmail.com",
    "icloud.com", "me.com", "aol.com", "proton.me", "protonmail.com", "zohomail.in",
    "zohomail.com", "mail.com", "gmx.com", "yandex.com", "tutanota.com",
}

DISPOSABLE_EMAIL_DOMAINS = {
    "mailinator.com", "10minutemail.com", "guerrillamail.com", "yopmail.com", "temp-mail.org",
    "tempmail.com", "sharklasers.com", "trashmail.com", "getnada.com", "dispostable.com",
    "maildrop.cc", "throwawaymail.com", "fakeinbox.com", "mintemail.com", "emailondeck.com",
}

# Second-level labels used under country codes, e.g. example.co.in -> registrable "example.co.in"
_SECOND_LEVEL = {"co", "org", "net", "gov", "ac", "edu", "res", "nic", "firm", "gen", "ind", "com", "ltd", "plc"}

_INVISIBLE = re.compile(r"[​-‏‪-‮⁠-⁤﻿]")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
# UPI handle: name@bank with no dot after @ (so it is not an email)
UPI_RE = re.compile(r"\b[A-Za-z0-9.\-_]{2,256}@(?:ok)?[A-Za-z]{2,64}\b(?!\.[A-Za-z])")
URL_RE = re.compile(r"\b(?:https?://|www\.)[^\s<>()\"']+", re.IGNORECASE)
BARE_DOMAIN_RE = re.compile(
    r"\b(?<![@\w.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|in|co\.in|org|net|io|ai|co|tech|info|biz|xyz|online|site|org\.in|net\.in|example))\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?:(?:\+|00)91[\s-]?)?(?<!\d)[6-9](?:[\s-]?\d){9}(?!\d)")
AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr|rupees?)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(k\b|/-)?"
    r"|([0-9][0-9,]*)\s*(?:/-|rupees?|rupaye|rupaiye|rupay|rs\b|inr\b)",
    re.IGNORECASE,
)
CIN_RE = re.compile(r"\b[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}\b")
CIN_LIKE_RE = re.compile(r"\bCIN\s*[:\-]?\s*([A-Z0-9]{10,25})\b", re.IGNORECASE)

KNOWN_UPI_SUFFIXES = {
    "ybl", "ibl", "axl", "okaxis", "okhdfcbank", "okicici", "oksbi", "paytm", "upi", "apl", "yapl",
    "axisbank", "icici", "sbi", "hdfcbank", "kotak", "fbl", "pthdfc", "ptsbi", "ptyes", "ptaxis",
    "jupiteraxis", "freecharge", "waicici", "wasbi", "wahdfcbank", "abfspay", "rapl", "idfcbank",
    "indus", "yesbank", "barodampay", "unionbank", "pnb", "boi", "cnrb", "airtel", "jio", "slice",
}


def strip_invisible(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    return _INVISIBLE.sub("", text)


def has_invisible(text: str) -> bool:
    return bool(_INVISIBLE.search(text or ""))


def registrable_domain(host: str | None) -> str | None:
    if not host:
        return None
    host = host.strip().lower().rstrip(".")
    host = re.sub(r"^https?://", "", host)
    host = host.split("/")[0].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2:
        return None
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in _SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def domain_of_url(url: str | None) -> str | None:
    if not url:
        return None
    url = url.strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "http://" + url
    try:
        return registrable_domain(urlparse(url).hostname)
    except ValueError:
        return None


def domain_of_email(email: str | None) -> str | None:
    if not email or "@" not in email:
        return None
    return registrable_domain(email.rsplit("@", 1)[1])


def extract_emails(text: str) -> list[str]:
    seen: list[str] = []
    for match in EMAIL_RE.findall(text or ""):
        m = match.strip(".").lower()
        if m not in seen:
            seen.append(m)
    return seen


def extract_upi_ids(text: str) -> list[str]:
    found: list[str] = []
    for match in UPI_RE.findall(text or ""):
        handle = match.lower()
        suffix = handle.rsplit("@", 1)[1]
        if suffix in KNOWN_UPI_SUFFIXES and handle not in found:
            found.append(handle)
    return found


def extract_urls(text: str) -> list[str]:
    urls = [u.rstrip(".,;:!?") for u in URL_RE.findall(text or "")]
    email_domains = {domain_of_email(e) for e in extract_emails(text)}
    for match in BARE_DOMAIN_RE.findall(text or ""):
        d = match.lower()
        if registrable_domain(d) in email_domains:
            continue
        if not any(d in u.lower() for u in urls):
            urls.append(d)
    return urls


def extract_phones(text: str) -> list[str]:
    phones: list[str] = []
    for match in PHONE_RE.findall(text or ""):
        digits = re.sub(r"\D", "", match)[-10:]
        if digits not in phones:
            phones.append(digits)
    return phones


def parse_amount(raw: str, suffix: str | None = None) -> int | None:
    try:
        value = float(raw.replace(",", ""))
    except ValueError:
        return None
    if suffix and suffix.lower() == "k":
        value *= 1000
    return int(value)


def extract_amounts(text: str) -> list[tuple[int, int, int]]:
    """Return (amount, start, end) for every rupee amount in the text."""
    out = []
    for m in AMOUNT_RE.finditer(text or ""):
        raw = m.group(1) or m.group(3)
        if not raw:
            continue
        amount = parse_amount(raw, m.group(2))
        if amount:
            out.append((amount, m.start(), m.end()))
    return out


def normalize_company(name: str | None) -> str:
    if not name:
        return ""
    n = name.lower()
    n = re.sub(r"\b(private|pvt|limited|ltd|llp|inc|corp|corporation|company|co|opc|india|technologies|"
               r"technology|tech|solutions|services|software|systems|labs|global|infotech)\b\.?", " ", n)
    n = re.sub(r"[^a-z0-9 ]+", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?।])\s+|\n+", text or "")
    return [p.strip() for p in parts if p and p.strip()]


def format_inr(amount: int | None) -> str:
    if amount is None:
        return ""
    s = str(int(amount))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])
