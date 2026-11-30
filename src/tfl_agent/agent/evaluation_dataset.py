"""Phase 6.5C.1: frozen external evaluation cohort, no inference or labels."""
from pathlib import Path
import hashlib
import json
import re
import csv
import unicodedata
from datetime import datetime, timezone

AGENT_PIN = "f904e5dabbf16bcf4ced5ec46810bf0e65be6263"
KNOWN_SOURCE_STUDIES = {"P-VCNA-003","ARV-471-BC-201","CPX-POM-001","OMO-103-01","WTX-330x2101","SP11631"}
# Same nine cases and physical body pages as Notebook 28; reference pages
# are from the independent first-pass reference-page inventory, not predictions.
STUDIES = [
    dict(study_id="RV546", nct="NCT04658667", body_pages=[8,26], boundary_page=28,
         marker="APPENDIX 1. TABLE SHELLS",
         sha256="2212bc226a0ac72f8f37b82d8d870781e223582eb678916e844356f8f9f5192b",
         targets=[
          ("5","Participant Disposition by Vaccination Group",[30]),
          ("14","Adverse Events Occurring in 5% of Participants in Any Vaccination Group by MedDRA System Organ Class and Preferred Term, and Vaccination Group",[39]),
          ("16","Number and Percentage of Participants Experiencing Solicited Reactogenicity Events with 95% Confidence Intervals, by Event and Vaccination Group",[41])]),
    dict(study_id="RESP30X-EBA", nct="NCT06041919", body_pages=[1,36], boundary_page=37,
         marker="12.1 Table Shells",
         sha256="a761ce97ee702acef9a457bb5b39c4d2a82eab5009885cec9f4f562a1887e93e",
         targets=[
          ("14.1.2","Demographic Data",[38,39]),
          ("14.1.3","Medical History",[40]),
          ("14.3.2.1.2","Clinical Safety Laboratory Tests – Haematology Change from Baseline over time",[51])]),
    dict(study_id="B3461058", nct="NCT03842163", body_pages=[1,17], boundary_page=18,
         marker="LIST OF TABLES AND TABLE SHELLS",
         sha256="ea04be230aa6d79e40bbc2cef6a1048b7915ae8e9f5d3077cf8177959be11a6e",
         targets=[
          ("15.1.1","Number and Percentage of Patients in Each Analysis Set",[18]),
          ("15.1.2-FAS1-2","Demography and Baseline Characteristics – FAS1, 2",[18,19]),
          ("15.2.1","Prevalence of Patients with Cardiac Fixation at the Radionuclide Bone Scintigraphy and / or SPECT Performed – FAS1",[20])])
]

def sha_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()

def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKC",s).casefold()))

def title_hint(title, page_text):
    """A locator check, never a semantic correctness score."""
    a, b = norm(title), norm(page_text)
    if not a or not b:
        return "unverified"
    return "literal_title_found" if a in b else "requires_target_isolation"

def validate_ranges(study, page_count):
    lo, hi = study["body_pages"]
    boundary = study["boundary_page"]
    if not 1 <= lo <= hi < boundary <= page_count:
        raise ValueError("Invalid body/reference boundary")
    ids = set()
    for entry, title, pages in study["targets"]:
        if entry in ids or not title.strip() or not pages or len(set(pages)) != len(pages):
            raise ValueError("Invalid/duplicate target")
        ids.add(entry)
        if not all(boundary <= p <= page_count for p in pages):
            raise ValueError("Reference overlaps inference body or is out of bounds")

def check_registry(root):
    registry = Path(root)/"library/Library_Registry.json"
    generic_readme = Path(root)/"generic_template_library/README.md"
    sources = {x["study_id"].casefold() for x in json.loads(registry.read_text())["studies"]}
    known = {s.casefold() for s in KNOWN_SOURCE_STUDIES}
    if sources != known:
        raise ValueError("Source registry changed; do not silently alter cohort")
    if any(s["study_id"].casefold() in sources for s in STUDIES):
        raise ValueError("Study-level library overlap")
    return dict(registry_sha256=sha_file(registry), generic_readme_sha256=sha_file(generic_readme),
                library_source_studies=sorted(KNOWN_SOURCE_STUDIES),
                registry_study_overlap=False,
                development_overlap="No known overlap with six development cases; same cohort previously used for token-limit compatibility repair and retrieval preparation.",
                strict_untouched_holdout=False,
                caveat="Registry identity check, not proof of all historical data exposure or model pretraining independence.")

