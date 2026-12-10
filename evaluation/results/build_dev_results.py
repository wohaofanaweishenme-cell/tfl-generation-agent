"""Write the dev-set result tables (stdlib only, no API key).

    python evaluation/results/build_dev_results.py

- dev_element_judgments.csv is rebuilt from the committed judge cache in evaluation/dev/cache/Gemini_Judge
  (main judging of the end-to-end run 20261210T033044Z: reference elements and the full system's verdicts).
- dev_per_case.csv, dev_ablation.csv and dev_per_kind.csv hold the numbers reported by that run
  (Report/Ablation_Summary.json, Judge_Repeat_Summary.json) and by the notebook 33 ablation run, transcribed here
  so the report can lift them; the ablation baseline A per case is its main judging, rounded to whole percent.
"""
import csv
import json
from pathlib import Path

from build_heldout_results import counts, parse, valid_elements

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "evaluation" / "dev" / "cache" / "Gemini_Judge"
OUT = Path(__file__).resolve().parent

# case -> (reference-extraction fingerprint, end-to-end shell-comparison fingerprint), main judging
FP = {
    "RV546__5": ("333936b0d516", "c1413779d464"),
    "RV546__14": ("c44bdcc6cbb1", "7276b8c93312"),
    "RV546__16": ("243cfbdc455d", "b3f069685602"),
    "RESP30X-EBA__14.1.2": ("58878963c689", "4e3a84798cf5"),
    "RESP30X-EBA__14.1.3": ("c755a8c8a4b7", "228497f00443"),
    "RESP30X-EBA__14.3.2.1.2": ("911f05a86c10", "77af8ae45afc"),
    "B3461058__15.1.1": ("bf8e2d8c8978", "a0b675b5018a"),
    "B3461058__15.1.2-FAS1-2": ("088ad45a0057", "9c70ded9ab73"),
    "B3461058__15.2.1": ("e3bd21dc6172", "50f1e752e775"),
}
TITLES = {
    "RV546__5": "Participant Disposition by Vaccination Group",
    "RV546__14": "Adverse Events Occurring in 5% of Participants in Any Vaccination Group by MedDRA SOC and PT, and Vaccination Group",
    "RV546__16": "Number and Percentage of Participants Experiencing Solicited Reactogenicity Events with 95% CIs, by Event and Vaccination Group",
    "RESP30X-EBA__14.1.2": "Demographic Data",
    "RESP30X-EBA__14.1.3": "Medical History",
    "RESP30X-EBA__14.3.2.1.2": "Clinical Safety Laboratory Tests – Haematology Change from Baseline over time",
    "B3461058__15.1.1": "Number and Percentage of Patients in Each Analysis Set",
    "B3461058__15.1.2-FAS1-2": "Demography and Baseline Characteristics – FAS1, 2",
    "B3461058__15.2.1": "Prevalence of Patients with Cardiac Fixation at the Radionuclide Bone Scintigraphy and / or SPECT Performed – FAS1",
}
UNSCORED = {"RESP30X-EBA__14.1.2": 5, "RESP30X-EBA__14.1.3": 1}
# Verdicts the run's quote check on the generated DOCX downgraded to uncertain (main judging).
DOWNGRADED = {("RESP30X-EBA__14.3.2.1.2", "S001")}

