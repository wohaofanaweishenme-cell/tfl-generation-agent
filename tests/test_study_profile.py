"""Study profile: lexical section selection, verbatim validation, use in shells; offline."""
from pathlib import Path
from tfl_agent.tools.generic_library import load_generic_library
from tfl_agent.agent.study_profile import select_chunks, validate_profile, extract_profile, score_chunk
from tfl_agent.agent.convention_kb import load_convention_kb
from tfl_agent.agent.draft_shell_generation import build_draft_spec

DESIGN = ("4.1 Study Design. Study arms are given below. Group 1 Drug X 10 mg; Group 2 Drug X 20 mg; "
          "pooled placebo recipients form the Placebo group. Summaries are presented by group and for All Participants. "
          "Participants return at Visit 2 (Day 7) and Visit 3 (Day 28).")
SETS = "5.1 Analysis Sets. The Safety Set includes all dosed participants. The Per-Protocol Set excludes major deviations."
CORPUS = [
    {"chunk_id": "toc", "section": None, "pages": [2], "text": "4.1 Study Design 7 5.1 Analysis Sets 9 6.2 Visits 11 7.1 Safety 12 ......."},
    {"chunk_id": "d1", "section": "4.1 Study Design", "pages": [7], "text": DESIGN},
    {"chunk_id": "s1", "section": "5.1 Analysis Sets", "pages": [9], "text": SETS},
    {"chunk_id": "x", "section": "9 Efficacy", "pages": [20], "text": "The primary endpoint is change in score."},
]
RAW = {"display_groups": [{"label": "Drug X 10 mg", "chunk_id": "d1", "quote": "Group 1 Drug X 10 mg"},
                          {"label": "Drug X 20 mg", "chunk_id": "d1", "quote": "Group 2 Drug X 20 mg"},
                          {"label": "Placebo", "chunk_id": "d1", "quote": "pooled placebo recipients form the Placebo group"},
                          {"label": "Invented Arm", "chunk_id": "d1", "quote": "Group 9 Invented Arm"}],
       "total_label": {"label": "All Participants", "chunk_id": "d1", "quote": "for All Participants"},
       "visits": [{"label": "Visit 2", "chunk_id": "d1", "quote": "Visit 2 (Day 7)"},
                  {"label": "Visit 3", "chunk_id": "d1", "quote": "Visit 3 (Day 28)"}],
       "analysis_sets": [{"label": "Safety Set", "chunk_id": "s1", "quote": "The Safety Set includes all dosed participants"},
                         {"label": "Per-Protocol Set", "chunk_id": "s1", "quote": "The Per-Protocol Set excludes major deviations"}],
       "coding": []}


class Caller:
    model = "fake"
    def call(self, payload, system=None, schema=None):
        self.payload = payload
        return RAW, {"status": "response_received", "usage": {"promptTokenCount": 10}}


def test_select_prefers_design_over_toc():
    assert score_chunk(CORPUS[1]) > score_chunk(CORPUS[0])
    sel = select_chunks(CORPUS, max_chunks=2)
    assert [c["chunk_id"] for c in sel] == ["d1", "s1"]


def test_validate_drops_non_verbatim():
    prof = validate_profile(RAW, CORPUS)
    assert [g["label"] for g in prof["display_groups"]] == ["Drug X 10 mg", "Drug X 20 mg", "Placebo"]
    assert prof["dropped_items"] == 1 and prof["total_label"]["label"] == "All Participants"


def test_profile_drives_columns_visits_and_sets():
    prof = extract_profile("S", CORPUS, Caller())
    lib = load_generic_library(Path(__file__).resolve().parents[1] / "generic_template_library")
    r = {"complete_candidate_pipeline": True, "recommended_template": "TBL_CRITERION_COUNTS", "proposed_preset": None,
         "generation_authorized": False, "confirmed_template": None, "matching_protocol_valid": True,
         "matching": {"rank_prefix": []}, "entry_id": "14.1.1", "sap_sha256": "a" * 64,
         "target": {"title": "Participant Disposition by Treatment Group", "output_type": "table"},
         "source_chunks": [], "claim_audit": []}
    spec, audit, _ = build_draft_spec(r, lib, kb=load_convention_kb(), enhanced=True, profile=prof)
    assert [g["label"]["value"] for g in spec["columns"]["groups"]] == ["Drug X 10 mg", "Drug X 20 mg", "Placebo"]
    assert spec["columns"]["total"]["label"]["value"] == "All Participants"
    assert spec["columns"]["stub_header"]["value"] == "Participant Disposition"
    items = [i["label"] for b in spec["row_blocks"] for i in (b.get("items") or {}).get("value", [])]
    assert "[CANDIDATE] Completed Visit 2" in items and "[CANDIDATE] Completed Visit 3" in items
    assert audit["study_profile"]["display_groups"][0]["label"] == "Drug X 10 mg"
    r["target"]["title"] = "Number of Participants in Each Analysis Set"
    spec, _, _ = build_draft_spec(r, lib, kb=load_convention_kb(), enhanced=True, profile=prof)
    items = [i["label"] for b in spec["row_blocks"] for i in (b.get("items") or {}).get("value", [])]
    assert "[CANDIDATE] Safety Set" in items and "[CANDIDATE] Per-Protocol Set" in items


