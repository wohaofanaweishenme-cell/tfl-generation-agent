# Development set: 9 tables from 3 public SAPs

- **Split:** dev. These cases were used during development (prompt contract, token-limit compatibility fixes, retrieval preparation, the KB / validation v2 / study-profile ablation and the end-to-end round in notebook 34). Scores on them are development results, not an independent test.
- **Agent input:** the SAP body pages listed per study. Reference pages start at or after the appendix boundary and never enter the agent (`evaluation_dataset.validate_ranges`).
- **Reference:** the table shell in each SAP's appendix (the official shell published with the SAP, not programmed TFL output).
- **Reference answers:** in the current runs the reference elements are elicited by the Gemini judge from the shell page images (`Shell_Reference.json`) and from the full SAP body (`Spec_Reference.json`). They are cached with the runs but have not been manually reviewed or exported into this file (`reference: null`). See [DATA_MANIFEST.md](../DATA_MANIFEST.md#known-gaps).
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
