"""Impersonation agent: does the offer borrow a big company's name without using its real domain?"""
from __future__ import annotations

from collections import Counter

from ..brands import find_brand_by_name, find_brand_claim, is_official, looks_like
from ..safety import UNTRUSTED_RULE
from ..schemas import CheckResult, Finding, OfferFacts, OfficialSite
from ..search import web_search
from ..text_utils import FREE_EMAIL_DOMAINS, registrable_domain
from .base import Context, EvidenceBook

AGENT, TITLE = "impersonation", "Impersonation"
_NOT_OFFICIAL_SOURCES = {"wikipedia.org", "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
                         "youtube.com", "glassdoor.com", "glassdoor.co.in", "ambitionbox.com", "indeed.com",
                         "naukri.com", "crunchbase.com", "zaubacorp.com", "tofler.in", "justdial.com", "quora.com",
                         "reddit.com", "medium.com", "internshala.com", "unstop.com"}


async def _official_domain_online(ctx: Context, brand_name: str) -> str | None:
    resp = await web_search(f"{brand_name} official website", max_results=8)
    domains = [registrable_domain(r["url"].split("/")[2]) for r in resp.results if "//" in r["url"]]
    domains = [d for d in domains if d and d not in _NOT_OFFICIAL_SOURCES]
    if not domains:
        return None
    if ctx.llm.available:
        listing = "\n".join(f"- {r['title']} ({r['url']})" for r in resp.results)
        out = await ctx.llm.json(f"Brand: {brand_name}\nResults:\n{listing}\nWhich domain is the official website?",
                                 OfficialSite, system="Pick the brand's official website domain. " + UNTRUSTED_RULE)
        if out and out.confident and out.domain and registrable_domain(out.domain) in domains:
            return registrable_domain(out.domain)
    top, count = Counter(domains).most_common(1)[0]
    return top if count >= 2 else None


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("IMP", AGENT)
    findings: list[Finding] = []
    brand = find_brand_by_name(facts.claimed_brand) or find_brand_by_name(facts.company_name)
    claim_quote = None
    if not brand:
        claim = find_brand_claim(ctx.raw_text)
        if claim:
            brand, claim_quote = claim
    contacts = {d for d in (facts.sender_domain, facts.website_domain) if d}
    company_contacts = {d for d in contacts if d not in FREE_EMAIL_DOMAINS}

    if brand:
        official = [d for d in company_contacts if is_official(d, brand)]
        unofficial = [d for d in company_contacts if not is_official(d, brand)]
        lookalikes = [d for d in unofficial if looks_like(d, brand)]
        uses_free_email = facts.sender_domain in FREE_EMAIL_DOMAINS
        claim_eid = ev.add(f"Offer uses the {brand['name']} name", f"Official domains: {', '.join(brand['domains'])}",
                           quote=claim_quote)
        if lookalikes:
            eid = ev.add("Lookalike domain", f"{lookalikes[0]} imitates {brand['name']} but is not an official domain")
            findings.append(Finding(code="LOOKALIKE_DOMAIN", evidence_ids=[claim_eid, eid],
                                    params={"brand": brand["name"], "domain": lookalikes[0]}))
        elif uses_free_email or unofficial or not official:
            where = facts.sender_email if uses_free_email else (", ".join(unofficial) or "a phone/WhatsApp number only")
            eid = ev.add("Contact is not official", f"The offer's contact is {where}")
            findings.append(Finding(code="IMPERSONATION", evidence_ids=[claim_eid, eid], params={"brand": brand["name"]}))
        else:
            eid = ev.add("Official domain confirmed", f"{', '.join(official)} belongs to {brand['name']}")
            findings.append(Finding(code="OFFICIAL_DOMAIN_VERIFIED", evidence_ids=[eid], params={"brand": brand["name"]}))

        if findings and findings[0].code != "OFFICIAL_DOMAIN_VERIFIED" and ctx.online:
            ctx.step(AGENT, f"Looking for {brand['name']}'s own warnings about fake offers…")
            resp = await web_search(f"{brand['name']} fraudulent job offer warning recruitment fraud", max_results=6)
            for r in resp.results:
                host = r["url"].split("/")[2] if "//" in r["url"] else ""
                if is_official(host, brand):
                    eid = ev.add(f"{brand['name']} warns about fake offers", r["title"][:140], url=r["url"],
                                 quote=r["snippet"][:180])
                    findings[0].evidence_ids.append(eid)
                    break
        summary = "Official domain confirmed" if findings[0].code == "OFFICIAL_DOMAIN_VERIFIED" \
            else f"Uses the {brand['name']} name without its official domain"
        return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items,
                           data={"brand": brand["name"]})

    # A brand we don't know: look up its official site online and compare
    other = facts.claimed_brand
    if other and facts.company_name and other.lower() != facts.company_name.lower() and company_contacts and ctx.online:
        ctx.step(AGENT, f"Finding {other}'s official website…")
        official = await _official_domain_online(ctx, other)
        if official and official not in company_contacts:
            eid = ev.add(f"{other}'s website found online", f"Official site appears to be {official}; the offer uses "
                         f"{', '.join(sorted(company_contacts))}")
            findings.append(Finding(code="IMPERSONATION_POSSIBLE", evidence_ids=[eid], params={"brand": other}))
            return CheckResult(agent=AGENT, title=TITLE, summary=f"Doesn't match {other}'s website",
                               findings=findings, evidence=ev.items)
    return CheckResult(agent=AGENT, title=TITLE, summary="Doesn't claim to be a well-known company",
                       findings=findings, evidence=ev.items)
