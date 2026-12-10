"""Interactive interface (interface/): offline run with a synthetic SAP, a synthetic
encoder and replayed (fake) model responses. No network, no API calls."""
import json
from pathlib import Path

import pytest

from interface import pipeline as ip

ROOT = Path(__file__).resolve().parents[1]


class Encoder:
    model_name = "synthetic-test-encoder"

    def encode(self, texts, is_query=False):
        import numpy as np
        return np.array([[1., float("age" in t.lower()), float("safety" in t.lower())] for t in texts])


def make_pdf(path):
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "8.2 Demographics and Baseline Characteristics")
    page.insert_text((72, 100), "Demographic characteristics such as age and sex will be summarized by treatment group.")
    page.insert_text((72, 120), "Continuous variables will be summarized with n, mean, SD, median, minimum and maximum.")
    page = doc.new_page()
    page.insert_text((72, 72), "Table 14.1.1 MOCK SHELL NEVER RETRIEVE")
    doc.save(path)
    doc.close()


def fake_replay(backend, pdf, title, num, replay):
    """Write DeepSeek responses for this exact request into a replay folder."""
    from tfl_agent.agent.extraction_v2 import upgrade_plan
    plan = upgrade_plan(backend.agent().prepare(pdf, title, body_pages=(1, 1), entry_id=num))
    tid = "TBL_VARIABLE_SUMMARY"
    match = {"ranking": [tid], "recommended_template": tid, "supported_template": None,
             "selection_status": "uncertain", "proposed_preset": None, "reason": "test only",
             "candidate_assessments": [{"template_id": tid, "compatibility": "uncertain", "reason": "test",
                                        "missing_information": [], "citations": []}]}
    chunk = plan["source_chunks"][0]
    quote = "Demographic characteristics such as age and sex will be summarized by treatment group."
    assert quote in chunk["text"]
    spec = {"claims": [{"field": "row_requirements", "value": "age", "source": "sap", "chunk_id": chunk["chunk_id"],
                        "exact_quote": quote, "applicability": "target_specific", "reason": "test"}]}
    replay.mkdir(parents=True, exist_ok=True)
    for key, obj in (("matching_request", match), ("specification_request", spec)):
        fp = plan[key]["fingerprint"]
        (replay / f"{fp}.result.json").write_text(json.dumps(
            {"fingerprint": fp, "raw_response": json.dumps(obj), "finish_reason": "stop",
             "status": "response_received"}))


def test_parse_targets():
    ok, bad = ip.parse_targets("14.1.1 | Demographics\nTable 14.2.1: Survival\n\nnonsense")
    assert ok == [("14.1.1", "Demographics"), ("14.2.1", "Survival")] and bad == ["nonsense"]


def test_example_study_inputs_only():
    ex = ip.example_study()
    assert ex["study_id"] == "RP6530-2101" and ex["body_pages"] == (4, 21) and len(ex["targets"]) == 7
    assert all(set(t) == {0, 1} or len(t) == 2 for t in ex["targets"])


def test_replay_run_generates_shell_without_calls(tmp_path):
    pdf = tmp_path / "sap.pdf"
    make_pdf(pdf)
    replay = tmp_path / "replay"
    backend = ip.Backend(tmp_path / "out", replay_dirs=[replay], encoder=Encoder())
    title = "Demographic and Baseline Characteristics - Safety Analysis Set"
    fake_replay(backend, pdf, title, "14.1.1", replay)
    run = backend.run(pdf, [("14.1.1", title)], (1, 1), mode="replay", study_id="TEST")
    t = run["tables"][0]
    assert t["status"] == "shell_generated", t.get("error")
    assert run["summary"]["new_calls"] == {"deepseek": 0, "gemini_profile": 0, "gemini_reviewer": 0}
    assert t["cache_sources"] == {"matching": "verified_frozen_archive", "specification": "verified_frozen_archive"}
    assert Path(t["docx"]).is_file() and "Table 14.1.1" in t["shell_html"] and "<table" in t["shell_html"]
    assert any(c["value"] == "age" for c in t["claims"])
    assert t["evidence"] and all("MOCK SHELL" not in e["text"] for e in t["evidence"])
    assert Path(run["zip"]).is_file()
    info = backend.export_demo_cache(tmp_path / "demo")
    assert info["copied"] == 2  # both DeepSeek responses; Gemini was never called


def test_replay_miss_is_reported_not_called(tmp_path):
    pdf = tmp_path / "sap.pdf"
    make_pdf(pdf)
    backend = ip.Backend(tmp_path / "out", encoder=Encoder())
    run = backend.run(pdf, [("14.1.1", "Demographics")], (1, 1), mode="replay")
    t = run["tables"][0]
    assert t["status"] == "incomplete" and "Cache miss" in t["error"]
    assert run["summary"]["new_calls"]["deepseek"] == 0


def test_live_mode_requires_keys(tmp_path):
    pdf = tmp_path / "sap.pdf"
    make_pdf(pdf)
    backend = ip.Backend(tmp_path / "out", encoder=Encoder())
    with pytest.raises(ValueError, match="API key"):
        backend.run(pdf, [("14.1.1", "Demographics")], (1, 1), mode="live")


def test_replay_reviewer_uses_same_fingerprint(tmp_path):
    from tfl_agent.agent.validation_v2 import GeminiReviewer
    payload = {"x": 1}
    inner = GeminiReviewer(tmp_path / "own", authorized=False)
    fp = ip.gemini_fingerprint(inner, payload)
    src = tmp_path / "replay"
    src.mkdir()
    (src / f"{fp}.result.json").write_text(json.dumps(
        {"fingerprint": fp, "status": "response_received", "finish_reason": "STOP", "raw_text": "{\"ok\": true}"}))
    rr = ip.ReplayReviewer(inner, ip.index_cache_dirs([src]))
    obj, rec = rr.call(payload)
    assert obj == {"ok": True} and rr.new_attempts == 0


def test_interface_outside_frozen_agent_files():
    from tfl_agent.agent.heldout_dataset import FROZEN_GLOBS
    files = {p for g in FROZEN_GLOBS for p in ROOT.glob(g)}
    assert not any("interface" in p.relative_to(ROOT).parts or "demo_cache" in p.relative_to(ROOT).parts
                   for p in files)


def test_ui_builds(tmp_path):
    pytest.importorskip("gradio")
    from interface.app import build_ui
    backend = ip.Backend(tmp_path / "out", encoder=Encoder())
    build_ui(backend)
