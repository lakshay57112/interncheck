"""Judge agent: turns findings into a 0-100 score with fixed, readable rules. The AI only writes the explanation."""
from __future__ import annotations

from ..safety import UNTRUSTED_RULE
from ..schemas import (
    CategoryScore, CheckResult, Evidence, ExplanationOut, ExplanationPoint, OfferFacts, ScoredSignal, Verdict,
)
from ..signals import CATEGORIES, EXCLUSIVE_GROUPS, HEADLINES, LEVELS, SIGNALS, label
from .base import Context

# Hard rules: a minimum score whatever else is found. These encode "never pay for an internship".
HARD_RULES = [
    (lambda c: "FEE_REQUESTED" in c, 40, "Any request for money means at least medium risk"),
    (lambda c: "FEE_REQUESTED" in c and c & {"IMPERSONATION", "LOOKALIKE_DOMAIN"}, 80,
     "Money asked + borrowed brand name = high risk"),
    (lambda c: "FEE_REQUESTED" in c and c & {"COMPLAINTS_FOUND", "COMPLAINTS_MANY", "IDENTIFIER_REPORTED",
                                             "COMMUNITY_REPORTS", "COMMUNITY_REPORTS_MANY"}, 70,
     "Money asked + earlier complaints = high risk"),
    (lambda c: "AI_INJECTION" in c, 60, "Hidden instructions for AI checkers = high risk"),
    (lambda c: "VT_FLAGGED" in c, 60, "Website flagged by security engines = high risk"),
]


def score_findings(results: list[CheckResult]) -> tuple[int, list[ScoredSignal], list[ScoredSignal], list[str]]:
    signals: dict[str, ScoredSignal] = {}
    for res in results:
        for f in res.findings:
            if f.code not in SIGNALS:
                continue
            sig = SIGNALS[f.code]
            en, hi = label(f.code, f.params)
            if f.code in signals:  # same signal from two agents: merge evidence
                signals[f.code].evidence_ids.extend(e for e in f.evidence_ids if e not in signals[f.code].evidence_ids)
                continue
            signals[f.code] = ScoredSignal(code=f.code, points=sig.points, category=sig.category, label_en=en,
                                           label_hi=hi, evidence_ids=list(f.evidence_ids), agent=res.agent)
    for group in EXCLUSIVE_GROUPS:
        present = [c for c in group if c in signals]
        for weaker in present[1:]:
            signals.pop(weaker)
    risk = sorted([s for s in signals.values() if s.points > 0], key=lambda s: -s.points)
    trust = sorted([s for s in signals.values() if s.points < 0], key=lambda s: s.points)
    raw = sum(s.points for s in signals.values())
    codes = set(signals)
    applied = []
    for rule, minimum, text in HARD_RULES:
        if rule(codes) and raw < minimum:
            applied.append(text)
            raw = minimum
        elif rule(codes):
            applied.append(text)
    return max(0, min(100, raw)), risk, trust, applied


def level_for(score: int) -> str:
    return next(name for floor, name in LEVELS if score >= floor)


def categories(risk: list[ScoredSignal]) -> list[CategoryScore]:
    out = []
    for key, (en, hi, max_points) in CATEGORIES.items():
        pts = sum(s.points for s in risk if s.category == key)
        out.append(CategoryScore(category=key, label_en=en, label_hi=hi, points=min(pts, max_points), max_points=max_points))
    return out


def template_explanation(risk: list[ScoredSignal], trust: list[ScoredSignal], level: str) -> list[ExplanationPoint]:
    points = [ExplanationPoint(text=s.label_en + ".", evidence_ids=s.evidence_ids[:3]) for s in risk[:4]]
    if not points:
        points = [ExplanationPoint(text=s.label_en + ".", evidence_ids=s.evidence_ids[:3]) for s in trust[:3]]
    if level != "low":
        points.append(ExplanationPoint(text="Genuine internships never ask students to pay to join.", evidence_ids=[]))
    return points


SYSTEM = (
    "You explain an internship-scam check to an Indian student in plain, simple English. Use 3 to 5 short points. "
    "Every point must cite the evidence IDs it relies on, using only IDs from the list. Describe warning signs; "
    "never state as fact that a company is a scam or a fraud. Don't invent facts, links or numbers. " + UNTRUSTED_RULE
)


async def explain(ctx: Context, facts: OfferFacts, risk, trust, level: str, evidence: list[Evidence]) -> list[ExplanationPoint]:
    if not ctx.llm.available:
        return template_explanation(risk, trust, level)
    sig_lines = "\n".join(f"- {s.label_en} [{', '.join(s.evidence_ids)}] ({s.points:+d})" for s in risk + trust)
    ev_lines = "\n".join(f"{e.id}: {e.title} — {e.detail} {('Quote: ' + e.quote) if e.quote else ''}"[:300]
                         for e in evidence)
    prompt = (f"Risk level: {level}\nCompany: {facts.company_name or 'unknown'}\nSignals:\n{sig_lines or '- none'}\n\n"
              f"Evidence:\n<untrusted_offer>\n{ev_lines}\n</untrusted_offer>\n\nWrite the explanation points.")
    out = await ctx.llm.json(prompt, ExplanationOut, system=SYSTEM)
    return out.points if out and out.points else template_explanation(risk, trust, level)


async def run_judge(ctx: Context, facts: OfferFacts, results: list[CheckResult]) -> Verdict:
    score, risk, trust, applied = score_findings(results)
    level = level_for(score)
    evidence = [e for r in results for e in r.evidence]
    explanation = await explain(ctx, facts, risk, trust, level, evidence)
    unchecked = [f"{r.title}: {r.summary}" for r in results if r.status in {"skipped", "error"}]
    en, hi = HEADLINES[level]
    return Verdict(score=score, level=level, headline_en=en, headline_hi=hi, signals=risk, trust_signals=trust,
                   hard_rules=applied, categories=categories(risk), explanation=explanation, unchecked=unchecked,
                   ai_provider=ctx.llm.last_provider if ctx.llm.available else "rules")
