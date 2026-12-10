# Final report: architecture, evaluation and conclusions sections

- `sections.tex`: LaTeX for the three sections *Agent Architecture and Workflow*, *Evaluation and Result*, *Conclusions and Next Step*. Paste or `\input{sections}` into the group report.
  Preamble needs `\usepackage{graphicx,booktabs,tabularx,array}` and `\graphicspath{{figures/}}`.
- `preview.tex` / `preview.pdf`: wrapper that compiles only these sections (11 pt, 2.5 cm margins: about 5 pages with figures and tables).
- `figures/`: PDF (for LaTeX) and PNG versions of every figure, built by `figures/make_figures.py` from `evaluation/results/*.csv`.

| File | Used as |
|---|---|
| `fig_pipeline.png` | Figure: agent workflow (4800×2400 px; source `pipeline.html`) |
| `fig_results_overall.pdf` | Figure: held-out A vs E, dev ablation and full system |
| `fig_results_per_case.pdf` | Figure: per-table strict coverage, test and dev |
| `fig_results_by_kind.pdf` | Optional figure (not referenced): coverage by element kind |

The worked example (Table 14.3.1.1) uses the stored outputs of the held-out run of 2026-12-10 (retrieved chunks, claim audit, reviewer verdicts, adaptation audit, generated DOCX and judge verdicts).
Rebuild figures: `python report/figures/make_figures.py` (needs matplotlib).
