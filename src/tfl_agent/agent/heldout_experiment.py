"""Held-out test run on RP6530-2101: baseline (A) vs full system (E), same judge.

    A_baseline  fresh retrieval -> DeepSeek matching + extraction v1 -> v1 validation
                -> baseline mapping (no KB, no profile) -> DOCX
    E_profile   fresh retrieval -> DeepSeek matching + extraction v2 -> validation v2
                -> study profile -> KB + enhanced mapping -> DOCX

Both arms share retrieval and the matching call (identical request, cached once).
Nothing here reads the reference manifest; the judge alone sees the shell pages.
"""
from __future__ import annotations

from pathlib import Path

from tfl_agent.agent import ablation_experiment as ab
from tfl_agent.agent import final_evaluation as ev
from tfl_agent.agent.draft_shell_generation import generate_editable_draft

ARMS = ("A_baseline", "E_profile")


def baseline_generations(cases, results, library, out):
    """A arm DOCX: v1 results, baseline mapping, no KB and no profile."""
    out = Path(out)
    gens, rows = {}, []
    for c in cases:
        cid = c["case_id"]
        r = results.get(cid)
        row = {"arm": "A_baseline", "case_id": cid, "status": "not_run"}
        if r is None or not r.get("complete_candidate_pipeline"):
            row["status"] = "no_complete_candidate"
        else:
            d = out / cid
            try:
                g = generate_editable_draft(r, library, d)
                ev.save(d / "Generation_Summary.json", g)
                gens[cid] = g
                row.update(status=g["status"], bindings=g["mapped_evidence_bindings"],
                           kb_defaults=g.get("convention_defaults_used"), issues=g["unresolved_or_review_issues"])
            except Exception as exc:
                row.update(status="draft_generation_failed", error=f"{type(exc).__name__}: {str(exc)[:200]}")
        rows.append(row)
        print("A_baseline", cid, row["status"], flush=True)
    return gens, rows


def _subset(rows, ids):
    return [r for r in rows if r["case_id"] in ids]


def per_case(all_shells, all_specs, cases, prior):
    out = []
    for c in cases:
        cid = c["case_id"]
        row = {"case_id": cid, "title": c["target_title"], "prior_dev_target": cid in prior}
        for arm in ARMS:
            sh = next((r for r in all_shells if r["ablation_arm"] == arm and r["case_id"] == cid and r["kind"] == "ALL"), None)
            sp = next((r for r in all_specs if r["ablation_arm"] == arm and r["case_id"] == cid
                       and r["field"] == "ALL" and r["arm"] == "retained"), None)
            row[f"{arm}_elements"] = sh and sh["reference_elements"]
            row[f"{arm}_strict"] = sh and sh["estimated_strict_coverage"]
            row[f"{arm}_partial"] = sh and sh["estimated_partial_credit_coverage"]
            row[f"{arm}_spec_coverage"] = sp and sp["estimated_reference_coverage"]
        out.append(row)
    return out


def report(cases, all_specs, all_shells, shell_runs, gen_rows, v2_reports, test_set, out):
    """Summaries on all 7 cases and on the never-targeted subset, plus per-case rows."""
    out = Path(out)
    prior = {c["case_id"] for c in test_set["cases"] if c["prior_dev_target"]}
    subsets = {"All_cases": {c["case_id"] for c in cases},
               "Never_targeted": {c["case_id"] for c in cases if c["case_id"] not in prior}}
    tables = {}
    for name, ids in subsets.items():
        d = out / name
        table, validation = ab.summarize(_subset(all_specs, ids), _subset(all_shells, ids),
                                         _subset(gen_rows, ids), {k: v for k, v in v2_reports.items() if k in ids}, d)
        rep, _ = ab.repeat_stats([_subset(run, ids) for run in shell_runs], d)
        tables[name] = dict(cases=len(ids), arms=table, repeats=rep)
    cases_rows = per_case(all_shells, all_specs, cases, prior)
    ev.save(out / "Per_Case.json", cases_rows)
    ev.write_csv(out / "Per_Case.csv", cases_rows)
    ev.save(out / "Heldout_Summary.json", tables)
    f = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    lines = ["# Held-out test: RP6530-2101 (Tenalisib, NCT05021900)", "",
             "References are the SAP's section 12 mock shells, not official TFL outputs. "
             "Scores are Gemini-judge estimates, not expert gold.", "",
             "Prior use: " + test_set["prior_use"], "",
             "| Subset | Cases | Arm | Shell strict (mean of runs) | SD | Shell partial (mean) | Retained spec coverage | Claim precision |",
             "|---|---|---|---|---|---|---|---|"]
    for name, t in tables.items():
        for row in t["arms"]:
            r = next((x for x in t["repeats"] if x["arm"] == row["arm"]), {})
            lines.append(f"| {name} | {t['cases']} | {row['arm']} | {f(r.get('strict_mean'))} | {f(r.get('strict_sd'))} | "
                         f"{f(r.get('partial_mean'))} | {f(row['retained_reference_coverage'])} | {f(row['retained_claim_precision'])} |")
    lines += ["", "| Case | Prior target | A strict | E strict | A partial | E partial |", "|---|---|---|---|---|---|"]
    for r in cases_rows:
        lines.append(f"| {r['case_id']} | {'yes' if r['prior_dev_target'] else 'no'} | {f(r['A_baseline_strict'])} | "
                     f"{f(r['E_profile_strict'])} | {f(r['A_baseline_partial'])} | {f(r['E_profile_partial'])} |")
    (out / "Heldout_Summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tables, cases_rows
