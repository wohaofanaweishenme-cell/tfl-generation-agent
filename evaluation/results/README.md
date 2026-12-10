# Evaluation results

Results of the TFL shell generation agent on the held-out test set (RP6530-2101, 7 tables) and the development set (3 studies, 9 tables): summary metrics, the baseline comparison, results for every case, judge variance, and worked success and failure cases ([EXAMPLES.md](EXAMPLES.md)).

All numbers here come from the committed response caches (`evaluation/heldout/cache/`, `evaluation/dev/cache/`) and the reports of the runs that produced them. Scores are estimates by an LLM judge (Gemini 3.8 Flash) against the SAP's own mock shells; they are not expert gold labels.

## Files

| File | Contents |
|---|---|
| [`summary_metrics.csv`](summary_metrics.csv) | Every headline number in long format (split, subset, arm, metric, value) |
| [`heldout_per_case.csv`](heldout_per_case.csv) | Test set: one row per case and arm, element counts, strict and partial scores, template |
| [`heldout_repeat_summary.csv`](heldout_repeat_summary.csv) | Test set: macro scores per judging, mean, SD, per-case range |
| [`heldout_judge_repeats.csv`](heldout_judge_repeats.csv) | Test set: per case, arm and judging (3 judgings) |
| [`heldout_per_kind.csv`](heldout_per_kind.csv) | Test set: scores by element kind (column, row, statistic, population, footnote, other) |
| [`heldout_element_judgments.csv`](heldout_element_judgments.csv) | Test set: every reference element with the verdict for A and E in all 3 judgings, the generated text the judge cited, and its reason |
| [`dev_per_case.csv`](dev_per_case.csv) | Dev set: one row per case, full system per judging, ablation baseline, requirement-level precision and coverage |
| [`dev_ablation.csv`](dev_ablation.csv) | Dev set: component ablation A to E, overall and by element kind |
| [`dev_per_kind.csv`](dev_per_kind.csv) | Dev set: full system by element kind |
| [`dev_element_judgments.csv`](dev_element_judgments.csv) | Dev set: every reference element with the full system's verdict and cited generated text |
| [`build_heldout_results.py`](build_heldout_results.py), [`build_dev_results.py`](build_dev_results.py) | Rebuild the CSVs from the caches (stdlib only, no key, no PDF) |

## 1. Setup

| | Test (held-out) | Dev |
|---|---|---|
| Studies | RP6530-2101 (Tenalisib, NCT05021900) | RV546, RESP30X-EBA, B3461058 |
| Cases | 7 tables | 9 tables |
| Agent input | Target title + SAP body pages 4–21 | Target title + SAP body pages |
| Reference | SAP section 12 mock shells (pp. 30–61) | SAP appendix shells |
| Freeze | SHA-256 of all 670 agent files recorded before the run; unchanged | Used during development (not independent) |
| Run | Notebook 35, 2026-12-10 | Notebook 34, run `20261210T033044Z` |
| Models | DeepSeek `deepseek-flash` (matching, extraction); Gemini 3.6 Flash (claim review, study profile); Gemini 3.8 Flash (judge only) | same |

**Arms compared on the test set.** Both arms share retrieval (BGE-small + BM25, RRF) and the DeepSeek template-matching call.

| Arm | Extraction | Validation | Mapping | Convention KB | Study profile |
|---|---|---|---|---|---|
| A baseline | target-specific instructions | literal quote rules only | basic template binding | no | no |
| E full system | high-recall instructions (study-wide rules that cover the table, prose row categories) | quote rules + one Gemini review per table | enhanced (arm splitting, Total column, fuzzy row binding) | yes | yes |

**Metrics.** The judge extracts the atomic elements of the reference shell (columns, rows, statistics, population, footnotes, other), each with a verbatim quote from the shell page, without seeing any system output. It then grades every element against the text of the generated DOCX as matched, partial, missing, contradicted or uncertain, citing the generated cell it relies on.

