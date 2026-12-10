# Success and failure examples

Each example sets the SAP's mock shell (the reference) against the shell the agent generated, element by element. Verdicts are the judge's (main judging unless noted); the full lists are in [`heldout_element_judgments.csv`](heldout_element_judgments.csv) and [`dev_element_judgments.csv`](dev_element_judgments.csv). Reference page images are in [`../heldout/reference_pages/`](../heldout/reference_pages/) and [`../dev/reference_pages/`](../dev/reference_pages/).

**How the generated excerpts were obtained.** The generated tables below are rebuilt from the DOCX cells that the judge quoted verbatim, with their cell locators (row R, column C, paragraph P). Cells that no judging quoted are left out, so rows can skip numbers. Markers come from the agent: `[CANDIDATE]` = study-specific value with a SAP quote, still to be confirmed; `[DEFAULT]` = clinical convention default from the KB; `[REVIEW]` = template text the reviewer should check; `xx` = placeholder for a number.

---

## Success 1: Test 14.3.1.1, Overall Summary of Adverse Events

Strict 55.9% (A baseline 29.4%), partial 66.2% (A 32.4%); 34 reference elements. Stable across judgings (55.9 / 55.9 / 58.8).

**Reference (SAP p. 48–49).** Columns: Tenalisib 800 mg BID (N=xx), Tenalisib 1200 mg BID (N=XX), Overall (N=XX), each with n (%) and E. Rows: Any non-TEAE, Any TEAE, Related TEAEs, Serious TEAEs, Grade ≥ 3 TEAEs, TEAEs leading to discontinuation / dose reduction / drug interruption (each also "Related"), Fatal TEAEs, Related Fatal TEAEs, Protocol-Defined AESI, Pregnancy, Abortion, Birth defects, Overdose. Six footnotes.

**Generated, full system E (excerpt)**

| Locator | Text |
|---|---|
| R1 C2–C4 | Tenalisib 800 mg BID (N=xx) · Tenalisib 1200 mg BID (N=xx) · overall (N=xx) |
| R3 C1 / C2 | `[REVIEW FORMAT] TEAE` / `xx (xx.x)` |
| R4–R8 C1 | TEAE related to study drug · TEAE with CTCAE grade >= 3 · Related TEAE with CTCAE grade >= 3 · Serious TEAE · Related serious TEAE |
| R11 C1 | `[DEFAULT] TEAE leading to death` |
| R17–R20 C1 | `[CANDIDATE]` TEAEs leading to discontinuation · TEAEs leading to dose reduction · Related Serious TEAEs leading to discontinuation · TEAEs leading to dose interruptions |
| R21–R24 C1 | `[CANDIDATE]` Related Fatal TEAEs · Protocol-Defined Adverse Events of Special Interest · Pregnancy, abortion, birth defects/congenital anomalies · Overdose |
| P9 | `[DEFAULT]` TEAE = adverse event with onset on or after the first dose of study treatment, ... |

**Generated, baseline A (excerpt).** No treatment-group header cells; rows are the template's generic list (`[REVIEW] TEAE`, `[REVIEW] Serious TEAE`, `[REVIEW] TEAE leading to dose modification`, `[REVIEW] TEAE leading to death`).

**What decided it**

| Reference element | A | E | E cites |
|---|---|---|---|
| 3 group columns (800 mg, 1200 mg, Overall) | missing ×3 | matched ×3 | R1 C2–C4, from the study profile (SAP p. 5: "Group 1 (Tenalisib 800 mg BID) and Group 2 (Tenalisib 1200 mg BID)") |
| TEAEs leading to drug interruption | missing | matched | R20 `[CANDIDATE] TEAEs leading to dose interruptions` |
| Related Fatal TEAEs, AESI, Overdose | missing ×3 | matched ×3 | R21, R22, R24, SAP prose categories extracted as one claim each |
| Pregnancy / Abortion / Birth defects | missing ×3 | partial ×3 | combined in one row (R23) instead of three |
| n (%), E | partial | partial | E (event count) column not generated |
| Related TEAEs leading to discontinuation, dose reduction, interruption; Any non-TEAE | missing | missing | no row generated |

The judge also flagged two KB default rows absent from the shell as extra content (R15 `Any TEAE leading to study withdrawal`, R16 `Any TEAE by maximum severity`).

---

## Success 2: Dev RV546 Table 16, Solicited Reactogenicity Events with 95% CIs

Strict 89.4% mean of 3 judgings (94.7 / 78.9 / 94.7), partial 92%; 19 elements, 18 matched in the main judging.

