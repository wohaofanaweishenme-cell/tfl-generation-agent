"""Clinical Convention KB and enhanced mapping: opt-in, marked, and schema-valid."""
from pathlib import Path
import copy
import pytest
from docx import Document
from tfl_agent.tools.generic_library import load_generic_library
from tfl_agent.agent.convention_kb import load_convention_kb, kb_rows, footnote_covered
from tfl_agent.agent.draft_shell_generation import (
    FAMILIES, build_draft_spec, generate_editable_draft, same_label)


@pytest.fixture(scope="module")
def library():
    return load_generic_library(Path(__file__).resolve().parents[1]/"generic_template_library")


@pytest.fixture(scope="module")
def kb():
    return load_convention_kb()


def result(tid, title, claims):
    text = " ; ".join(v for _, v in claims)
    audit = []
    for i, (field, val) in enumerate(claims):
        audit.append({"claim_index": i, "field": field, "value": val, "source": "sap", "chunk_id": "c1",
                      "exact_quote": val, "exact_match": True, "literal_support": True,
                      "source_spans": [{"page": 1, "block_id": "b1", "start": text.index(val),
                                        "end": text.index(val)+len(val)}],
                      "rule_route": "unverified_candidate"})
    return {"complete_candidate_pipeline": True, "recommended_template": tid, "proposed_preset": None,
            "generation_authorized": False, "confirmed_template": None, "matching_protocol_valid": True,
            "matching": {"rank_prefix": [tid]}, "entry_id": "14.1.1", "target": {"title": title, "output_type": "table"},
            "sap_sha256": "a"*64, "source_chunks": [{"chunk_id": "c1", "text": text}], "claim_audit": audit}


def all_text(path):
    doc = Document(path)
    return " ".join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells])


def test_kb_loads_and_covers_all_families(kb):
    assert {e["family"] for e in kb.entries} == FAMILIES
    assert kb.sha256 and len(kb.sha256) == 64


def test_kb_match_by_title(kb):
    e, basis = kb.match("TBL_CRITERION_COUNTS", "Participant Disposition by Vaccination Group")
    assert e["topic"] == "disposition" and basis == "title_trigger"
    e, basis = kb.match("TBL_CRITERION_COUNTS", "Some unrelated counts")
    assert e is None and basis == "no_title_trigger"
    e, basis = kb.match("TBL_SHIFT_CROSSTAB", "Anything")
    assert e["topic"] == "lab_shift" and basis == "sole_family_entry"


def test_comparison_rows_need_two_groups(kb):
    e, _ = kb.match("TBL_TIME_TO_EVENT", "Time to Progression")
    labels = [r["label"] for r in kb_rows(e)]
    assert not any("Hazard ratio" in x for x in labels)
    assert any("Hazard ratio" in x for x in (r["label"] for r in kb_rows(e, comparative=True)))


def test_same_label_fuzzy():
    assert same_label("Age (years)", "Age", True)
    assert same_label("Completed", "Completed study", True)
    assert not same_label("Completed", "Completed study", False)
    assert not same_label("Sex", "Race", True)


def test_footnote_coverage():
    claims = [{"field": "denominator", "value": "number of vaccinated participants"}]
    assert footnote_covered("Percentages are based on the number of participants in each group (N).", claims)
    assert not footnote_covered("Adverse events are coded using MedDRA version xx.x.", claims)


def test_baseline_unchanged_without_options(library):
    r = result("TBL_VARIABLE_SUMMARY", "Demographic Characteristics", [("treatment_groups", "Group A")])
    spec, audit, _ = build_draft_spec(copy.deepcopy(r), library)
    assert "convention_kb" not in audit and "adaptation_mode" not in audit
    assert spec["columns"]["total"]["enabled"]["status"] == "unresolved"


def test_demographics_defaults_marked(tmp_path, library, kb):
    r = result("TBL_VARIABLE_SUMMARY", "Demographic and Baseline Characteristics - Safety Analysis Set",
               [("treatment_groups", "Drug X 10 mg, Drug X 20 mg and Placebo"), ("row_requirements", "Age")])
    spec, audit, _ = build_draft_spec(r, library, kb=kb, enhanced=True)
    labels = [g["label"]["value"] for g in spec["columns"]["groups"]]
    assert labels == ["Drug X 10 mg", "Drug X 20 mg", "Placebo"]
    assert spec["columns"]["total"]["enabled"]["value"] is True
    assert spec["columns"]["total"]["enabled"]["source"] == "template_default"
    block_labels = [b["label"]["value"] for b in spec["row_blocks"]]
    assert "[DEFAULT] Sex" in block_labels and "[DEFAULT] Race" in block_labels and "[DEFAULT] Height" in block_labels
    assert not any(x.endswith("] Age (years)") for x in block_labels)  # Age already in preset layout
    used = audit["convention_kb"]["defaults_used"]
    assert used and all(u["kb_entry"] == "TBL_VARIABLE_SUMMARY::demographics_baseline" for u in used)
    info = generate_editable_draft(r, library, tmp_path/"demo", kb=kb, enhanced=True)
    text = all_text(tmp_path/"demo"/info["file"])
    assert "[DEFAULT] Sex" in text and "Drug X 20 mg" in text and "Total" in text
    assert "[DEFAULT] Percentages are based" in text
    assert info["convention_defaults_used"] == len(used)


