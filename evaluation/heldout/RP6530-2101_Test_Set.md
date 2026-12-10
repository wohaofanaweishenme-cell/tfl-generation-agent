# Held-out test set: RP6530-2101 (NCT05021900)

Statistical Analysis Plan, Tenalisib (RP6530) in locally advanced or metastatic breast cancer, Document Date 12MAY2023

- **Split:** test (held-out); the nine Phase 6.5C cases are the development set
- **Agent input:** SAP body pages 4–21. Excluded: pages 1-3: title page, table of contents (lists section 12); page 22 onward: end of 8.8.4 listings, sections 9-11, section 12 'Table shells and specifications' and every mock shell.
- **Reference:** SAP section 12 mock table shells (pages 27 onward). These are SAP shells, not official TFL outputs or programmed tables.
- **Freeze:** Frozen on creation: prompts, KB, library and code are not tuned against these cases. The build records SHA-256 of agent files.
- **Prior use:** This SAP was used during early retrieval development (Phase 2-4 demo notebooks), with body pages 4-21 as input and Tables 14.1.3.1 and 14.2.3.1 as demo targets. Generic retrieval vocabulary from that phase (e.g. clinical benefit rate, duration of clinical benefit, PFS rate, Brookmeyer-Crowley) may reflect this SAP. No study-specific text from it is in the template library, convention KB or prompts. Results are reported on all 7 cases and on the 5 never-targeted cases separately.

## Study-wide evidence (applies to every table)

- p.12 (display_groups): "All the patient data will be summarized by treatment group and overall."
- p.5 (display_groups): "Group 1 (Tenalisib 800 mg BID)"
- p.5 (display_groups): "Group 2 (Tenalisib 1200 mg BID)"

## 14.1.3.1 — Demographic and Baseline Characteristics

- **Input title:** Demographic and Baseline Characteristics – Safety Analysis Set
- **Population:** Safety Analysis Set
- **Reference shell pages:** 30, 31, 32, 33, 34, 35
- **Previously a development demo target:** yes

**Reference (SAP mock shell)**

- Columns: Tenalisib 800 mg BID (N=XX); Tenalisib 1200 mg BID (N=XX); Overall (N=XX)
- Rows:
  - Age (years): n, Mean, Median, Min, Max
  - Race [n (%)]: Asian, Black or African American, White/Caucasian, Others, Unknown/Not reported
  - Height (cm): n, Mean, Median, Min, Max
  - Weight (kg): n, Mean, Median, Min, Max
  - Childbearing potential [n (%)]
  - Menopausal status [n (%)]: Post-, Peri-, Pre-menopausal women
  - Time from the initial diagnosis to enrollment (months): n, Mean, Median, Q1, Q3, Min, Max
  - Number (%) of patients who received prior therapies
  - Time from date of last therapy to enrollment (days): n, Mean, Median, Q1, Q3, Min, Max
  - Total number of prior systemic therapies in any setting / metastatic setting [Median (Range)]
  - Prior systemic therapy classes: Chemotherapy, Aromatase Inhibitors, Fulvestrant, CDK4/6 Inhibitors, Others
  - Last Prior Therapy [n (%)]
  - Metastatic Sites [n (%)]
  - No. of lesion sites, n (%)
  - Subtypes [n (%)]
  - ECOG Performance Status
- Footnotes:
  - Percentages are based on the total number of patients (N) in each treatment group, Q1: First quartile, Q3: Third Quartile, ECOG:Eastern Cooperative Oncology Group.
  - *Partial dates are imputed using the missing data conventions as mentioned in the Statistical analysis plan.
  - **The baseline measurement is the last pre-treatment measurement taken on or before Cycle 1 Day 1.

**Supporting evidence in the SAP body (agent input)**

- p.15 (population): "All demographic and baseline summaries will be based on all the patients in the Safety analysis Set."
- p.15 (statistics): "Demographic and baseline characteristics data will be summarized using descriptive statistics (n, mean, Standard Deviation, median, minimum, maximum) for continuous variables, and using frequencies and percentages for categorical variables by treatment groups and overall."
- p.15 (rows): "Demographic characteristics will include age, race, gender, height, etc."
- p.15 (rows): "Disease characteristics will include time from initial diagnosis to enrolment, staging, number of prior therapies, (systemic therapy, radiotherapy and cancer surgery), type of cancer (locally"
- p.16 (rows): "Total number of prior systemic therapies in any setting and metastatic setting will be summarized using median and range."
- p.16 (rows): "The last prior therapy will be classified in the following categories and will be summarized by frequency and percentage-"

## 14.2.2.1 — Summary of Objective Response Rate and Clinical Benefit Rate

- **Input title:** Summary of Objective Response Rate and Clinical Benefit Rate – ITT Analysis Set
- **Population:** ITT Analysis Set
- **Reference shell pages:** 42, 43
- **Previously a development demo target:** no

**Reference (SAP mock shell)**

