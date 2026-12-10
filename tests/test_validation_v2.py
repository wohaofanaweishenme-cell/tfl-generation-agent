"""Validation v2: relaxed provenance gate, graded review, derived group labels; offline."""
import json
from pathlib import Path
import pytest
from tfl_agent.tools.generic_library import load_generic_library
from tfl_agent.agent.validation_v2 import (relaxed_literal, relax_rows, validate_v2, review_payload,
                                           GeminiReviewer)
from tfl_agent.agent.draft_shell_generation import build_draft_spec
from tfl_agent.agent.convention_kb import load_convention_kb

TEXT = ("The number and percentage of participants who complete each assessment will be presented by "
        "vaccination group (Vaccine Group 1, Vaccine Group 2, Placebo). Unless otherwise specified, "
        "percentages are based on the number of vaccinated participants. Continuous variables will be "
        "summarized with mean and SD.")


def row(i, field, value, quote, status="evidence_backed_candidate", issues=(), app="target_specific", occ=1,
        route="unverified_candidate"):
    s = TEXT.index(quote)
    return {"request_id": "r", "claim_index": i, "field": field, "value": value, "source": "sap", "chunk_id": "c1",
            "exact_quote": quote, "applicability": app, "reason": "x", "exact_match": True,
            "literal_support": value in quote, "quote_occurrences": occ,
            "source_spans": [{"page": 1, "block_id": "b", "start": s, "end": s + len(quote)}],
            "status": status, "issues": list(issues), "rule_route": route}


def result():
    rows = [
        row(0, "treatment_groups", "Vaccine Group 1, Vaccine Group 2, Placebo",
            "Vaccine Group 1, Vaccine Group 2, Placebo"),
        row(1, "denominator", "number of vaccinated participants",
            "Unless otherwise specified, percentages are based on the number of vaccinated participants",
            app="explicitly_applicable_study_rule", route="scope_or_field_review"),
        row(2, "statistics", "Mean (SD)", "summarized with mean and SD", status="rejected",
            issues=["value_not_literal"], route="rejected"),
        row(3, "row_requirements", "complete each assessment",
            "participants who complete each assessment", route="unverified_candidate"),
    ]
    return {"complete_candidate_pipeline": True, "recommended_template": "TBL_CRITERION_COUNTS",
            "proposed_preset": None, "generation_authorized": False, "confirmed_template": None,
            "matching_protocol_valid": True, "matching": {"rank_prefix": ["TBL_CRITERION_COUNTS"]},
            "request_id": "r", "study_id": "S", "entry_id": "14.1.1", "sap_sha256": "a" * 64,
            "target": {"title": "Participant Disposition by Vaccination Group", "output_type": "table"},
            "source_chunks": [{"chunk_id": "c1", "section": "9.1", "pages": [3], "text": TEXT}],
            "claim_audit": rows}


class FakeReviewer:
    model = "fake"
    def __init__(self, answer):
        self.answer = answer
        self.payloads = []
    def call(self, payload):
        self.payloads.append(payload)
        return self.answer, {"status": "response_received", "usage": {"promptTokenCount": 100, "candidatesTokenCount": 20}}


ANSWER = {"decisions": [
    {"claim_id": 0, "scope": "target_specific", "role": "display_requirement", "confidence": "confirmed", "reason": "arms"},
    {"claim_id": 1, "scope": "study_wide_applies", "role": "display_requirement", "confidence": "confirmed", "reason": "general rule covers table"},
    {"claim_id": 2, "scope": "study_wide_applies", "role": "display_requirement", "confidence": "likely", "reason": "continuous rule"},
    {"claim_id": 3, "scope": "target_specific", "role": "display_requirement", "confidence": "confirmed", "reason": "rows"}],
    "groups": [{"claim_id": 0, "text": "Vaccine Group 1"}, {"claim_id": 0, "text": "Vaccine Group 2"},
               {"claim_id": 0, "text": "Placebo"}, {"claim_id": 0, "text": "Invented Arm"}],
    "total_column": {"decision": "unknown", "claim_id": None}}


def test_relaxed_literal():
    assert relaxed_literal("Mean (SD)", "summarized with mean and SD")
    assert relaxed_literal("Mean (SD)", "mean and standard deviation")
    assert not relaxed_literal("Median", "mean and SD")


def test_relax_rows_only_value_literal_failures():
    rows = relax_rows(result()["claim_audit"])
    assert rows[2]["status"] == "evidence_backed_candidate" and rows[2]["literal_relaxed"]
    bad = row(9, "statistics", "Median", "summarized with mean and SD", status="rejected",
              issues=["value_not_literal"], route="rejected")
    assert relax_rows([bad])[0]["status"] == "rejected"


def test_payload_has_context_but_no_template_or_library():
    p = review_payload(result(), relax_rows(result()["claim_audit"]))
    assert set(p) == {"target_title", "claims"}
    assert all("context" in c and "template" not in json_keys(c) for c in p["claims"])


def json_keys(d):
    return " ".join(d.keys())


