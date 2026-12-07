"""Website & email agent: domain age (RDAP), first archive date (Wayback), mail servers (DNS), VirusTotal."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import dns.asyncresolver
import dns.exception
import dns.resolver

from ..net import client
from ..schemas import CheckResult, Finding, OfferFacts
from ..text_utils import DISPOSABLE_EMAIL_DOMAINS, FREE_EMAIL_DOMAINS
from .base import Context, EvidenceBook

AGENT, TITLE = "domain", "Website & email"


async def dns_status(domain: str) -> dict:
    """{'exists': bool|None, 'mx': bool|None}. None means we couldn't tell."""
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = 5
    out: dict = {"exists": None, "mx": None}
    try:
        await resolver.resolve(domain, "NS")
        out["exists"] = True
    except dns.resolver.NXDOMAIN:
        out["exists"] = False
        return out
    except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        out["exists"] = True
    except dns.exception.DNSException:
        return out
    try:
        answer = await resolver.resolve(domain, "MX")
        out["mx"] = len(answer) > 0
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        out["mx"] = False
    except dns.exception.DNSException:
        pass
    return out


async def rdap_created(domain: str) -> tuple[datetime | None, str | None]:
    resp = await client().get(f"https://rdap.org/domain/{domain}", headers={"Accept": "application/rdap+json"})
    if resp.status_code != 200:
        return None, None
    data = resp.json()
    for event in data.get("events", []):
        if event.get("eventAction") == "registration" and event.get("eventDate"):
            created = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
            return created, str(resp.url)
    return None, str(resp.url)


async def wayback_first(domain: str) -> str | None:
    resp = await client().get(
        "https://web.archive.org/cdx/search/cdx",
        params={"url": domain, "output": "json", "limit": "1", "fl": "timestamp"},
    )
    if resp.status_code != 200:
        return None
    rows = resp.json()
    return rows[1][0] if len(rows) > 1 else ""


async def virustotal(domain: str, api_key: str) -> dict | None:
    resp = await client().get(f"https://www.virustotal.com/api/v3/domains/{domain}", headers={"x-apikey": api_key})
    if resp.status_code != 200:
        return None
    return resp.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})


async def _safe(coro, default=None):
    try:
        return await asyncio.wait_for(coro, timeout=12)
    except Exception:
        return default


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("DOM", AGENT)
    findings: list[Finding] = []
    data: dict = {}
    sender, website = facts.sender_domain, facts.website_domain

    if sender in DISPOSABLE_EMAIL_DOMAINS:
        eid = ev.add("Throwaway email provider", f"{facts.sender_email} uses a disposable inbox service")
        findings.append(Finding(code="DISPOSABLE_EMAIL", evidence_ids=[eid], params={"domain": sender}))
    elif sender in FREE_EMAIL_DOMAINS:
        eid = ev.add("Free personal email", f"Offer comes from {facts.sender_email}, not a company address")
        findings.append(Finding(code="FREE_EMAIL", evidence_ids=[eid], params={"domain": sender}))

    company_sender = sender if sender and sender not in FREE_EMAIL_DOMAINS | DISPOSABLE_EMAIL_DOMAINS else None
    if company_sender and website and company_sender != website:
        eid = ev.add("Email and website don't match", f"Email domain {company_sender} vs website {website}")
        findings.append(Finding(code="EMAIL_WEBSITE_MISMATCH", evidence_ids=[eid],
                                params={"sender": company_sender, "website": website}))

    target = website or company_sender
    if not website and not company_sender:
        eid = ev.add("No company website or company email", "Only personal contact details were given")
        findings.append(Finding(code="NO_WEBSITE", evidence_ids=[eid]))
        return CheckResult(agent=AGENT, title=TITLE, summary="No company domain to check",
                           findings=findings, evidence=ev.items, data=data)
    if not ctx.online:
        return CheckResult(agent=AGENT, title=TITLE, status="skipped" if not findings else "ok",
                           summary="Live domain checks are off (offline mode)", findings=findings,
                           evidence=ev.items, data=data)

    ctx.step(AGENT, f"Looking up {target}…")
    vt_key = ctx.settings.virustotal_api_key
    dns_info, (created, rdap_url), first_seen, vt = await asyncio.gather(
        _safe(dns_status(target), {"exists": None, "mx": None}),
        _safe(rdap_created(target), (None, None)),
        _safe(wayback_first(target)),
        _safe(virustotal(target, vt_key)) if vt_key else asyncio.sleep(0, None),
    )
    data.update({"domain": target, "dns": dns_info, "first_seen": first_seen})

    if dns_info.get("exists") is False:
        eid = ev.add("Domain is not registered", f"DNS has no record of {target}")
        findings.append(Finding(code="DOMAIN_NOT_EXIST", evidence_ids=[eid], params={"domain": target}))
        return CheckResult(agent=AGENT, title=TITLE, summary=f"{target} doesn't exist", findings=findings,
                           evidence=ev.items, data=data)

    if created:
        days = (datetime.now(timezone.utc) - created).days
        data["age_days"] = days
        eid = ev.add("Domain registration date", f"{target} was registered on {created:%d %b %Y} ({days} days ago)",
                     url=rdap_url)
        if days < 60:
            findings.append(Finding(code="DOMAIN_VERY_NEW", evidence_ids=[eid], params={"days": str(days)}))
        elif days < 183:
            findings.append(Finding(code="DOMAIN_NEW", evidence_ids=[eid], params={"days": str(days)}))
        elif days >= 5 * 365:
            findings.append(Finding(code="DOMAIN_OLD", evidence_ids=[eid], params={"years": str(days // 365)}))

    if first_seen == "":
        eid = ev.add("No archive history", f"The Wayback Machine has no saved copy of {target}",
                     url=f"https://web.archive.org/web/*/{target}")
        findings.append(Finding(code="NO_WAYBACK", evidence_ids=[eid]))
    elif first_seen:
        ev.add("First archived", f"Wayback Machine first saw {target} on {first_seen[:4]}-{first_seen[4:6]}-{first_seen[6:8]}",
               url=f"https://web.archive.org/web/{first_seen}/{target}")

    if company_sender and dns_info.get("mx") is False and company_sender == target:
        eid = ev.add("No mail servers", f"{target} has no MX records, so it can't receive email")
        findings.append(Finding(code="NO_MX", evidence_ids=[eid]))

    if vt:
        bad = int(vt.get("malicious", 0)) + int(vt.get("suspicious", 0))
        eid = ev.add("VirusTotal scan", f"{bad} security engine(s) flag {target}",
                     url=f"https://www.virustotal.com/gui/domain/{target}")
        if bad >= 2:
            findings.append(Finding(code="VT_FLAGGED", evidence_ids=[eid], params={"count": str(bad)}))

    age = f"{data['age_days']} days old" if "age_days" in data else "age unknown"
    return CheckResult(agent=AGENT, title=TITLE, summary=f"{target}: {age}", findings=findings,
                       evidence=ev.items, data=data)