- Columns: Tenalisib 800 mg BID (N=xx); Tenalisib 1200 mg BID (N=xx); Overall (N=xx); each with Number (%) of patients and 95% CI*
- Rows:
  - CR
  - PR
  - SD
  - SD>=24 weeks
  - PD
  - Not Evaluated
  - ORR (CR+PR)
  - CBR (CR+PR+SD>=24 weeks)
- Footnotes:
  - The ITT analysis set includes all patients who received at least 1 dose of study medication.
  - Percentages are based on the total number of patients (N) in each treatment group.
  - * The 95% CIs are reported using exact method based on binomial distribution.
  - BOR definition; 'Not evaluated' for patients without post-baseline assessment
  - For SD ≥24 weeks, patients with treatment duration ≥168 (±7) days are summarized.
  - Abbreviations CR, PR, SD, PD, ORR, CBR

**Supporting evidence in the SAP body (agent input)**

- p.17 (rows): "Overall Response Rate (ORR): It is defined as sum of CR and PR rates."
- p.17 (rows): "Clinical Benefit Rate (CBR): It is defined as sum of CR, PR and SD at 24 weeks or longer."
- p.17 (statistics): "these percentages using exact method based on binomial distribution."
- p.9 (population): "All efficacy parameters will be summarized using ITT and PP analysis set."
- p.14 (population): "The ITT is the primary analysis population and will include data from patients who have received at least 1"

## 14.2.3.1 — Summary of Progression Free Survival

- **Input title:** Summary of Progression Free Survival – ITT Analysis Set
- **Population:** ITT Analysis Set
- **Reference shell pages:** 44, 45
- **Previously a development demo target:** yes

**Reference (SAP mock shell)**

- Columns: Tenalisib 800 mg BID (N=xx); Tenalisib 1200 mg BID (N=xx); Overall (N=xx)
- Rows:
  - Number (%) of patients with Progressive Disease/Death
  - Progressive Disease, n (%)
  - Death, n (%)
  - Number (%) of censored patients
  - Reason for Censoring n(%)
  - Time to Progressive Disease/ Death (days): Quartiles (95% CI)* Q1, Median, Q3
  - Range (min, max)
- Footnotes:
  - The ITT analysis set includes data from all patients who received at least 1 dose of study medication.
  - Percentages are based on the total number of patients (N) in each treatment group.
  - PFS definition and censoring rule
  - Quartiles are calculated using Kaplan-Meier Estimate method. The 95% confidence intervals are calculated using Brookmeyer and Crowley Method.

**Supporting evidence in the SAP body (agent input)**

- p.10 (rows): "Progression Free Survival (PFS): It is defined as time from the first dose of study drug to"
- p.17 (statistics): "This variable will be analyzed via Kaplan-Meier methodology and displayed graphically for each treatment"
- p.17 (statistics): "The Q1, median and Q3 PFS time will be provided. The 95% CI for the Q1, median, and Q3 PFS time"
- p.17 (rows): "The number and % of patients with disease progressive events (further divided into progression or death) will be provided."
- p.17 (rows): "The number and % of patients censored (further divided by reasons for censoring) will be provided."

## 14.3.1.1 — Overall Summary of Adverse Events

- **Input title:** Overall Summary of Adverse Events – Safety Analysis Set
- **Population:** Safety Analysis Set
- **Reference shell pages:** 48, 49
- **Previously a development demo target:** no

**Reference (SAP mock shell)**

- Columns: Tenalisib 800 mg BID (N=xx) n (%), E; Tenalisib 1200 mg BID (N=XX) n (%), E; Overall (N=XX) n (%), E
- Rows:
  - Any non-TEAE
  - Any TEAE
  - Related TEAEs
  - Serious TEAEs
  - Related Serious TEAEs
  - Grade ≥ 3 TEAEs
  - Related Grade ≥ 3 TEAEs
  - TEAEs leading to discontinuation
  - Related TEAEs leading to discontinuation
  - TEAEs leading to dose reduction^
  - Related TEAEs leading to dose reduction^
  - Serious TEAEs leading to discontinuation
  - Related Serious TEAEs leading to discontinuation
  - TEAEs leading to drug interruption
  - Related TEAEs leading to drug interruption
  - Fatal TEAEs
  - Related Fatal TEAEs
  - Protocol-Defined Adverse Events of Special Interest: Pregnancy, Abortion, Birth defects/congenital anomalies, Overdose
- Footnotes:
  - Percentages are based on the total number of patients (N) in each treatment group.
  - Treatment-Emergent Adverse Events are those that start on or after the date of first dose of study drug.
  - Discontinuation refers to discontinuation of study drug.
  - Patients under the category 'Drug interruption followed by dose reduction' are counted in both the groups 'Drug interruption' and 'Dose reduction'.
  - ^The dose reduction information is collated from the treatment exposure page of the eCRF.
  - n: Number of patients with any event, E: Number of events, TEAE: Treatment-Emergent Adverse Event.

**Supporting evidence in the SAP body (agent input)**

