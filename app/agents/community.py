"""Community agent: has anyone reported this company, domain, phone, UPI ID or email on InternCheck before?"""
from __future__ import annotations

from ..schemas import CheckResult, Finding, OfferFacts
from ..storage import count_reports
from ..text_utils import FREE_EMAIL_DOMAINS, normalize_company
from .base import Context, EvidenceBook

AGENT, TITLE = "community", "User reports"
KIND = {"company": "company name", "domain": "website", "email": "email", "phone": "phone number", "upi": "UPI ID"}


def report_entities(facts: OfferFacts) -> list[tuple[str, str]]:
    entities: list[tuple[str, str]] = []
    if facts.company_name:
        entities.append(("company", normalize_company(facts.company_name)))
    for d in {facts.website_domain, facts.sender_domain}:
        if d and d not in FREE_EMAIL_DOMAINS:
            entities.append(("domain", d))
    if facts.sender_email:
        entities.append(("email", facts.sender_email))
    entities += [("phone", p) for p in facts.phones] + [("upi", u) for u in facts.upi_ids]
    return [(t, v) for t, v in entities if v]


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("COM", AGENT)
    counts = await count_reports(report_entities(facts))
    if not counts:
        return CheckResult(agent=AGENT, title=TITLE, summary="No earlier reports")
    top_key, top = max(counts.items(), key=lambda kv: kv[1])
    kind = KIND.get(top_key.split(":", 1)[0], "detail")
    eid = ev.add("Reported by other students", f"This {kind} was reported {top} time(s) on InternCheck")
    code = "COMMUNITY_REPORTS_MANY" if top >= 3 else "COMMUNITY_REPORTS"
    return CheckResult(agent=AGENT, title=TITLE, summary=f"Reported {top} time(s) before",
                       findings=[Finding(code=code, evidence_ids=[eid], params={"count": str(top)})],
                       evidence=ev.items, data={"counts": len(counts)})
