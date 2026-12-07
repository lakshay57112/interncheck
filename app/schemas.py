"""Data models shared by the agents, the pipeline and the API."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class OfferFacts(BaseModel):
    """Structured facts pulled out of an offer message."""

    company_name: Optional[str] = Field(None, description="Company or organisation offering the internship")
    claimed_brand: Optional[str] = Field(
        None, description="Well-known company the offer claims to be from or partnered with, if any"
    )
    website: Optional[str] = Field(None, description="Company website URL mentioned in the offer")
    sender_email: Optional[str] = Field(None, description="Email address the offer came from or asks you to reply to")
    phones: list[str] = Field(default_factory=list, description="Phone or WhatsApp numbers in the offer")
    upi_ids: list[str] = Field(default_factory=list, description="UPI IDs the offer asks you to pay to")
    cin: Optional[str] = Field(None, description="Corporate Identification Number (CIN) if quoted")
    role: Optional[str] = Field(None, description="Internship role or title")
    fee_requested: bool = Field(False, description="True if the candidate is asked to pay any money for any reason")
    fee_amount_inr: Optional[int] = Field(None, description="Amount the candidate must pay, in rupees")
    fee_purpose: Optional[str] = Field(None, description="What the payment is said to be for, in the offer's words")
    stipend_inr: Optional[int] = Field(None, description="Monthly stipend promised, in rupees")
    interview_mentioned: bool = Field(False, description="True if the offer mentions an interview or test round")
    language: str = Field("en", description="Main language: en, hi or hinglish")

    # Filled in by code, not by the model
    website_domain: Optional[str] = None
    sender_domain: Optional[str] = None


class Evidence(BaseModel):
    id: str
    agent: str
    title: str
    detail: str = ""
    url: Optional[str] = None
    quote: Optional[str] = None
    simulated: bool = False


class Finding(BaseModel):
    """A signal raised by an investigator. Points come from app/signals.py, not from the agent."""

    code: str
    evidence_ids: list[str] = Field(default_factory=list)
    params: dict[str, str] = Field(default_factory=dict)


class CheckResult(BaseModel):
    agent: str
    title: str
    status: Literal["ok", "skipped", "error"] = "ok"
    summary: str = ""
    findings: list[Finding] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    data: dict = Field(default_factory=dict)
    simulated: bool = False


class ScoredSignal(BaseModel):
    code: str
    points: int
    category: str
    label_en: str
    label_hi: str
    evidence_ids: list[str]
    agent: str


class CategoryScore(BaseModel):
    category: str
    label_en: str
    label_hi: str
    points: int
    max_points: int


class ExplanationPoint(BaseModel):
    text: str
    evidence_ids: list[str] = Field(default_factory=list)


class Drafts(BaseModel):
    verify_reply: str
    complaint: str
    warning_en: str
    warning_hi: str


class Verdict(BaseModel):
    score: int
    level: Literal["low", "medium", "high"]
    headline_en: str
    headline_hi: str
    signals: list[ScoredSignal]
    trust_signals: list[ScoredSignal]
    hard_rules: list[str]
    categories: list[CategoryScore]
    explanation: list[ExplanationPoint]
    unchecked: list[str]
    drafts: Optional[Drafts] = None
    ai_provider: str = "rules"


# ---- Schemas the LLM fills in -------------------------------------------------


class MessageFlag(BaseModel):
    code: Literal[
        "URGENCY",
        "NO_INTERVIEW",
        "UNREALISTIC_STIPEND",
        "GUARANTEED_PLACEMENT",
        "WHATSAPP_ONLY",
        "FEE_DISGUISED",
        "PERSONAL_UPI",
    ]
    quote: str = Field(description="Exact words copied from the offer that show this")


class MessageFlags(BaseModel):
    flags: list[MessageFlag] = Field(default_factory=list)


class ThreadLabel(BaseModel):
    index: int
    about_this_company: bool
    stance: Literal["complaint", "positive", "neutral"]
    mentions_payment: bool
    quote: str = Field("", description="Short exact phrase from the snippet that supports the stance")


class ThreadLabels(BaseModel):
    labels: list[ThreadLabel] = Field(default_factory=list)


class ExplanationOut(BaseModel):
    points: list[ExplanationPoint] = Field(default_factory=list)


class OfficialSite(BaseModel):
    domain: Optional[str] = Field(None, description="The brand's official website domain, e.g. example.com")
    confident: bool = False
