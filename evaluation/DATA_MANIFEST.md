# Data manifest

Every SAP this project uses, what it was used for, where to get it, and how the evaluation cases are split.
Machine-readable versions: [`sap_manifest.csv`](sap_manifest.csv) (one row per SAP) and [`cases.csv`](cases.csv) (one row per evaluation case).

All SAPs are public documents posted on ClinicalTrials.gov. No patient-level data is used anywhere in the project.

## 1. Roles

| Role | SAPs | What is used | Used to build or tune the agent? |
|---|---|---|---|
| **library** | 6 | The TFL shells in each SAP's appendix (431 source shells) | Yes: they were abstracted into the generic template library (16 templates, 66 presets) the agent retrieves from |
| **dev** | 3 | 9 target tables: SAP body as input, appendix shell as reference | Yes: development and ablation set |
| **test** | 1 | 7 target tables: SAP body pages 4–21 as input, section 12 mock shells as reference | No: frozen held-out set (see prior-use note) |

No study appears in more than one role (checked in code by `evaluation_dataset.check_registry`).

## 2. SAPs

### Library (template sources)

These PDFs are committed under `library/studies/<study>/original/`. Their shells were transcribed into `library/TFL_Template_Library/` (431 DOCX, all approved) and then generalised into `generic_template_library/` (v1.0.0, approved 2026-11-26). At run time the agent only reads `generic_template_library/`; the 431 historical shells are never used as evidence for a new SAP.

