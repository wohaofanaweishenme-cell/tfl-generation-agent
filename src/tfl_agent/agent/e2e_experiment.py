"""Full end-to-end run on the 9 evaluation cases, no replay of retrieval or DeepSeek caches.

fresh BGE retrieval (er.run_rankings) -> DeepSeek matching + extraction v2 (new cache dir)
-> validation v2 (Gemini review) -> study profile -> KB + enhanced mapping -> DOCX -> judge.

Evaluation references (Spec/Shell reference extraction by the judge) may be reused from the
formal evaluation cache: they depend only on the SAP and the reference shell, never on the
agent, so reusing them changes nothing about the pipeline under test.
"""
from __future__ import annotations

import time
from pathlib import Path

from tfl_agent.agent import final_evaluation as ev
from tfl_agent.agent.unified_pipeline import TFLAgent, ResponseExecutor, finish_prepared
from tfl_agent.agent.extraction_v2 import upgrade_plan, VERSION as EXTRACTION_VERSION

E2E_ARM = "E_profile"  # full configuration: validation v2 + KB + enhanced mapping + study profile


def compare_retrieval(new_ranks, formal_ranks):
    """Whether fresh retrieval reproduced the formal evidence lists (then retrieval metrics carry over)."""
    rows = []
    for cid, r in new_ranks.items():
        f = formal_ranks.get(cid)
        same = bool(f) and r["primary_ids"] == f["primary_ids"] and r["supplementary_ids"] == f["supplementary_ids"]
        overlap = None
        if f:
            a, b = set(r["primary_ids"] + r["supplementary_ids"]), set(f["primary_ids"] + f["supplementary_ids"])
            overlap = round(len(a & b) / max(1, len(a | b)), 4)
        rows.append({"case_id": cid, "identical_evidence": same, "evidence_jaccard": overlap})
    return rows


def run_fresh_generation(cases, ranks, corpus, library_path, cache, out, authorized, key, cap=18,
                         extraction="v2"):
    """Like ev.run_generation, but with extraction v2 and a cache directory of its own."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    executor = ResponseExecutor(cache_dir=Path(cache), authorized=authorized,
                                max_new_attempts=cap if authorized else 0, api_key=key)
    agent = TFLAgent(library_path, executor=executor)
    results, rows = {}, []
    for c in cases:
        cid = c["case_id"]
        d = out / cid
        d.mkdir(exist_ok=True)
        row = dict(case_id=cid, study_id=c["study_id"], title=c["target_title"], status="failed",
                   extraction=EXTRACTION_VERSION if extraction == "v2" else "v1")
        before, t = executor.new_attempts, time.perf_counter()
        try:
            plan = ev.frozen_plan(c, ranks[cid], corpus[c["study_id"]], agent.library_context)
            if extraction == "v2":
                plan = upgrade_plan(plan)
            ev.save(d / "Prepared_Plan.json", plan)
            result = finish_prepared(plan, executor)
            ev.save(d / "Agent_Result.json", result)
            results[cid] = result
            usage = {k: (v.get("usage") or {}) for k, v in result["responses"].items()}
            row.update(status="candidate_complete" if result["complete_candidate_pipeline"] else "incomplete",
                       template=result["recommended_template"], stage_status=result["stage_status"],
                       raw_claims=len(result["claim_audit"]),
                       rejected_claims=sum(r["status"] == "rejected" for r in result["claim_audit"]),
                       matching_tokens=usage.get("matching", {}).get("total_tokens"),
                       extraction_tokens=usage.get("specification", {}).get("total_tokens"))
        except Exception as exc:
            row.update(error_type=type(exc).__name__, error=str(exc)[:400])
            ev.save(d / "Failure.json", row)
        row["new_attempts"] = executor.new_attempts - before
        row["seconds"] = round(time.perf_counter() - t, 3)
        rows.append(row)
        print(cid, row["status"], "| claims:", row.get("raw_claims"), "| new calls:", row["new_attempts"], flush=True)
    ev.save(out / "Generation_Rows.json", rows)
    ev.write_csv(out / "Generation_Rows.csv", rows)
    return agent.library_context, results, rows, executor.new_attempts, executor.stop_reason
