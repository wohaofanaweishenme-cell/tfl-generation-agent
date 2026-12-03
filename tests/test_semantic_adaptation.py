"""Offline tests: no LLM calls or evaluation reference data."""
import copy
import pytest
from pathlib import Path
from docx import Document
from tfl_agent.tools.generic_library import load_generic_library
from tfl_agent.agent.draft_shell_generation import FAMILIES
from tfl_agent.agent.semantic_adaptation import (eligible_claims,prepare_review,validate_decisions,reviewed_result,compile_plan,render_plan,format_supported,improve)
from tfl_agent.agent.unified_pipeline import ResponseExecutor

@pytest.fixture(scope="module")
def library():
    return load_generic_library(Path(__file__).resolve().parents[1]/"generic_template_library")

def fixture(tid):
    text="Group A; age, weight; mean; Safety Population; by treatment and overall; bad phrase; suspect denominator"
    def claim(i,field,v,status="evidence_backed_candidate",app="target_specific",route="scope_or_field_review"):
        j=text.index(v)
        return dict(claim_index=i,field=field,value=v,source="sap",chunk_id="c1",exact_quote=v,exact_match=True,literal_support=True,
            quote_occurrences=1,source_spans=[dict(page=4,block_id="b1",start=j,end=j+len(v))],status=status,applicability=app,
            rule_route=route,issues=[],risk_flags=[])
    cs=[claim(0,"treatment_groups","Group A"),claim(1,"endpoint","age, weight"),claim(2,"statistics","mean"),
        claim(3,"analysis_population","Safety Population"),claim(4,"column_requirements","by treatment and overall"),
        claim(5,"row_requirements","bad phrase","rejected"),claim(6,"denominator","suspect denominator","needs_review","uncertain")]
    return dict(request_id="r",study_id="study",entry_id="1.2",sap_sha256="a"*64,complete_candidate_pipeline=True,recommended_template=tid,
        proposed_preset=None,generation_authorized=False,confirmed_template=None,matching_protocol_valid=True,matching={"rank_prefix":[tid]},
        target={"title":"Target table","output_type":"table"},source_chunks=[{"chunk_id":"c1","section":"1","text":text}],claim_audit=cs)

def reviewed(tid):
    r=fixture(tid)
    d=[dict(claim_id=i,status="uncertain" if i==6 else "supported",reason="Synthetic test decision.") for i in eligible_claims(r)]
    return r,reviewed_result(r,validate_decisions(r,{"decisions":d}))

def ref(i,s):return dict(claim_id=i,text=s)
def plan():
    return dict(population=ref(3,"Safety Population"),groups=[ref(0,"Group A")],overall=ref(4,"overall"),
        rows=[dict(label=ref(1,"age"),statistics=[dict(kind="mean",evidence=ref(2,"mean"))],categories=[]),
              dict(label=ref(1,"weight"),statistics=[],categories=[]),
              dict(label=ref(5,"bad phrase"),statistics=[],categories=[]),
              dict(label=ref(1,"invented value"),statistics=[],categories=[])],
        notes=[ref(6,"suspect denominator")])

def test_hard_validation_and_identity(library):
    r,rr=reviewed("TBL_VARIABLE_SUMMARY")
    assert set(eligible_claims(r))=={0,1,2,3,4,6}
    assert rr["claim_audit"][5]["rule_route"]=="scope_or_field_review" or rr["claim_audit"][5]["rule_route"]=="rejected"
    retained={i for f in rr["specification"]["fields"].values() for i in f["claim_indices"]}
    assert retained=={0,1,2,3,4}
    assert r["claim_audit"][1]["rule_route"]=="scope_or_field_review"
    assert not rr["generation_authorized"]
    with pytest.raises(ValueError):validate_decisions(r,{"decisions":[]})
    with pytest.raises(ValueError):validate_decisions(r,{"decisions":[{"claim_id":5,"status":"supported","reason":"wrong"}]})
    req=prepare_review(r,library)
    assert req["config"]["payload"]["task"]=="semantic_adaptation_v1"
    assert len(req["config"]["payload"]["claims"])==6
    assert not format_supported("pct","5% of participants",library.style)
    assert format_supported("n_pct","frequency and percentage",library.style)

@pytest.mark.parametrize("tid",sorted(FAMILIES))
def test_render_and_literal_guards(tmp_path,library,tid):
    r,rr=reviewed(tid);before=copy.deepcopy(library.style)
    spec,audit,style=compile_plan(rr,library,plan())
    assert spec["template_id"]==tid and spec["population"]["value"]=="Safety Population"
    assert len(audit["rejected_plan_bindings"])>=3
    assert not any(i in {5,6} for x in audit["applied_plan_bindings"] for i in x["claim_indices"])
    g=render_plan(rr,library,plan(),tmp_path/tid)
    assert g["schema_valid"] and g["native_word_tables"] and not g["generation_authorized"]
    doc=Document(tmp_path/tid/g["file"])
    text=" ".join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells])
    assert "Group A" in text and "Safety Population" in text and "DRAFT - NOT CLINICALLY VALIDATED" in text
    assert "invented value" not in text and "bad phrase" not in text and "suspect denominator" not in text
    assert library.style==before

def test_no_api_without_authorization(tmp_path,library):
    r=fixture("TBL_VARIABLE_SUMMARY")
    with pytest.raises(RuntimeError,match="No complete semantic response"):
        improve(r,library,ResponseExecutor(),tmp_path)
    assert not list(tmp_path.rglob("*.docx"))
