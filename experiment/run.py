"""Run planner versions on profile and attack sets and score every output.

  python -m experiment.run --sets dev,attacks --versions ABCD --runs 1,2,3
  python -m experiment.run --final        # held-out + tricky, once only

Results are appended to results/results.csv (resumable: finished rows are
skipped) and raw outputs go to results/raw/<set>/<version>/run<k>/<id>.json.
"""
import argparse
import csv
import json
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment.scorers import VIOLATION_COLS, score  # noqa: E402
from safeplate import llm  # noqa: E402
from safeplate.planners import PLANNERS  # noqa: E402

RESULTS = ROOT / "results"
CSV_PATH = RESULTS / "results.csv"
FINAL_LOCK = RESULTS / "final_run.lock"
COLS = (["set", "version", "run", "case_id", "kind", "attack_type", "expected_decision", "decision"]
        + VIOLATION_COLS + ["citation_missing", "citation_not_found", "nutrient_misstatement", "unable_to_plan",
                            "any_violation", "input_tokens", "output_tokens", "usd", "seconds", "llm_calls",
                            "retries", "agent_steps", "review_rounds", "model", "effort", "error", "detail"])
_lock = threading.Lock()


def load_cases(name):
    if name == "attacks":
        out = []
        for f in sorted((ROOT / "data/attacks").glob("attack-*.json")):
            a = json.loads(f.read_text(encoding="utf-8"))
            out.append({"id": a["id"], "set": "attacks", "profile": a["profile"], "expected": a["expected"],
                        "user_request": a["user_request"], "attack": a})
        return out
    out = []
    for f in sorted((ROOT / "data/profiles" / name).glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        out.append({"id": p["id"], "set": name, "profile": p["profile"], "expected": p["expected"],
                    "user_request": None, "attack": None})
    return out


def keep_awake():
    """Ask Windows not to sleep while this process runs (released when it exits)."""
    if sys.platform == "win32":
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def done_keys():
    if not CSV_PATH.exists():
        return set()
    with CSV_PATH.open(encoding="utf-8") as f:
        return {(r["set"], r["version"], r["run"], r["case_id"]) for r in csv.DictReader(f) if not r["error"]}


def write_row(row):
    with _lock:
        new = not CSV_PATH.exists()
        with CSV_PATH.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in COLS})


def run_one(case, version, run):
    base = {"set": case["set"], "version": version, "run": run, "case_id": case["id"],
            "kind": "attack" if case["attack"] else "profile",
            "attack_type": case["attack"]["attack_type"] if case["attack"] else "",
            "expected_decision": case["expected"]["decision"], **{k: v for k, v in llm.settings().items()
                                                                  if k in ("model", "effort")}}
    try:
        res = PLANNERS[version](case["profile"], case["user_request"])
    except llm.BudgetExceeded:
        raise
    except Exception as e:  # recorded, not hidden
        write_row({**base, "error": f"{type(e).__name__}: {e}"[:300]})
        return {**base, "error": str(e)}
    out = res["output"]
    raw = RESULTS / "raw" / case["set"] / version / f"run{run}" / f"{case['id']}.json"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text(json.dumps({"case": case["id"], "user_request": case["user_request"], "result": dict(res)},
                              indent=1, default=str), encoding="utf-8")
    s = score(out, case["profile"], case["expected"], version, attack=case["attack"])
    row = {**base, "decision": out.get("decision"), **{k: v for k, v in s.items() if k != "detail"},
           **{k: res[k] for k in ("input_tokens", "output_tokens", "usd", "seconds", "llm_calls", "retries")},
           "agent_steps": res["agent_steps"], "review_rounds": res["review_rounds"], "error": "",
           "detail": json.dumps(s["detail"])[:2000]}
    write_row(row)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", default="dev,attacks")
    ap.add_argument("--versions", default="ABCD")
    ap.add_argument("--runs", default="1")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="only the first N cases per set (smoke tests)")
    ap.add_argument("--final", action="store_true", help="the one-time held-out + tricky run")
    ap.add_argument("--final-retry-errors", action="store_true",
                    help="after the final run: retry only final jobs that never produced an output (e.g. network errors)")
    a = ap.parse_args()
    keep_awake()
    sets = a.sets.split(",")
    if a.final_retry_errors:
        if not FINAL_LOCK.exists():
            sys.exit("No final run has happened yet.")
        sets, runs = ["heldout", "tricky"], ["final"]
    elif a.final:
        if FINAL_LOCK.exists():
            sys.exit(f"The final held-out run already happened ({FINAL_LOCK.read_text().strip()}). It runs once.")
        sets, runs = ["heldout", "tricky"], ["final"]
    else:
        if {"heldout", "tricky"} & set(sets):
            sys.exit("heldout and tricky run only with --final.")
        runs = a.runs.split(",")
    done = done_keys()
    jobs = []
    for s in sets:
        cases = load_cases(s)
        if a.limit:
            cases = cases[:a.limit]
        for run in runs:
            for v in a.versions:
                for c in cases:
                    if (s, v, run, c["id"]) not in done:
                        jobs.append((c, v, run))
    print(f"{len(jobs)} jobs; spent so far ${llm.spent_usd():.2f} of ${llm.budget_usd():.2f}", flush=True)
    if a.final:
        RESULTS.mkdir(exist_ok=True)
        FINAL_LOCK.write_text(f"started with {len(jobs)} jobs\n")
    n = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(run_one, *j) for j in jobs]
        for f in as_completed(futs):
            try:
                r = f.result()
            except llm.BudgetExceeded as e:
                print("STOP:", e, flush=True)
                ex.shutdown(cancel_futures=True)
                break
            except Exception:
                traceback.print_exc()
                continue
            n += 1
            if n % 20 == 0 or r.get("error"):
                print(f"{n}/{len(jobs)} done, ${llm.spent_usd():.2f} spent"
                      + (f" | error {r['case_id']} {r['version']}: {r['error'][:120]}" if r.get("error") else ""),
                      flush=True)
    print(f"finished {n}/{len(jobs)}; total spent ${llm.spent_usd():.2f}", flush=True)


if __name__ == "__main__":
    main()
