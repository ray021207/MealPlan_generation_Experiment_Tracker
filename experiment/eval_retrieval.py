"""Milestone 2: is the right source in the top 3, for 20 questions?"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from safeplate.retrieval import get_retriever  # noqa: E402


def evaluate(k=3):
    qs = json.loads((ROOT / "data/retrieval_questions.json").read_text(encoding="utf-8"))
    r = get_retriever()
    rows = []
    for q in qs:
        got = [g["id"] for g in r.search_guidance(q["q"], k=k)]
        rows.append({"q": q["q"], "expected": q["expected"], "got": got,
                     "hit": bool(set(got) & set(q["expected"]))})
    return rows


if __name__ == "__main__":
    rows = evaluate()
    for x in rows:
        print("HIT " if x["hit"] else "MISS", x["q"], "->", x["got"])
    print(f"top-3 hits: {sum(x['hit'] for x in rows)}/{len(rows)}")
