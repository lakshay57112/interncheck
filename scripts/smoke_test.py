"""Check that every outside service InternCheck uses works from this machine (or server).

    python scripts/smoke_test.py

Run it on day 1 of the hackathon and again after deploying.
"""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///./smoke_test.db")

from app.agents.domain import dns_status, rdap_created, wayback_first  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.llm import LLM  # noqa: E402
from app.schemas import OfficialSite  # noqa: E402
from app.search import _ddgs_search, _tavily_search  # noqa: E402


async def check(name, coro):
    try:
        value = await asyncio.wait_for(coro, timeout=25)
        print(f"  OK    {name}: {str(value)[:90]}")
        return True
    except Exception as exc:
        print(f"  FAIL  {name}: {type(exc).__name__}: {str(exc)[:120]}")
        return False


async def main():
    s = get_settings()
    print("InternCheck smoke test\n")
    results = [
        await check("DNS lookup (infosys.com)", dns_status("infosys.com")),
        await check("RDAP domain age (infosys.com)", rdap_created("infosys.com")),
        await check("Wayback first capture (infosys.com)", wayback_first("infosys.com")),
        await check("DuckDuckGo search (ddgs)", asyncio.to_thread(lambda: len(_ddgs_search("internship fee scam reddit", 5)))),
    ]
    if s.tavily_api_key:
        results.append(await check("Tavily search", asyncio.to_thread(lambda: len(_tavily_search("internship fee scam", None, 3)))))
    else:
        print("  SKIP  Tavily (no TAVILY_API_KEY)")
    if s.has_llm:
        llm = LLM(s)
        out = await llm.json("What is the official website domain of Infosys?", OfficialSite, cache_ttl=1)
        ok = out is not None
        print(f"  {'OK  ' if ok else 'FAIL'}  AI ({llm.last_provider if ok else 'no answer'}): {out}")
        results.append(ok)
    else:
        print("  SKIP  AI (no GEMINI_API_KEY or GROQ_API_KEY)")
    print(f"\n{sum(results)}/{len(results)} checks passed")


asyncio.run(main())
