"""Rebuild the held-out result tables from the committed judge cache (no API key, no PDF, stdlib only).

    python evaluation/results/build_heldout_results.py

Reads evaluation/heldout/cache/Gemini_Judge{,_repeat1,_repeat2} and DeepSeek, writes the heldout_*.csv files
next to this script and prints the summary means so they can be checked against Heldout_Summary.md.

Mapping notes
- Each shell-comparison response is keyed by the fingerprint of its request; the same fingerprint is used for
  the main judging and both repeats, so one fingerprint = one (case, arm) pair. The pairs are listed in ARM below
  and were identified from the element count and content of each response and from the reported per-case scores.
- Scores are recomputed as matched / N (strict) and (matched + 0.5 * partial) / N (partial credit), macro-averaged
  over the scored cases. The judge's own quote check on the generated DOCX cannot be re-run without the DOCX;
  for the main judging the recomputed values equal the reported ones for every scored case.
- 14.1.3.1 and 14.3.1.6 are unscored: 9 of 39 and 1 of 18 reference elements failed the verbatim quote check
  against the shell page, so the run gives them no strict/partial score. Their element verdicts are still listed.
"""
import collections
import csv
import json
import re
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "evaluation" / "heldout" / "cache"
OUT = Path(__file__).resolve().parent
RUNS = ["Gemini_Judge", "Gemini_Judge_repeat1", "Gemini_Judge_repeat2"]
STUDY = "RP6530-2101"
ARM = {
    "abeaed03cd4e": ("14.1.3.1", "A"), "279950440d5c": ("14.1.3.1", "E"),
    "18b36b65c620": ("14.2.2.1", "A"), "51c859dc9fec": ("14.2.2.1", "E"),
    "8e0935e76b95": ("14.2.3.1", "A"), "52591a0c75aa": ("14.2.3.1", "E"),
    "1047eefbd339": ("14.3.1.1", "A"), "f9528cf4faa7": ("14.3.1.1", "E"),
    "bbb75db018c1": ("14.3.1.6", "A"), "32e3a72efcac": ("14.3.1.6", "E"),
    "25732726c05c": ("14.3.2.1", "A"), "e6d706111bd6": ("14.3.2.1", "E"),
    "e27f5c9a7609": ("14.3.6.1", "A"), "0fe5dbc18933": ("14.3.6.1", "E"),
}
CASES = ["14.1.3.1", "14.2.2.1", "14.2.3.1", "14.3.1.1", "14.3.1.6", "14.3.2.1", "14.3.6.1"]
TITLES = {
    "14.1.3.1": "Demographic and Baseline Characteristics – Safety Analysis Set",
    "14.2.2.1": "Summary of Objective Response Rate and Clinical Benefit Rate – ITT Analysis Set",
    "14.2.3.1": "Summary of Progression Free Survival – ITT Analysis Set",
    "14.3.1.1": "Overall Summary of Adverse Events – Safety Analysis Set",
    "14.3.1.6": "Treatment-Emergent Adverse Events by System Organ Class, Preferred Term and maximum CTCAE grade – Safety Analysis Set",
    "14.3.2.1": "Descriptive Summary of Hematology parameters – Safety Analysis Set",
    "14.3.6.1": "Duration of Treatment Exposure and Compliance – Safety Analysis Set",
}
PRIOR_TARGET = {"14.1.3.1", "14.2.3.1"}
UNSCORED = {"14.1.3.1": 9, "14.3.1.6": 1}  # reference elements that failed the quote check
SCORED = [c for c in CASES if c not in UNSCORED]
NEVER = [c for c in CASES if c not in PRIOR_TARGET]
# Retained-claim reference coverage per case, from the run's Per_Case.csv (None = reference requirements incomplete).
SPEC_COVERAGE = {
    "14.2.2.1": (0.3333, 0.5556), "14.2.3.1": (0.4545, 0.6364),
    "14.3.2.1": (0.1429, 0.4286), "14.3.6.1": (0.2857, 0.4286),
}
KINDS = ["column", "row", "statistic", "population", "footnote", "other"]
STATUSES = ["matched", "partial", "missing", "contradicted", "uncertain"]


def parse(path):
    text = (json.loads(path.read_text(encoding="utf-8")).get("raw_text") or "").strip()
    text = re.sub(r"^```(json)?", "", text)
    return json.loads(re.sub(r"```$", "", text))


