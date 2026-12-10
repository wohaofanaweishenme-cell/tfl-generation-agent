# Final report: architecture, evaluation and conclusions sections

- `sections.tex`: LaTeX for the three sections *Agent Architecture and Workflow*, *Evaluation and Result*, *Conclusions and Next Step*. Paste or `\input{sections}` into the group report.
  Preamble needs `\usepackage{graphicx,booktabs,tabularx,array}` and `\graphicspath{{figures/}}`.
- `preview.tex` / `preview.pdf`: wrapper that compiles only these sections (11 pt, 2.5 cm margins: about 5 pages with figures and tables).
- `figures/`: PNG figures (300 dpi; the pipeline at 4800×2400), built by `figures/make_figures.py` from `evaluation/results/*.csv`.

| File | Used as |
|---|---|
| `fig_pipeline.png` | Figure: agent workflow (4800×2400 px; source `pipeline.html`) |
| `fig_results_per_case.png` | Figure: strict and partial coverage per scored table, test and dev |
| `fig_results_by_kind.png` | Figure: strict coverage by reference element kind |

The worked example (Table 14.3.1.1) uses the stored outputs of the held-out run of 2026-12-10 (retrieved chunks, claim audit, reviewer verdicts, adaptation audit, generated DOCX and judge verdicts).
Rebuild figures: `python report/figures/make_figures.py` (needs matplotlib).
