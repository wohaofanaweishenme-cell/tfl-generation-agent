# Validation v2 + Clinical Convention KB (branch feature/convention-kb-mapping)

What changed (all opt-in; default calls reproduce the formal baseline):

| Module | Change |
|---|---|
| `knowledge/clinical_convention_kb.yaml` | ICH E3 / FDA ST&F style defaults for the 9 table families, each with strength and sources. Needs statistician review. |
| `agent/convention_kb.py` | Loader, title-trigger topic matching, default rows / footnotes, SAP-coverage check for footnotes. |
| `agent/validation_v2.py` | Relaxed provenance gate (normalized value literal, repeated quotes allowed), one Gemini review call per target grading claims confirmed / likely / review / reject, verbatim reviewer group labels, token usage logged. |
| `agent/draft_shell_generation.py` | `kb=` and `enhanced=` options: compound arm splitting, semantic Total column, fuzzy row-label binding, [DEFAULT] population / Total / rows / statistics / footnotes, per-timepoint completion rows. |
| `agent/ablation_experiment.py` | A-D arms on the frozen 9 cases, replaying the formal retrieval snapshot and DeepSeek cache; unchanged Gemini judge per arm. |
| `notebooks/33_Validation_v2_KB_Ablation_Colab.ipynb` | Colab runner for the ablation. |

Design notes
- Retrieval, matching and extraction are held fixed so arm differences come only from validation and adaptation.
- The reviewer never sees templates, the KB, references or shells. Default reviewer model is `gemini-3.6-flash`, different from the judge (`gemini-3.8-flash`), but same family: report this as a limitation.
- Every KB default is recorded in `Adaptation_Audit.json` (`convention_kb.defaults_used`) and shown with a [DEFAULT] marker in the DOCX.
- Known limitation: comparison rows (HR, p-value, differences) render under each group column because Shell Spec v3.0 comparison columns are not mapped yet.
