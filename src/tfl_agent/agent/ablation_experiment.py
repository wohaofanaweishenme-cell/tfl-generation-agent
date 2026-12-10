"""A-D ablation of validation v2 and the Clinical Convention KB on the frozen 9-case cohort.

Retrieval, template matching and DeepSeek extraction are held fixed (replayed from the
standalone evaluation cache), so every difference between arms comes from the
validation and shell-adaptation stages:

    A_baseline    v1 validation, baseline mapping, no KB   (= formal evaluation)
    B_validation  v2 validation, enhanced mapping, no KB
    C_kb          v1 validation, enhanced mapping, KB
    D_full        v2 validation, enhanced mapping, KB

Each arm is scored by the unchanged Gemini judge from final_evaluation.
"""
from __future__ import annotations

import json
import shutil
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from tfl_agent.agent import final_evaluation as ev
from tfl_agent.agent.draft_shell_generation import generate_editable_draft
from tfl_agent.agent.validation_v2 import validate_v2

ARMS = {
    "A_baseline": {"v2": False, "kb": False, "enhanced": False},
    "B_validation": {"v2": True, "kb": False, "enhanced": True},
    "C_kb": {"v2": False, "kb": True, "enhanced": True},
    "D_full": {"v2": True, "kb": True, "enhanced": True},
    "E_profile": {"v2": True, "kb": True, "enhanced": True, "profile": True},
}
SHELL_KINDS = ("ALL",) + tuple(ev.KINDS)


def load_retrieval_snapshot(cache):
    """Rankings/corpus from the standalone evaluation's own verified snapshot (no BGE rerun)."""
    snap = ev.read(Path(cache) / "Native_Retrieval_Snapshot.json")
    payload = snap["payload"]
    if ev.fingerprint(payload) != snap["payload_sha256"]:
        raise ValueError("Retrieval snapshot checksum mismatch")
    rankings, corpus = payload["rankings"], payload["corpus"]
    return {r["case_id"]: r for r in rankings}, corpus