| Study | NCT | SAP | Repo copy (SHA-256, first 12) | Shells used |
|---|---|---|---|---|
| P-VCNA-003 | [NCT05673811](https://clinicaltrials.gov/study/NCT05673811) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/11/NCT05673811/SAP_001.pdf) | `SAP_001_11 copy 2.pdf` (343e8554fae1) | 64: 25 T, 37 L, 2 F |
| ARV-471-BC-201 | [NCT05549505](https://clinicaltrials.gov/study/NCT05549505) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/05/NCT05549505/SAP_001.pdf) | `SAP_001_05 copy.pdf` (ac6ebc7497c8) | 106: 64 T, 29 L, 13 F |
| CPX-POM-001 | [NCT04608045](https://clinicaltrials.gov/study/NCT04608045) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/45/NCT04608045/SAP_001.pdf) | `SAP_001_45 copy.pdf` (13956459d19e) | 61: 27 T, 33 L, 1 F |
| OMO-103-01 | [NCT04808362](https://clinicaltrials.gov/study/NCT04808362) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/62/NCT04808362/SAP_001.pdf) | `SAP_001_62 copy.pdf` (1aa3f12d5e1f) | 37: 20 T, 16 L, 1 F |
| WTX-330x2101 | [NCT05678998](https://clinicaltrials.gov/study/NCT05678998) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/98/NCT05678998/SAP_001.pdf) | `SAP_001_98 copy.pdf` (62eff36b7554) | 93: 35 T, 56 L, 2 F |
| SP11631 | [NCT04174599](https://clinicaltrials.gov/study/NCT04174599) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/99/NCT04174599/SAP_001.pdf) | `SAP_001_99 copy.pdf` (513b744f284e) | 70: 37 T, 32 L, 1 F |

Full hashes, SAP versions and shell page ranges are in `sap_manifest.csv`. Per-shell provenance (source page, section, approval) is in each study's `Study_Metadata.json` and `source_registry/`.

### Dev

| Study | NCT | SAP (downloaded at run time) | Agent input | Tables |
|---|---|---|---|---|
| RV546 | [NCT04658667](https://clinicaltrials.gov/study/NCT04658667) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/67/NCT04658667/SAP_001.pdf) | pp. 8–26 | 5, 14, 16 |
| RESP30X-EBA | [NCT06041919](https://clinicaltrials.gov/study/NCT06041919) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/19/NCT06041919/SAP_001.pdf) | pp. 1–36 | 14.1.2, 14.1.3, 14.3.2.1.2 |
| B3461058 | [NCT03842163](https://clinicaltrials.gov/study/NCT03842163) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/63/NCT03842163/SAP_001.pdf) | pp. 1–17 | 15.1.1, 15.1.2-FAS1-2, 15.2.1 |

The PDFs are not committed; `evaluation_dataset.resolve_pdf` downloads each one and refuses it unless its SHA-256 matches the frozen value. Case list: [`dev/Dev_Set.md`](dev/Dev_Set.md).

### Test (held-out)

| Study | NCT | SAP (downloaded at run time) | Agent input | Tables |
|---|---|---|---|---|
| RP6530-2101 (Tenalisib) | [NCT05021900](https://clinicaltrials.gov/study/NCT05021900) | [SAP_001.pdf](https://cdn.clinicaltrials.gov/large-docs/00/NCT05021900/SAP_001.pdf) (`SAP_001_00.pdf`) | pp. 4–21 | 14.1.3.1, 14.2.2.1, 14.2.3.1, 14.3.1.1, 14.3.1.6, 14.3.2.1, 14.3.6.1 |

Labeled cases: [`heldout/RP6530-2101_Test_Set.json`](heldout/RP6530-2101_Test_Set.json) (readable: [`.md`](heldout/RP6530-2101_Test_Set.md)).

## 3. Evaluation set

| | Dev (9 cases) | Test (7 cases) |
|---|---|---|
| Input | Target title + SAP body pages | Target title + SAP body pages 4–21 |
| Reference answer | Appendix shell of the same SAP, as 132 atomic elements (title, columns, rows, statistics, population, footnotes) with page and verbatim quote; page images in `dev/reference_pages/` | Section 12 mock shell of the same SAP, written out per case: columns, rows, footnotes, population; page images in `heldout/reference_pages/` |
| Supporting evidence | 72 requirements the SAP body states for the 9 tables, each with a verbatim body quote | Verbatim SAP-body quotes with page numbers, per case and study-wide; each quote is re-found in the PDF on every run (`heldout_dataset.check_pdf`) |
| Leakage guard | Reference pages are after the appendix boundary and outside the input range | Input pages contain no `Table 14.x` text and no section 12 heading; table of contents excluded |
| Frozen | Case list, pages and PDF hashes in `evaluation_dataset.STUDIES` | Case list in the test-set JSON; SHA-256 of all 670 agent files in [`heldout/Agent_Freeze_Manifest.json`](heldout/Agent_Freeze_Manifest.json) (combined `f526ceda…`) |
| Labels file | [`dev/Dev_Set.json`](dev/Dev_Set.json) | [`heldout/RP6530-2101_Test_Set.json`](heldout/RP6530-2101_Test_Set.json) |

**Reviewing the test labels.** The reference rows, columns and footnotes were transcribed from the mock shells and the supporting quotes were selected from the SAP body; the page numbers and quotes are machine-checked against the PDF on every run, but the structural content should be checked by a person against shell pages 30–61 before it is reported as manually reviewed.

**Freeze check.** `python -c "from tfl_agent.agent.heldout_dataset import freeze_check; print(freeze_check())"` prints `unchanged_since_freeze: True` on this branch (checked 2026-12-10).

**Prior use of the test SAP.** RP6530-2101 was the demo study of the early retrieval phases (body pages 4–21; tables 14.1.3.1 and 14.2.3.1 were demo targets). Results are therefore reported on all 7 cases and on the 5 never-targeted cases separately. No study-specific text from it is in the template library, the convention KB or the prompts.

## 4. Other data in the repository

| Path | What it is |
|---|---|
| `knowledge/clinical_convention_kb.yaml` | ICH E3 / FDA-style presentation defaults for the 9 table families, with sources (needs statistician review) |
| `demo_cache/RP6530-2101/` | 14 DeepSeek + 8 Gemini responses for key-free replay of the 7 test tables in the interface |
| `input/synthetic_sap.pdf`, `examples/` | Synthetic fixtures for the midterm MVP only |
| `evaluation/phase64d_development_review.json` | Qualitative development review of claims from library studies, not gold |

## 5. Known gaps

1. **Dev reference answers are judge-elicited.** They were produced by the Gemini evaluation judge from the shell page images and exported from dev run `20261210T033044Z`. They are not yet manually reviewed; `dev/Dev_Set.md` lists each element next to links to its page image for that review.
2. **Response caches are committed** in `dev/cache/` (dev runs, 242 files) and `heldout/cache/` (held-out run, 200 files): model responses only, no keys. Notebooks 34 and 35 copy them into their run cache, so a run with both API switches off reproduces the reported numbers without new calls.
3. **Library NCT identifiers** were matched by protocol number and by the ClinicalTrials.gov document folder (the `SAP_001_NN` file names carry the last two NCT digits). The repo copies have not been byte-compared with fresh downloads.
4. **Test SAP hash** is recorded per run rather than pinned in code. The reported run used SHA-256 `01700c9d98314e587c49b1123a232b585c17b0046d0e27eefaadd7b0add9fe2a`.
