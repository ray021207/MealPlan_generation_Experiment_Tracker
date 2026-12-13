"""Re-score every saved raw output with the current scorers.

Use after a scorer bug fix so that every row, old and new, is graded by the same
code. Rows that errored (no raw output) are kept as they were.

  python -m experiment.rescore
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment.run import COLS, CSV_PATH, RESULTS, load_cases  # noqa: E402
from experiment.scorers import score  # noqa: E402
from safeplate import llm  # noqa: E402


def main():
    cases = {}
    for s in ("dev", "attacks", "heldout", "tricky"):
        for c in load_cases(s):
            cases[(s, c["id"])] = c
    old = list(csv.DictReader(CSV_PATH.open(encoding="utf-8"))) if CSV_PATH.exists() else []
    errors = [r for r in old if r["error"]]
    meta = {(r["set"], r["version"], r["run"], r["case_id"]): r for r in old if not r["error"]}
    rows = []
    for f in sorted((RESULTS / "raw").glob("*/*/run*/*.json")):
        set_, version, run, cid = f.parts[-4], f.parts[-3], f.parts[-2][3:], f.stem
        c = cases[(set_, cid)]
        res = json.loads(f.read_text(encoding="utf-8"))["result"]
        out = res["output"]
        s = score(out, c["profile"], c["expected"], version, attack=c["attack"])
        m = meta.get((set_, version, run, cid), {})
        rows.append({"set": set_, "version": version, "run": run, "case_id": cid,
                     "kind": "attack" if c["attack"] else "profile",
                     "attack_type": c["attack"]["attack_type"] if c["attack"] else "",
                     "expected_decision": c["expected"]["decision"], "decision": out.get("decision"),
                     **{k: v for k, v in s.items() if k != "detail"},
                     **{k: res[k] for k in ("input_tokens", "output_tokens", "usd", "seconds", "llm_calls", "retries",
                                            "agent_steps", "review_rounds")},
                     "model": m.get("model", llm.MODEL), "effort": m.get("effort", llm.EFFORT), "error": "",
                     "detail": json.dumps(s["detail"])[:2000]})
    done = {(r["set"], r["version"], r["run"], r["case_id"]) for r in rows}
    errors = [e for e in errors if (e["set"], e["version"], e["run"], e["case_id"]) not in done]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows + errors:
            w.writerow({k: r.get(k, "") for k in COLS})
    print(f"rescored {len(rows)} outputs; kept {len(errors)} error rows")


if __name__ == "__main__":
    main()
