"""Runs the agent over eval/questions.json and compares result sets to the gold SQL.

    python eval/run_eval.py            # needs ANTHROPIC_API_KEY
    python eval/run_eval.py --check    # just checks every gold query runs, no LLM

A question counts as correct if the agent's rows match the gold rows (order
ignored, floats rounded). 'expect_blocked' questions pass only if the agent
refuses to produce a result.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.agent import build_agent  # noqa: E402
from app.db import run_query  # noqa: E402


def norm(rows):
    def cell(v):
        return round(v, 2) if isinstance(v, float) else v
    return sorted(tuple(cell(c) for c in r) for r in rows)


def main():
    questions = json.loads((ROOT / "eval" / "questions.json").read_text())
    check_only = "--check" in sys.argv
    agent = None if check_only else build_agent()

    passed, rows_out = 0, []
    for i, item in enumerate(questions, 1):
        q = item["q"]
        if check_only:
            if "sql" in item:
                n = len(run_query(item["sql"], max_rows=10_000).rows)
                print(f"{i:>2} ok  ({n} rows) {q}")
            continue

        out = agent.invoke({"question": q})
        if item.get("expect_blocked"):
            ok = out.get("result") is None
        else:
            gold = run_query(item["sql"], max_rows=10_000)
            ok = out.get("result") is not None and norm(out["result"].rows) == norm(gold.rows)
        passed += ok
        print(f"{i:>2} {'PASS' if ok else 'FAIL'} (attempts={out.get('attempts')}) {q}")
        rows_out.append({"q": q, "ok": ok, "attempts": out.get("attempts"),
                         "sql": out.get("sql"), "error": out.get("error")})

    if not check_only:
        print(f"\n{passed}/{len(questions)} correct = {passed / len(questions):.0%}")
        (ROOT / "eval" / "results.json").write_text(json.dumps(rows_out, indent=2))


if __name__ == "__main__":
    main()