def test_total_from_sap_and_disposition_rows(library, kb):
    r = result("TBL_CRITERION_COUNTS", "Participant Disposition by Vaccination Group",
               [("column_requirements", "by vaccination group and all participants"),
                ("denominator", "percentage of enrolled participants")])
    spec, audit, _ = build_draft_spec(r, library, kb=kb, enhanced=True)
    assert spec["columns"]["total"]["enabled"]["source"] == "study_setting"
    items = [i["label"] for b in spec["row_blocks"] for i in (b.get("items") or {}).get("value", [])]
    assert any(x.startswith("[DEFAULT] ") and "Lost to follow-up" in x for x in items)
    notes = [f["text"]["value"] for f in spec["footnotes"]]
    assert not any("Percentages are based" in n for n in notes if n)  # SAP denominator covers it


@pytest.mark.parametrize("tid", sorted(FAMILIES))
def test_enhanced_kb_renders_all_families(tmp_path, library, kb, tid):
    r = result(tid, "Summary of Adverse Events by System Organ Class - Safety Analysis Set",
               [("treatment_groups", "Group A"), ("statistics", "mean"), ("row_requirements", "Age")])
    info = generate_editable_draft(r, library, tmp_path/tid, kb=kb, enhanced=True)
    assert info["schema_valid"] and info["native_word_tables"] >= 1
    assert "Group A" in all_text(tmp_path/tid/info["file"])


def _shell(template, preset, title):
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    r = {"complete_candidate_pipeline": True, "recommended_template": template, "proposed_preset": preset,
         "generation_authorized": False, "confirmed_template": None, "matching_protocol_valid": True,
         "matching": {"rank_prefix": []}, "entry_id": "14.1.1", "sap_sha256": "a" * 64,
         "target": {"title": title, "output_type": "table"}, "source_chunks": [], "claim_audit": []}
    spec, audit, _ = build_draft_spec(r, lib, kb=load_convention_kb(), enhanced=True)
    items = [i["label"] for b in spec["row_blocks"] for i in (b.get("items") or {}).get("value", [])]
    return items, audit


def test_disposition_excludes_oncology_preset_row():
    items, _ = _shell("TBL_CRITERION_COUNTS", "disposition", "Participant Disposition by Treatment Group")
    assert not any("Progressive disease" in x for x in items)


def test_cross_family_match_drops_unrelated_presets():
    items, audit = _shell("TBL_RESPONSE_RATE", "binary_rate",
                          "Number of Participants Reporting Solicited Local Adverse Reactions")
    assert audit["convention_kb"]["match_basis"] == "cross_family_title_trigger"
    assert not any("respon" in x.lower() for x in items)
    assert any(x.startswith("[DEFAULT]") for x in items)


def test_abbreviation_footnotes_and_sentence_notes():
    from tfl_agent.agent.convention_kb import kb_global_footnotes
    from tfl_agent.agent.draft_shell_generation import sentence_of
    kb = load_convention_kb()
    notes = kb_global_footnotes(kb, "TBL_VARIABLE_SUMMARY", "[DEFAULT] Safety Population")
    assert notes[0] == "N = Number of participants in the Safety Population."
    assert any(n.startswith("n = ") for n in notes)
    long_def = "All participants who received the active vaccination or placebo, and for whom data exist"
    assert "analysis population" in kb_global_footnotes(kb, "TBL_CODED_TERM_HIERARCHY", long_def)[0]
    assert "Events" in kb_global_footnotes(kb, "TBL_CODED_TERM_HIERARCHY", "Safety Set")[1]
    chunk = {"chunk_id": "c", "text": "Intro text. Qualitative variables will be described using\nfrequency and "
             "percentage (referring to filled data). Next sentence."}
    claim = {"chunk_id": "c", "exact_quote": "referring to filled data", "value": "filled data"}
    assert sentence_of(claim, [chunk]) == ("Qualitative variables will be described using frequency and "
                                           "percentage (referring to filled data).")


def test_target_specific_ci_gets_subcolumn(tmp_path):
    from tfl_agent.agent.draft_shell_generation import generate_editable_draft
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    r = {"complete_candidate_pipeline": True, "recommended_template": "TBL_CRITERION_COUNTS", "proposed_preset": None,
         "generation_authorized": False, "confirmed_template": None, "matching_protocol_valid": True,
         "matching": {"rank_prefix": []}, "entry_id": "16", "sap_sha256": "a" * 64,
         "target": {"title": "Number and Percentage of Participants Experiencing Solicited Reactogenicity Events with 95% Confidence Intervals",
                    "output_type": "table"}, "source_chunks": [], "claim_audit": []}
    spec, _, _ = build_draft_spec(r, lib, kb=load_convention_kb(), enhanced=True)
    assert spec["config"].get("ci_subcolumn") is True
    spec0, _, _ = build_draft_spec(r, lib, kb=load_convention_kb(), enhanced=False)
    assert "ci_subcolumn" not in spec0["config"]  # baseline unchanged
    g = generate_editable_draft(r, lib, tmp_path, kb=load_convention_kb(), enhanced=True)
    doc = Document(tmp_path / g["file"])
    assert "95% CI" in [c.text for c in doc.tables[0].rows[1].cells]
