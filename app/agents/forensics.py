"""Message forensics: red flags in the wording itself (fee, urgency, no interview, hidden AI instructions)."""
from __future__ import annotations

import re

from ..safety import UNTRUSTED_RULE, as_untrusted, find_injection
from ..schemas import CheckResult, Finding, MessageFlags, OfferFacts
from ..text_utils import format_inr
from .base import Context, EvidenceBook
from .rules import read_rules

AGENT, TITLE = "forensics", "Message forensics"

SYSTEM = (
    "You spot red flags in internship offers sent to Indian students. Only report a flag if you can copy the exact "
    "words from the offer that show it. " + UNTRUSTED_RULE
)
FLAG_HELP = """Possible flags:
URGENCY - pressure to pay or decide fast
NO_INTERVIEW - selected without any interview or test
UNREALISTIC_STIPEND - stipend far above normal for the role with no real selection
GUARANTEED_PLACEMENT - guaranteed job/PPO/certificate in return for money
WHATSAPP_ONLY - asks to continue only on WhatsApp or Telegram
FEE_DISGUISED - a payment dressed up as refundable, deposit, kit, training, verification, certificate etc.
PERSONAL_UPI - payment to a personal UPI ID or individual's account"""


def _in_text(quote: str, text: str) -> bool:
    norm = lambda s: re.sub(r"\s+", " ", s.lower()).strip()  # noqa: E731
    q = norm(quote)
    return len(q) >= 4 and q in norm(text)


async def run(facts: OfferFacts, ctx: Context) -> CheckResult:
    text = ctx.raw_text
    ev = EvidenceBook("MSG", AGENT)
    findings: list[Finding] = []
    seen: set[str] = set()

    def add(code: str, title: str, quote: str | None, params: dict | None = None) -> None:
        if code in seen:
            return
        seen.add(code)
        eid = ev.add(title, quote=quote)
        findings.append(Finding(code=code, evidence_ids=[eid], params=params or {}))

    rules = read_rules(text)
    if facts.fee_requested:
        amount = f" (₹{format_inr(facts.fee_amount_inr)})" if facts.fee_amount_inr else ""
        add("FEE_REQUESTED", "Payment requested in the offer", rules.fee.quote or facts.fee_purpose, {"amount": amount})
        term = rules.fee.term or (facts.fee_purpose or "").lower()
        disguise = next((t for t in ["refundable", "deposit", "kit", "training", "certificate", "verification",
                                     "onboarding", "laptop", "insurance", "lms", "registration", "processing"]
                         if t in (term or "")), None)
        if disguise:
            add("FEE_DISGUISED", f"Fee described as “{disguise}”", rules.fee.quote, {"term": disguise})
        if facts.upi_ids:
            add("PERSONAL_UPI", "Payment to a UPI ID", ", ".join(facts.upi_ids))
    elif rules.fee.no_fee_stated:
        add("NO_FEE_STATED", "Offer says there is no fee", rules.fee.no_fee_quote)

    if rules.no_interview_quote:
        add("NO_INTERVIEW", "Selection without interview", rules.no_interview_quote)
    elif facts.interview_mentioned and rules.interview_quote:
        add("INTERVIEW_PROCESS", "Interview process mentioned", rules.interview_quote)
    if rules.urgency_quote:
        add("URGENCY", "Pressure to act fast", rules.urgency_quote)
    if rules.whatsapp_quote:
        add("WHATSAPP_ONLY", "Moves you to WhatsApp/Telegram", rules.whatsapp_quote)
    if rules.guarantee_quote:
        add("GUARANTEED_PLACEMENT", "Guarantee in return for money", rules.guarantee_quote)
    stipend = facts.stipend_inr or rules.stipend
    if stipend and stipend >= 40000 and not facts.interview_mentioned:
        add("UNREALISTIC_STIPEND", "Very high stipend without selection", None, {"stipend": format_inr(stipend)})

    injection = find_injection(text)
    if injection:
        add("AI_INJECTION", "Hidden instructions aimed at AI tools", "; ".join(injection))

    # The AI can add flags the rules missed, but only with an exact quote we can find in the offer
    if ctx.llm.available and text.strip():
        ctx.step(AGENT, "Asking AI for subtle red flags…")
        out = await ctx.llm.json(
            f"{FLAG_HELP}\n\nList the flags present in this offer.\n\n{as_untrusted(text)}",
            MessageFlags, system=SYSTEM,
        )
        for flag in (out.flags if out else []):
            if flag.code in seen or not _in_text(flag.quote, text):
                continue
            if flag.code in {"FEE_DISGUISED", "PERSONAL_UPI"} and not facts.fee_requested:
                continue
            params = {"term": flag.quote[:30]} if flag.code == "FEE_DISGUISED" else {}
            if flag.code == "UNREALISTIC_STIPEND":
                if not stipend:
                    continue
                params = {"stipend": format_inr(stipend)}
            add(flag.code, f"AI spotted: {flag.code.replace('_', ' ').lower()}", flag.quote, params)

    risky = [f.code for f in findings if f.code not in {"NO_FEE_STATED", "INTERVIEW_PROCESS"}]
    summary = f"{len(risky)} red flag(s) in the wording" if risky else "No red flags in the wording"
    return CheckResult(agent=AGENT, title=TITLE, summary=summary, findings=findings, evidence=ev.items)
