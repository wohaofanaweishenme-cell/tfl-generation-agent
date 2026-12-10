# Submission guide: TFL Shell Generation Agent

Repository: https://github.com/wohaofanaweishenme-cell/tfl-generation-agent (branch `main`)

## Where to find each item

1. **Final report**: the group report PDF is submitted separately. LaTeX and figures for the architecture, evaluation and conclusion sections are in `report/`.
2. **Data and labeled evaluation set**: `evaluation/DATA_MANIFEST.md` (every SAP with link, SHA-256 and role) and `evaluation/cases.csv` (all splits). The dev set is in `evaluation/dev/Dev_Set.json` and the held-out test set in `evaluation/heldout/RP6530-2101_Test_Set.json`. Reference shell images are in `evaluation/*/reference_pages/`.
3. **Working agent**:
   - Code: `src/tfl_agent/agent/` (main pipeline: `unified_pipeline.py`; prompts are in `extraction_v2.py` and `validation_v2.py`)
   - Schemas: `schemas/`
   - Template library: `generic_template_library/`
   - Convention knowledge base: `knowledge/clinical_convention_kb.yaml`
   - Interactive interface: `interface/` and `notebooks/36_Interactive_Interface_Colab.ipynb`
   - Example outputs: `evaluation/heldout/example_outputs/` (generated DOCX, claims with SAP quotes, audit)
4. **Evaluation results**: `evaluation/results/README.md`. It covers summary metrics, every test case, baseline comparison, judge variance and success and failure examples (`EXAMPLES.md`), with CSVs in the same folder.
5. **README**: `README.md` (install, run, test, packages, API access, reproducing results without keys).

## Quick start (no API key needed)

1. Open `notebooks/36_Interactive_Interface_Colab.ipynb` in Google Colab.
2. Run cells 1 and 2, then open the `gradio.live` link.
3. Choose **Bundled example: RP6530-2101**, mode **Replay**, and press **Run**. Each table shows the generated shell, the SAP claims with quotes and the retrieved evidence, and offers the DOCX for download.

To reproduce the test results, run `notebooks/35_Heldout_Test_Colab.ipynb` with both API switches off. Every model call is then served from the committed cache.
