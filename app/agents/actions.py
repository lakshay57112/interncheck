"""Action agent: ready-to-copy next steps. Built from templates so nothing is invented."""
from __future__ import annotations

from ..schemas import Drafts, OfferFacts, Verdict
from ..text_utils import format_inr


def _contacts(facts: OfferFacts) -> list[str]:
    lines = []
    if facts.sender_email:
        lines.append(f"Email: {facts.sender_email}")
    if facts.website:
        lines.append(f"Website: {facts.website}")
    lines += [f"Phone/WhatsApp: {p}" for p in facts.phones]
    lines += [f"UPI ID: {u}" for u in facts.upi_ids]
    return lines


def build_drafts(facts: OfferFacts, verdict: Verdict) -> Drafts:
    company = facts.company_name or "your company"
    role = facts.role or "the internship"
    amount = f"₹{format_inr(facts.fee_amount_inr)}" if facts.fee_amount_inr else "a payment"

    verify = (
        f"Hello,\n\nThank you for the offer for {role} at {company}. Before I accept, could you please share:\n"
        f"1. The offer letter from an official {company} email address\n"
        f"2. Your company's CIN (Corporate Identification Number)\n"
        f"3. The name and LinkedIn profile of the person who will be my manager\n"
        f"4. Written confirmation that there is no fee, deposit or charge of any kind to join\n\n"
        f"I'm happy to proceed once I have these.\n\nRegards"
    )

    reasons = "\n".join(f"- {s.label_en}" for s in verdict.signals[:6]) or "- See attached messages"
    contacts = "\n".join(f"- {c}" for c in _contacts(facts)) or "- (add the numbers/IDs that contacted you)"
    complaint = (
        "Category: Online financial fraud → Job/internship fraud\n\n"
        f"I received an internship offer from “{company}” for {role}. I was asked to pay {amount}"
        f"{' for ' + facts.fee_purpose if facts.fee_purpose else ''} before joining.\n\n"
        f"Contact details used:\n{contacts}\n\n"
        f"Warning signs found (InternCheck risk score {verdict.score}/100):\n{reasons}\n\n"
        "I'm attaching screenshots of the messages and any payment receipts.\n\n"
        "File at https://cybercrime.gov.in or call the national cybercrime helpline 1930. "
        "If you already paid, call 1930 as soon as possible and keep your transaction ID ready."
    )

    if verdict.level == "low":
        warning_en = (f"Checked an internship offer from {company} on InternCheck: low risk, no fee asked. "
                      "Still, never pay to join any internship \U0001F64F")
        warning_hi = (f"InternCheck पर {company} के इंटर्नशिप ऑफ़र की जाँच की: कम जोखिम, कोई फीस नहीं माँगी गई। "
                      "फिर भी, किसी भी इंटर्नशिप के लिए कभी पैसे न दें \U0001F64F")
    else:
        warning_en = (f"⚠️ Heads up: an internship offer from “{company}” is asking students to pay "
                      f"{amount}. InternCheck rated it {verdict.level.upper()} risk ({verdict.score}/100). "
                      "Real internships never charge you. Don't pay, and report it at cybercrime.gov.in or 1930.")
        warning_hi = (f"⚠️ सावधान: “{company}” नाम से इंटर्नशिप ऑफ़र में छात्रों से "
                      f"{amount if facts.fee_amount_inr else 'पैसे'} माँगे जा रहे हैं। InternCheck ने इसे "
                      f"{'ज़्यादा' if verdict.level == 'high' else 'मध्यम'} जोखिम ({verdict.score}/100) बताया है। "
                      "असली इंटर्नशिप कभी पैसे नहीं माँगती। पैसे न दें और cybercrime.gov.in या 1930 पर शिकायत करें।")
    return Drafts(verify_reply=verify, complaint=complaint, warning_en=warning_en, warning_hi=warning_hi)