def test_tidy_drops_abbreviation_and_prefixes_bare_visits():
    from tfl_agent.agent.study_profile import _tidy_lists
    p = {"analysis_sets": [{"label": x} for x in ["Full Analysis Set 1", "FAS1", "FAS 3.1", "Safety Set"]],
         "visits": [{"label": x} for x in ["7", "Visit S1", "1", "6 (Exit)", "Day 14"]]}
    q = _tidy_lists(p)
    assert [x["label"] for x in q["analysis_sets"]] == ["Full Analysis Set 1", "FAS 3.1", "Safety Set"]
    assert [x["label"] for x in q["visits"]] == ["Visit S1", "Visit 1", "Visit 6 (Exit)", "Day 14"]
    assert q["visits"][1]["raw_label"] == "1"


def test_descriptive_sentences_feed_statistics_not_rows():
    from tfl_agent.agent.draft_shell_generation import descriptive, phrase_stat_keys
    assert descriptive("mean, standard deviation, median, 1st and 3rd quartiles, minimum and maximum")
    assert descriptive("each safety event") and not descriptive("Any solicited local reaction")
    assert phrase_stat_keys("mean, standard deviation, median, 1st and 3rd quartiles, minimum and maximum") == \
        ["mean_sd", "median", "q1_q3", "min_max"]
    assert phrase_stat_keys("95% exact Clopper-Pearson CI") == ["ci"]


def test_validate_is_layout_insensitive_but_still_verbatim():
    chunks = [{"chunk_id": "t", "section": "3.1 Design", "pages": [5],
               "text": "Group 1   16  Full\nIHV01/A244  4 placebo\nImmuno-\ngenicity Population: all – vaccinated"}]
    raw = {"display_groups": [{"label": "Full IHV01/A244", "chunk_id": "t", "quote": "Group 1 16 Full IHV01/A244 4 placebo"},
                              {"label": "Half IHV01", "chunk_id": "t", "quote": "Group 2 16 Half IHV01"}],
           "total_label": None, "visits": [],
           "analysis_sets": [{"label": "Immunogenicity Population", "chunk_id": "t",
                              "quote": "Immunogenicity Population: all - vaccinated"}], "coding": []}
    prof = validate_profile(raw, chunks)
    assert [g["label"] for g in prof["display_groups"]] == ["Full IHV01/A244"]
    assert [a["label"] for a in prof["analysis_sets"]] == ["Immunogenicity Population"]
    assert prof["dropped_items"] == 1


def test_reviewer_cap_counts_this_run_only(tmp_path, monkeypatch):
    import requests
    from tfl_agent.agent.validation_v2 import GeminiReviewer
    for i in range(5):
        (tmp_path / f"old{i}.attempt.json").write_text("{}")
    def boom(*a, **k):
        raise RuntimeError("offline")
    monkeypatch.setattr(requests.Session, "post", boom)
    monkeypatch.setattr("time.sleep", lambda s: None)
    rv = GeminiReviewer(tmp_path, authorized=True, key="k", cap=1)
    rv.call({"x": 1})
    assert rv.new_attempts == 1  # five old attempts do not exhaust this run's cap
    out, rec = rv.call({"x": 2})
    assert rv.new_attempts == 1 and rec["status"] == "not_attempted"


def test_parse_schedule_of_events_header():
    from tfl_agent.agent.study_profile import parse_schedule
    corpus = [{"chunk_id": "x", "pages": [1], "text": "no schedule here"},
              {"chunk_id": "s", "pages": [12], "text": "Table 2: Schedule of Events\nVisit S1 1 2 3 4 5 6 (Exit) 7 Visit Day -45 to -16 0 1 7 14 168 336 Post Database\nLock Visit Week 0 1"}]
    v = parse_schedule(corpus)
    assert [x["label"] for x in v] == ["Visit 1 (Day 0)", "Visit 2 (Day 1)", "Visit 3 (Day 7)", "Visit 4 (Day 14)",
                                       "Visit 5 (Day 168)", "Visit 6 (Exit, Day 336)"]
    assert v[0]["quote"] in " ".join(corpus[1]["text"].split()) and v[0]["chunk_id"] == "s"
    assert parse_schedule(corpus[:1]) == []
