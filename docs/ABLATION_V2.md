# Validation v2 + Clinical Convention KB (branch feature/convention-kb-mapping)

What changed (all opt-in; default calls reproduce the formal baseline):

| Module | Change |
|---|---|
| `knowledge/clinical_convention_kb.yaml` | ICH E3 / FDA ST&F style defaults for the 9 table families, each with strength and sources. Needs statistician review. |
| `agent/convention_kb.py` | Loader, title-trigger topic matching, default rows / footnotes, SAP-coverage check for footnotes. |
| `agent/validation_v2.py` | Relaxed provenance gate (normalized value literal, repeated quotes allowed), one Gemini review call per target grading claims confirmed / likely / review / reject, verbatim reviewer group labels, token usage logged. |
| `agent/draft_shell_generation.py` | `kb=` and `enhanced=` options: compound arm splitting, semantic Total column, fuzzy row-label binding, [DEFAULT] population / Total / rows / statistics / footnotes, per-timepoint completion rows. |
| `agent/study_profile.py` | Study-level profile: one Gemini call per SAP over lexically selected design / analysis-set / visit sections; extracts display groups, Total label, visits, analysis sets, coding versions; each item must be verbatim in its quoted chunk or it is dropped. |
| `agent/ablation_experiment.py` | A-E arms (E = D + study profile) on the frozen 9 cases, replaying the formal retrieval snapshot and DeepSeek cache; unchanged Gemini judge per arm. |
| `notebooks/33_Validation_v2_KB_Ablation_Colab.ipynb` | Colab runner for the ablation. |

Design notes
- Profile items render as [CANDIDATE] (study fact with page evidence, still unconfirmed). KB rows marked `from_profile` expand into one row per profile item; `stub_header` gives the first-column header per topic.
- KB matching order: same-family title trigger > cross-family title trigger (preset rows without SAP evidence are then dropped) > sole family entry. `exclude_preset` removes preset rows that do not fit a topic (e.g. oncology reasons in disposition).
- Judge budget is per run: `prepare_judge_cache` sets the cap to existing attempts + `NEW_JUDGE_BUDGET` and logs each run in `Ablation_Budget.json`.
- Retrieval, matching and extraction are held fixed so arm differences come only from validation and adaptation.
- The reviewer never sees templates, the KB, references or shells. Default reviewer model is `gemini-3.6-flash`, different from the judge (`gemini-3.8-flash`), but same family: report this as a limitation.
- Every KB default is recorded in `Adaptation_Audit.json` (`convention_kb.defaults_used`) and shown with a [DEFAULT] marker in the DOCX.
- Known limitation: comparison rows (HR, p-value, differences) render under each group column because Shell Spec v3.0 comparison columns are not mapped yet.
- Enhanced mapping routes descriptive SAP sentences ("mean, SD, median ...", "number and proportion of ...", "each safety event") to statistics instead of rows, and the "Additional candidate rows" block no longer repeats KB rows.
- Study profile v2 prompt: descriptive arm names over bare identifiers, full visit designations, contextual quotes, defined analysis sets only; post-processing drops abbreviation duplicates (FAS1 vs Full Analysis Set 1) and prefixes bare visit numbers from the preceding visit word (raw label kept).
- Judge variance: `RepeatJudge` re-judges only the shell comparison in a fresh cache directory (same cached reference), `repeat_stats` reports mean / min-max / SD per arm and per-case range (`Report/Judge_Repeat_Summary.md`).
- Gemini caps (reviewer, profile) count new attempts in the current run only; cached responses are never counted. Profile quotes are checked layout-insensitively (case, dashes, quotes, whitespace and line-break hyphenation), still character-verbatim; elided quotes need every part.

## End-to-end round (notebook 34)
- Diagnosis (formal run, 9 cases): of 72 reference requirements, 23 were extracted, 38 were in the passages the extractor saw but missed, 8 were never retrieved, 3 came from the title. Extraction, not retrieval, is the ceiling.
- `agent/extraction_v2.py`: same DeepSeek call and output contract, new instructions: study-wide presentation rules whose stated scope covers the table (column structure, statistics lists, rounding, CI method, pooling) as `explicitly_applicable_study_rule`, prose row categories one claim each, conditional rules as `uncertain`.
- Footnotes (enhanced mode): one note per SAP sentence (`sentence_of` expands the verbatim quote to its sentence) instead of concatenated fragments; KB `global_footnotes` add N / n / Events abbreviation notes with the population name.
- `agent/e2e_experiment.py` + `notebooks/34_E2E_Full_Pipeline_Colab.ipynb`: fresh BGE retrieval, fresh DeepSeek calls in a new cache directory, validation v2, study profile, KB, judge with 2 repeat judgings. Judge reference extraction is reused from the formal cache when found (agent-independent).
- Colab paths: notebooks look in `Colab Notebooks/agent/ultra` first, then `final presentation`; outputs go to `ultra/`.

## A+B round
- A: `parse_schedule` reads a schedule-of-events header ("Visit S1 1 2 ... Visit Day -45 to -16 0 1 ...") deterministically into "Visit 4 (Day 14)" style visits (verbatim header as quote; screening and undated visits left out); it replaces prose visits when found. Profile prompt v3: dosing regimens become groups when no arm names exist.
- B: a target-specific CI (or a CI named in the title) gets its own "95% CI" sub-column under each group (`config.ci_subcolumn`, renderer); event counts named in the SAP add the E sub-column for coded-term tables. Wide tables use a 2 pt smaller table font. Study-wide CI rules do not add CI columns.
- Finding: RESP30X arm names (RESP301tds etc.) and its visit schedule are not in the SAP body text (only in the shells / an unextracted table), so they cannot be recovered from evidence.