def test_validate_v2_grades_and_caps():
    r2, rep = validate_v2(result(), FakeReviewer(ANSWER))
    by = {r["claim_index"]: r for r in r2["claim_audit"]}
    # conditional 'unless otherwise specified' rule is capped at likely but retained
    assert by[1]["v2_confidence"] == "likely" and by[1]["rule_route"] == "unverified_candidate"
    assert by[2]["rule_route"] == "unverified_candidate" and by[2]["literal_relaxed"]
    labels = [d["value"] for d in r2["derived_claims"] if d["status"] == "derived_group_label"]
    assert labels == ["Vaccine Group 1", "Vaccine Group 2", "Placebo"]  # invented arm dropped
    assert rep["v1_retained"] == 2 and rep["v2_retained"] == 4
    assert r2["specification"]["fields"]["denominator"]["status"] == "candidate"


def test_no_decision_means_review_not_retained():
    r2, rep = validate_v2(result(), FakeReviewer(None))
    assert rep["v2_retained"] == 0
    assert all(r["rule_route"] in ("scope_or_field_review", "rejected") for r in r2["claim_audit"])


def test_v2_result_feeds_generation():
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    r2, _ = validate_v2(result(), FakeReviewer(ANSWER))
    spec, audit, _ = build_draft_spec(r2, lib, kb=load_convention_kb(), enhanced=True)
    labels = [g["label"]["value"] for g in spec["columns"]["groups"]]
    assert labels[:3] == ["Vaccine Group 1", "Vaccine Group 2", "Placebo"]
    notes = " ".join(f["text"]["value"] or "" for f in spec["footnotes"])
    assert "number of vaccinated participants" in notes
    assert "Percentages are based" not in notes  # SAP denominator replaces KB default


def test_reviewer_dry_run_makes_no_call(tmp_path):
    rv = GeminiReviewer(tmp_path, authorized=False)
    out, rec = rv.call({"target_title": "t", "claims": []})
    assert out is None and rec["status"] == "not_attempted"
    assert not list(tmp_path.glob("*.attempt.json"))


def test_ablation_run_arms_offline(tmp_path):
    from tfl_agent.agent.ablation_experiment import run_arms, summarize, ARMS
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    v2, reps, gens, rows = run_arms([{"case_id": "S__1"}], {"S__1": result()}, {}, lib, load_convention_kb(),
                                    FakeReviewer(ANSWER), tmp_path)
    assert set(gens) == set(ARMS) - {"E_profile"}  # no profiles -> E skipped
    assert all(gens[a]["S__1"]["schema_valid"] for a in ("B_validation", "C_kb", "D_full"))
    assert gens["B_validation"]["S__1"]["convention_defaults_used"] == 0
    assert gens["D_full"]["S__1"]["convention_defaults_used"] > 0
    table, val = summarize([], [], rows, reps, tmp_path)
    assert val["v2_retained"] == 4 and (tmp_path / "Ablation_Summary.md").exists()


def test_ablation_profile_arm(tmp_path):
    from tfl_agent.agent.ablation_experiment import run_arms, extract_profiles
    import importlib.util
    spec = importlib.util.spec_from_file_location("_sp_fixture", Path(__file__).with_name("test_study_profile.py"))
    sp = importlib.util.module_from_spec(spec); spec.loader.exec_module(sp)
    CORPUS, Caller = sp.CORPUS, sp.Caller
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    cases = [{"case_id": "S__1", "study_id": "S"}]
    profs = extract_profiles(cases, {"S": CORPUS}, Caller(), tmp_path)
    assert (tmp_path / "Study_Profiles" / "S.json").exists()
    _, _, gens, _ = run_arms(cases, {"S__1": result()}, {}, lib, load_convention_kb(), FakeReviewer(ANSWER),
                             tmp_path, profiles=profs)
    assert gens["E_profile"]["S__1"]["schema_valid"]
    spec = json.loads(next((tmp_path / "Generation" / "E_profile" / "S__1").rglob("*Spec*.json")).read_text())
    labels = [g["label"]["value"] for g in spec["columns"]["groups"]]
    assert labels == ["Drug X 10 mg", "Drug X 20 mg", "Placebo"]


def test_repeat_judge_routes_and_stats(tmp_path):
    from tfl_agent.agent import final_evaluation as ev
    from tfl_agent.agent.ablation_experiment import RepeatJudge, repeat_stats

    class Base:
        stop = None; new_attempts = 0; calls = []
        def call(self, task, payload, schema, images=()):
            self.calls.append(schema); return {"cached": True}, {"status": "response_received"}
    base = Base()
    rj = RepeatJudge(base, tmp_path / "r1", False, None, cap=3)
    assert rj.call("t", {}, ev.REF_SHELL_SCHEMA)[0] == {"cached": True}
    out, rec = rj.call("t", {}, ev.COMPARE_SHELL_SCHEMA)
    assert out is None and rec["status"] == "not_attempted" and base.calls == [ev.REF_SHELL_SCHEMA]
    row = lambda arm, cid, s: {"ablation_arm": arm, "kind": "ALL", "case_id": cid,
                               "estimated_strict_coverage": s, "estimated_partial_credit_coverage": s}
    runs = [[row("C_kb", "a", 0.5), row("C_kb", "b", 0.1)], [row("C_kb", "a", 0.3), row("C_kb", "b", 0.1)]]
    table, cases = repeat_stats(runs, tmp_path)
    assert table[0]["strict_runs"] == [0.3, 0.2] and table[0]["strict_mean"] == 0.25
    assert cases[0]["range"] == 0.2 and (tmp_path / "Judge_Repeat_Summary.md").exists()
