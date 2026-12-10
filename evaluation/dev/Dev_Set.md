# Development set: 9 tables from 3 public SAPs

- **Split:** dev. These cases were used during development (prompt contract, token-limit compatibility fixes, retrieval preparation, the KB / validation v2 / study-profile ablation and the end-to-end round in notebook 34). Scores on them are development results, not an independent test.
- **Agent input:** the SAP body pages listed per study. Reference pages start at or after the appendix boundary and never enter the agent (`evaluation_dataset.validate_ranges`).
- **Reference:** the table shell in each SAP's appendix (the official shell published with the SAP, not programmed TFL output).
- **Reference answers:** elicited by the evaluation judge (Gemini `gemini-3.8-flash`, which never sees the agent's output) from the shell page images in [`reference_pages/`](reference_pages/) (132 shell elements, each with page and verbatim quote) and from the full SAP body (72 supporting-evidence requirements with verbatim body quotes). Exported from dev run `20261210T033044Z`. **Not yet manually reviewed:** check each case below against its page image.
- **Library overlap:** none of the three studies is one of the six template-library studies (`evaluation_dataset.check_registry`).
- **PDF integrity:** each SAP is downloaded from ClinicalTrials.gov at run time and must match the SHA-256 below, or the run stops.

| Case | NCT | Table (input title) | Agent input pages | Reference shell pages |
|---|---|---|---|---|
| RV546__5 | [NCT04658667](https://cdn.clinicaltrials.gov/large-docs/67/NCT04658667/SAP_001.pdf) | Participant Disposition by Vaccination Group | 8–26 | 30 |
| RV546__14 | [NCT04658667](https://cdn.clinicaltrials.gov/large-docs/67/NCT04658667/SAP_001.pdf) | Adverse Events Occurring in 5% of Participants in Any Vaccination Group by MedDRA System Organ Class and Preferred Term, and Vaccination Group | 8–26 | 39 |
| RV546__16 | [NCT04658667](https://cdn.clinicaltrials.gov/large-docs/67/NCT04658667/SAP_001.pdf) | Number and Percentage of Participants Experiencing Solicited Reactogenicity Events with 95% Confidence Intervals, by Event and Vaccination Group | 8–26 | 41 |
| RESP30X-EBA__14.1.2 | [NCT06041919](https://cdn.clinicaltrials.gov/large-docs/19/NCT06041919/SAP_001.pdf) | Demographic Data | 1–36 | 38, 39 |
| RESP30X-EBA__14.1.3 | [NCT06041919](https://cdn.clinicaltrials.gov/large-docs/19/NCT06041919/SAP_001.pdf) | Medical History | 1–36 | 40 |
| RESP30X-EBA__14.3.2.1.2 | [NCT06041919](https://cdn.clinicaltrials.gov/large-docs/19/NCT06041919/SAP_001.pdf) | Clinical Safety Laboratory Tests – Haematology Change from Baseline over time | 1–36 | 51 |
| B3461058__15.1.1 | [NCT03842163](https://cdn.clinicaltrials.gov/large-docs/63/NCT03842163/SAP_001.pdf) | Number and Percentage of Patients in Each Analysis Set | 1–17 | 18 |
| B3461058__15.1.2-FAS1-2 | [NCT03842163](https://cdn.clinicaltrials.gov/large-docs/63/NCT03842163/SAP_001.pdf) | Demography and Baseline Characteristics – FAS1, 2 | 1–17 | 18, 19 |
| B3461058__15.2.1 | [NCT03842163](https://cdn.clinicaltrials.gov/large-docs/63/NCT03842163/SAP_001.pdf) | Prevalence of Patients with Cardiac Fixation at the Radionuclide Bone Scintigraphy and / or SPECT Performed – FAS1 | 1–17 | 20 |

| Study | SAP SHA-256 | Appendix boundary |
|---|---|---|
| RV546 | `2212bc226a0ac72f8f37b82d8d870781e223582eb678916e844356f8f9f5192b` | p.28 "APPENDIX 1. TABLE SHELLS" |
| RESP30X-EBA | `a761ce97ee702acef9a457bb5b39c4d2a82eab5009885cec9f4f562a1887e93e` | p.37 "12.1 Table Shells" |
| B3461058 | `ea04be230aa6d79e40bbc2cef6a1048b7915ae8e9f5d3077cf8177959be11a6e` | p.18 "LIST OF TABLES AND TABLE SHELLS" |

Note: B3461058__15.1.2-FAS1-2 is an evaluation case ID (the shell covers FAS1 and FAS2); its printed table number must be checked against the shell page and is not used as a renderer table number.

## Reference answers and supporting evidence per case

### RV546__5: Participant Disposition by Vaccination Group

Shell page images: [RV546__5__Reference_Page_30.png](reference_pages/RV546__5__Reference_Page_30.png)
Acceptable templates: TBL_CRITERION_COUNTS

**Reference (shell elements)**

- S001 [other] Table title (p.30: "Table 5: Participant Disposition by Vaccination Group")
- S002 [column] First stub column header (p.30: "Participant Disposition")
- S003 [column] Treatment group column Full IHV01/A244 (p.30: "Full IHV01/A244 (N=X)")
- S004 [column] Treatment group column Fractional IHV01/A244 (p.30: "Fractional IHV01/A244 (N=X)")
- S005 [column] Treatment group column Full IHV01/A244 + ALFQ (p.30: "Full IHV01/A244 + ALFQ (N=X)")
- S006 [column] Treatment group column Fractional IHV01/A244 + ALFQ (p.30: "Fractional IHV01/A244 + ALFQ (N=X)")
- S007 [column] Treatment group column Placebo (p.30: "Placebo (N=X)")
- S008 [column] Total column All Participants (p.30: "All Participants (N=X)")
- S009 [statistic] Sub-column statistic n (p.30: "n")
- S010 [statistic] Sub-column statistic % (p.30: "%")
- S011 [row] Disposition row Screened (p.30: "Screened")
- S012 [row] Disposition row Enrolled/Randomized (p.30: "Enrolled/Randomized")
- S013 [row] Disposition row Received Study Vaccination (p.30: "Received Study Vaccination (Visit 1, Day 0)")
- S014 [row] Disposition row Completed Visit 2 (p.30: "Completed Visit 2 (Day 1)")
- S015 [row] Disposition row Completed Visit 3 (p.30: "Completed Visit 3 (Day 7)")
- S016 [row] Disposition row Completed Visit 4 (p.30: "Completed Visit 4 (Day 14)")
- S017 [row] Disposition row Completed Visit 5 (p.30: "Completed Visit 5 (Day 168)")
- S018 [row] Disposition row Completed Follow-up (p.30: "Completed Follow-up (Visit 6, Day 336)")
- S019 [row] Disposition row Completed All Scheduled Blood Draws (p.30: "Completed All Scheduled Blood Draws")
- S020 [footnote] Footnote defining N (p.30: "Note: N = Number of randomized participants")

**Supporting evidence in the SAP body**

- R001 [treatment_groups] Group participants by vaccination group with pooled placebo recipients as a fifth group (Group 1: Full IHV01/A244, Group 2: Fractional IHV01/A244, Group 3: Full IHV01/A244 + ALFQ, Group 4: Fractional IHV01/A244 + ALFQ, and Placebo). ("For analysis purposes, participants will be grouped by vaccination regimen received, so placebo participants will be considered the fifth Vaccination Group.")
- R002 [treatment_groups] Present summary columns by vaccination group in the order specified in the protocol (Group 1 through Group 4 and Placebo) along with the pooled placebo group. ("will be presented by vaccination group (with pooled placebo recipients).")
- R003 [column_requirements] Structure summary tables with a column for each vaccination group in the order presented in the protocol and annotate with the total population size relevant to that table/vaccination group, including missing observations. ("All summary tables will be structured with a column for each vaccination group in the order presented in the protocol and will be annotated with the total population size relevant to that table/vaccination group, including any missing observations.")
- R004 [row_requirements] Display the number of participants who enroll in the trial. ("The number of participants who enroll in the trial")
- R005 [row_requirements] Display participants who complete each assessment, overall completing visits, and study assessments. ("Participant disposition variables will include the numbers of participants in each group and overall completing visits and study assessments.")
- R006 [row_requirements] Display participants who withdraw from the trial or discontinue the study drug, along with reasons for withdrawal or discontinuation. ("The percentage of participants who withdraw from the trial or discontinue the study drug, and reasons for withdrawal or discontinuation, will be summarized by group")
- R007 [row_requirements] Summarize randomized participants who withdraw before receiving study vaccination in participant disposition exhibits. ("Any randomized participants who withdraw before receiving the study vaccination will be summarized in the participant disposition exhibits and reported in a listing.")
- R008 [row_requirements] Summarize missed visits and withdrawals due to COVID-19 by group if there are sufficiently many. ("Missed visits and withdrawals due to COVID-19 will be listed, and they will be summarized by group if there are sufficiently many of these.")
- R009 [statistics] Report counts (number) and percentages for participant disposition categories, including assessment completions and study withdrawals/discontinuations. ("the number and percentage of participants who complete each assessment, will be presented by vaccination group (with pooled placebo recipients). The percentage of participants who withdraw from the trial or discontinue the study drug")
- R010 [statistics] Report percentages to the nearest whole number, presenting values greater than zero but less than 1% as '<1' and values greater than 99% but less than 100% as '>99%'. ("Percentages will be reported to the nearest whole number; values greater than zero but less than 1% will be presented as “<1”; values greater than 99% but less than 100% will be reported as “>99%”.")
- R011 [missing_data] Do not perform imputation for missing values. ("No imputation will be performed for missing values.")

### RV546__14: Adverse Events Occurring in 5% of Participants in Any Vaccination Group by MedDRA System Organ Class and Preferred Term, and Vaccination Group

Shell page images: [RV546__14__Reference_Page_39.png](reference_pages/RV546__14__Reference_Page_39.png)
Acceptable templates: TBL_CODED_TERM_HIERARCHY

**Reference (shell elements)**

- S001 [row] Section header for Serious Adverse Events (p.39: "Serious Adverse Events")
- S002 [row] Overall term row 'All' for SOC and PT (p.39: "All")
- S003 [row] Hierarchical MedDRA SOC row placeholder (p.39: "SOC1")
- S004 [row] Hierarchical MedDRA Preferred Term row placeholder (p.39: "PT1")
- S005 [row] Section header for Other (Non-Serious) Adverse Events (p.39: "Other (Non-Serious) Adverse Events")
- S006 [row] Section header for Solicited Adverse Events (p.39: "Solicited Adverse Events")
- S007 [row] Section header for Clinical Laboratory Adverse Events (p.39: "Clinical Laboratory Adverse Events")
- S008 [column] Column for MedDRA System Organ Class (p.39: "MedDRA System Organ Class")
- S009 [column] Column for MedDRA Preferred Term (p.39: "MedDRA Preferred Term")
- S010 [column] Treatment group column: Full IHV01/A244 (p.39: "Full IHV01/A244 (N=X)")
- S011 [column] Treatment group column: Fractional IHV01/A244 (p.39: "Fractional IHV01/A244 (N=X)")
- S012 [column] Treatment group column: Full IHV01/A244 + ALFQ (p.39: "Full IHV01/A244 + ALFQ (N=X)")
- S013 [column] Treatment group column: Fractional IHV01/A244 + ALFQ (p.39: "Fractional IHV01/A244 + ALFQ (N=X)")
- S014 [column] Treatment group column: Placebo (p.39: "Placebo (N=X)")
- S015 [column] Total column: All Participants (p.39: "All Participants (N=X)")
- S016 [statistic] Sub-column for subject count n (p.39: "n")
- S017 [statistic] Sub-column for percentage % (p.39: "%")
- S018 [statistic] Sub-column for event count Events (p.39: "Events")
- S019 [population] Safety Population definition for N (p.39: "Note: N = Number of participants in the Safety Population;")
- S020 [footnote] Definitions of abbreviations N, n, and Events (p.39: "Note: N = Number of participants in the Safety Population; n = Number of participants reporting event; Events = Total frequency of events reported.")

**Supporting evidence in the SAP body**

- R001 [analysis_population] Summaries and analysis of safety data will be presented for the Safety Population. ("All summaries and analysis of safety data will be presented for the Safety Population.")
- R002 [treatment_groups] Summarize by vaccination group, including placebo participants as the fifth Vaccination Group. ("For analysis purposes, participants will be grouped by vaccination regimen received, so placebo participants will be considered the fifth Vaccination Group.")
- R003 [column_requirements] Structure summary tables with a column for each vaccination group in the order presented in the protocol, annotated with the total population size relevant to that table/vaccination group. ("All summary tables will be structured with a column for each vaccination group in the order presented in the protocol and will be annotated with the total population size relevant to that table/vaccination group, including any missing observations.")
- R004 [row_requirements] Categorize events by MedDRA System Organ Class (SOC) and Preferred Term (PT). ("Unsolicited AEs will be listed and summarized by MedDRA system order class (SOC) and preferred term (PT) for each vaccination group.")
- R005 [row_requirements] Include adverse events occurring in at least 5% of participants in any vaccination group. ("Adverse Events Occurring in 5% of Participants in Any Vaccination Group by MedDRA System Organ Class and Preferred Term, and Vaccination Group")
- R006 [statistics] Present the number and percentage of participants reporting each preferred term. ("The number and percentage of participants reporting each PT, along with the associated 95% exact Clopper-Pearson CI for the underlying probability of the event, will be presented.")
- R007 [confidence_intervals] Present 95% exact Clopper-Pearson confidence intervals for the underlying probability of each event. ("along with the associated 95% exact Clopper-Pearson CI for the underlying probability of the event, will be presented.")
- R008 [analysis_methods] A participant will be counted only once per PT per reporting period. ("A participant will be counted only once per PT per reporting period.")

### RV546__16: Number and Percentage of Participants Experiencing Solicited Reactogenicity Events with 95% Confidence Intervals, by Event and Vaccination Group

Shell page images: [RV546__16__Reference_Page_41.png](reference_pages/RV546__16__Reference_Page_41.png)
Acceptable templates: TBL_RESPONSE_RATE

**Reference (shell elements)**

- S001 [column] Group column: Full IHV01/A244 (N=X) (p.41: "Full 
IHV01/A244 
(N=X)")
- S002 [column] Group column: Fractional IHV01/A244 (N=X) (p.41: "Fractional 
IHV01/A244 
(N=X)")
- S003 [column] Group column: Full IHV01/A244 + ALFQ (N=X) (p.41: "Full 
IHV01/A244 + 
ALFQ 
(N=X)")
- S004 [column] Group column: Fractional IHV01/A244 + ALFQ (N=X) (p.41: "Fractional 
IHV01/A244 + 
ALFQ 
(N=X)")
- S005 [column] Group column: Placebo (N=X) (p.41: "Placebo 
(N=X)")
- S006 [column] Total column: All Participants (N = X) (p.41: "All Participants 
(N = X)")
- S007 [statistic] Count n (p.41: "n")
- S008 [statistic] Percentage % (p.41: "%")
- S009 [statistic] Confidence Interval: 95% CI (p.41: "95% CI")
- S010 [row] Row header: Event (p.41: "Event")
- S011 [row] Category row: Any Reactogenicity (p.41: "Any 
Reactogenicity")
- S012 [row] Category row: Any Systemic Reactogenicity (p.41: "Any Systemic 
Reactogenicity")
- S013 [row] Category row placeholder: [Systemic Event 1] (p.41: "[Systemic Event 1]")
- S014 [row] Category row placeholder: [Systemic Event 2] (p.41: "[Systemic Event 2]")
- S015 [row] Category row: Any Local Reactogenicity (p.41: "Any Local 
Reactogenicity")
- S016 [row] Category row placeholder: [Local Event 1] (p.41: "[Local Event 1]")
- S017 [row] Category row placeholder: [Local Event 2] (p.41: "[Local Event 2]")
- S018 [population] Safety Population defined in note (p.41: "Safety Population")
- S019 [footnote] Note explaining denominator N (p.41: "Note: N = Number of participants in the Safety Population")

**Supporting evidence in the SAP body**

- R001 [analysis_population] Summaries and analysis of safety data will be presented for the Safety Population (defined as all participants who received the active vaccination or placebo, and for whom any post-dose data is available). ("All summaries and analysis of safety data will be presented for the Safety Population.")
- R002 [treatment_groups] Participants will be grouped by vaccination regimen received, with placebo participants considered the fifth Vaccination Group (Group 1: Full IHV01/A244; Group 2: Fractional IHV01/A244; Group 3: Full IHV01/A244 + ALFQ; Group 4: Fractional IHV01/A244 + ALFQ; and placebo). ("For analysis purposes, participants will be grouped by vaccination regimen received, so placebo participants will be considered the fifth Vaccination Group.")
- R003 [column_requirements] Summary tables will be structured with a column for each vaccination group in the order presented in the protocol and annotated with the total population size relevant to that table/vaccination group, including any missing observations. ("All summary tables will be structured with a column for each vaccination group in the order presented in the protocol and will be annotated with the total population size relevant to that table/vaccination group, including any missing observations.")
- R004 [endpoint] Solicited local reactogenicity symptoms include erythema, induration, pain/tenderness, swelling, and limitation of leg movement; solicited systemic reactogenicity symptoms include fever, tiredness, chills, myalgia, arthralgia, headache, nausea, and rash. ("symptoms of local (at the injection site) reactogenicity: erythema, induration, pain/tenderness, swelling and limitation of leg movement, and for symptoms of systemic reactogenicity: fever, tiredness, chills, myalgia, arthralgia, headache, nausea, and rash.")
- R005 [timepoints] The reactogenicity period evaluated is the first 7 days after vaccination (at any point during the reactogenicity period). ("at any point during the reactogenicity period (first 7 days after vaccination)")
- R006 [statistics] Report the number and percentage (or proportion) of participants experiencing each safety event. ("the number and proportion of participants experiencing each safety event at any point during the reactogenicity period (first 7 days after vaccination)")
- R007 [statistics] Percentages will be reported to the nearest whole number; values greater than zero but less than 1% will be presented as '<1'; values greater than 99% but less than 100% will be reported as '>99%'. Proportions, if presented, will be given to two decimal places (values greater than zero but less than 0.01 as '<0.01'). ("Proportions will be presented as two decimal places; values greater than zero but less than 0.01 will be presented as “<0.01”. Percentages will be reported to the nearest whole number; values greater than zero but less than 1% will be presented as “<1”; values greater than 99% but less than 100% will be reported as “>99%”.")
- R008 [confidence_intervals] Report the associated exact 95% Clopper-Pearson confidence interval for the underlying probability of the event. ("associated 95% exact Clopper-Pearson CI for the underlying probability of the event")
- R009 [analysis_methods] Calculated confidence intervals will be used to compare pairs of individual vaccination groups instead of formal hypothesis testing; when CIs for the same event in two groups do not overlap, this corresponds to a p-value of less than 0.05 for the analogous exact binomial test. Collapsed comparisons between collapsed groups (Groups 1+2 vs. Groups 3+4 and Groups 1+3 vs. Groups 2+4) will be evaluated via exact binomial tests (or Chi-squared tests if computational challenges arise). ("The likelihood of reporting AEs, SAEs, and AESIs will be compared between collapsed groups (Groups 1+2 vs. Groups 3+4 to assess ALFQ safety, Groups 1+3 vs. Groups 2+4 to assess vaccine dose) via exact binomial tests. If computational challenges arise, Chi-squared tests may be used instead. Calculated confidence intervals will be used to compare pairs of individual vaccination groups, instead of formal hypothesis testing; when CIs for the same event in two groups do not overlap, this corresponds to a p-value of less than 0.05 for the analogous exact binomial test.")
- R010 [missing_data] No imputation will be performed for missing values, and the number of non-missing values in each group will be described. ("No imputation will be performed for missing values. Outliers will not be excluded from the primary analyses but will be discussed in the analysis report. The number of non-missing values in each group will be described for all analyses.")
- R011 [denominator] The denominator for percentages will be based on the number of non-missing observations for an assessment or based on the number of participants in a population, described for each exhibit. ("The denominator for the percentages may be based on the number of non-missing observations for an assessment or based on the number of participants in a population. This will be described for each exhibit.")

### RESP30X-EBA__14.1.2: Demographic Data

Shell page images: [RESP30X-EBA__14.1.2__Reference_Page_38.png](reference_pages/RESP30X-EBA__14.1.2__Reference_Page_38.png), [RESP30X-EBA__14.1.2__Reference_Page_39.png](reference_pages/RESP30X-EBA__14.1.2__Reference_Page_39.png)
Acceptable templates: TBL_VARIABLE_SUMMARY

**Reference (shell elements)**

- S001 [population] Analysis population stated as Safety Population (p.38: "Safety Population")
- S002 [row] Categorical variable block for Gender with categories Male, Female, Total (p.38: "Gender
Male
Female
Total")
- S003 [row] Categorical variable block for Race with categories Caucasian, Black, Coloured, Other, Total (p.38: "Race
Caucasian
Black
Coloured
Other
Total")
- S004 [row] Continuous variable block for Age (yr) (p.39: "Age (yr)")
- S005 [row] Continuous variable block for Weight (kg) (p.39: "Weight (kg)")
- S006 [row] Continuous variable block for Height (m) (p.39: "Height (m)")
- S007 [row] Continuous variable block for BMI (kg/m^2) (p.39: "BMI (kg/m^2)")
- S008 [statistic] Descriptive statistics for continuous parameters: n, Mean, SD, Median, Q1-Q3, Min-Max (p.39: "n
Mean
SD
Median
Q1-Q3
Min- Max")

**Supporting evidence in the SAP body**

- R001 [analysis_population] The demographic data analysis will be performed on the Safety Population (defined as all randomised participants who took at least one dose of study treatment). ("Summary statistics will be calculated for age, race and gender, height, weight, and body mass index (BMI) for the Safety Population.")
- R002 [treatment_groups] Demographic data will be summarised by treatment and overall. ("Demographic data will be summarised by treatment and overall.")
- R003 [endpoint] Demographic characteristics to be summarised include age, race, gender, height, weight, and body mass index (BMI). ("Summary statistics will be calculated for age, race and gender, height, weight, and body mass index (BMI) for the Safety Population.")
- R004 [statistics] Summary statistics for continuous variables will include number (n), mean, standard deviations (SD), median, first quartile (Q1), third quartile (Q3), minimum (min), and maximum (max); skewed continuous variables will be expressed as median with inter-quartile range, and normal data as mean with SD. ("Descriptive summaries will be presented using summary statistics (e.g. number (n), mean, standard deviations (SD), median, first quartile (Q1), third quartile (Q3), minimum (min), maximum (max)) for continuous variables or number and percentage n (%) for categorical/discrete variables. Continuous variables will be expressed as median with inter- quartile range for skewed data and mean with SD for normal data.")
- R005 [statistics] Categorical/discrete variables will be summarised using number and percentage n (%). Percentages will not be provided for a zero count, and 100% will be provided to zero decimal places. ("number and percentage n (%) for categorical/discrete variables. Continuous variables will be expressed as median with inter- quartile range for skewed data and mean with SD for normal data. The percentages will not be provided for a zero count. The mean, median, SD, Q1, and Q3 will be presented to 1 more decimal place (dp) than the raw data, and min and max to the same number of dps as the raw data. Percentages will not be provided for a zero count and 100% will be provided to zero dps.")
- R006 [statistics] Decimal presentation rules: mean, median, SD, Q1, and Q3 will be presented to 1 more decimal place than the raw data; min and max will be presented to the same number of decimal places as the raw data. ("The mean, median, SD, Q1, and Q3 will be presented to 1 more decimal place (dp) than the raw data, and min and max to the same number of dps as the raw data.")
- R007 [missing_data] No missing data will be replaced, and missing values will be shown in summaries as missing. ("Handling of Dropouts or Missing Data: No missing data will be replaced, and it will be shown in any summaries as missing for all analyses.")
- R008 [timepoints] In the event of more than a single data point prior to the administration of trial medication, baseline is defined as the first of these observations. ("In the event of more than a single data point (for a particular variable) prior to the administration of trial medication, “baseline” will be regarded as the first of these observations.")

### RESP30X-EBA__14.1.3: Medical History

Shell page images: [RESP30X-EBA__14.1.3__Reference_Page_40.png](reference_pages/RESP30X-EBA__14.1.3__Reference_Page_40.png)
Acceptable templates: TBL_CODED_TERM_HIERARCHY

**Reference (shell elements)**

- S001 [row] Table title displaying table number and description (p.40: "Table 14.1.3: Medical History")
- S002 [population] Target population definition (p.40: "Safety Population")
- S003 [column] Treatment group column header 1 (p.40: "RESP301tds")
- S004 [column] Treatment group column header 2 (p.40: "RESP301qd")
- S005 [column] Treatment group column header 3 (p.40: "RESP301bd")
- S006 [column] Treatment group column header 4 (p.40: "RESP301tdsHR")
- S007 [statistic] Reported summary statistics indicator (p.40: "n (%)")
- S008 [row] Overall condition flag summary row (p.40: "Subjects With Any History")
- S009 [row] System Organ Class hierarchy category level row (p.40: "SOC1")
- S010 [row] Preferred term hierarchy row (p.40: "Preferred term 1")
- S011 [row] Instruction note for repeating SOC and PT rows (p.40: "< repeat for all SOC and Preferred Terms >")

**Supporting evidence in the SAP body**

- R001 [analysis_population] The analysis will be conducted on the Safety Population. ("The results of the medical history (refer to Adverse Events for an explanation regarding the coding of medical history), vital signs, safety laboratory values, and physical examination at baseline/screening will be tabulated by treatment for the Safety Population.")
- R002 [treatment_groups] Medical history results will be tabulated by treatment group. ("The results of the medical history (refer to Adverse Events for an explanation regarding the coding of medical history), vital signs, safety laboratory values, and physical examination at baseline/screening will be tabulated by treatment for the Safety Population.")
- R003 [timepoints] Medical history evaluated at baseline/screening. ("The results of the medical history (refer to Adverse Events for an explanation regarding the coding of medical history), vital signs, safety laboratory values, and physical examination at baseline/screening will be tabulated by treatment for the Safety Population.")
- R004 [analysis_methods] Medical history will be coded following the coding explanation provided for Adverse Events (using MedDRA). ("The results of the medical history (refer to Adverse Events for an explanation regarding the coding of medical history), vital signs, safety laboratory values, and physical examination at baseline/screening will be tabulated by treatment for the Safety Population.")
- R005 [row_requirements] Events are coded using the Medical Dictionary for Regulatory Activities (MedDRA) and presented by Preferred Term within each MedDRA System Organ Class (SOC). ("All adverse events will be coded using the Medical Dictionary for Regulatory Activities (MedDRA) and will be presented by Preferred Term within each MedDRA System Organ Class (SOC).")
- R006 [missing_data] No missing data will be replaced; missing data will be shown in summaries as missing. ("Handling of Dropouts or Missing Data: No missing data will be replaced, and it will be shown in any summaries as missing for all analyses.")
- R007 [statistics] Categorical/discrete variables will be summarized using count and percentage n (%). Percentages will not be provided for zero counts, and 100% will be displayed to 0 decimal places. ("Descriptive summaries will be presented using summary statistics (e.g. number (n), mean, standard deviations (SD), median, first quartile (Q1), third quartile (Q3), minimum (min), maximum (max)) for continuous variables or number and percentage n (%) for categorical/discrete variables. Continuous variables will be expressed as median with inter- quartile range for skewed data and mean with SD for normal data. The percentages will not be provided for a zero count. The mean, median, SD, Q1, and Q3 will be presented to 1 more decimal place (dp) than the raw data, and min and max to the same number of dps as the raw data. Percentages will not be provided for a zero count and 100% will be provided to zero dps.")

### RESP30X-EBA__14.3.2.1.2: Clinical Safety Laboratory Tests – Haematology Change from Baseline over time

Shell page images: [RESP30X-EBA__14.3.2.1.2__Reference_Page_51.png](reference_pages/RESP30X-EBA__14.3.2.1.2__Reference_Page_51.png)
Acceptable templates: TBL_PARAMETER_BY_VISIT

**Reference (shell elements)**

- S001 [other] Table title (p.51: "Table 14.3.2.1.2: Clinical Safety Laboratory Tests – Haematology Change from Baseline over time")
- S002 [population] Target population (p.51: "Safety Population")
- S003 [column] All participants column header (p.51: "All participants")
- S004 [column] Treatment group RESP301tds column header with n (%) subheader (p.51: "RESP301tds 
n (%)")
- S005 [column] Treatment group RESP301qd column header with n (%) subheader (p.51: "RESP301qd 
n (%)")
- S006 [column] Treatment group RESP301bd column header with n (%) subheader (p.51: "RESP301bd 
n (%)")
- S007 [column] Treatment group RESP301tdsHR column header with n (%) subheader (p.51: "RESP301tdsHR 
n (%)")
- S008 [row] Parameter row header (p.51: "Basophils (%)")
- S009 [row] Timepoint row header (p.51: "Day 1")
- S010 [statistic] Sample size statistic row (p.51: "n")
- S011 [statistic] Mean statistic row (p.51: "Mean")
- S012 [statistic] Standard Deviation statistic row (p.51: "SD")
- S013 [statistic] Median statistic row (p.51: "Median")
- S014 [statistic] First and third quartiles statistic row (p.51: "Q1-Q3")
- S015 [statistic] Minimum and maximum statistic row (p.51: "Min- Max")
- S016 [other] Parameter repetition instruction (p.51: "< repeat for all parameters >")

**Supporting evidence in the SAP body**

- R001 [analysis_population] Summaries will be presented for the Safety Population (all randomised participants who took at least one dose of study treatment). ("The Safety analysis population will consist of all randomised participants who took at least one dose of study treatment.")
- R002 [endpoint] Safety laboratory haematology parameters change from baseline. ("The recorded values and the change from baseline will be summarized by treatment and time of collection.")
- R003 [treatment_groups] Summaries are presented by treatment group. ("The recorded values and the change from baseline will be summarized by treatment and time of collection.")
- R004 [timepoints] Summaries are evaluated and reported by time of collection over the course of the study. ("The recorded values and the change from baseline will be summarized by treatment and time of collection.")
- R005 [timepoints] Baseline is defined as the first observation in the event of more than a single data point prior to trial medication administration. ("In the event of more than a single data point (for a particular variable) prior to the administration of trial medication, “baseline” will be regarded as the first of these observations.")
- R006 [statistics] Descriptive summary statistics for continuous variables will include number (n), mean, SD, median, Q1, Q3, minimum, and maximum, expressed as median with inter-quartile range for skewed data and mean with SD for normal data. ("Descriptive summaries will be presented using summary statistics (e.g. number (n), mean, standard deviations (SD), median, first quartile (Q1), third quartile (Q3), minimum (min), maximum (max)) for continuous variables or number and percentage n (%) for categorical/discrete variables. Continuous variables will be expressed as median with inter- quartile range for skewed data and mean with SD for normal data.")
- R007 [missing_data] No missing data will be replaced, and missing data will be presented as missing in all summaries. ("Handling of Dropouts or Missing Data: No missing data will be replaced, and it will be shown in any summaries as missing for all analyses.")

### B3461058__15.1.1: Number and Percentage of Patients in Each Analysis Set

Shell page images: [B3461058__15.1.1__Reference_Page_18.png](reference_pages/B3461058__15.1.1__Reference_Page_18.png)
Acceptable templates: TBL_CRITERION_COUNTS

**Reference (shell elements)**

- S001 [row] Stub header for analysis set categories (p.18: "Analysis 
Set")
- S002 [column] Grade 0 column with sample size N (p.18: "Grade 0
(N=XX)")
- S003 [column] Grade 1 column with sample size N (p.18: "Grade 1
(N=XX)")
- S004 [column] Grade 2 column with sample size N (p.18: "Grade 2
(N=XX)")
- S005 [column] Grade 3 column with sample size N (p.18: "Grade 3
(N=XX)")
- S006 [column] Unknown grade column with sample size N (p.18: "Unknown grade
(N=XX)")
- S007 [column] Total column with sample size N (p.18: "Total
(N=XX)")
- S008 [row] Selected row category with No and Yes subrows (p.18: "Selected
No
xx (xx.x%)
Yes
xx (xx.x%)")
- S009 [row] FAS1 row category with No and Yes subrows (p.18: "FAS1
No
xx (xx.x%) xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)
Yes xx (xx.x%) xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)")
- S010 [row] FAS2 row category with No and Yes subrows (p.18: "FAS2
No
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)
Yes
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)")
- S011 [row] FAS3 row category with No and Yes subrows (p.18: "FAS3
No
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)
Yes
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)")
- S012 [row] FAS4 row category with No and Yes subrows (p.18: "FAS4
No
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)
Yes
xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)")
- S013 [row] Safety Set row category with No and Yes subrows (p.18: "Safety Set No
xx (xx.x%) xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)
Yes xx (xx.x%) xx (xx.x%) xx (xx.x%) xx (xx.x%)
xx (xx.x%)
xx (xx.x%)")
- S014 [statistic] Count and percentage format (p.18: "xx (xx.x%)")

**Supporting evidence in the SAP body**

- R001 [statistics] Report the number and percentage of patients for each analysis set ("Number and Percentage of Patients in Each Analysis Set")
- R002 [row_requirements] Report categories for each analysis set including Full Analysis Set 1 (FAS1), Full Analysis Set 2 (FAS2), Full Analysis Set 3 (FAS3 with FAS 3.1 and FAS 3.2), and Safety Analysis Set (SAF) ("5 ANALYSIS SETS/POPULATIONS 5.1 FULL ANALYSIS SET Full Analysis Set 1 – Primary population Full Analysis Set 1 (FAS1) includes all patients who meet eligibility (inclusion/exclusion) criteria and with a radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD/99mTc-PYP/99mTc-HMDP. Full Analysis Set 2 – All FAS1 patients with positive scintigraphy (grade 1, 2 or 3) Full Analysis Set 2 (FAS2) is a subset of FAS1 patients with grading of cardiac retention equal to grade 1, grade 2 or grade 3.")
- R003 [missing_data] Missing data will not be imputed ("Missing data will not be imputed.")

### B3461058__15.1.2-FAS1-2: Demography and Baseline Characteristics – FAS1, 2

Shell page images: [B3461058__15.1.2-FAS1-2__Reference_Page_18.png](reference_pages/B3461058__15.1.2-FAS1-2__Reference_Page_18.png), [B3461058__15.1.2-FAS1-2__Reference_Page_19.png](reference_pages/B3461058__15.1.2-FAS1-2__Reference_Page_19.png)
Acceptable templates: TBL_VARIABLE_SUMMARY

**Reference (shell elements)**

- S001 [population] Target population FAS1, 2 (p.18: "Table 15.1.2 Demography and Baseline Characteristics – FAS1, 2")
- S002 [column] Grade 0 column (p.18: "Grade 0")
- S003 [column] FAS 2 super-header spanning Grade 1, Grade 2, Grade 3, Grade 1 or 2 or 3 (p.18: "FAS 2")
- S004 [column] Grade 1 sub-column (p.18: "Grade 1")
- S005 [column] Grade 2 sub-column (p.18: "Grade 2")
- S006 [column] Grade 3 sub-column (p.18: "Grade 3")
- S007 [column] Grade 1 or 2 or 3 sub-column (p.18: "Grade 1 or 2 
or 3")
- S008 [column] Total (FAS 1) column (p.18: "Total (FAS 1)")
- S009 [row] Age (years) continuous summary block (p.18: "Age (years)")
- S010 [statistic] Continuous summary statistics (p.18: "Mean ± SD")
- S011 [statistic] Continuous quartiles statistic (p.18: "Q1 ; Q3")
- S012 [statistic] Continuous range statistic (p.18: "Min. ; Max.")
- S013 [statistic] Missing count (p.18: "Missing")
- S014 [row] Age (in class) categorical summary block (p.18: "Age (in class)")
- S015 [row] Gender categorical summary block (p.19: "Gender")
- S016 [row] Weight (kg) continuous summary block (p.19: "Weight (kg)")
- S017 [row] BMI (kg/m²) continuous summary block (p.19: "BMI (kg/m²)")

**Supporting evidence in the SAP body**

- R001 [analysis_population] Full Analysis Set 1 (FAS1) and Full Analysis Set 2 (FAS2) ("FAS1, 2")
- R002 [analysis_population] FAS1 comprises all patients meeting eligibility (inclusion/exclusion) criteria who had a radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD/99mTc-PYP/99mTc-HMDP. ("Full Analysis Set 1 (FAS1) includes all patients who meet eligibility (inclusion/exclusion) criteria and with a radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD/99mTc-PYP/99mTc-HMDP.")
- R003 [analysis_population] FAS2 is a subset of FAS1 patients with grading of cardiac retention equal to grade 1, grade 2 or grade 3. ("Full Analysis Set 2 (FAS2) is a subset of FAS1 patients with grading of cardiac retention equal to grade 1, grade 2 or grade 3.")
- R004 [endpoint] Demography and baseline characteristics ("Demography and Baseline Characteristics")
- R005 [missing_data] Missing data will not be imputed. ("Missing data will not be imputed.")
- R006 [statistics] For quantitative variables, summarize number of filled and missing data, mean, standard deviation, median, 1st and 3rd quartiles, minimum, and maximum. ("Quantitative variables will be described using number of filled and missing data, mean, standard deviation, median, 1st and 3rd quartiles, minimum and maximum.")
- R007 [confidence_intervals] The 95% CI of the mean will be provided for quantitative variables assuming a normal distribution. ("The 95%CI of the mean will also be provided, assuming a normal distribution.")
- R008 [statistics] In case of departure from normality for quantitative variables, results will be interpreted based on median and IQR. ("In case of departure from normality, results will be interpreted based on median and Interquartile Range (IQR).")
- R009 [statistics] For qualitative variables, summarize number of filled and missing data, and for each modality, frequency and percentage. ("Qualitative variables will be described using number of filled and missing data and, for each modality, the frequency and percentage (referring to filled data).")
- R010 [denominator] Percentages for qualitative variables refer to filled data. ("frequency and percentage (referring to filled data).")
- R011 [confidence_intervals] A 95% confidence interval will be associated to binomial proportions using the Wilson score method. ("A 95% confidence interval (CI) will be associated to binomial proportions using the Wilson score method.")

### B3461058__15.2.1: Prevalence of Patients with Cardiac Fixation at the Radionuclide Bone Scintigraphy and / or SPECT Performed – FAS1

Shell page images: [B3461058__15.2.1__Reference_Page_20.png](reference_pages/B3461058__15.2.1__Reference_Page_20.png)
Acceptable templates: TBL_RESPONSE_RATE

**Reference (shell elements)**

- S001 [population] Target population FAS1 specified in title (p.20: "FAS1")
- S002 [column] Total column with N header (p.20: "Total
(N=XX)")
- S003 [column] Variable header column (p.20: "Variable(s)")
- S004 [row] Primary endpoint row label (p.20: "Prevalence of patients with cardiac fixation at the radionuclide bone scintigraphy and 
/or SPECT performed")
- S005 [row] Confidence interval row label (p.20: "IC95%")
- S006 [statistic] Subject count and percentage (p.20: "xx (xx.x%)")
- S007 [statistic] 95% confidence interval bounds (p.20: "[xx.x% - xx.x%]")

**Supporting evidence in the SAP body**

- R001 [analysis_population] The analysis must be conducted on Full Analysis Set 1 (FAS1), defined as all patients who meet eligibility (inclusion/exclusion) criteria and have a radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD/99mTc-PYP/99mTc-HMDP. ("Full Analysis Set 1 (FAS1) includes all patients who meet eligibility (inclusion/exclusion) criteria and with a radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD/99mTc-PYP/99mTc-HMDP.")
- R002 [endpoint] Prevalence of patients with cardiac fixation at the radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD or 99mTc-PYP or 99mTc-HMDP, where cardiac fixation is defined as cardiac retention of grade 1, grade 2, or grade 3, and without cardiac fixation is defined as grade 0. ("Patients with cardiac fixation at the radionuclide bone scintigraphy and/or SPECT performed with 99mTc-DPD or 99mTc-PYP or 99mTc-HMDP will be defined as patients with a cardiac retention of grade 1, grade 2 or grade 3. Patients without cardiac fixation at the radionuclide bone scintigraphy performed and/or SPECT with 99mTc-DPD or 99mTc-PYP or 99mTc-HMDP will be defined as patients with a cardiac retention of grade 0.")
- R003 [statistics] Provide the count (frequency) and percentage/prevalence along with the number of filled and missing data. ("Qualitative variables will be described using number of filled and missing data and, for each modality, the frequency and percentage (referring to filled data).")
- R004 [confidence_intervals] Report a 95% confidence interval for the percentage/prevalence calculated using the Wilson score method for binomial proportions. ("A 95% confidence interval (CI) will be associated to binomial proportions using the Wilson score method.")
- R005 [denominator] Percentages must refer to filled data. ("Qualitative variables will be described using number of filled and missing data and, for each modality, the frequency and percentage (referring to filled data).")
- R006 [missing_data] Missing data will not be imputed. ("Missing data will not be imputed.")
