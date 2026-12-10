"""Build the report figures from the committed evaluation CSVs.

Run from the repository root:  python report/figures/make_figures.py
Needs matplotlib only. Every number is read from evaluation/results/*.csv.
"""
import csv
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "evaluation" / "results"
OUT = Path(__file__).resolve().parent

BLUE = "#257de0"    # E full system
ORANGE = "#f47230"  # A baseline
INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.edgecolor": INK2,
    "axes.labelcolor": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
})


def read(name):
    with open(RES / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(fig, stem):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def style_axis(ax, ymax=100):
    ax.set_ylim(0, ymax)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


# Figure 1 (fig_pipeline.png) is drawn in pipeline.html and rendered with Playwright at 3x.


# ---------------------------------------------------------------- Figure 2
def fig_overall():
    rep = {(r["subset"], r["arm"]): r for r in read("heldout_repeat_summary.csv")}
    abl = {r["arm"]: r for r in read("dev_ablation.csv")}
    summ = read("summary_metrics.csv")
    dev_full = {r["metric"]: float(r["value_pct"]) for r in summ
                if r["split"] == "dev" and r["arm"] == "E_full_system" and r["value_pct"].replace(".", "").isdigit()}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.6), gridspec_kw={"width_ratios": [1.15, 1]})
    groups = [("all_7_cases", "Test: all scored\n(5 tables)"), ("never_targeted_5_cases", "Test: never-targeted\n(4 tables)")]
    w = 0.18
    for gi, (key, label) in enumerate(groups):
        for k, (metric, sd, off) in enumerate([("strict_mean_pct", "strict_sd_pct", -1.5), ("partial_mean_pct", "partial_sd_pct", 0.5)]):
            for arm, col, d in (("A", ORANGE, 0), ("E", BLUE, 1)):
                r = rep[(key, arm)]
                x = gi + (off + d) * w + (0.04 if k else 0)
                v = float(r[metric])
                hatch = None if metric.startswith("strict") else "////"
                ax1.bar(x, v, w * 0.95, color=col if hatch is None else "white", edgecolor=col, hatch=hatch,
                        linewidth=1.0, yerr=float(r[sd]), error_kw=dict(lw=0.7, capsize=2, ecolor=INK2))
                ax1.text(x, v + float(r[sd]) + 1.5, f"{v:.1f}", ha="center", va="bottom", fontsize=6.2, color=INK)
    ax1.set_xticks(range(len(groups)))
    ax1.set_xticklabels([g[1] for g in groups])
    ax1.set_ylabel("Shell coverage (%)")
    style_axis(ax1, 75)
    from matplotlib.patches import Patch
    ax1.legend(handles=[Patch(fc=ORANGE, ec=ORANGE, label="A baseline, strict"),
                        Patch(fc=BLUE, ec=BLUE, label="E full system, strict"),
                        Patch(fc="white", ec=INK2, hatch="////", label="partial credit")],
               loc="upper left", fontsize=6.3, ncol=1)
    ax1.set_title("(a) Held-out test (RP6530-2101), mean of 3 judgings ± SD", fontsize=7.5, loc="left", color=INK)

    arms = ["A", "B", "C", "D", "E"]
    xs = range(len(arms))
    vals = [float(abl[a]["strict_mean"]) for a in arms]
    sds = [float(abl[a]["strict_sd"]) for a in arms]
    cols = [ORANGE, "#9c9c9c", "#9c9c9c", "#9c9c9c", BLUE]
    ax2.bar(xs, vals, 0.55, color=cols, yerr=sds, error_kw=dict(lw=0.7, capsize=2, ecolor=INK2))
    for x, v, s in zip(xs, vals, sds):
        ax2.text(x, v + s + 1.5, f"{v:.1f}", ha="center", fontsize=6.2, color=INK)
    full = dev_full["shell_strict_coverage_mean"]
    ax2.bar(5.2, full, 0.55, color=BLUE, yerr=dev_full["shell_strict_coverage_sd"],
            error_kw=dict(lw=0.7, capsize=2, ecolor=INK2))
    ax2.text(5.2, full + dev_full["shell_strict_coverage_sd"] + 1.5, f"{full:.1f}", ha="center", fontsize=6.2, color=INK)
    ax2.axvline(4.6, color=GRID, lw=0.8)
    ax2.set_xticks(list(xs) + [5.2])
    ax2.set_xticklabels(["A\nbase", "B\n+review", "C\n+KB", "D\n+rev+KB", "E\n+profile", "E full\nsystem"], fontsize=6.4)
    style_axis(ax2, 75)
    ax2.set_title("(b) Dev set (9 tables, 7 scored), strict, 3 judgings", fontsize=7.5, loc="left", color=INK)
    ax2.text(2, 68, "component ablation\n(fixed retrieval + extraction)", ha="center", fontsize=6, color=INK2)
    ax2.text(5.2, 68, "end to end", ha="center", fontsize=6, color=INK2)
    fig.tight_layout()
    save(fig, "fig_results_overall")


