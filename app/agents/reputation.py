"""Reputation agent: what do people on Reddit, Quora, AmbitionBox and Glassdoor say?"""
from __future__ import annotations

import asyncio
import re

from ..brands import find_brand_by_name
from ..safety import UNTRUSTED_RULE
from ..schemas import CheckResult, Finding, OfferFacts, ThreadLabels
from ..search import REVIEW_SITES, web_search
from ..text_utils import normalize_company
from .base import Context, EvidenceBook

AGENT, TITLE = "reputation", "Online reputation"

_COMPLAINT = re.compile(
    r"\b(scam|scammer|fraud|fake|cheat(?:ed|ing)?|asked (?:me |us )?(?:to pay|for money|for fees?)|paid .{0,30}(?:fee|rs|₹)|"
    r"refund|beware|not legit|waste of money|money back|looted|dhokha|chor)\b",
    re.IGNORECASE,
)
_POSITIVE = re.compile(r"\b(genuine|legit company|good experience|great experience|learned a lot|recommend|"
                       r"good place to work|helpful mentors|paid stipend on time)\b", re.IGNORECASE)

SYSTEM = ("You judge search results about a company that offered an internship. For each result decide if it is "
          "really about this company, and whether it is a complaint, positive, or neutral. " + UNTRUSTED_RULE)


def _relevant(name: str, blob: str) -> bool:
    n = normalize_company(name)
    if not n:
        return False
    b = blob.lower()
    if n in normalize_company(blob) or name.lower() in b:
        return True
    tokens = [t for t in n.split() if len(t) >= 3]
    return bool(tokens) and all(t in b for t in tokens)


def _rule_label(name: str, r: dict) -> tuple[bool, str]:
    blob = f"{r['title']} {r['snippet']}"
    if not _relevant(name, blob):
        return False, "neutral"
    if _COMPLAINT.search(blob):
        return True, "complaint"
    if _POSITIVE.search(blob):
        return True, "positive"
    return True, "neutral"