def load_runs():
    shells, refs = {}, {}
    for i, d in enumerate(RUNS):
        for p in sorted((CACHE / d).glob("*.result.json")):
            j = parse(p)
            fp = p.name[:12]
            if fp in ARM:
                case, arm = ARM[fp]
                shells[(case, arm, i)] = sorted(j["assessments"], key=lambda a: a["reference_id"])
                if i == 0:
                    shells[(case, arm, "extra")] = j.get("extra_findings", [])
            elif i == 0 and "elements" in j:
                case = re.search(r"Table (14\.\d\.\d\.\d)", j["boundary_reason"]).group(1)
                refs[case] = j
    return shells, refs


def tokens(s):
    return set(re.findall(r"[a-z0-9]+", s.lower())) - {"the", "a", "of", "and", "is", "in", "for", "with", "to", "row", "column", "header"}


def valid_elements(case, refs, assessments):
    """Reference IDs are S001.. over the elements that passed the quote check, in order. For the two cases with
    failed quotes, recover which elements were kept by aligning element text with the judge's reasons."""
    els = refs[case]["elements"]
    if len(els) == len(assessments):
        return [dict(reference_id=f"S{k + 1:03d}", **e) for k, e in enumerate(els)], []
    n, m = len(els), len(assessments)
    neg = -1e9
    dp = [[neg] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    take = {}
    for i in range(1, n + 1):
        for j in range(m + 1):
            best, t = dp[i - 1][j], False
            if j and dp[i - 1][j - 1] > neg:
                x = tokens(els[i - 1]["requirement"] + " " + els[i - 1]["quote"])
                y = tokens(assessments[j - 1]["reason"] + " " + assessments[j - 1].get("generated_quote", ""))
                v = dp[i - 1][j - 1] + len(x & y) / (len(x) or 1)
                if v > best:
                    best, t = v, True
            dp[i][j], take[(i, j)] = best, t
    keep, j = [], m
    for i in range(n, 0, -1):
        if take[(i, j)]:
            keep.append(i - 1)
            j -= 1
    keep.reverse()
    valid = [dict(reference_id=f"S{k + 1:03d}", **els[i]) for k, i in enumerate(keep)]
    return valid, [els[i] for i in range(n) if i not in keep]


def counts(ass):
    c = collections.Counter(a["status"] for a in ass)
    return {s: c[s] for s in STATUSES}


def strict(ass):
    return counts(ass)["matched"] / len(ass)


def partial(ass):
    c = counts(ass)
    return (c["matched"] + 0.5 * c["partial"]) / len(ass)


def pct(x, digits=1):
    return "" if x is None else round(100 * x, digits)


def templates():
    out = {}
    for p in sorted((CACHE / "DeepSeek").glob("*.result.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))["raw_response"].strip()
        j = json.loads(re.sub(r"```$", "", re.sub(r"^```(json)?", "", raw)))
        if "ranking" in j:
            out[j["recommended_template"]] = out.get(j["recommended_template"], []) + [(j["selection_status"], j["proposed_preset"], j["reason"])]
    return out


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    shells, refs = load_runs()
    picked = templates()
    template_of = {}
    for tid, lst in picked.items():
        for status, preset, reason in lst:
            for case in CASES:
                if tid in refs[case]["acceptable_templates"] and case not in template_of and (
                        tid != "TBL_VARIABLE_SUMMARY" or (("xposure" in reason) == (case == "14.3.6.1"))):
                    template_of[case] = (tid, status, preset)
                    break

    per_case, repeats, elements, kinds_rows = [], [], [], []
    for case in CASES:
        valid, invalid = valid_elements(case, refs, shells[(case, "E", 0)])
        by_id = {e["reference_id"]: e for e in valid}
        tid, status, preset = template_of[case]
        for arm in "AE":
            runs = [shells[(case, arm, i)] for i in range(3)]
            c = counts(runs[0])
            scored = case not in UNSCORED
            st = [strict(r) for r in runs]
            pa = [partial(r) for r in runs]
            per_case.append(dict(
                study=STUDY, case=case, title=TITLES[case], arm="A_baseline" if arm == "A" else "E_full_system",
                prior_dev_target="yes" if case in PRIOR_TARGET else "no", scored="yes" if scored else "no",
                reference_elements_extracted=len(refs[case]["elements"]), reference_elements_valid=len(valid),
                reference_elements_failed_quote_check=len(invalid), **{f"{k}_main": v for k, v in c.items()},
                strict_main_pct=pct(st[0]) if scored else "", strict_mean3_pct=pct(mean(st)) if scored else "",
                partial_main_pct=pct(pa[0]) if scored else "", partial_mean3_pct=pct(mean(pa)) if scored else "",
                retained_spec_coverage_pct=pct(SPEC_COVERAGE[case][arm == "E"]) if case in SPEC_COVERAGE else "",
                extra_findings_main=len(shells[(case, arm, "extra")]),
                selected_template=tid, template_in_judge_acceptable_set="yes" if tid in refs[case]["acceptable_templates"] else "no",
                matching_status=status, preset=preset))
            for i in range(3):
                repeats.append(dict(case=case, arm=arm, run=["main", "repeat1", "repeat2"][i], scored="yes" if scored else "no",
                                    strict_pct=pct(st[i]) if scored else "", partial_pct=pct(pa[i]) if scored else "",
                                    **counts(runs[i])))
            if scored:
                for kind in KINDS:
                    rr = [a for a in runs[0] if by_id[a["reference_id"]]["kind"] == kind]
                    if rr:
                        kinds_rows.append(dict(case=case, arm=arm, kind=kind, n=len(rr), strict=strict(rr), partial=partial(rr)))
        a_runs = [shells[(case, "A", i)] for i in range(3)]
        e_runs = [shells[(case, "E", i)] for i in range(3)]
        for k, e in enumerate(valid):
            rid = e["reference_id"]
            a = [next(x for x in r if x["reference_id"] == rid) for r in a_runs]
            x = [next(y for y in r if y["reference_id"] == rid) for r in e_runs]
            elements.append(dict(
                case=case, scored="yes" if case not in UNSCORED else "no", reference_id=rid, kind=e["kind"],
                reference_requirement=e["requirement"], reference_page=e["page"], reference_quote=" ".join(e["quote"].split()),
                A_main=a[0]["status"], A_repeat1=a[1]["status"], A_repeat2=a[2]["status"],
                E_main=x[0]["status"], E_repeat1=x[1]["status"], E_repeat2=x[2]["status"],
                E_generated_locator=x[0]["generated_locator"], E_generated_quote=" ".join(x[0]["generated_quote"].split()),
                E_judge_reason=x[0]["reason"], A_judge_reason=a[0]["reason"]))
        for e in invalid:
            elements.append(dict(case=case, scored="no", reference_id="(failed quote check)", kind=e["kind"],
                                 reference_requirement=e["requirement"], reference_page=e["page"],
                                 reference_quote=" ".join(e["quote"].split()), A_main="", A_repeat1="", A_repeat2="",
                                 E_main="", E_repeat1="", E_repeat2="", E_generated_locator="", E_generated_quote="",
                                 E_judge_reason="not compared: quote not found verbatim on the shell page", A_judge_reason=""))

    # Per kind, macro over scored cases that have the kind (main judging).
    kind_summary = []
    for subset, ids in (("all_scored", SCORED), ("never_targeted_scored", [c for c in SCORED if c in NEVER])):
        for kind in KINDS:
            row = dict(subset=subset, kind=kind)
            for arm in "AE":
                rr = [r for r in kinds_rows if r["arm"] == arm and r["kind"] == kind and r["case"] in ids]
                row[f"{arm}_cases"] = len(rr)
                row[f"{arm}_elements"] = sum(r["n"] for r in rr)
                row[f"{arm}_strict_pct"] = pct(mean(r["strict"] for r in rr)) if rr else ""
                row[f"{arm}_partial_pct"] = pct(mean(r["partial"] for r in rr)) if rr else ""
            kind_summary.append(row)

    summary = []
    for subset, ids in (("all_7_cases", SCORED), ("never_targeted_5_cases", [c for c in SCORED if c in NEVER])):
        for arm in "AE":
            st = [mean(strict(shells[(c, arm, i)]) for c in ids) for i in range(3)]
            pa = [mean(partial(shells[(c, arm, i)]) for c in ids) for i in range(3)]
            rng = [max(strict(shells[(c, arm, i)]) for i in range(3)) - min(strict(shells[(c, arm, i)]) for i in range(3)) for c in ids]
            summary.append(dict(subset=subset, scored_cases=len(ids), arm=arm,
                                strict_runs_pct="/".join(str(pct(v)) for v in st), strict_mean_pct=pct(mean(st)),
                                strict_sd_pct=pct(pstdev(st)), partial_runs_pct="/".join(str(pct(v)) for v in pa),
                                partial_mean_pct=pct(mean(pa)), partial_sd_pct=pct(pstdev(pa)),
                                per_case_strict_range_mean_pct=pct(mean(rng)), per_case_strict_range_max_pct=pct(max(rng))))

    write("heldout_per_case.csv", per_case)
    write("heldout_judge_repeats.csv", repeats)
    write("heldout_element_judgments.csv", elements)
    write("heldout_per_kind.csv", kind_summary)
    write("heldout_repeat_summary.csv", summary)
    for r in summary:
        print(r)


if __name__ == "__main__":
    main()
