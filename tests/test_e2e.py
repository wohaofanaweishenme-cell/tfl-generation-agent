"""End-to-end helpers, offline: extraction v2 keeps the payload/contract, retrieval comparison."""
from tfl_agent.agent.unified_pipeline import make_request, verify_request, SPEC_SYSTEM
from tfl_agent.agent.extraction_v2 import upgrade_plan, SPEC_SYSTEM_V2
from tfl_agent.agent.e2e_experiment import compare_retrieval


def test_upgrade_plan_changes_only_instructions():
    payload = {"target": {"title": "T", "output_type": "table"}, "allowed_fields": {}, "sap_evidence": []}
    plan = {"specification_request": make_request("specification", payload, SPEC_SYSTEM), "x": 1}
    new = upgrade_plan(plan)
    req = new["specification_request"]
    verify_request(req)
    assert req["config"]["payload"] == payload and req["config"]["system"] == SPEC_SYSTEM_V2
    assert req["fingerprint"] != plan["specification_request"]["fingerprint"]
    assert plan["specification_request"]["config"]["system"] == SPEC_SYSTEM and new["x"] == 1
    for key in ("field, value, source, chunk_id, exact_quote, applicability, reason",
                "explicitly_applicable_study_rule", "Do not paraphrase or use ellipses"):
        assert key in SPEC_SYSTEM_V2  # same output contract as v1


def test_compare_retrieval():
    a = {"c": {"primary_ids": ["1", "2"], "supplementary_ids": ["3"]}}
    assert compare_retrieval(a, a)[0] == {"case_id": "c", "identical_evidence": True, "evidence_jaccard": 1.0}
    b = {"c": {"primary_ids": ["1"], "supplementary_ids": ["4"]}}
    assert compare_retrieval(a, b)[0]["evidence_jaccard"] == 0.25


def test_colab_notebooks_compile():
    import ast
    from pathlib import Path
    import nbformat
    root = Path(__file__).resolve().parents[1] / "notebooks"
    for name in ("33_Validation_v2_KB_Ablation_Colab.ipynb", "34_E2E_Full_Pipeline_Colab.ipynb", "36_Interactive_Interface_Colab.ipynb",
                 "35_Heldout_Test_Colab.ipynb"):
        nb = nbformat.read(root / name, 4)
        for cell in nb.cells:
            if cell.cell_type == "code":
                ast.parse(cell.source)
