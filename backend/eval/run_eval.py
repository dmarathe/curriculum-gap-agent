"""Run the evaluation suite: generate artifacts for each test case and judge them.

Usage (from the backend directory):

    ../.venv/bin/python -m eval.run_eval

Prints a per-case score table and overall averages, and writes eval/results.json.
"""

import asyncio
import json
from pathlib import Path

from eval.judge import _CRITERIA, judge_artifacts
from generate import ModelUnavailableError, generate_artifacts

_EVAL_DIR = Path(__file__).resolve().parent
TESTSET = _EVAL_DIR / "testset.json"
RESULTS = _EVAL_DIR / "results.json"


async def _run_case(case: dict) -> dict:
    try:
        artifacts = await generate_artifacts(
            topic=case["topic"],
            region=case.get("region"),
            grade=case.get("grade"),
            subject=case.get("subject"),
            language=case.get("language", "en"),
        )
    except ModelUnavailableError as exc:
        return {"name": case["name"], "error": str(exc)}

    scores = await judge_artifacts(case, artifacts)
    scores["name"] = case["name"]
    scores["lengths"] = {k: len(v or "") for k, v in artifacts.items()}
    return scores


async def main() -> None:
    cases = json.loads(TESTSET.read_text(encoding="utf-8"))
    print(f"Running {len(cases)} eval cases...\n")

    results = []
    for i, case in enumerate(cases):
        print(f"  - {case['name']} ({case['topic']})")
        results.append(await _run_case(case))
        # Pace requests to stay under the Groq free-tier per-minute rate limit.
        if i < len(cases) - 1:
            await asyncio.sleep(20)

    header = ["case"] + _CRITERIA + ["avg"]
    print("\n" + " | ".join(f"{h:>20}" if h == "case" else f"{h:>18}" for h in header))
    print("-" * 120)

    totals = {c: [] for c in _CRITERIA}
    for r in results:
        if "error" in r:
            print(f"{r['name']:>20} | ERROR: {r['error'][:70]}")
            continue
        row_scores = [r.get(c, 0) for c in _CRITERIA]
        for c, s in zip(_CRITERIA, row_scores):
            totals[c].append(s)
        avg = sum(row_scores) / len(row_scores) if row_scores else 0
        cells = [f"{r['name']:>20}"] + [f"{s:>18}" for s in row_scores] + [f"{avg:>18.2f}"]
        print(" | ".join(cells))

    print("-" * 120)
    overall = []
    summary = {}
    for c in _CRITERIA:
        vals = totals[c]
        m = sum(vals) / len(vals) if vals else 0
        summary[c] = round(m, 2)
        overall.append(m)
    grand = sum(overall) / len(overall) if overall else 0
    summary["overall"] = round(grand, 2)
    print(f"{'AVERAGE':>20} | " + " | ".join(f"{summary[c]:>18}" for c in _CRITERIA)
          + f" | {grand:>18.2f}")

    RESULTS.write_text(
        json.dumps({"summary": summary, "results": results}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved detailed results to {RESULTS}")


if __name__ == "__main__":
    asyncio.run(main())
