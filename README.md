# TFL Shell Generation Agent

An agent that reads a clinical-trial **Statistical Analysis Plan (SAP)** and drafts an **editable Word table shell** for a requested TFL (Table, Figure, Listing), with every study-specific element traced to a verbatim SAP quote and every gap left as an open review question.

> Research prototype. Shells are drafts for a statistician to review; nothing here is validated for clinical or regulatory use.

## What it does

```
SAP PDF + target table (number | title)
  1. Parse & chunk the SAP body (PyMuPDF; you choose the body pages)
  2. Retrieve evidence: BGE-small embeddings + BM25, fused with RRF
  3. Match a template from the generic library (DeepSeek)
  4. Extract a specification: population, columns, rows, statistics, footnotes, each with a SAP quote (DeepSeek)
  5. Validate claims: literal quote check + one Gemini review per table
  6. Study profile: treatment groups, visits, analysis sets from the SAP (one Gemini call per SAP)
  7. Adapt the template with the clinical convention KB and render a native Word table (DOCX)
```

Outputs per table: `Generated_TFL_<id>.docx`, `Adapted_Shell_Spec.json`, `Adaptation_Audit.json` (where every cell came from), `Generation_Summary.json`, plus the retrieved evidence and validation reports.

Main code: `src/tfl_agent/agent/` (`unified_pipeline.py`, `extraction_v2.py`, `validation_v2.py`, `study_profile.py`, `convention_kb.py`, `draft_shell_generation.py`), the template library in `generic_template_library/`, the KB in `knowledge/clinical_convention_kb.yaml`, and the web interface in `interface/`.

## Requirements