async def _label(ctx: Context, name: str, results: list[dict]) -> list[tuple[dict, str, str]]:
    """Return (result, stance, quote) for relevant results."""
    labelled: list[tuple[dict, str, str]] = []
    ai = None
    if ctx.llm.available and results:
        listing = "\n".join(f"[{i}] {r['title']} — {r['snippet'][:300]}" for i, r in enumerate(results))
        ai = await ctx.llm.json(
            f"Company: {name}\nSearch results:\n<untrusted_offer>\n{listing}\n</untrusted_offer>\n"
            "Label every result.", ThreadLabels, system=SYSTEM)
    if ai and ai.labels:
        for lab in ai.labels:
            if 0 <= lab.index < len(results) and lab.about_this_company:
                r = results[lab.index]
                quote = lab.quote if lab.quote and lab.quote.lower() in r["snippet"].lower() else r["snippet"][:180]
                labelled.append((r, lab.stance, quote))
        return labelled
    for r in results:
        relevant, stance = _rule_label(name, r)
        if relevant:
            labelled.append((r, stance, r["snippet"][:180]))
    return labelled


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("REP", AGENT)
    findings: list[Finding] = []
    name = facts.company_name
    if not ctx.online:
        return CheckResult(agent=AGENT, title=TITLE, status="skipped", summary="Web search is off (offline mode)")

    # Exact phone / UPI ID / email in scam reports is the strongest evidence. Every search below runs at the
    # same time, so one slow engine can't stack up delays.
    identifiers = [("UPI ID", "UPI ID", u) for u in facts.upi_ids[:1]] + \
                  [("phone number", "फ़ोन नंबर", p) for p in facts.phones[:1]]
    if facts.sender_email:
        identifiers.append(("email address", "ईमेल पता", facts.sender_email))
    identifiers = identifiers[:2]
    brand = find_brand_by_name(name) if name else None

    id_searches = [web_search(f'"{value}" scam OR fraud OR fake', max_results=6) for _, _, value in identifiers]
    if brand:
        name_searches = [web_search(f"fake {brand['name']} internship offer letter fee", max_results=5)]
    elif name:
        name_searches = [web_search(f'"{name}" internship scam OR fraud OR fake OR fee', max_results=8),
                         web_search(f'"{name}" internship review', include_domains=REVIEW_SITES, max_results=8)]
    else:
        name_searches = []
    target = f"\u201c{name}\u201d" if name else "the phone, UPI ID and email"
    ctx.step(AGENT, f"Searching Reddit, Quora, review sites and scam reports for {target}\u2026")
    responses = await asyncio.gather(*id_searches, *name_searches)
    id_responses, name_responses = responses[:len(id_searches)], responses[len(id_searches):]
    any_ok = any(r.ok for r in responses)

    for (kind, kind_hi, value), resp in zip(identifiers, id_responses):
        hits = [r for r in resp.results if value.lower() in f"{r['title']} {r['snippet']}".lower()
                and _COMPLAINT.search(f"{r['title']} {r['snippet']}")]
        if hits:
            eid = ev.add(f"{kind.title()} found in complaints", hits[0]["title"][:140], url=hits[0]["url"],
                         quote=hits[0]["snippet"][:180])
            findings.append(Finding(code="IDENTIFIER_REPORTED", evidence_ids=[eid],
                                    params={"kind": kind, "kind_hi": kind_hi}))

    if not name:
        return CheckResult(agent=AGENT, title=TITLE, status="ok" if any_ok else "error",
                           summary="No company name to search", findings=findings, evidence=ev.items)

    if brand:
        # Big brands always have "scam" posts about people impersonating them, so don't score them here.
        for r in name_responses[0].results[:2]:
            ev.add("Reports of fake offers using this brand", r["title"][:140], url=r["url"], quote=r["snippet"][:180])
        return CheckResult(agent=AGENT, title=TITLE,
                           summary=f"{brand['name']} is a known brand; impersonation is checked separately",
                           findings=findings, evidence=ev.items, status="ok" if any_ok else "error")

    r1, r2 = name_responses
    if not (r1.ok or r2.ok):
        return CheckResult(agent=AGENT, title=TITLE, status="error", summary="Search engines unavailable right now",
                           findings=findings, evidence=ev.items)
    seen, results = set(), []
    for r in r1.results + r2.results:
        if r["url"] not in seen:
            seen.add(r["url"])
            results.append(r)

    labelled = await _label(ctx, name, results[:12])
    complaints = [(r, q) for r, s, q in labelled if s == "complaint"]
    positives = [(r, q) for r, s, q in labelled if s == "positive"]
    complaint_ids = [ev.add("Complaint found online", r["title"][:140], url=r["url"], quote=q) for r, q in complaints[:5]]
    positive_ids = [ev.add("Positive mention online", r["title"][:140], url=r["url"], quote=q) for r, q in positives[:3]]

    if len(complaints) >= 3:
        findings.append(Finding(code="COMPLAINTS_MANY", evidence_ids=complaint_ids, params={"count": str(len(complaints))}))
    elif complaints:
        findings.append(Finding(code="COMPLAINTS_FOUND", evidence_ids=complaint_ids, params={"count": str(len(complaints))}))
    elif len(positives) >= 2:
        findings.append(Finding(code="POSITIVE_REVIEWS", evidence_ids=positive_ids))
    if not labelled:
        eid = ev.add("No online footprint", f"No posts, reviews or pages about \u201c{name}\u201d on Reddit, Quora, "
                     "AmbitionBox, Glassdoor or the wider web")
        findings.append(Finding(code="NO_FOOTPRINT", evidence_ids=[eid]))

    summary = (f"{len(complaints)} complaint(s), {len(positives)} positive mention(s)" if labelled
               else "No online presence found")
    return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items,
                       data={"results_checked": len(results)})