# ---------------------------------------------------------------- Figure 3
def fig_per_case():
    rows = read("heldout_judge_repeats.csv")
    cases = ["14.2.2.1", "14.2.3.1", "14.3.1.1", "14.3.2.1", "14.3.6.1"]
    short = {"14.2.2.1": "14.2.2.1\nORR/CBR", "14.2.3.1": "14.2.3.1\nPFS", "14.3.1.1": "14.3.1.1\nAE",
             "14.3.2.1": "14.3.2.1\nHemat.", "14.3.6.1": "14.3.6.1\nExpos."}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.5), gridspec_kw={"width_ratios": [1, 1.3]})
    w = 0.36
    for i, c in enumerate(cases):
        for arm, col, d in (("A", ORANGE, -w / 2), ("E", BLUE, w / 2)):
            v = [float(r["strict_pct"]) for r in rows if r["case"] == c and r["arm"] == arm]
            m = sum(v) / len(v)
            ax1.bar(i + d, m, w * 0.92, color=col, label=None)
            ax1.scatter([i + d] * len(v), v, s=7, color=INK, zorder=3, linewidths=0)
    ax1.set_xticks(range(len(cases)))
    ax1.set_xticklabels([short[c] for c in cases], fontsize=6.2)
    ax1.set_ylabel("Strict coverage (%)")
    style_axis(ax1, 100)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax1.legend(handles=[Patch(fc=ORANGE, label="A baseline"), Patch(fc=BLUE, label="E full system"),
                        Line2D([], [], marker="o", ls="", ms=3, color=INK, label="single judging")],
               loc="upper left", fontsize=6.2, ncol=3)
    ax1.set_title("(a) Held-out test, per scored table", fontsize=7.5, loc="left", color=INK)

    dev = [r for r in read("dev_per_case.csv") if r["scored"] == "yes"]
    lab = {"5": "RV546\nT5", "14": "RV546\nT14", "16": "RV546\nT16\n", "14.3.2.1.2": "RESP30X\n14.3.2.\n1.2",
           "15.1.1": "B346-\n1058\n15.1.1", "15.1.2-FAS1-2": "B346-\n1058\n15.1.2", "15.2.1": "B346-\n1058\n15.2.1"}
    for i, r in enumerate(dev):
        a = float(r["ablationA_strict_pct"])
        runs = [float(r[k]) for k in ("E_strict_main_pct", "E_strict_repeat1_pct", "E_strict_repeat2_pct")]
        ax2.bar(i - w / 2, a, w * 0.92, color=ORANGE)
        ax2.bar(i + w / 2, sum(runs) / 3, w * 0.92, color=BLUE)
        ax2.scatter([i + w / 2] * 3, runs, s=7, color=INK, zorder=3, linewidths=0)
    ax2.set_xticks(range(len(dev)))
    ax2.set_xticklabels([lab[r["case"]] for r in dev], fontsize=5.9)
    style_axis(ax2, 100)
    ax2.set_title("(b) Dev set, per scored table (A = ablation baseline)", fontsize=7.5, loc="left", color=INK)
    fig.tight_layout()
    save(fig, "fig_results_per_case")


# ---------------------------------------------------------------- Figure 4
def fig_kind():
    ho = {r["kind"]: r for r in read("heldout_per_kind.csv") if r["subset"] == "all_scored"}
    dv = {r["kind"]: r for r in read("dev_per_kind.csv")}
    kinds = ["column", "row", "statistic", "population", "footnote"]
    n = {k: ho[k]["E_elements"] for k in kinds}
    fig, ax = plt.subplots(figsize=(4.6, 2.2))
    w = 0.26
    series = [("Test A", ORANGE, [float(ho[k]["A_strict_pct"]) for k in kinds]),
              ("Test E", BLUE, [float(ho[k]["E_strict_pct"]) for k in kinds]),
              ("Dev E", "#00b894", [float(dv[k]["E_strict_pct"]) for k in kinds])]
    for j, (name, col, vals) in enumerate(series):
        xs = [i + (j - 1) * w for i in range(len(kinds))]
        ax.bar(xs, vals, w * 0.92, color=col, label=name)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:.0f}", ha="center", fontsize=5.8, color=INK)
    ax.set_xticks(range(len(kinds)))
    ax.set_xticklabels([f"{k}\n(test n={n[k]})" for k in kinds], fontsize=6.4)
    ax.set_ylabel("Strict coverage (%)")
    style_axis(ax, 100)
    ax.legend(loc="upper right", fontsize=6.3, ncol=3)
    fig.tight_layout()
    save(fig, "fig_results_by_kind")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_overall()
    fig_per_case()
    fig_kind()
    print("written to", OUT)