- Python 3.11 or newer, Git. A GPU is optional (retrieval runs on CPU).
- Python packages: listed in `pyproject.toml` (`PyMuPDF`, `python-docx`, `jsonschema`, `openai`, `PyYAML`; extras `retrieval` = `sentence-transformers`, `numpy`; `test` = `pytest`, `nbformat`, `nbclient`). The notebooks pin `transformers==4.57.6`, `sentence-transformers==5.7.0`, `PyMuPDF==1.28.2`; the interface also needs `gradio>=5`.
- The embedding model `BAAI/bge-small-en-v1.5` (revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`) is downloaded from Hugging Face on first use.
- Internet access to ClinicalTrials.gov, to download the dev and test SAPs (see [Data](#data)).

### API access (only for live runs)

| Service | Used for | Model | Key name |
|---|---|---|---|
| DeepSeek (`https://api.deepseek.com`, OpenAI-compatible) | template matching + specification extraction, 2 calls per table | `deepseek-flash` | `DEEPSEEK_API_KEY` |
| Google Gemini (`generativelanguage.googleapis.com`) | claim review (1 per table), study profile (1 per SAP) | `gemini-3.6-flash` | `GEMINI_API_KEY` |
| Google Gemini | evaluation judge only (notebooks 34 and 35) | `gemini-3.8-flash` | `GEMINI_API_KEY` |

**No keys are in this repository and none are needed to replay cached runs.** For live runs, put keys in Colab Secrets (key icon in the Colab sidebar) or in environment variables. Never commit them. Every paid call is off by default (`AUTHORIZE_DEEPSEEK = False`, `AUTHORIZE_GEMINI = False`) and is capped per run.

## Quick start: Google Colab

The final notebooks live in Google Drive under `Colab Notebooks/agent/ultra/` and are also in `notebooks/` here. Each one clones this repository (branch `feature/convention-kb-mapping`), installs it and runs the tests it depends on, so you only need to open it and run the cells in order. Outputs go to `ultra/` in your Drive.

| Notebook | What it does | Paid calls |
|---|---|---|
| [`36_Interactive_Interface_Colab.ipynb`](https://colab.research.google.com/github/wohaofanaweishenme-cell/tfl-generation-agent/blob/feature/convention-kb-mapping/notebooks/36_Interactive_Interface_Colab.ipynb) | **Start here.** Launches the web interface: pick the bundled example SAP or upload one, choose tables, Run, and download the DOCX/ZIP | None in Replay mode |
| [`35_Heldout_Test_Colab.ipynb`](https://colab.research.google.com/github/wohaofanaweishenme-cell/tfl-generation-agent/blob/feature/convention-kb-mapping/notebooks/35_Heldout_Test_Colab.ipynb) | Held-out test on 7 tables of RP6530-2101: leakage checks, baseline arm A vs full system arm E, Gemini judge with 2 repeats, report | ≈ 21 DeepSeek + ≈ 78 Gemini when switched on |
| [`34_E2E_Full_Pipeline_Colab.ipynb`](https://colab.research.google.com/github/wohaofanaweishenme-cell/tfl-generation-agent/blob/feature/convention-kb-mapping/notebooks/34_E2E_Full_Pipeline_Colab.ipynb) | Full end-to-end run on the 9 dev tables with fresh retrieval and fresh model calls, judged | ≈ 18 DeepSeek + ≈ 48 Gemini when switched on |

### Run the interface (notebook 36)

1. Open notebook 36 in Colab. Leave `USE_DRIVE = True` to keep outputs and reuse the held-out cache, or set it to `False` to run without Drive.
2. Run cell 1 (setup, about 3 minutes), then cell 2. Open the `*.gradio.live` link it prints.
3. In the app choose **Bundled example: RP6530-2101**, keep body pages **4–21**, keep the 7 preset tables, mode **Replay**, and press **Run**.
4. For each table you get the shell preview, specification claims with SAP quotes, the retrieved evidence, open review questions and the study profile, plus the DOCX and a ZIP of all outputs.

Replay serves model responses from `demo_cache/` (committed) and needs no key. A table whose inputs differ from the cached run (other body pages, other titles, a new SAP) shows `incomplete: cache miss`; switch to **Live** and enter keys for it. Live mode makes 2 DeepSeek + 1 Gemini calls per table plus 1 Gemini call per SAP.

## Local install

```bash
git clone --branch feature/convention-kb-mapping https://github.com/wohaofanaweishenme-cell/tfl-generation-agent.git
cd tfl-generation-agent
python -m venv .venv && source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e ".[retrieval,test]" gradio requests
```

Run the interface locally (replay works with no key):

```bash
python -m interface.app --out App_Outputs                   # add --share for a public link
# live mode: export DEEPSEEK_API_KEY=... GEMINI_API_KEY=...  before starting
```

The example SAP is looked up as `SAP_001_00.pdf` in the folders given with `--example-dir` and otherwise downloaded from ClinicalTrials.gov.

Use the agent from Python:

```python
from interface.pipeline import Backend, find_example_pdf, example_study

backend = Backend("App_Outputs", replay_dirs=["demo_cache"])          # keys: deepseek_key=..., gemini_key=...
study = example_study()                                              # RP6530-2101, 7 targets, pages 4-21
pdf = find_example_pdf(["."])                                        # looks for SAP_001_00.pdf here, else downloads it
run = backend.run(pdf, study["targets"], body_pages=study["body_pages"], mode="replay", study_id=study["study_id"])
```

## Test

```bash
# tests for the final agent (offline, about 10 s; the same set the notebooks run)
python -m pytest -q tests/test_heldout.py tests/test_draft_shell_generation.py tests/test_convention_kb.py \
  tests/test_validation_v2.py tests/test_study_profile.py tests/test_e2e.py tests/test_interface.py

# check that no agent file changed since the test set was frozen
python -c "from tfl_agent.agent.heldout_dataset import freeze_check; print(freeze_check())"
```

On 2026-12-10 the final-agent set gave 65 passed, 1 skipped (the skip needs `gradio`), and the freeze check gave `unchanged_since_freeze: True` (combined SHA-256 `f526ceda…`, 670 files). The full suite (`python -m pytest -q`, also run by GitHub Actions) gave 237 passed, 1 skipped. Nine midterm-MVP tests that depended on the old single-template fixture library were removed.

## Reproduce the reported results

All results (per case, per element, judge variance, ablation, success and failure examples) are collected in **[evaluation/results/](evaluation/results/README.md)** as Markdown and CSV.

### Held-out test (RP6530-2101, 7 tables)

Reported in `Heldout_Summary.md` (run of 2026-12-10, 3 judgings per shell):

| Subset | Arm | Shell strict (mean) | SD | Shell partial | Claim precision |
|---|---|---|---|---|---|
| All 7 cases | A baseline | 23.8% | 2.4% | 34.9% | 100.0% |
| All 7 cases | E full system | 45.6% | 0.3% | 55.6% | 98.0% |
| 5 never-targeted cases | A baseline | 25.3% | 0.6% | 33.3% | 100.0% |
| 5 never-targeted cases | E full system | 45.7% | 1.1% | 54.8% | 98.2% |

Scores are Gemini-judge estimates against the SAP's own mock shells, not expert gold. For 14.1.3.1 and 14.3.1.6 the judge's own reference extraction failed its quote check (9 and 1 elements with quotes not found on the shell page), so those two cases get no strict/partial shell score and the shell means cover the other cases (5 of 7, and 4 of 5 never-targeted).

**With no API cost:** run notebook 35 with both switches **off**. The responses of the reported run are committed in `evaluation/heldout/cache/` (21 DeepSeek, 1 profile, 7 reviewer, 42 judge + 2 × 14 repeat-judge responses; no keys) and cell 1 copies them into the run cache (`ultra/Heldout_Test/heldout_cache`). Every call is then read from the cache, keyed by a hash of the exact request, so cells 2–7 rebuild the dataset, retrieval, shells and report and print the table above without new calls. A request whose inputs changed (different code, pages or retrieval result) is a cache miss and is skipped, not paid for. Checked on 2026-12-10: a Colab CPU run of notebook 35 with both switches off made 0 new calls and produced a `Heldout_Summary.md` and `Per_Case.csv` identical to the reported ones. If a case ever misses the cache (for example after a library upgrade changes retrieval), it is reported as not attempted rather than paid for.

**Live:** turn on `AUTHORIZE_DEEPSEEK` and `AUTHORIZE_GEMINI` with keys in Colab Secrets. Cached calls are reused; only missing ones are paid for, up to the caps in cell 1.

### Dev set (9 tables)

Notebook 34, same procedure, with the cache committed in `evaluation/dev/cache/`. Reported dev result (run `20261210T033044Z`, full system E, 3 judgings): shell strict 47.4% (SD 1.0%), partial 58.1% (SD 0.5%); retained specification coverage 46.6%. These cases were used during development, so this is not an independent result.

## Data

See **[evaluation/DATA_MANIFEST.md](evaluation/DATA_MANIFEST.md)** for every SAP with its ClinicalTrials.gov link, SHA-256, role and tables. In short:

| Role | SAPs | Cases | Labels |
|---|---|---|---|
| Template library | 6 (P-VCNA-003, ARV-471-BC-201, CPX-POM-001, OMO-103-01, WTX-330x2101, SP11631) | 431 source shells → 16 templates / 66 presets | `library/`, `generic_template_library/` |
| Dev | 3 (RV546, RESP30X-EBA, B3461058) | 9 tables | [`evaluation/dev/Dev_Set.json`](evaluation/dev/Dev_Set.json) |
| Test (held-out) | 1 (RP6530-2101) | 7 tables | [`evaluation/heldout/RP6530-2101_Test_Set.json`](evaluation/heldout/RP6530-2101_Test_Set.json) |

All splits as one list: [`evaluation/cases.csv`](evaluation/cases.csv). The dev cases were used during development; only the test set is held out, and it was frozen with SHA-256 hashes of every agent file before it was run.

## Repository layout

```text
src/tfl_agent/              agent package (pipeline, extraction, validation, profile, KB, rendering, evaluation)
interface/                  Gradio app (app.py) and pipeline wrapper (pipeline.py)
generic_template_library/   approved generic template library v1.0.0 (read-only at run time)
library/                    six-study source library: 431 shells + the source SAP PDFs
knowledge/                  clinical convention KB (YAML)
prompts/, schemas/          prompts and JSON schemas
evaluation/                 data manifest, dev and test sets, freeze manifest, results/ (all evaluation results)
demo_cache/                 cached model responses for key-free replay
notebooks/                  Colab notebooks (34, 35, 36 are the final ones; 01–33 are earlier phases)
tests/                      pytest suite
docs/                       design notes (ABLATION_V2.md), checkpoints, the midterm README
```

## Limitations

- Tables only; figures and listings are not generated. Body page ranges are chosen by the user, not detected.
- Comparison columns (hazard ratio, p-value, differences) are not mapped to their own columns yet.
- The study profile can only recover what is in the SAP body text; arm names that appear only in shells stay unresolved.
- The evaluation judge and the reviewer are both Gemini models; the test set is small (7 tables, one study) and was used in early retrieval demos.

## Responsible use

Do not commit API keys, `.env` files, proprietary SAPs or patient data. All SAPs used here are public ClinicalTrials.gov documents. Generated shells must be reviewed by a statistician.

The midterm MVP instructions (synthetic fixture demo, notebooks 01–03) are in [docs/MIDTERM_README.md](docs/MIDTERM_README.md).