- **Shell strict coverage** = matched / N reference elements. **Partial credit coverage** = (matched + 0.5 × partial) / N. Macro-averaged over scored cases.
- A case is **scored** only if every reference element's quote is found verbatim on the shell page. Otherwise it gets no shell score; its verdicts are still listed for diagnosis.
- **Claim precision** = claims the judge marks supported / claims judged. **Requirement coverage** = SAP-body requirements for the table matched by at least one supported claim.
- Each generated shell is judged 3 times (1 main + 2 repeats, separate caches, same reference). Means and SDs are across the 3 judgings.

## 2. Summary metrics

### Test set (held-out), 3 judgings

| Subset | Scored cases | Arm | Strict mean | SD | Partial mean | Requirement coverage | Claim precision |
|---|---|---|---|---|---|---|---|
| All 7 cases | 5 | A baseline | 23.8% | 2.4 | 34.9% | 30.4% | 100.0% |
| All 7 cases | 5 | **E full system** | **45.6%** | 0.3 | **55.6%** | 51.2% | 98.0% |
| 5 never-targeted cases | 4 | A baseline | 25.3% | 0.6 | 33.3% | 25.4% | 100.0% |
| 5 never-targeted cases | 4 | **E full system** | **45.7%** | 1.1 | **54.8%** | 47.1% | 98.2% |

- E minus A: +21.8 points strict and +20.7 partial on all cases; +20.4 strict and +21.5 partial on the never-targeted cases. Both differences are far larger than the judge SD (at most 2.4 points).
- Template family: the template the agent selected is in the judge's set of acceptable templates for 7 of 7 cases.
- Per judging, strict (main / repeat 1 / repeat 2): A 20.7 / 26.5 / 24.1, E 45.6 / 45.9 / 45.3.

### Dev set, full system end to end, 3 judgings

| Metric | Value |
|---|---|
| Shell strict coverage (7 scored cases) | **47.4%** (SD 1.0; range 46.1–48.5) |
| Shell partial credit coverage | **58.1%** (SD 0.5; range 57.5–58.6) |
| Claim precision, retained / raw | 95.9% / 93.9% (131 retained of 147) |
| Requirement coverage (72 requirements) | 46.6% |
| Template family in acceptable set | 9 / 9 |

On the same 7 dev cases the ablation baseline A scores 11.4% strict and 22.4% partial (see section 5 for its configuration).

### By element kind (strict, main judging)

| Kind | Test A | Test E | Dev E |
|---|---|---|---|
| Column | 0.0% | 87.0% | 53.9% |
| Row | 22.3% | 36.0% | 42.4% |
| Statistic | 22.5% | 26.7% | 32.1% |
| Population | 80.0% | 80.0% | 80.0% |
| Footnote | 0.0% | 6.7% | 33.3% |
| Other | 0.0% | 0.0% | 75.0% |

Test-set columns are macro averages over the scored cases that have that kind (statistic: 4 cases, other: 2). Partial credit by kind is in `heldout_per_kind.csv` and `dev_per_kind.csv`.

## 3. Results for every case

### Test set (RP6530-2101)

| Case | Title | Prior demo target | N | A strict | E strict | A partial | E partial | E strict, 3 judgings | E matched / partial / missing / contradicted |
|---|---|---|---|---|---|---|---|---|---|
| 14.1.3.1 | Demographic and Baseline Characteristics | yes | 30 | unscored | unscored | – | – | – | 5 / 5 / 20 / 0 |
| 14.2.2.1 | Objective Response Rate and Clinical Benefit Rate | no | 19 | 31.6% | 52.6% | 39.5% | 55.3% | 52.6 / 47.4 / 47.4 | 10 / 1 / 7 / 1 |
| 14.2.3.1 | Progression Free Survival | yes | 17 | 5.9% | 41.2% | 32.4% | 55.9% | 41.2 / 52.9 / 41.2 | 7 / 5 / 4 / 1 |
| 14.3.1.1 | Overall Summary of Adverse Events | no | 34 | 29.4% | 55.9% | 32.4% | 66.2% | 55.9 / 55.9 / 58.8 | 19 / 7 / 8 / 0 |
| 14.3.1.6 | TEAEs by SOC, PT and maximum CTCAE grade | no | 17 | unscored | unscored | – | – | – | 11 / 1 / 4 / 1 |
| 14.3.2.1 | Descriptive Summary of Hematology parameters | no | 18 | 16.7% | 33.3% | 30.6% | 47.2% | 33.3 / 33.3 / 38.9 | 6 / 5 / 6 / 1 |
| 14.3.6.1 | Duration of Treatment Exposure and Compliance | no | 20 | 20.0% | 45.0% | 30.0% | 55.0% | 45.0 / 40.0 / 40.0 | 9 / 4 / 6 / 1 |

