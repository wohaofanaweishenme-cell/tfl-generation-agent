"""Held-out test set (RP6530-2101): definition, leakage checks, evaluator lookup. Offline."""
import pytest

from tfl_agent.agent import heldout_dataset as hd
from tfl_agent.agent import final_evaluation as ev


def test_test_set_definition():
    t = hd.load_test_set()
    ids = [c["entry_id"] for c in t["cases"]]
    assert ids == ["14.1.3.1", "14.2.2.1", "14.2.3.1", "14.3.1.1", "14.3.1.6", "14.3.2.1", "14.3.6.1"]
    lo, hi = t["agent_input"]["body_pages"]
    assert (lo, hi) == (4, 21)
    pages = [p for c in t["cases"] for p in c["reference_pages"]]
    assert len(pages) == len(set(pages)) and min(pages) > hi
    for c in t["cases"]:
        assert c["title"].endswith(c["population"]) and c["printed_title"] in c["title"]
        assert ev.numeric_id({"entry_id": c["entry_id"], "study_id": t["study_id"]}) == c["entry_id"]
        assert c["supporting_evidence"] and all(lo <= e["page"] <= hi for e in c["supporting_evidence"])
        assert c["reference"]["rows"] and c["reference"]["columns"] and c["reference"]["footnotes"]
    assert sorted(hd.never_targeted(t)) == ["RP6530-2101__" + x for x in
                                            ("14.2.2.1", "14.3.1.1", "14.3.1.6", "14.3.2.1", "14.3.6.1")]
    assert "not official TFL outputs" in t["reference_source"]


def test_reference_locations_covers_heldout():
    c = hd.load_test_set()["cases"][4]
    pages, targets = ev.reference_locations({"study_id": "RP6530-2101", "entry_id": c["entry_id"],
                                             "target_title": c["title"]})
    assert pages == [53] and len(targets) == 7
    with pytest.raises(ValueError):
        ev.reference_locations({"study_id": "RP6530-2101", "entry_id": "14.3.1.6", "target_title": "other"})


def fake_sap(tmp_path, leak=False):
    import pymupdf
    t = hd.load_test_set()
    refs = {c["reference_pages"][0]: c for c in t["cases"]}
    pdf = pymupdf.open()
    for p in range(1, 63):
        page = pdf.new_page()
        text = "Sponsor Protocol ID: RP6530-2101\n"
        if p == 22:
            text += "12. Table shells and specifications\n"
        elif p in refs:
            text += f"Table {refs[p]['entry_id']}\n{refs[p]['printed_title']}\n"
        elif 4 <= p <= 21:
            text += "Body text. " + ("See Table 14.1.3.1." if leak and p == 10 else "") + "\n"
            if p == 15:
                text += "All demographic and baseline summaries will be based on all the patients in the Safety analysis Set.\n"
        page.insert_textbox(pymupdf.Rect(36, 36, 560, 800), text, fontsize=8)
    path = tmp_path / "SAP_001_00.pdf"
    pdf.save(path)
    return path


def test_build_and_leakage_check(tmp_path):
    path = fake_sap(tmp_path)
    audit = hd.build_heldout_dataset(path, tmp_path / "out")
    assert audit["checks"]["body_free_of_shells"] and len(audit["cases"]) == 7
    assert audit["agent_freeze"]["files"] > 10
    inf = ev.read(tmp_path / "out" / "Inference_Manifest.json")
    assert all(x["body_pages"] == [4, 21] and "reference_shell_pages" not in x for x in inf)
    evidence = ev.read(tmp_path / "out" / "Evidence_Check.json")
    assert any(e["verified"] for e in evidence)
    with pytest.raises(ValueError, match="different|differs"):
        hd.build_heldout_dataset(path, tmp_path / "out2", expected_sha256="0" * 64)
    leak = tmp_path / "leak"
    leak.mkdir()
    with pytest.raises(ValueError, match="Shell reference inside agent input"):
        hd.build_heldout_dataset(fake_sap(leak, leak=True), tmp_path / "out3")


def test_report_subsets(tmp_path):
    from tfl_agent.agent import heldout_experiment as hx
    t = hd.load_test_set()
    cases = [{"case_id": c["case_id"], "target_title": c["title"]} for c in t["cases"]]
    shells = [dict(case_id=c["case_id"], kind="ALL", ablation_arm=a, reference_elements=10,
                   estimated_strict_coverage=s, estimated_partial_credit_coverage=s, validated_extra_findings=0)
              for c in cases for a, s in (("A_baseline", 0.1), ("E_profile", 0.5))]
    tables, rows = hx.report(cases, [], shells, [shells], [], {}, t, tmp_path)
    assert tables["All_cases"]["cases"] == 7 and tables["Never_targeted"]["cases"] == 5
    assert rows[0]["prior_dev_target"] and rows[0]["E_profile_strict"] == 0.5
    assert "not official TFL outputs" in (tmp_path / "Heldout_Summary.md").read_text()


def test_agent_unchanged_since_freeze():
    # Fails if any agent file (code, KB, prompts, library) changed after the test set was frozen.
    f = hd.freeze_check()
    assert f["unchanged_since_freeze"], f["changed_files"]