# End-to-end full system (run 20261210T033044Z). counts = main judging after the quote check;
# strict per judging (main / repeat1 / repeat2); partial = main judging and 3-judging mean.
# ablation A = baseline arm of the notebook 33 ablation (main judging, strict / partial, whole percent).
# spec = retained claims, supported, reference requirements, covered.
E2E = {
    "RV546__5": dict(n=20, c=(13, 4, 3, 0, 0), strict=(65.0, 65.0, 65.0), partial_main=75.0, partial_mean=74, A=(12, 15), spec=(19, 19, 11, 2)),
    "RV546__14": dict(n=20, c=(9, 6, 5, 0, 0), strict=(45.0, 50.0, 50.0), partial_main=60.0, partial_mean=62, A=(10, 22), spec=(21, 20, 8, 5)),
    "RV546__16": dict(n=19, c=(18, 0, 1, 0, 0), strict=(94.7, 78.9, 94.7), partial_main=94.7, partial_mean=92, A=(4, 8), spec=(24, 24, 11, 3)),
    "RESP30X-EBA__14.1.2": dict(n=8, c=(4, 4, 0, 0, 0), strict=None, partial_main=None, partial_mean=None, A=None, spec=(12, 12, 8, 3)),
    "RESP30X-EBA__14.1.3": dict(n=11, c=(5, 2, 4, 0, 0), strict=None, partial_main=None, partial_mean=None, A=None, spec=(12, 10, 7, 4)),
    "RESP30X-EBA__14.3.2.1.2": dict(n=16, c=(4, 3, 8, 0, 1), strict=(25.0, 18.8, 18.8), partial_main=34.4, partial_mean=32, A=(23, 30), spec=(5, 5, 7, 3)),
    "B3461058__15.1.1": dict(n=14, c=(2, 5, 7, 0, 0), strict=(14.3, 14.3, 14.3), partial_main=32.1, partial_mean=32, A=(0, 8), spec=(11, 11, 3, 2)),
    "B3461058__15.1.2-FAS1-2": dict(n=17, c=(9, 1, 7, 0, 0), strict=(52.9, 52.9, 47.1), partial_main=55.9, partial_mean=55, A=(18, 32), spec=(17, 16, 11, 10)),
    "B3461058__15.2.1": dict(n=7, c=(3, 1, 1, 2, 0), strict=(42.9, 42.9, 42.9), partial_main=50.0, partial_mean=60, A=(14, 40), spec=(10, 9, 6, 1)),
}
# Ablation on the 9 dev cases (fixed retrieval and extraction; 7 scored cases; 3 judgings).
ABLATION = [
    dict(arm="A", validation="rule routing only", mapping="basic", kb="no", study_profile="no", strict_mean=11.4, strict_sd=1.5, partial_mean=22.4, retained_spec_coverage=12.2, row=15.8, column=0.0, statistic=16.7, population=40.0, footnote=0.0, kb_defaults=0),
    dict(arm="B", validation="rules + reviewer grading", mapping="enhanced", kb="no", study_profile="no", strict_mean=15.2, strict_sd=3.3, partial_mean=25.1, retained_spec_coverage=35.9, row=15.8, column=7.1, statistic=17.9, population=60.0, footnote=0.0, kb_defaults=0),
    dict(arm="C", validation="rule routing only", mapping="enhanced", kb="yes", study_profile="no", strict_mean=29.1, strict_sd=2.0, partial_mean=39.3, retained_spec_coverage=12.2, row=36.1, column=6.8, statistic=27.4, population=40.0, footnote=0.0, kb_defaults=99),
    dict(arm="D", validation="rules + reviewer grading", mapping="enhanced", kb="yes", study_profile="no", strict_mean=22.3, strict_sd=0.8, partial_mean=33.7, retained_spec_coverage=35.9, row=26.3, column=18.7, statistic=7.1, population=60.0, footnote=0.0, kb_defaults=88),
    dict(arm="E", validation="rules + reviewer grading", mapping="enhanced", kb="yes", study_profile="yes", strict_mean=35.0, strict_sd=0.9, partial_mean=47.5, retained_spec_coverage=35.9, row=26.3, column=52.1, statistic=16.7, population=60.0, footnote=0.0, kb_defaults=89),
]
# Full system end to end, per element kind, main judging, macro over the 7 scored cases.
PER_KIND = [("population", 80.0, 90.0), ("other", 75.0, 75.0), ("column", 53.9, 57.7), ("row", 42.4, 49.1),
            ("footnote", 33.3, 66.7), ("statistic", 32.1, 50.0), ("ALL (main judging)", 48.5, 57.5)]


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    per_case = []
    for case, d in E2E.items():
        s = d["strict"]
        ret, sup, req, cov = d["spec"]
        per_case.append(dict(
            study=case.split("__")[0], case=case.split("__")[1], title=TITLES[case], scored="no" if case in UNSCORED else "yes",
            reference_elements=d["n"], reference_elements_failed_quote_check=UNSCORED.get(case, 0),
            matched=d["c"][0], partial=d["c"][1], missing=d["c"][2], contradicted=d["c"][3], uncertain=d["c"][4],
            E_strict_main_pct=s[0] if s else "", E_strict_repeat1_pct=s[1] if s else "", E_strict_repeat2_pct=s[2] if s else "",
            E_strict_mean3_pct=round(sum(s) / 3, 1) if s else "", E_strict_range_pct=round(max(s) - min(s), 1) if s else "",
            E_partial_main_pct=d["partial_main"] if s else "", E_partial_mean3_pct=d["partial_mean"] if s else "",
            ablationA_strict_pct=d["A"][0] if d["A"] else "", ablationA_partial_pct=d["A"][1] if d["A"] else "",
            retained_claims=ret, supported_claims=sup, claim_precision_pct=round(100 * sup / ret, 1),
            reference_requirements=req, requirements_covered=cov, requirement_coverage_pct=round(100 * cov / req, 1)))
    write("dev_per_case.csv", per_case)
    write("dev_ablation.csv", ABLATION)
    write("dev_per_kind.csv", [dict(kind=k, E_strict_pct=a, E_partial_pct=b) for k, a, b in PER_KIND])

    results = {p.name[:12]: p for p in CACHE.glob("*.result.json")}
    rows = []
    for case, (ref_fp, cmp_fp) in FP.items():
        ref = parse(results[ref_fp])
        ass = sorted(parse(results[cmp_fp])["assessments"], key=lambda a: a["reference_id"])
        valid, invalid = valid_elements(case, {case: ref}, ass)
        assert len(valid) == E2E[case]["n"] and counts(ass)["matched"] >= E2E[case]["c"][0], case
        assert sum(1 for x in ass if x["status"] == "matched" and (case, x["reference_id"]) not in DOWNGRADED) == E2E[case]["c"][0], case
        by_id = {a["reference_id"]: a for a in ass}
        for e in valid:
            a = by_id[e["reference_id"]]
            rows.append(dict(case=case, scored="no" if case in UNSCORED else "yes", reference_id=e["reference_id"], kind=e["kind"],
                             reference_requirement=e["requirement"], reference_page=e["page"], reference_quote=" ".join(e["quote"].split()),
                             E_status=a["status"],
                             E_status_after_quote_check="uncertain" if (case, e["reference_id"]) in DOWNGRADED else a["status"],
                             E_generated_locator=a["generated_locator"],
                             E_generated_quote=" ".join(a["generated_quote"].split()), E_judge_reason=a["reason"]))
        for e in invalid:
            rows.append(dict(case=case, scored="no", reference_id="(failed quote check)", kind=e["kind"],
                             reference_requirement=e["requirement"], reference_page=e["page"], reference_quote=" ".join(e["quote"].split()),
                             E_status="", E_status_after_quote_check="", E_generated_locator="", E_generated_quote="",
                             E_judge_reason="not compared: quote not found verbatim on the shell page"))
    write("dev_element_judgments.csv", rows)
    s = [r for r in per_case if r["scored"] == "yes"]
    for i, k in enumerate(("E_strict_main_pct", "E_strict_repeat1_pct", "E_strict_repeat2_pct")):
        print(k, round(sum(r[k] for r in s) / len(s), 1))
    print("partial mean3", round(sum(r["E_partial_mean3_pct"] for r in s) / len(s), 1))


if __name__ == "__main__":
    main()