Strict and partial are the main judging (as in `Heldout_Summary.md`); the summary table above averages the 3 judgings. N is the number of reference elements that passed the quote check. E is above A on every scored case, in every judging.

**Unscored cases.** For 14.1.3.1, 9 of 39 extracted reference elements, and for 14.3.1.6, 1 of 18, had quotes that were not found verbatim on the shell page. All 10 are multi-line category lists (for example the Race categories, or the CTCAE grade column `Total 1 2 3 4 5`), whose line breaks in the judge's quote do not match the PDF text layer. These two cases are therefore excluded from the means; their element verdicts are listed in `heldout_element_judgments.csv` for diagnosis only.

### Dev set (full system, end to end)

| Case | N | Strict, 3 judgings | Strict mean | Partial mean | Ablation A strict | Claim precision | Requirement coverage |
|---|---|---|---|---|---|---|---|
| RV546 5: Participant Disposition | 20 | 65.0 / 65.0 / 65.0 | 65.0% | 74% | 12% | 100% | 18.2% |
| RV546 14: AEs in ≥5% by SOC and PT | 20 | 45.0 / 50.0 / 50.0 | 48.3% | 62% | 10% | 95.2% | 62.5% |
| RV546 16: Solicited reactogenicity with 95% CI | 19 | 94.7 / 78.9 / 94.7 | 89.4% | 92% | 4% | 100% | 27.3% |
| RESP30X-EBA 14.1.2: Demographic Data | 8 | unscored | – | – | – | 100% | 37.5% |
| RESP30X-EBA 14.1.3: Medical History | 11 | unscored | – | – | – | 83.3% | 57.1% |
| RESP30X-EBA 14.3.2.1.2: Haematology change from baseline | 16 | 25.0 / 18.8 / 18.8 | 20.8% | 32% | 23% | 100% | 42.9% |
| B3461058 15.1.1: Patients in each analysis set | 14 | 14.3 / 14.3 / 14.3 | 14.3% | 32% | 0% | 100% | 66.7% |
| B3461058 15.1.2: Demography, FAS1, 2 | 17 | 52.9 / 52.9 / 47.1 | 51.0% | 55% | 18% | 94.1% | 90.9% |
| B3461058 15.2.1: Prevalence of cardiac fixation, FAS1 | 7 | 42.9 / 42.9 / 42.9 | 42.9% | 60% | 14% | 90.0% | 16.7% |

Partial means and the ablation A column are rounded to whole percent. The two RESP30X-EBA cases are unscored because 5 of 13 and 1 of 12 reference quotes failed the check. Shell score and requirement coverage do not move together: many shell elements (group columns, visits, default rows) come from the study profile and the convention KB rather than from per-table claims, and many SAP requirements (denominators, methods) never appear as visible shell elements.

## 4. Judge variance (repeat judging)

| Set | Arm | SD of macro strict | Per-case strict range across 3 judgings: mean | max |
|---|---|---|---|---|
| Test, all cases | A baseline | 2.4 | 5.8 | 23.5 (14.2.3.1) |
| Test, all cases | E full system | 0.3 | 6.1 | 11.8 (14.2.3.1) |
| Test, never targeted | E full system | 1.1 | 4.7 | 5.6 |
| Dev | E full system | 1.0 | 4.7 | 15.8 (RV546 16) |

Single cases move by up to about 12 to 24 points between judgings (an element flipping between matched and partial on a 17–19 element table is 5–6 points each), while the macro mean moves by at most 2.4 points. Differences in the overall mean below about 2 points should not be read as real; the A to E difference on the test set (about 21 points) is well above that.

## 5. Component ablation (dev set)

