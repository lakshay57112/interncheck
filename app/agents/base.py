"""Shared context passed to every agent, plus a tiny evidence numbering helper."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

from ..config import Settings
from ..llm import LLM
from ..schemas import Evidence

log = logging.getLogger("interncheck.agents")


@dataclass
class Context:
    settings: Settings
    llm: LLM
    raw_text: str = ""
    images: list[tuple[bytes, str]] = field(default_factory=list)
    lang: str = "en"
    sample_id: Optional[str] = None
    fixtures: dict[str, Any] = field(default_factory=dict)
    live: bool = True

    def emit(self, event: dict) -> None:
        """Send a live event to the UI timeline (no-op outside a streaming run)."""
        try:
            from langgraph.config import get_stream_writer

            get_stream_writer()(event)
        except Exception:
            pass

    def step(self, agent: str, message: str) -> None:
        self.emit({"type": "progress", "agent": agent, "message": message})

    @property
    def online(self) -> bool:
        return self.live and not self.settings.offline


class EvidenceBook:
    """Numbers evidence per agent (DOM-1, DOM-2, ...) so parallel agents never clash."""

    def __init__(self, prefix: str, agent: str, simulated: bool = False):
        self.prefix = prefix
        self.agent = agent
        self.simulated = simulated
        self.items: list[Evidence] = []

    def add(self, title: str, detail: str = "", url: str | None = None, quote: str | None = None) -> str:
        eid = f"{self.prefix}-{len(self.items) + 1}"
        self.items.append(Evidence(id=eid, agent=self.agent, title=title, detail=detail, url=url,
                                   quote=quote, simulated=self.simulated))
        return eid
