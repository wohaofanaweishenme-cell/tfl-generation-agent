"""Held-out test set: 7 tables from SAP RP6530-2101 (Tenalisib, NCT05021900).

Split: the nine Phase 6.5C cases (evaluation_dataset.STUDIES) are the development set;
this study is the test set. It is frozen: prompts, KB, library and code are not tuned
against it. The labeled cases (input, reference, supporting evidence) live in
evaluation/heldout/RP6530-2101_Test_Set.json.

References are the SAP's own section 12 mock table shells, not official TFL outputs.
The agent only sees body pages 4-21; the table of contents (which lists section 12),
section 12 and every shell page are outside that range and are checked to stay out.

Prior use (disclosed in every report): this SAP was the demo study of the early
retrieval phases (body pages 4-21; Tables 14.1.3.1 and 14.2.3.1 as demo targets), so
results are reported on all 7 cases and on the 5 never-targeted cases separately.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from tfl_agent.agent.evaluation_dataset import check_registry, norm, sha_file, write_json

ROOT = Path(__file__).resolve().parents[3]
TEST_SET = ROOT / "evaluation" / "heldout" / "RP6530-2101_Test_Set.json"
FREEZE = ROOT / "evaluation" / "heldout" / "Agent_Freeze_Manifest.json"  # written when the test set was frozen
PDF_NAMES = ("SAP_001_00.pdf", "NCT05021900_SAP_001.pdf")
MIN_PAGES = 62
# Files that define the agent's behaviour; hashed at build time so a later run can
# show nothing was changed after the test set was frozen.
FROZEN_GLOBS = ("src/tfl_agent/**/*.py", "knowledge/**/*", "prompts/**/*", "generic_template_library/**/*")


def load_test_set(path=TEST_SET):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def heldout_study(test_set=None):
    """Same shape as an evaluation_dataset.STUDIES entry (used by reference_locations)."""
    t = test_set or load_test_set()
    lo, hi = t["agent_input"]["body_pages"]
    return dict(study_id=t["study_id"], nct=t["nct"], body_pages=[lo, hi], boundary_page=hi + 1,
                marker="12. Table shells and specifications", sha256=None,
                targets=[(c["entry_id"], c["title"], c["reference_pages"]) for c in t["cases"]])


HELDOUT_STUDIES = [heldout_study()]


def never_targeted(test_set=None):
    t = test_set or load_test_set()
    return [c["case_id"] for c in t["cases"] if not c["prior_dev_target"]]


def find_pdf(dirs, allow_download=True, dest_dir=None):
    """First SAP PDF found in dirs (ultra first), else download it from ClinicalTrials.gov."""
    for d in dirs:
        if d is None:
            continue
        for name in PDF_NAMES:
            p = Path(d) / name
            if p.is_file():
                return p, "local"
    if not allow_download:
        raise FileNotFoundError("SAP_001_00.pdf not found in " + ", ".join(str(d) for d in dirs if d))
    import requests
    nct = load_test_set()["nct"]
    url = "https://cdn.clinicaltrials.gov/large-docs/{}/{}/SAP_001.pdf".format(nct[-2:], nct)
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF-"):
        raise ValueError("Download is not a PDF: " + url)
    dest = Path(dest_dir or dirs[0]) / PDF_NAMES[1]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    return dest, url


def agent_freeze_manifest(root=ROOT):
    root = Path(root)
    files = sorted({p for g in FROZEN_GLOBS for p in root.glob(g)
                    if p.is_file() and "__pycache__" not in p.parts})
    rows = {str(p.relative_to(root)): sha_file(p) for p in files}
    combined = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return dict(files=len(rows), combined_sha256=combined, sha256=rows)


def freeze_check(root=ROOT):
    """Agent files now vs. at freeze time; lists any file that changed since."""
    now = agent_freeze_manifest(root)
    frozen = json.loads(FREEZE.read_text()) if FREEZE.is_file() else None
    changed = None if frozen is None else sorted(
        k for k in set(now["sha256"]) | set(frozen["sha256"]) if now["sha256"].get(k) != frozen["sha256"].get(k))
    return dict(files=now["files"], combined_sha256=now["combined_sha256"],
                frozen_combined_sha256=frozen and frozen["combined_sha256"],
                unchanged_since_freeze=None if frozen is None else not changed, changed_files=changed)


def check_pdf(pdf, study, test_set):
    """Leakage and identity checks on the PDF. Raises on any failure."""
    n = len(pdf)
    if n < MIN_PAGES:
        raise ValueError(f"Expected at least {MIN_PAGES} pages, got {n}")
    lo, hi = study["body_pages"]
    page = lambda p: pdf[p - 1].get_text()
    header = " ".join(page(p) for p in range(1, 4))
    if norm(study["study_id"]) not in norm(header):
        raise ValueError("Study identity mismatch (RP6530-2101 not on pages 1-3)")
    if norm(study["marker"]) not in norm(page(study["boundary_page"])):
        raise ValueError("Section 12 marker not on page %d" % study["boundary_page"])
    body = {p: page(p) for p in range(lo, hi + 1)}
    for p, text in body.items():
        if re.search(r"Table\s+14\.\d", text):
            raise ValueError(f"Shell reference inside agent input (page {p})")
        if norm(study["marker"]) in norm(text):
            raise ValueError(f"Section 12 heading inside agent input (page {p})")
    targets = []
    for c in test_set["cases"]:
        pages = c["reference_pages"]
        if not all(hi < p <= n for p in pages):
            raise ValueError("Reference page overlaps agent input: " + c["entry_id"])
        ref = " ".join(page(p) for p in pages)
        first = page(pages[0])
        if norm(c["printed_title"]) not in norm(ref) or norm("Table " + c["entry_id"]) not in norm(first):
            raise ValueError("Shell title not found on reference pages: " + c["entry_id"])
        targets.append(c["entry_id"])
    shared = [(a, b) for i, a in enumerate(test_set["cases"]) for b in test_set["cases"][i + 1:]
              if set(a["reference_pages"]) & set(b["reference_pages"])]
    if shared:
        raise ValueError("Selected targets share a reference page")
    evidence = []
    for c in [{"case_id": "common", "supporting_evidence": test_set["common_evidence"]}, *test_set["cases"]]:
        for e in c["supporting_evidence"]:
            found = [p for p, t in body.items() if norm(e["quote"]) in norm(t)]
            evidence.append(dict(case_id=c["case_id"], quote=e["quote"], expected_page=e["page"],
                                 found_pages=found, verified=e["page"] in found))
    return dict(page_count=n, header_identity=True, boundary_marker=True, body_free_of_shells=True,
                titles_on_reference_pages=targets, shared_reference_pages=False, evidence=evidence)


def build_heldout_dataset(pdf_path, out, root=ROOT, expected_sha256=None, source="local", commit=None):
    """Write Inference_Manifest (agent input only), Reference_Manifest (evaluation only),
    the labeled test set and an audit with leakage checks and the agent freeze manifest."""
    import pymupdf
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    t = load_test_set()
    study = heldout_study(t)
    sha = sha_file(pdf_path)
    if expected_sha256 and sha != expected_sha256:
        raise ValueError("SAP PDF differs from the one this test set was first built with")
    with pymupdf.open(pdf_path) as pdf:
        checks = check_pdf(pdf, study, t)
    registry = check_registry(root)
    lib = json.loads((Path(root) / "library/Library_Registry.json").read_text())
    if any(norm(s["study_id"]) == norm(study["study_id"]) for s in lib["studies"]):
        raise ValueError("Test study is in the template library")
    inference, references = [], []
    for c in t["cases"]:
        inference.append(dict(case_id=c["case_id"], study_id=study["study_id"], entry_id=c["entry_id"],
                              target_title=c["title"], sap_path=str(pdf_path), sap_sha256=sha,
                              body_pages=study["body_pages"], status="ready", split="test"))
        references.append(dict(case_id=c["case_id"], reference_pdf=str(pdf_path), source_sha256=sha,
                               reference_shell_pages=c["reference_pages"], reference_kind="SAP mock shell",
                               shared_selected_target_pages=[], prior_dev_target=c["prior_dev_target"]))
    verified = sum(e["verified"] for e in checks["evidence"])
    audit = dict(split="test", study_id=study["study_id"], nct=study["nct"], sap_sha256=sha, sap_source=source,
                 commit=commit, cases=[c["case_id"] for c in t["cases"]],
                 never_targeted_cases=never_targeted(t), agent_input_pages=study["body_pages"],
                 reference_source=t["reference_source"], frozen=t["frozen"], prior_use=t["prior_use"],
                 checks={k: v for k, v in checks.items() if k != "evidence"},
                 supporting_evidence_verified=f"{verified}/{len(checks['evidence'])}",
                 library_registry=registry, agent_freeze=freeze_check(root))
    write_json(out / "Inference_Manifest.json", inference)
    write_json(out / "Reference_Manifest.json", references)
    write_json(out / "Evidence_Check.json", checks["evidence"])
    write_json(out / "Test_Set.json", t)
    write_json(out / "Dataset_Audit.json", audit)
    return audit
