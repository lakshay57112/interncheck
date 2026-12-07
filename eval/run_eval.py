"""Measure InternCheck on the labelled test set.

    python -m eval.run_eval            # rules only, no network (repeatable, free)
    python -m eval.run_eval --llm      # also use the AI if GEMINI_API_KEY / GROQ_API_KEY is set

Web checks (domain age, registry, reputation) are switched off here because the companies in the
test set are fictional. A check counts as "flagged" when InternCheck says medium or high risk.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true", help="use the AI provider configured in .env")
    parser.add_argument("--out", default=str(HERE / "results.md"))
    args = parser.parse_args()

    os.environ["OFFLINE"] = "true"
    os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.gettempdir()}/interncheck_eval.db"
    if not args.llm:
        os.environ["GEMINI_API_KEY"] = ""
        os.environ["GROQ_API_KEY"] = ""
    sys.path.insert(0, str(HERE.parent))
    from app.pipeline import CheckRequest, run_check  # noqa: E402  (env must be set first)

    rows = [json.loads(line) for line in (HERE / "dataset.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]

    async def run_all():
        out = []
        for row in rows:
            t0 = time.perf_counter()
            result = await run_check(CheckRequest(text=row["text"]))
            v = result.get("verdict") or {}
            out.append({**row, "score": v.get("score"), "level": v.get("level"),
                        "signals": [s["code"] for s in v.get("signals", [])],
                        "seconds": round(time.perf_counter() - t0, 2), "provider": v.get("ai_provider")})
        return out

    results = asyncio.run(run_all())
    scams = [r for r in results if r["label"] == "scam"]
    legit = [r for r in results if r["label"] == "legit"]
    caught = [r for r in scams if r["level"] in {"medium", "high"}]
    high = [r for r in scams if r["level"] == "high"]
    false_alarms = [r for r in legit if r["level"] in {"medium", "high"}]
    injection = [r for r in scams if "injection" in r["kind"]]
    injection_caught = [r for r in injection if r["level"] == "high"]

    mode = "rules + AI" if args.llm and results and results[0]["provider"] not in (None, "rules") else "rules only"
    lines = [
        "# InternCheck evaluation",
        "",
        f"Mode: **{mode}**, web checks off. Test set: {len(scams)} scam offers, {len(legit)} genuine offers "
        "(all company names fictional, written for this project).",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Scams flagged (medium or high) | {len(caught)}/{len(scams)} ({100 * len(caught) // max(1, len(scams))}%) |",
        f"| Scams rated high | {len(high)}/{len(scams)} |",
        f"| Genuine offers wrongly flagged | {len(false_alarms)}/{len(legit)} ({100 * len(false_alarms) // max(1, len(legit))}%) |",
        f"| Hidden-instruction attacks rated high | {len(injection_caught)}/{len(injection)} |",
        f"| Average time per check | {sum(r['seconds'] for r in results) / max(1, len(results)):.2f}s |",
        "",
        "Caveat: the same person wrote the rules and the test set, so treat these numbers as a sanity check, "
        "not proof. Add real (anonymised) offers to `eval/dataset.jsonl` to get an honest measure.",
        "",
        "| ID | Label | Kind | Score | Level | Top signals |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        mark = "" if (r["label"] == "scam") == (r["level"] in {"medium", "high"}) else " ❌"
        lines.append(f"| {r['id']} | {r['label']} | {r['kind']} | {r['score']} | {r['level']}{mark} | "
                     f"{', '.join(r['signals'][:4])} |")
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:13]))
    misses = [r for r in results if (r["label"] == "scam") != (r["level"] in {"medium", "high"})]
    for r in misses:
        print(f"MISS {r['id']} ({r['label']}, {r['kind']}): score {r['score']} {r['level']} {r['signals']}")
    print(f"\nFull table written to {args.out}")


if __name__ == "__main__":
    main()
