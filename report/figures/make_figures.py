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

INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": "Inter",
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
    for ext in ("png",):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def style_axis(ax, ymax=100):
    ax.set_ylim(0, ymax)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


# Figure 1 (fig_pipeline.png) is drawn in pipeline.html and rendered with Playwright at 3x.


# ---------------------------------------------------------------- Figure 2
def fig_per_case():
    """Strict (solid, mean of 3 judgings, dots = single judgings) and partial credit (hatched) per scored table."""
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    rows = [r for r in read("heldout_judge_repeats.csv") if r["arm"] == "E" and r["scored"] == "yes"]
    test_cases = ["14.2.2.1", "14.2.3.1", "14.3.1.1", "14.3.2.1", "14.3.6.1"]
    test_lab = {"14.2.2.1": "14.2.2.1\nORR / CBR", "14.2.3.1": "14.2.3.1\nPFS", "14.3.1.1": "14.3.1.1\nAE overview",
                "14.3.2.1": "14.3.2.1\nHematology", "14.3.6.1": "14.3.6.1\nExposure"}
    test = []
    for c in test_cases:
        st = [float(r["strict_pct"]) for r in rows if r["case"] == c]
        pa = [float(r["partial_pct"]) for r in rows if r["case"] == c]
        test.append((test_lab[c], st, sum(pa) / len(pa)))
    dev_lab = {"5": "RV546\nT5", "14": "RV546\nT14", "16": "RV546\nT16", "14.3.2.1.2": "RESP30X\n14.3.2.1.2",
               "15.1.1": "B3461058\n15.1.1", "15.1.2-FAS1-2": "B3461058\n15.1.2", "15.2.1": "B3461058\n15.2.1"}
    dev = []
    for r in read("dev_per_case.csv"):
        if r["scored"] != "yes":
            continue
        st = [float(r[k]) for k in ("E_strict_main_pct", "E_strict_repeat1_pct", "E_strict_repeat2_pct")]
        dev.append((dev_lab[r["case"]], st, float(r["E_partial_mean3_pct"])))

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [5, 7]})
    w = 0.38
    for ax, data, title in ((axes[0], test, "(a) Held-out test set (RP6530-2101)"),
                            (axes[1], dev, "(b) Development set")):
        for i, (lab, st, pa) in enumerate(data):
            m = sum(st) / len(st)
            ax.bar(i - w / 2, m, w * 0.92, color=BLUE)
            ax.scatter([i - w / 2] * len(st), st, s=8, color=INK, zorder=3, linewidths=0)
            ax.bar(i + w / 2, pa, w * 0.92, color="white", edgecolor=BLUE, hatch="////", linewidth=0.9)
            ax.text(i - w / 2, max(st) + 2, f"{m:.0f}", ha="center", fontsize=5.8, color=INK)
            ax.text(i + w / 2, pa + 2, f"{pa:.0f}", ha="center", fontsize=5.8, color=INK)
        ax.set_xticks(range(len(data)))
        ax.set_xticklabels([d[0] for d in data], fontsize=5.8)
        style_axis(ax, 105)
        ax.set_title(title, fontsize=7.5, loc="left", color=INK)
    axes[0].set_ylabel("Shell coverage (%)")
    axes[1].legend(handles=[Patch(fc=BLUE, label="strict (mean of 3 judgings)"),
                            Line2D([], [], marker="o", ls="", ms=3, color=INK, label="single judging"),
                            Patch(fc="white", ec=BLUE, hatch="////", label="partial credit (mean)")],
                   loc="upper right", fontsize=6, ncol=1)
    fig.tight_layout()
    save(fig, "fig_results_per_case")


# ---------------------------------------------------------------- Figure 3
def fig_kind():
    ho = {r["kind"]: r for r in read("heldout_per_kind.csv") if r["subset"] == "all_scored"}
    dv = {r["kind"]: r for r in read("dev_per_kind.csv")}
    kinds = ["column", "row", "statistic", "population", "footnote"]
    fig, ax = plt.subplots(figsize=(4.6, 2.1))
    w = 0.36
    for j, (name, col, vals) in enumerate([
            ("Held-out test", BLUE, [float(ho[k]["E_strict_pct"]) for k in kinds]),
            ("Development", "#00b894", [float(dv[k]["E_strict_pct"]) for k in kinds])]):
        xs = [i + (j - 0.5) * w for i in range(len(kinds))]
        ax.bar(xs, vals, w * 0.92, color=col, label=name)
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:.0f}", ha="center", fontsize=6, color=INK)
    ax.set_xticks(range(len(kinds)))
    ax.set_xticklabels([f"{k}\n(test n={ho[k]['E_elements']})" for k in kinds], fontsize=6.4)
    ax.set_ylabel("Strict coverage (%)")
    style_axis(ax, 100)
    ax.legend(loc="upper right", fontsize=6.3, ncol=2)
    fig.tight_layout()
    save(fig, "fig_results_by_kind")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_per_case()
    fig_kind()
    print("written to", OUT)