The ablation holds retrieval and extraction fixed and varies only validation and shell adaptation, so differences between arms come from those components alone. Its configuration is simpler than the full system in section 2: extraction uses the target-specific instructions, there is no schedule-of-events parsing and no CI sub-column, and footnotes are concatenated quote fragments rather than whole SAP sentences. Its absolute numbers are therefore lower and are used only to compare components.

| Arm | Validation | Mapping | KB | Profile | Strict (SD) | Partial | Requirement coverage | Column | Row | Statistic | KB defaults |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | rules only | basic | – | – | 11.4% (1.5) | 22.4% | 12.2% | 0.0% | 15.8% | 16.7% | 0 |
| B | rules + review | enhanced | – | – | 15.2% (3.3) | 25.1% | 35.9% | 7.1% | 15.8% | 17.9% | 0 |
| C | rules only | enhanced | yes | – | 29.1% (2.0) | 39.3% | 12.2% | 6.8% | 36.1% | 27.4% | 99 |
| D | rules + review | enhanced | yes | – | 22.3% (0.8) | 33.7% | 35.9% | 18.7% | 26.3% | 7.1% | 88 |
| E | rules + review | enhanced | yes | yes | 35.0% (0.9) | 47.5% | 35.9% | 52.1% | 26.3% | 16.7% | 89 |

- The review step raises requirement coverage of retained claims from 12.2% to 35.9% but adds little to the shell on its own (B).
- The convention KB contributes most to rows (C).
- D is below C mainly on statistics (7.1% vs 27.4%): more SAP claims reach the mapping and replace some KB defaults.
- The study profile fills the group columns (column 18.7% → 52.1%) and gives the best arm.
- With high-recall extraction instead of target-specific extraction (same review), requirement coverage of retained claims is 46.6% at 95.9% precision.

## 6. Success and failure cases

Worked examples with reference and generated shell excerpts are in **[EXAMPLES.md](EXAMPLES.md)**. In short:

| Case | Outcome | Why |
|---|---|---|
| Test 14.3.1.1 Overall Summary of AEs | Success: 55.9% strict (A 29.4%) | Profile supplies both dose groups and Overall; SAP prose categories become rows (dose reduction, interruption, AESI, overdose) |
| Dev RV546 16 Solicited reactogenicity | Success: 89.4% strict | Five vaccination groups + Total, each split into n (%) and 95% CI; KB rows for local and systemic events |
| Test 14.2.2.1 ORR and CBR | Mixed: 52.6% strict | Columns and BOR rows correct; CBR rendered as "Disease control rate (CR + PR + SD)" and the ≥24-week SD row is missing |
| Test 14.3.2.1 Hematology | Failure: 33.3% strict | No Actual / Change from baseline sub-columns and no visit rows; generic baseline footnote contradicts the shell |
| Test 14.3.6.1 Exposure and compliance | Failure on structure: 45.0% strict | Shell is by cycle; generated table is by parameter with unresolved unit placeholders |
| Dev B3461058 15.1.1 Analysis sets | Failure: 14.3% strict | Shell columns are scintigraphy grades that appear only in the appendix, not in the SAP body |

## 7. Limits of these results

- Small test set: 7 tables from one study, 5 scored. The test SAP was used in early retrieval demos (14.1.3.1 and 14.2.3.1 were demo targets), so the 5 never-targeted cases are reported separately; their result is the same within judge noise.
- No expert gold standard: references and verdicts come from an LLM judge. The judge (Gemini 3.8 Flash) and the in-pipeline reviewer (Gemini 3.6 Flash) are different models of the same family.
- Shell scores count structure and labels only; generated numbers are placeholders.
- Strict and partial on the test set use the judge's verdicts after its quote check on the generated DOCX; for the main judging every scored verdict passed, and the recomputed scores equal the reported ones.

## Reproduce

```bash
python evaluation/results/build_heldout_results.py   # prints the 4 summary rows of section 2
python evaluation/results/build_dev_results.py       # prints the dev means per judging (48.5 / 46.1 / 47.5) and partial 58.1
```

To regenerate the shells and the judge calls themselves, run notebook 35 (test) or 34 (dev) with both API switches off: every call is served from the committed cache and the run reproduces `Heldout_Summary.md` and `Per_Case.csv` with 0 new calls (see the main README).