**Reference (SAP p. 41).** Columns: Full IHV01/A244, Fractional IHV01/A244, Full IHV01/A244 + ALFQ, Fractional IHV01/A244 + ALFQ, Placebo, All Participants (each N = X), with n, %, 95% CI. Rows: Event; Any Reactogenicity; Any Systemic Reactogenicity, [Systemic Event 1], [Systemic Event 2]; Any Local Reactogenicity, [Local Event 1], [Local Event 2]. Note: Safety Population, N definition.

**Generated (excerpt)**

| Locator | Text |
|---|---|
| R1 C1 | Event |
| R1 C2, C4, C6, C8, C10, C12 | Full IHV01/A244 (N=xx) · Fractional IHV01/A244 (N=xx) · Full IHV01/A244 + ALFQ (N=xx) · Fractional IHV01/A244 + ALFQ (N=xx) · placebo (N=xx) · Total (N=xx) |
| R2 C2 / C3 (repeated per group) | n (%) / 95% CI |
| R3–R5 C1 | `[DEFAULT]` Any solicited local reaction · Pain · Tenderness |
| R8–R10 C1 | `[DEFAULT]` Any solicited systemic reaction · Fever · Fatigue |
| P3 / P14 | Safety Population / `[DEFAULT]` N = Number of participants in the Safety Population. |

Group names come from the study profile, the 95% CI sub-column from the SAP's target-specific CI statement, and the event rows from the KB reactogenicity entry. The one missing element is the overall "Any Reactogenicity" row. The spread across judgings (78.9 to 94.7) is three elements moving between matched and partial, not a change in the shell.

---

## Mixed: Test 14.2.2.1, Objective Response Rate and Clinical Benefit Rate

Strict 52.6% (A 31.6%), partial 55.3%; 19 elements.

| Reference element | E verdict | Generated text | Note |
|---|---|---|---|
| 3 group columns | matched ×3 | Tenalisib 800 mg BID (N=xx) · Tenalisib 1200 mg BID (N=xx) · overall (N=xx) | profile |
| CR, PR, SD, PD, Not Evaluated | matched (NE partial in 2 of 3 judgings) | `[REVIEW] Complete response (CR)` ... `[REVIEW] Not evaluable (NE)` | template rows |
| ORR (CR+PR) | matched | `[REVIEW FORMAT] Objective response rate (CR + PR)` | |
| CBR (CR+PR+SD>=24 weeks) | **contradicted** | `[REVIEW] Disease control rate (CR + PR + SD)` | template row kept; the SAP's own CBR definition (p. 17) was not bound to it |
| SD>=24 weeks | missing | – | |
| Number (%) of patients / 95% CI* sub-headers | missing | – | CI rendered as a row (R9 `[REVIEW] 95% CI`) |
| 6 footnotes (ITT definition, exact binomial CI, BOR, SD ≥24 weeks, abbreviations, denominator) | 5 missing, 1 partial | P5 `[CANDIDATE] Unless otherwise specified, the denominator ...` | |

The judge also flagged four KB default rows as extra content: `Responders`, `Non-responders (including missing)`, `Difference vs control (95% CI)` and `p-value`. The study compares two dose levels and has no control arm.

---

## Failure 1: Test 14.3.2.1, Descriptive Summary of Hematology Parameters

Strict 33.3% (A 16.7%), partial 47.2%; 18 elements. The lowest scored test case.

**Reference (SAP p. 55)**

| Visit / Statistics | Tenalisib 800 mg BID (N=xx): Actual values · Change from baseline | Tenalisib 1200 mg BID (N=xx): Actual · Change | Overall (N=xx): Actual · Change |
|---|---|---|---|
| Parameter (unit) | | | |
| Baseline: N, Mean, SD, Median, Min, Max | | | |
| Cycle 1 Day 1: N, Mean, SD, Median, Min, Max | | | |
| ... continue for all visits and parameters | | | |

**Generated (full system E)**

| R | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| 1 | Parameter / Visit | Tenalisib 800 mg BID (N=xx) | Tenalisib 1200 mg BID (N=xx) | overall (N=xx) |
| 2 | Hemoglobin | | | |
| 3 | for each cycle | | | |
| 4–7 | n · Mean (SD) · Median · Min, Max | | | |
| 8 | ... | | | |

P5: `[DEFAULT] Baseline is defined as the last non-missing value on or before the first dose of study treatment.`

**Where it fails**

