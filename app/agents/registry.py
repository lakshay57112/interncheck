"""Registry agent: is the company in India's MCA register?

MCA has no free public API, so this agent (1) decodes any CIN quoted in the offer, (2) searches public
company-data sites that mirror MCA records, and (3) can use a downloaded MCA CSV if MCA_CSV_PATH is set.
It always links to MCA's own master-data page so the student can confirm by hand.
"""
from __future__ import annotations

import csv
import difflib
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from ..brands import find_brand_by_name
from ..schemas import CheckResult, Finding, OfferFacts
from ..search import web_search
from ..text_utils import CIN_RE, normalize_company
from .base import Context, EvidenceBook

AGENT, TITLE = "registry", "Company registration"
MCA_URL = "http://mca.gov.in/masterdata"
MIRROR_SITES = ["zaubacorp.com", "tofler.in", "thecompanycheck.com", "falconebiz.com", "instafinancials.com"]

STATES = {"AP", "AR", "AS", "BR", "CT", "CG", "GA", "GJ", "HR", "HP", "JH", "JK", "KA", "KL", "MP", "MH", "MN",
          "ML", "MZ", "NL", "OR", "OD", "PB", "RJ", "SK", "TN", "TR", "UP", "UR", "UK", "WB", "AN", "CH", "DN",
          "DD", "DL", "LD", "PY", "TG", "TS", "LA"}
TYPES = {"PTC": "Private company", "PLC": "Public company", "FTC": "Subsidiary of a foreign company",
         "GOI": "Government of India company", "SGC": "State government company", "NPL": "Not-for-profit (Section 8)",
         "OPC": "One person company", "GAP": "Public company limited by guarantee",
         "GAT": "Private company limited by guarantee", "ULL": "Unlimited public company",
         "ULT": "Unlimited private company", "FLC": "Listed foreign subsidiary"}
_INACTIVE = re.compile(r"\b(strike off|struck off|under process of striking off|dormant|under liquidation|"
                       r"liquidated|dissolved|amalgamated|converted to llp)\b", re.IGNORECASE)
_ACTIVE = re.compile(r"\bstatus\s*(?:is|:)?\s*active\b|\bactive company\b|\bis an active\b", re.IGNORECASE)


def decode_cin(cin: str) -> dict | None:
    cin = cin.strip().upper()
    if not CIN_RE.fullmatch(cin):
        return None
    year = int(cin[8:12])
    if cin[6:8] not in STATES or cin[12:15] not in TYPES or not 1850 <= year <= date.today().year:
        return None
    return {"listed": cin[0] == "L", "industry_code": cin[1:6], "state": cin[6:8], "year": year,
            "type": TYPES[cin[12:15]], "number": cin[15:]}


def _similar(a: str, b: str) -> bool:
    na, nb = normalize_company(a), normalize_company(b)
    if not na or not nb:
        return False
    if na == nb or (len(na) > 4 and (na in nb or nb in na)):
        return True
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.85


@lru_cache
def _csv_index(path: str) -> dict[str, dict]:
    index: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        for row in csv.DictReader(fh):
            name = row.get("COMPANY_NAME") or row.get("CompanyName") or ""
            if name:
                index[normalize_company(name)] = row
    return index


def csv_lookup(path: str, company: str) -> dict | None:
    if not path or not Path(path).exists():
        return None
    return _csv_index(path).get(normalize_company(company))


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    ev = EvidenceBook("REG", AGENT)
    findings: list[Finding] = []
    data: dict = {}
    company = facts.company_name

    if facts.cin:
        decoded = decode_cin(facts.cin)
        if decoded is None:
            eid = ev.add("CIN doesn't follow the official format", f"Quoted CIN: {facts.cin}", url=MCA_URL)
            findings.append(Finding(code="CIN_INVALID", evidence_ids=[eid], params={"cin": facts.cin}))
        else:
            data["cin"] = decoded
            eid = ev.add("CIN decoded", f"{decoded['type']}, registered in {decoded['state']} in {decoded['year']}",
                         url=MCA_URL)
            if decoded["year"] >= date.today().year - 1:
                findings.append(Finding(code="REG_VERY_NEW", evidence_ids=[eid], params={"year": str(decoded["year"])}))

    brand = find_brand_by_name(company)
    if not company or brand:
        summary = "Well-known company — registration not in question" if brand else "No company name to look up"
        return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items, data=data)

    row = csv_lookup(ctx.settings.mca_csv_path, company)
    if row:
        status = row.get("COMPANY_STATUS", "")
        eid = ev.add("Found in MCA data file", f"{row.get('COMPANY_NAME')} — status: {status}, "
                     f"CIN {row.get('CORPORATE_IDENTIFICATION_NUMBER', '?')}", url=MCA_URL)
        code = "REG_INACTIVE" if _INACTIVE.search(status) else ("REG_ACTIVE" if "active" in status.lower() else None)
        if code:
            findings.append(Finding(code=code, evidence_ids=[eid], params={"status": status}))
        return CheckResult(agent=AGENT, title=TITLE, summary=f"Registered ({status})", findings=findings,
                           evidence=ev.items, data=data)

    if not ctx.online:
        return CheckResult(agent=AGENT, title=TITLE, status="skipped", summary="Registry search is off (offline mode)",
                           findings=findings, evidence=ev.items, data=data)

    ctx.step(AGENT, f"Searching MCA records for “{company}”…")
    resp = await web_search(f'"{company}" CIN company', include_domains=MIRROR_SITES, max_results=8)
    match = None
    for r in resp.results:
        blob = f"{r['title']} {r['snippet']}"
        title_name = re.split(r"\s[-|–]\s|:\s", r["title"])[0]
        if _similar(company, title_name) or _similar(company, blob[:120]):
            match = r
            break

    if match:
        blob = f"{match['title']} {match['snippet']}"
        cin_m = CIN_RE.search(blob.upper())
        eid = ev.add("Registration record found", f"{match['title'][:120]}", url=match["url"],
                     quote=match["snippet"][:200])
        data["record_url"] = match["url"]
        inactive = _INACTIVE.search(blob)
        if inactive:
            findings.append(Finding(code="REG_INACTIVE", evidence_ids=[eid], params={"status": inactive.group(0).title()}))
        elif _ACTIVE.search(blob):
            findings.append(Finding(code="REG_ACTIVE", evidence_ids=[eid]))
        if cin_m and not facts.cin:
            decoded = decode_cin(cin_m.group(0))
            if decoded:
                data["cin"] = decoded
                if decoded["year"] >= date.today().year - 1:
                    findings.append(Finding(code="REG_VERY_NEW", evidence_ids=[eid],
                                            params={"year": str(decoded["year"])}))
        summary = "Found in public company records"
    elif resp.ok:
        eid = ev.add("No registration record found", f"Searched public MCA mirrors for “{company}”. "
                     "Confirm on MCA's site before trusting this.", url=MCA_URL)
        findings.append(Finding(code="REG_NOT_FOUND", evidence_ids=[eid]))
        summary = "Not found in public company records"
    else:
        return CheckResult(agent=AGENT, title=TITLE, status="error", summary="Search engines unavailable right now",
                           findings=findings, evidence=ev.items, data=data)
    return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items, data=data)