def resolve_pdf(study, data_dir, legacy_dir=None, allow_download=True):
    """Use exact hash, prefer final presentation, then prior Drive folder."""
    import requests
    name = study["nct"]+"_SAP_001.pdf"
    url = "https://cdn.clinicaltrials.gov/large-docs/{}/{}/SAP_001.pdf".format(study["nct"][-2:],study["nct"])
    dest = Path(data_dir)/name
    candidates = [dest]
    if legacy_dir is not None:
        candidates.append(Path(legacy_dir)/name)
    for path in candidates:
        if path.is_file():
            if sha_file(path) == study["sha256"]:
                return path, url
            if path == dest:
                raise ValueError("Existing final-presentation PDF hash mismatch: "+name)
    if not allow_download:
        raise FileNotFoundError(name)
    dest.parent.mkdir(parents=True,exist_ok=True)
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF-") or hashlib.sha256(r.content).hexdigest() != study["sha256"]:
        raise ValueError("Public PDF differs from frozen fingerprint: "+name)
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(r.content)
    tmp.replace(dest)
    return dest, url

def write_json(path, obj):
    Path(path).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf-8")

def build_dataset(root, data_dir, out, legacy_dir=None, allow_download=True):
    import pymupdf
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    audit = check_registry(root)
    inference, references, failures = [], [], []
    for s in STUDIES:
        study_inference, study_references = [], []
        try:
            path, url = resolve_pdf(s,data_dir,legacy_dir,allow_download)
            with pymupdf.open(path) as pdf:
                validate_ranges(s,len(pdf))
                header = " ".join(pdf[i].get_text() for i in range(min(3,len(pdf))))
                boundary = pdf[s["boundary_page"]-1].get_text()
                if norm(s["study_id"]) not in norm(header):
                    raise ValueError("Study identity mismatch")
                if norm(s["marker"]) not in norm(boundary):
                    raise ValueError("Appendix boundary mismatch")
                lo,hi = s["body_pages"]
                body = [pdf[p-1].get_text() for p in range(lo,hi+1)]
                if not any(t.strip() for t in body):
                    raise ValueError("No selectable SAP body text")
                if any(norm(s["marker"]) in norm(t) for t in body[-2:]):
                    raise ValueError("Boundary marker in final body pages")
                # Physical body indices remain unchanged. Inference consumers MUST
                # pass body_pages; reference pages must never enter the agent.
                for entry,title,pages in s["targets"]:
                    cid=s["study_id"]+"__"+entry
                    study_inference.append(dict(case_id=cid,study_id=s["study_id"],entry_id=entry,
                        target_title=title,sap_path=str(path),sap_sha256=s["sha256"],
                        body_pages=s["body_pages"],status="ready"))
                    texts=[pdf[p-1].get_text() for p in pages]
                    shared=sorted(p for p in pages if any(p in ps for e,_,ps in s["targets"] if e!=entry))
                    hint=title_hint(title," ".join(texts))
                    # A page may contain neighboring shells even if not shared by
                    # selected cases. Always require target-region isolation before scoring.
                    study_references.append(dict(case_id=cid,source_url=url,reference_pdf=str(path),
                        source_sha256=s["sha256"],reference_shell_pages=pages,
                        title_locator=hint,shared_selected_target_pages=shared,
                        target_region_status="isolation_required_before_scoring",
                        has_selectable_text=any(t.strip() for t in texts)))
            inference.extend(study_inference)
            references.extend(study_references)
        except Exception as exc:
            for entry,title,_ in s["targets"]:
                cid=s["study_id"]+"__"+entry
                failures.append(dict(case_id=cid,error_type=type(exc).__name__,message=str(exc)))
    # Preserve fixed denominator: no replacement after failures.
    expected=[s["study_id"]+"__"+e for s in STUDIES for e,_,_ in s["targets"]]
    if sorted(expected)!=sorted([x["case_id"] for x in inference]+[x["case_id"] for x in failures]):
        raise RuntimeError("Incomplete accounting")
    audit.update(agent_commit=AGENT_PIN,cohort_status="external_post_compatibility_fix",
                 new_llm_attempts=0,selected_cases=len(expected),ready_cases=len(inference),
                 failed_cases=len(failures),all_cases=expected,
                 selection="Previously frozen purposive cohort; three targets per study",
                 reference_isolation="Reference manifest evaluation-only. Exact shell regions not yet extracted.",
                 score_status="not_evaluated")
    write_json(out/"Inference_Manifest.json",inference)
    write_json(out/"Reference_Manifest.json",references)
    write_json(out/"Dataset_Audit.json",audit)
    write_json(out/"Failures.json",failures)
    with (out/"Case_Status.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["case_id","status","title_locator","shared_pages","error"])
        w.writeheader()
        for cid in expected:
            ref=next((x for x in references if x["case_id"]==cid),None)
            fail=next((x for x in failures if x["case_id"]==cid),None)
            w.writerow(dict(case_id=cid,status="ready" if ref and not fail else "failed",
                title_locator=ref["title_locator"] if ref else "",
                shared_pages=ref["shared_selected_target_pages"] if ref else "",
                error=fail["message"] if fail else ""))
    return audit
