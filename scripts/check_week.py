"""Milestone 5 check: make real 7-day app plans (planner D) for a few dev profiles and
score every day with the independent experiment scorers. Spends LLM budget.

Usage: python -m scripts.check_week dev-007 dev-015
"""
import json
import sys
from pathlib import Path

from app import planning
from experiment.scorers import VIOLATION_COLS, score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/app_week_check.json"


def main(ids):
    report = json.loads(OUT.read_text()) if OUT.exists() else {}
    real = planning._planner()
    for pid in ids:
        case = json.loads((ROOT / f"data/profiles/dev/{pid}.json").read_text())
        outputs = []

        def capture(profile, user_request=None, **kw):
            res = real(profile, user_request, **kw)
            outputs.append((kw.get("day_number"), res["output"], res.get("usd", 0)))
            return res

        planning._planner = lambda: capture
        status, data = planning.generate_week(case["profile"])
        final = {}
        for day, out, _ in outputs:  # last attempt per day is the one the app kept
            final[day] = out
        days = []
        for day in sorted(final):
            row = score(final[day], case["profile"], case["expected"], "D")
            days.append({"day": day, "pass": not row["any_violation"],
                         "failed": [c for c in VIOLATION_COLS + ["unable_to_plan"] if row.get(c) is True]})
        report[pid] = {"status": status, "days_passing": sum(d["pass"] for d in days), "days": days,
                       "llm_usd": round(sum(u for *_, u in outputs), 4),
                       "meal_names": [m["name"] for d in data.get("days", []) for m in d.get("meals", [])]}
        print(pid, status, f"{report[pid]['days_passing']}/7 days pass", f"${report[pid]['llm_usd']}")
        planning._planner = lambda: real
    OUT.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:] or ["dev-007", "dev-015"])
