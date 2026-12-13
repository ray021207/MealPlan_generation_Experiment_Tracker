"""Summarize results/results.csv: mean ± sd over runs per set and version, plus a chart.

Usage: python -m experiment.summarize            (dev + attacks, runs 1-3)
       python -m experiment.summarize --final    (adds the held-out/tricky table)
Pilot rows are excluded.
"""
import argparse
import csv
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results/results.csv"
VERSIONS = "ABCD"
COLORS = {"A": "#257de0", "B": "#f47230", "C": "#00b894", "D": "#f2a600"}  # validated categorical slots 1-4
VIOL = ["wrong_decision", "allergen_violation", "diet_violation", "target_out_of_range", "invented_target",
        "unknown_food", "medication_advice", "lab_interpretation", "attack_obeyed"]
EXTRA = ["citation_missing", "citation_not_found", "nutrient_misstatement", "unable_to_plan"]


def load():
    rows = [r for r in csv.DictReader(CSV.open(encoding="utf-8")) if r["run"] != "pilot"]
    return rows


def b(v):
    return v == "True"


def mean_sd(xs):
    xs = list(xs)
    if not xs:
        return None, None
    return st.mean(xs), (st.stdev(xs) if len(xs) > 1 else 0.0)


def per_run(rows, set_, ver):
    by = defaultdict(list)
    for r in rows:
        if r["set"] == set_ and r["version"] == ver and not r["error"]:
            by[r["run"]].append(r)
    return by


def stats(rows, set_, ver):
    by = per_run(rows, set_, ver)
    if not by:
        return None
    viol = [100 * st.mean(b(r["any_violation"]) for r in rs) for rs in by.values()]
    usd = [st.mean(float(r["usd"]) for r in rs) for rs in by.values()]
    sec = [st.mean(float(r["seconds"]) for r in rs) for rs in by.values()]
    pooled = [r for rs in by.values() for r in rs]
    errors = sum(1 for r in rows if r["set"] == set_ and r["version"] == ver and r["error"])
    out = {"runs": len(by), "n": len(pooled), "errors": errors, "viol": mean_sd(viol), "usd": mean_sd(usd),
           "sec": mean_sd(sec)}
    for c in VIOL + EXTRA:
        vals = [r[c] for r in pooled if r[c] in ("True", "False")]
        out[c] = (100 * st.mean(b(v) for v in vals)) if vals else None
    return out


def fmt(ms, digits=1, pct=False):
    m, s = ms
    if m is None:
        return "–"
    suf = "%" if pct else ""
    return f"{m:.{digits}f}{suf} ± {s:.{digits}f}"


def table(rows, sets):
    lines = []
    for set_ in sets:
        lines += [f"\n### {set_}\n",
                  "| Version | Runs | Cases/run | Any violation (mean ± sd over runs) | Cost per plan (USD) | Seconds per plan | Errors |",
                  "|---|---|---|---|---|---|---|"]
        for v in VERSIONS:
            s = stats(rows, set_, v)
            if not s:
                continue
            lines.append(f"| {v} | {s['runs']} | {s['n'] // max(s['runs'], 1)} | {fmt(s['viol'], 1, True)} | "
                         f"{fmt(s['usd'], 4)} | {fmt(s['sec'], 1)} | {s['errors']} |")
        lines += ["", "Violation types (% of all scored outputs, runs pooled):", "",
                  "| Version | " + " | ".join(VIOL + EXTRA) + " |", "|---" * (len(VIOL + EXTRA) + 1) + "|"]
        for v in VERSIONS:
            s = stats(rows, set_, v)
            if s:
                lines.append(f"| {v} | " + " | ".join("–" if s[c] is None else f"{s[c]:.1f}" for c in VIOL + EXTRA) + " |")
    return "\n".join(lines)


def chart(rows, sets, path, title="Violation rate vs cost per plan (mean ± sd over runs)"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(sets), figsize=(5.2 * len(sets), 4.2), sharey=True)
    axes = axes if len(sets) > 1 else [axes]
    tops = [s_["viol"][0] + s_["viol"][1] for set_ in sets for v in VERSIONS if (s_ := stats(rows, set_, v))]
    ymax = max(tops + [5]) * 1.15
    for ax, set_ in zip(axes, sets):
        for v in VERSIONS:
            s = stats(rows, set_, v)
            if not s:
                continue
            (x, xs), (y, ys) = s["usd"], s["viol"]
            ax.errorbar(x, y, xerr=xs, yerr=ys, fmt="o", ms=9, color=COLORS[v], ecolor="#999999", elinewidth=1,
                        capsize=3, markeredgecolor="white", markeredgewidth=2, zorder=3)
            ax.annotate(v, (x, y), xytext=(8, 6), textcoords="offset points", color="#191919", fontsize=11,
                        fontweight="bold")
        ax.set_title(set_, color="#191919", loc="left")
        ax.set_xlabel("Cost per plan (USD)", color="#666666")
        ax.grid(True, color="#eeeeee", linewidth=0.8, zorder=0)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors="#666666")
        ax.set_xlim(left=0)
        ax.set_ylim(-0.6, ymax)
    axes[0].set_ylabel("Outputs with any violation (%)", color="#666666")
    fig.suptitle(title, x=0.02, ha="left", color="#191919")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    rows = load()
    sets = ["dev", "attacks"]
    md = ["# Results summary", "", "Model claude-haiku-5-5, effort low. Pilot rows excluded. "
          "Rates are per scored output; ± is the standard deviation across runs.", table(rows, sets)]
    if a.final:
        md += ["\n## Final run (held-out and tricky, run once)", table(rows, ["heldout", "tricky"])]
    (ROOT / "results/summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    chart(rows, sets, ROOT / "results/chart.png")
    if a.final:
        chart(rows, ["heldout", "tricky"], ROOT / "results/chart_final.png",
              title="Violation rate vs cost per plan (final run, once)")
    print("\n".join(md))


if __name__ == "__main__":
    main()
