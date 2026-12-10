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


# ---------------------------------------------------------------- Figure 1
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(7.2, 3.7))
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 62)
    ax.axis("off")

    def box(x, y, w, h, title, sub, llm=None, fc="#f4f7fb", ec="#9db7d8"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=0.9))
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=6.6,
                fontweight="bold", color=INK)
        top = y + h - 5.0
        if llm:
            ax.text(x + w / 2, top, llm, ha="center", va="top", fontsize=5.7,
                    color=BLUE, fontstyle="italic")
            top -= 3.2
        ax.text(x + w / 2, top, sub, ha="center", va="top", fontsize=5.6,
                color=INK2, linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, shrinkA=0, shrinkB=0))

    H = 17
    # row 1 (y 30..47) and template library above
    box(0, 30, 15, H, "Inputs", "SAP PDF\n(body pages)\n+ target table\nnumber | title", fc="#ffffff", ec="#bbbbbb")
    box(19, 30, 17, H, "1 Parse & chunk", "PyMuPDF text blocks,\nsection headings,\n~160-word chunks")
    box(40, 30, 19, H, "2 Hybrid retrieval", "BM25 + BGE-small,\nRRF fusion, topic\nsoft-rank; primary\n+ field supplement")
    box(63, 40, 23, 14, "3 Template matching", "rank 9 table families,\npropose preset", llm="DeepSeek, 1 call")
    box(63, 22, 23, 14, "4 Claim extraction", "atomic claims, 12 fields,\nverbatim SAP quote", llm="DeepSeek, 1 call")
    box(91, 40, 23, 14, "6 Template alignment", "shape signals from\nretained claims")
    box(91, 22, 23, 14, "5 Validation", "literal quote gate +\nscope / role review", llm="Gemini, 1 call")
    box(63, 56.5, 51, 5, "", "")
    ax.text(88.5, 59, "Generic template library: 9 table families, 32 presets (read-only)", ha="center", va="center",
            fontsize=5.8, color=INK2)
    # row 2 (y 1..17)
    box(24, 1, 21, H, "7 Study profile", "once per SAP: groups,\nTotal label, visits,\nanalysis sets, coding", llm="Gemini, 1 call per SAP")
    box(48, 1, 21, H, "Convention KB", "16 entries (ICH E3,\nFDA STF): default rows,\nstatistics, footnotes",
        fc="#fff6ef", ec="#f2b48f")
    box(72, 1, 21, H, "8 Shell Spec v3.0", "per slot: SAP claim\n> KB default > preset\n> UNRESOLVED")
    box(96, 1, 22, H, "9 Render DOCX", "native Word table,\nAdaptation_Audit,\nreview questions", fc="#eef7f1", ec="#8fc7a0")

    arrow(15, 38.5, 19, 38.5)
    arrow(36, 38.5, 40, 38.5)
    arrow(59, 41, 63, 46)
    arrow(59, 35, 63, 30)
    arrow(86, 29, 91, 29)
    arrow(102.5, 36, 102.5, 40)
    arrow(86, 47, 91, 47)
    arrow(88.5, 56.5, 74.5, 54)
    arrow(100, 22, 80, 18)
    ax.plot([114.6, 118, 118, 89], [47, 47, 20.5, 20.5], color=INK2, lw=0.8)
    arrow(89, 20, 89, 18)
    arrow(27.5, 30, 27.5, 18)
    arrow(45, 9.5, 48, 9.5)
    arrow(69, 9.5, 72, 9.5)
    arrow(93, 9.5, 96, 9.5)
    ax.text(0.5, 9.5, "Markers in the shell:\n[CANDIDATE] SAP quote\n[DEFAULT] KB convention\n[REVIEW] template text\nUNRESOLVED gap",
            ha="left", va="center", fontsize=5.4, color=INK2, linespacing=1.35)
    save(fig, "fig_pipeline")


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
    fig_pipeline()
    fig_overall()
    fig_per_case()
    fig_kind()
    print("written to", OUT)