def prepare_judge_cache(src, dst, new_budget):
    """Copy the formal judge cache (references, A-arm comparisons) into a new directory,
    so cached calls are reused and the formal cache is never modified. Raises the
    lifetime cap by new_budget for this directory only."""
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    copied = 0
    if src.is_dir():
        for p in src.glob("*.json"):
            q = dst / p.name
            if not q.exists():
                shutil.copy2(p, q)
                copied += 1
    existing = len(list(dst.glob("*.attempt.json")))
    # new_budget = maximum NEW judge attempts in this run; history kept for audit.
    cap = existing + int(new_budget)
    marker = dst / "Ablation_Budget.json"
    history = ev.read(marker).get("runs", []) if marker.exists() else []
    history.append({"existing_attempts": existing, "new_budget": int(new_budget), "cap": cap,
                    "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    ev.save(marker, {"runs": history})
    ev.JUDGE_CAP = cap
    return {"copied": copied, "existing_attempts": existing, "cap": cap}


def extract_profiles(cases, corpus, caller, out):
    """One study-profile call per SAP (shared by all its tables)."""
    from tfl_agent.agent.study_profile import extract_profile
    profiles = {}
    for sid in dict.fromkeys(c["study_id"] for c in cases):
        prof = extract_profile(sid, corpus[sid], caller)
        profiles[sid] = prof
        ev.save(Path(out) / "Study_Profiles" / f"{sid}.json", prof)
        print("Profile", sid, prof["status"], "| groups:", [g["label"] for g in prof["display_groups"]],
              "| visits:", len(prof["visits"]), "| sets:", [a["label"] for a in prof["analysis_sets"]],
              "| dropped:", prof["dropped_items"], flush=True)
    return profiles


def run_arms(cases, results, baseline_generations, library, kb, reviewer, out, profiles=None, arms=None):
    """Generate B-E drafts from the same Agent results. A comes from ev.run_generation."""
    out = Path(out)
    profiles = profiles or {}
    v2_results, v2_reports = {}, {}
    gens = {"A_baseline": dict(baseline_generations)}
    rows = []
    for c in cases:
        cid = c["case_id"]
        r = results.get(cid)
        if r is None or not r.get("complete_candidate_pipeline"):
            continue
        v2, rep = validate_v2(r, reviewer)
        v2_results[cid], v2_reports[cid] = v2, rep
        ev.save(out / "Validation_v2" / cid / "Agent_Result_v2.json", v2)
        ev.save(out / "Validation_v2" / cid / "Validation_Report.json", rep)
    for arm, cfg in ARMS.items():
        if arm == "A_baseline" or (cfg.get("profile") and not profiles) or (arms and arm not in arms):
            continue
        gens[arm] = {}
        for c in cases:
            cid = c["case_id"]
            src = (v2_results if cfg["v2"] else results).get(cid)
            row = {"arm": arm, "case_id": cid, "status": "not_run"}
            if src is None or not src.get("complete_candidate_pipeline"):
                row["status"] = "no_complete_candidate"
            else:
                d = out / "Generation" / arm / cid
                try:
                    g = generate_editable_draft(src, library, d, kb=kb if cfg["kb"] else None,
                                                enhanced=cfg["enhanced"],
                                                profile=profiles.get(c["study_id"]) if cfg.get("profile") else None)
                    ev.save(d / "Generation_Summary.json", g)
                    gens[arm][cid] = g
                    row.update(status=g["status"], bindings=g["mapped_evidence_bindings"],
                               kb_defaults=g.get("convention_defaults_used"), issues=g["unresolved_or_review_issues"])
                except Exception as exc:
                    row.update(status="draft_generation_failed", error=f"{type(exc).__name__}: {str(exc)[:200]}")
            rows.append(row)
            print(arm, cid, row["status"], flush=True)
    ev.save(out / "Arm_Generation_Rows.json", rows)
    ev.write_csv(out / "Arm_Generation_Rows.csv", rows)
    return v2_results, v2_reports, gens, rows


def evaluate_arms(cases, corpus, context, results, v2_results, gens, gen_dirs, judge, out):
    """Run the unchanged judge per arm. References are cached and shared across arms."""
    out = Path(out)
    all_specs, all_shells, all_status = [], [], []
    for arm, cfg in ARMS.items():
        if arm not in gens:
            continue
        res = v2_results if cfg["v2"] else results
        specs, shells, _templates, status = ev.evaluate(cases, corpus, context, res, gens[arm], gen_dirs[arm],
                                                        judge, out / arm)
        all_specs += [dict(x, ablation_arm=arm) for x in specs]
        all_shells += [dict(x, ablation_arm=arm) for x in shells]
        all_status += [dict(x, ablation_arm=arm) for x in status]
        print(arm, "shell scored:", sum(x["shell_comparison"] == "scored" for x in status),
              "| new judge attempts so far:", judge.new_attempts, "| stop:", judge.stop, flush=True)
    for name, data in (("All_Spec_Metrics", all_specs), ("All_Shell_Metrics", all_shells),
                       ("All_Evaluation_Status", all_status)):
        ev.save(out / (name + ".json"), data)
        ev.write_csv(out / (name + ".csv"), data)
    return all_specs, all_shells, all_status


def _macro(rows, metric):
    vals = [r[metric] for r in rows if r.get(metric) is not None]
    return round(mean(vals), 4) if vals else None


def summarize(all_specs, all_shells, gen_rows, v2_reports, out):
    """Arm x component table (macro over scored cases) + spec coverage + counts."""
    out = Path(out)
    table = []
    for arm in ARMS:
        if not any(r["ablation_arm"] == arm for r in all_shells) and not any(r.get("arm") == arm for r in gen_rows):
            continue
        row = {"arm": arm}
        sh = [r for r in all_shells if r["ablation_arm"] == arm]
        for kind in SHELL_KINDS:
            kk = [r for r in sh if r["kind"] == kind]
            row[f"{kind}_strict"] = _macro(kk, "estimated_strict_coverage")
            row[f"{kind}_partial"] = _macro(kk, "estimated_partial_credit_coverage")
        allk = [r for r in sh if r["kind"] == "ALL"]
        row["scored_cases"] = sum(r.get("estimated_strict_coverage") is not None for r in allk)
        row["extra_findings"] = sum(r.get("validated_extra_findings") or 0 for r in allk)
        sp = [r for r in all_specs if r["ablation_arm"] == arm and r["field"] == "ALL" and r["arm"] == "retained"]
        row["retained_claim_precision"] = _macro(sp, "estimated_claim_precision")
        row["retained_reference_coverage"] = _macro(sp, "estimated_reference_coverage")
        raw = [r for r in all_specs if r["ablation_arm"] == arm and r["field"] == "ALL" and r["arm"] == "raw"]
        row["raw_reference_coverage"] = _macro(raw, "estimated_reference_coverage")
        row["raw_claim_precision"] = _macro(raw, "estimated_claim_precision")
        g = [r for r in gen_rows if r.get("arm") == arm]
        row["kb_defaults_rendered"] = sum(r.get("kb_defaults") or 0 for r in g)
        row["evidence_bindings"] = sum(r.get("bindings") or 0 for r in g) if g else None
        table.append(row)
    usage = defaultdict(int)
    for rep in v2_reports.values():
        for k, v in (rep.get("usage") or {}).items():
            if isinstance(v, int):
                usage[k] += v
    validation = {"cases": len(v2_reports),
                  "v1_retained": sum(r["v1_retained"] for r in v2_reports.values()),
                  "v2_retained": sum(r["v2_retained"] for r in v2_reports.values()),
                  "confidence_counts": dict(sum((Counter(r["confidence_counts"]) for r in v2_reports.values()), Counter())),
                  "literal_relaxed": sum(r["literal_relaxed"] for r in v2_reports.values()),
                  "reviewer_usage_this_run": dict(usage)}
    ev.save(out / "Ablation_Summary.json", {"arms": table, "validation_v2": validation})
    ev.write_csv(out / "Ablation_Summary.csv", table)
    lines = ["# Ablation summary (arms " + ", ".join(r["arm"] for r in table) + ")", "", "Macro over scored cases; Gemini-estimated coverage, not expert gold.", "",
             "| Arm | Overall strict | Overall partial | Row strict | Column strict | Statistic strict | Population strict | Footnote strict | Retained spec coverage | KB defaults | Extra findings |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    for r in table:
        lines.append(f"| {r['arm']} | {f(r['ALL_strict'])} | {f(r['ALL_partial'])} | {f(r['row_strict'])} | "
                     f"{f(r['column_strict'])} | {f(r['statistic_strict'])} | {f(r['population_strict'])} | "
                     f"{f(r['footnote_strict'])} | {f(r['retained_reference_coverage'])} | {r['kb_defaults_rendered']} | {r['extra_findings']} |")
    lines += ["", "Validation v2: " + json.dumps(validation, ensure_ascii=False)]
    (out / "Ablation_Summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return table, validation


class RepeatJudge:
    """Re-judges only the shell comparison with a fresh cache directory, so the same
    generated shell is scored again against the same cached reference. References and
    spec comparisons go to the main judge (cached). At most `cap` new calls."""
    def __init__(self, base, cache, authorized, key, cap):
        self.base, self.cap = base, cap
        self.inner = ev.Judge(cache, authorized and not base.stop, key)
        self.root = self.inner.root

    @property
    def new_attempts(self):
        return self.inner.new_attempts + self.base.new_attempts

    @property
    def stop(self):
        return self.inner.stop or self.base.stop

    def call(self, task, payload, schema, images=()):
        if schema is not ev.COMPARE_SHELL_SCHEMA:
            return self.base.call(task, payload, schema, images)
        if self.inner.new_attempts >= self.cap:
            return None, dict(status="not_attempted", fingerprint=None, reason="repeat cap")
        return self.inner.call(task, payload, schema, images)


def repeat_stats(shell_runs, out):
    """shell_runs: list of All_Shell_Metrics lists (run 0 = main). Per arm: macro overall
    strict / partial per run, then mean, min, max and SD across runs; per case spread too."""
    from statistics import pstdev
    out = Path(out)
    arms = [a for a in ARMS if any(r["ablation_arm"] == a for run in shell_runs for r in run)]
    table, cases = [], []
    for arm in arms:
        row = {"arm": arm, "runs": len(shell_runs)}
        for m, key in (("strict", "estimated_strict_coverage"), ("partial", "estimated_partial_credit_coverage")):
            per_run = [_macro([r for r in run if r["ablation_arm"] == arm and r["kind"] == "ALL"], key) for run in shell_runs]
            vals = [v for v in per_run if v is not None]
            row[f"{m}_runs"] = per_run
            row[f"{m}_mean"] = round(mean(vals), 4) if vals else None
            row[f"{m}_min"] = min(vals) if vals else None
            row[f"{m}_max"] = max(vals) if vals else None
            row[f"{m}_sd"] = round(pstdev(vals), 4) if len(vals) > 1 else None
        table.append(row)
        for cid in dict.fromkeys(r["case_id"] for run in shell_runs for r in run if r["ablation_arm"] == arm):
            v = [next((r["estimated_strict_coverage"] for r in run if r["ablation_arm"] == arm and r["kind"] == "ALL"
                       and r["case_id"] == cid), None) for run in shell_runs]
            got = [x for x in v if x is not None]
            cases.append({"arm": arm, "case_id": cid, "strict_runs": v,
                          "range": round(max(got) - min(got), 4) if got else None})
    ev.save(out / "Judge_Repeat_Summary.json", {"arms": table, "cases": cases})
    ev.write_csv(out / "Judge_Repeat_Cases.csv", cases)
    f = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    lines = ["# Judge repeat summary", "", f"Same generated shells, same cached references; shell comparison judged {len(shell_runs)} times.", "",
             "| Arm | Strict mean | Strict min-max | Strict SD | Partial mean | Partial min-max | Partial SD |", "|---|---|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {r['arm']} | {f(r['strict_mean'])} | {f(r['strict_min'])}-{f(r['strict_max'])} | {f(r['strict_sd'])} | "
                     f"{f(r['partial_mean'])} | {f(r['partial_min'])}-{f(r['partial_max'])} | {f(r['partial_sd'])} |")
    rng = [c["range"] for c in cases if c["range"] is not None]
    if rng:
        lines += ["", f"Per-case strict range across runs: mean {f(mean(rng))}, max {f(max(rng))}."]
    (out / "Judge_Repeat_Summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return table, cases