- *Actual / Change from baseline sub-columns: missing.* The SAP body states "Absolute and change from baseline values of laboratory parameters ... for each cycle for each treatment group and overall" (p. 20), but the mapping does not turn an "absolute and change" statement into paired sub-columns.
- *Visit rows (Baseline, Cycle 1 Day 1): missing.* The phrase "for each cycle" was bound as a literal row label (R3) instead of being expanded into visits. The study profile has the cycle schedule (C1D1, C1D15, C2D1, ...), but this table's repetition was not linked to it.
- *Baseline footnote: contradicted.* The KB default definition differs from the SAP's ("the last pre-treatment measurement taken on or before Cycle 1 Day 1").
- *Statistics: partial.* Mean and SD are combined as "Mean (SD)" where the shell lists them separately (3 partial verdicts); Median and Min, Max match.

---

## Failure 2: Test 14.3.6.1, Duration of Treatment Exposure and Compliance

Strict 45.0% (A 20.0%), partial 55.0%; 20 elements. Columns and statistics match; the table's organising dimension does not.

| Reference element | E verdict | Generated text |
|---|---|---|
| First column "Cycle" | **contradicted** | R1 C1 `Parameter` |
| Treatment Compliance (%) per cycle: Cycle 1, continue for remaining cycles | partial, missing, missing | R18 `[REVIEW] Compliance ([REVIEW] %)` |
| Duration of Treatment Exposure (days) | partial | R2 `[CANDIDATE] Duration of exposure ([REVIEW] {settings:definitions.exposure_duration_unit})` |
| 3 group columns, n, Median, Q1 Q3, Min Max | matched | R1 C2–C4, R3, R5–R7 |
| Exposure formula footnote | matched | P9 `[DEFAULT] Duration of exposure = date of last dose - date of first dose + 1.` |

Two causes: the template matcher returned this case with status `uncertain` (no template fully supports a by-cycle compliance summary), and the template's unit placeholder (`{settings:definitions.exposure_duration_unit}`) stayed unresolved in the output although the SAP gives "(day)". The judge also listed 5 extra rows that the shell does not have: cumulative dose, relative dose intensity, dose interruption and dose reduction counts (template) and duration category (KB default).

---

## Failure 3: Dev B3461058 Table 15.1.1, Number and Percentage of Patients in Each Analysis Set

Strict 14.3% in all 3 judgings, partial 32%; 14 elements.

**Reference (SAP p. 18).** Columns: Grade 0, Grade 1, Grade 2, Grade 3, Unknown grade, Total (each N=xx). Rows: Selected, FAS1, FAS2, FAS3, FAS4, Safety Set, each with No / Yes sub-rows; cells xx (xx.x%).

**Generated (excerpt)**

| R | C1 | C3 |
|---|---|---|
| 1 | Analysis Set | Total (N=xx) |
| 2 | `[DEFAULT] Enrolled` | |
| 4 | `[CANDIDATE] Full Analysis Set 1` | xx (xx.x) |
| 5 | `[CANDIDATE] Full Analysis Set 2` | |
| 6 | `[CANDIDATE] Full Analysis Set 3` | |
| 7 | `[CANDIDATE] Safety Analysis Set` | |

The analysis-set rows come from the profile (partial: the No / Yes sub-rows are missing), but the five scintigraphy-grade columns are missing: the grades as column headers appear only in the appendix shell, not in the SAP body the agent reads, so the agent left an unresolved group column. The same limit explains the two RESP30X-EBA failures, where the arm names (RESP301tds, RESP301qd, RESP301bd, RESP301tdsHR) appear only in the shells: an agent that reads only SAP body text cannot recover structure that the body never states.

---

## Patterns across cases

| Pattern | Seen in | Effect |
|---|---|---|
| Study profile fills treatment-group columns with names quoted from the SAP | every test case; dev RV546, B3461058 15.1.2 | Test column strict 0.0% (A) vs 87.0% (E) |
| SAP prose categories become one row each | Test 14.3.1.1, 14.2.3.1 | Rows the template lacks (AESI, overdose, PD / death split) appear as `[CANDIDATE]` rows |
| Template rows kept where the SAP defines the item differently | Test 14.2.2.1 (CBR vs DCR) | contradicted verdicts |
| Repetition structure (by cycle, by visit, actual vs change) not expanded | Test 14.3.2.1, 14.3.6.1; dev RESP30X-EBA 14.3.2.1.2 | missing column and row blocks |
| Shell-only design facts (arm names, grade columns) | Dev RESP30X-EBA, B3461058 15.1.1 | Cannot be recovered from body evidence |
| Footnotes paraphrase or default instead of the shell's wording | most cases | Test footnote strict 6.7% |