- p.19 (statistics): "An overall summary of TEAEs (number and percentage of patients along with the number of events) will be presented with the following:"
- p.19 (rows): "Any non-TEAE"
- p.19 (rows): "Related Fatal TEAEs"
- p.19 (rows): "Protocol-Defined Adverse Events of Special Interest:"
- p.19 (footnotes): "Treatment Emergent Adverse Events (TEAEs) are events with start date on or after the date of first dose of"
- p.14 (population): "The Safety Population will include all patients who receive at least 1 dose of the study medication."

## 14.3.1.6 — Treatment-Emergent Adverse Events by System Organ Class, Preferred Term and maximum CTCAE grade

- **Input title:** Treatment-Emergent Adverse Events by System Organ Class, Preferred Term and maximum CTCAE grade – Safety Analysis Set
- **Population:** Safety Analysis Set
- **Reference shell pages:** 53
- **Previously a development demo target:** no

**Reference (SAP mock shell)**

- Columns: System Organ Class / Preferred Term; CTCAE Grade; Tenalisib 800 mg BID (N=xx) n (%), E; Tenalisib 1200 mg BID (N=xx) n (%), E; Overall (N=xx) n (%), E
- Rows:
  - At least one TEAE: Total, 1, 2, 3, 4, 5
  - each SOC (e.g., Blood and lymphatic system disorders) and PT: Total, grades 1-5
- Footnotes:
  - Percentages are based on the total number of patients (N) in each treatment group.
  - n: Number of patients with any event, E: Number of events, CTCAE, TEAE abbreviations
  - If a patient has two or more adverse events in the same system organ class (or with the same preferred term) with different CTCAE grades, then the event with the highest grade is considered for that patient.
  - Treatment-Emergent Adverse Events are coded using MedDRA (version 24.0).
  - System organ classes are sorted in alphabetical order. Preferred terms are sorted within system organ class by descending order of frequency of overall preferred terms.
  - Treatment-Emergent Adverse Events are those that start on or after the date of first dose of study drug.
  - CTCAE Grade: 1=Mild, 2=Moderate, 3=Severe, 4=Life threatening, 5=Death

**Supporting evidence in the SAP body (agent input)**

- p.19 (footnotes): "Adverse events (AEs) will be coded using the Medical Dictionary for Regulatory Activities MedDRA Version"
- p.19 (rows): "Adverse events will be summarised by system organ class and preferred term; a patient will only be"
- p.19 (footnotes): "counted once per system organ class and once per preferred term within a treatment according to the"
- p.19 (statistics): "Patient counts and percentages and event counts will be"
- p.19 (rows): "TEAE with maximum CTCAE grade"

## 14.3.2.1 — Descriptive Summary of Hematology parameters

- **Input title:** Descriptive Summary of Hematology parameters – Safety Analysis Set
- **Population:** Safety Analysis Set
- **Reference shell pages:** 55
- **Previously a development demo target:** no

**Reference (SAP mock shell)**

- Columns: Visit/Statistics; for each of Tenalisib 800 mg BID, Tenalisib 1200 mg BID, Overall (N=xx): Actual values, Change from baseline values
- Rows:
  - Parameter (unit)
  - Baseline
  - Cycle 1 Day 1
  - ... all visits
  - statistics N, Mean, SD, Median, Min, Max
- Footnotes:
  - The baseline measurement is the last pre-treatment measurement taken on or before Cycle 1 Day 1
  - Only scheduled visits are included in the table.
  - EOT: End of Treatment; NE: Non-Estimable.

**Supporting evidence in the SAP body (agent input)**

- p.20 (rows): "Absolute and change from baseline values of laboratory parameters(viz. Total bilirubin, Hemoglobin,"
- p.20 (statistics): "will be presented using descriptive statistics (n, mean, median, standard deviation, minimum and maximum"
- p.20 (columns): "values) for each cycle for each treatment group and overall."
- p.20 (rows): "Hematology Chemistry"

## 14.3.6.1 — Duration of Treatment Exposure and Compliance

- **Input title:** Duration of Treatment Exposure and Compliance – Safety Analysis Set
- **Population:** Safety Analysis Set
- **Reference shell pages:** 61
- **Previously a development demo target:** no

**Reference (SAP mock shell)**

- Columns: Cycle; Tenalisib 800 mg BID (N=xx); Tenalisib 1200 mg BID (N=xx); Overall (N=xx)
- Rows:
  - Duration of Treatment Exposure (days)* Overall: n, Mean, SD, Median, Q1, Q3, Min, Max
  - Treatment Compliance (%)** per Cycle (Cycle 1, ... remaining cycles): n, Mean, SD, Median, Min, Max
- Footnotes:
  - * Duration of treatment exposure = date of last dose - date of first dose + 1.
  - ** As captured on CRF.
  - Q1: first quartile, Q3: third quartile

**Supporting evidence in the SAP body (agent input)**

- p.18 (footnotes): "Treatment Exposure (day) = Last day of dosing – First Day of dosing + 1"
- p.18 (rows): "A descriptive summary of duration of treatment (days) will be provided for each treatment group and by"
- p.18 (rows): "For each patient, the treatment compliance is captured for each cycle in the eCRF and is expressed as"
- p.18 (rows): "The treatment compliance, will be summarized descriptively per Cycle for each treatment"
