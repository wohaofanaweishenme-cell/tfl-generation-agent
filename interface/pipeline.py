"""Backend for the interactive interface: one SAP PDF + target titles -> draft shells.

This module only *wraps* the frozen agent (src/tfl_agent). It lives outside src/ so the
held-out SHA-256 freeze (heldout_dataset.FROZEN_GLOBS) is unaffected. The calls are the
same as notebooks 34/35 (full configuration, arm E_profile):

    BGE + BM25 retrieval (TFLAgent.prepare) -> DeepSeek matching + extraction v2
    -> validation v2 (Gemini reviewer) -> study profile (Gemini) -> KB + enhanced mapping
    -> editable DOCX shell.

Two modes:
  * replay: no API call is made. Every LLM response must already exist in a cache
    folder (the app's own cache, a bundled demo cache or e.g. ultra/Heldout_Test/heldout_cache).
    Retrieval still runs locally. Missing responses show up as "not_attempted".
  * live: new DeepSeek / Gemini calls are allowed, bounded by caps. Cached responses
    are reused first and never paid twice.

API keys are only held in memory; they are never written to disk or to outputs.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "generic_template_library"
DEMO_CACHE = ROOT / "demo_cache"
TEST_SET = ROOT / "evaluation" / "heldout" / "RP6530-2101_Test_Set.json"

BGE_MODEL = "BAAI/bge-small-en-v1.5"
BGE_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"  # same pin as notebooks 34/35
REVIEW_MODEL = "gemini-3.6-flash"
DEEPSEEK_LIFETIME_CAP = 80  # persistent cap for the app's own DeepSeek cache folder
MAX_TABLES_PER_RUN = 8


# ---------------------------------------------------------------- example study
def example_study():
    """Bundled example: the held-out SAP RP6530-2101 (public on ClinicalTrials.gov).
    Only agent *inputs* are used here (titles, table numbers, body pages)."""
    t = json.loads(TEST_SET.read_text(encoding="utf-8"))
    return {"study_id": t["study_id"], "nct": t["nct"], "body_pages": tuple(t["agent_input"]["body_pages"]),
            "targets": [(c["entry_id"], c["title"]) for c in t["cases"]], "pdf_names": ("SAP_001_00.pdf", "NCT05021900_SAP_001.pdf")}


def find_example_pdf(dirs, download_dir=None, allow_download=True):
    """Look for the example SAP in dirs, else download it from ClinicalTrials.gov."""
    from tfl_agent.agent import heldout_dataset as hd
    path, _source = hd.find_pdf([d for d in dirs if d], allow_download=allow_download, dest_dir=download_dir)
    return Path(path)


def parse_targets(text):
    """Lines like '14.2.1 | Summary of Overall Survival' (also tab or ' - ' separated)."""
    out, errors = [], []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"^(?:Table\s+)?(\d+(?:\.\d+)*)\s*(?:\||\t|:| - | – )\s*(.+)$", line, re.I)
        if not m:
            errors.append(line)
            continue
        out.append((m.group(1), m.group(2).strip()))
    return out, errors


def pdf_page_count(path):
    import pymupdf
    with pymupdf.open(path) as d:
        return len(d)


# ---------------------------------------------------------------- caches
def index_cache_dirs(dirs):
    """{fingerprint: result-file path} for every *.result.json under the given folders."""
    idx = {}
    for d in dirs:
        d = Path(d)
        if not d.is_dir():
            continue
        for p in d.rglob("*.result.json"):
            fp = p.name[: -len(".result.json")]
            if re.fullmatch(r"[0-9a-f]{64}", fp):
                idx.setdefault(fp, p)
    return idx


def frozen_records(index):
    """DeepSeek replay records for ResponseExecutor(frozen=...). Bad files are skipped."""
    out = {}
    for fp, p in index.items():
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and rec.get("fingerprint") == fp and "raw_response" in rec:
            out[fp] = rec
    return out


def gemini_fingerprint(reviewer, payload, system=None, schema=None):
    """Same fingerprint as validation_v2.GeminiReviewer.call."""
    body = reviewer.body(payload, system, schema)
    return hashlib.sha256(json.dumps({"model": reviewer.model, "body": body}, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()


class ReplayReviewer:
    """Wraps a GeminiReviewer: a response found in the replay index is copied into the
    reviewer's own cache first, so it is served as a cached (free) response."""
    def __init__(self, inner, index):
        self.inner, self.index = inner, index
        self.used = []  # fingerprints asked for (for demo-cache export)

    @property
    def model(self):
        return self.inner.model

    @property
    def new_attempts(self):
        return self.inner.new_attempts

    @property
    def stop(self):
        return self.inner.stop

    def call(self, payload, system=None, schema=None):
        fp = gemini_fingerprint(self.inner, payload, system, schema)
        self.used.append(fp)
        r = self.inner.root / (fp + ".result.json")
        src = self.index.get(fp)
        if not r.exists() and src is not None and Path(src).resolve() != r.resolve():
            shutil.copy2(src, r)
            a = self.inner.root / (fp + ".attempt.json")
            if not a.exists():
                a.write_text(json.dumps({"fingerprint": fp, "copied_from_replay": True}), encoding="utf-8")
        return self.inner.call(payload, system, schema)


# ---------------------------------------------------------------- encoder
_ENCODER = None


def pinned_encoder(device=None):
    """BGE-small at the pinned revision (shared across runs)."""
    global _ENCODER
    if _ENCODER is None:
        from sentence_transformers import SentenceTransformer
        from tfl_agent.tools.sap_hybrid import LocalEncoder
        if device is None:
            try:
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                device = "cpu"

        class PinnedBGE(LocalEncoder):
            def __init__(self):
                self.model_name = BGE_MODEL
                self.model = SentenceTransformer(BGE_MODEL, revision=BGE_REVISION, device=device,
                                                 trust_remote_code=False)
                self.batch_size = 32
                self.query_prefix = "Represent this sentence for searching relevant passages: "
                self.max_seq_length = self.model.max_seq_length
        _ENCODER = PinnedBGE()
    return _ENCODER


# ---------------------------------------------------------------- views
def docx_to_html(path):
    """Paragraphs and native Word tables, in document order, as simple HTML."""
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    import html
    doc = Document(path)
    parts = ['<div class="tfl-shell" style="font-family:Arial,Helvetica,sans-serif;font-size:13px;'
             'color:#111;background:#fff;padding:12px;overflow-x:auto">']
    for el in doc.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            t = Paragraph(el, doc).text.strip()
            if t:
                parts.append(f'<p style="margin:2px 0">{html.escape(t)}</p>')
        elif tag == "tbl":
            tbl = Table(el, doc)
            parts.append('<table style="border-collapse:collapse;margin:8px 0;min-width:60%">')
            for i, row in enumerate(tbl.rows):
                seen, cells = set(), []
                for c in row.cells:
                    if id(c._tc) in seen:
                        cells[-1][1] += 1
                        continue
                    seen.add(id(c._tc))
                    cells.append([c.text, 1])
                tagc = "th" if i == 0 else "td"
                style = ("border-top:1px solid #333;border-bottom:1px solid #333;padding:3px 8px;"
                         "text-align:left;vertical-align:top;white-space:pre-wrap")
                parts.append("<tr>" + "".join(
                    f'<{tagc} colspan="{span}" style="{style}">{html.escape(text)}</{tagc}>'
                    for text, span in cells) + "</tr>")
            parts.append("</table>")
    parts.append("</div>")
    return "".join(parts)


def claim_rows(result):
    rows = []
    for r in result.get("claim_audit") or []:
        pages = sorted({s.get("page") for s in r.get("source_spans") or [] if s.get("page") is not None})
        rows.append({"field": r.get("field"), "value": r.get("value"),
                     "kept": r.get("rule_route") == "unverified_candidate",
                     "confidence": r.get("v2_confidence"), "status": r.get("status"),
                     "source": r.get("source"), "chunk": r.get("chunk_id"),
                     "pages": ", ".join(map(str, pages)), "quote": r.get("exact_quote")})
    for d in result.get("derived_claims") or []:
        rows.append({"field": d.get("field"), "value": d.get("value"), "kept": True,
                     "confidence": "derived", "status": d.get("status"), "source": d.get("source"),
                     "chunk": d.get("chunk_id"), "pages": "", "quote": d.get("exact_quote") or d.get("quote")})
    return rows


def evidence_rows(result):
    prim = set((result.get("retrieval") or {}).get("primary_ids") or [])
    return [{"chunk": c["chunk_id"], "role": "primary" if c["chunk_id"] in prim else "supplementary",
             "section": c.get("section"), "pages": ", ".join(map(str, c.get("pages") or [])),
             "text": c.get("text")} for c in result.get("source_chunks") or []]


def issue_rows(spec):
    return [{"id": i.get("question_id"), "element": i.get("element_path"), "kind": i.get("kind"),
             "question": i.get("question")} for i in (spec or {}).get("issues") or []]


# ---------------------------------------------------------------- run
def _safe(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s))[:60] or "x"


def _save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


class Backend:
    """Holds paths, keys (memory only), the encoder and the agent between runs."""
    def __init__(self, out_dir, cache_dir=None, replay_dirs=(), deepseek_key=None, gemini_key=None,
                 review_model=REVIEW_MODEL, example_dirs=(), encoder=None, library=LIBRARY):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir = Path(cache_dir) if cache_dir else self.out_dir / "app_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.replay_dirs = [Path(d) for d in replay_dirs if d]
        self.deepseek_key, self.gemini_key = deepseek_key or None, gemini_key or None
        self.review_model = review_model
        self.example_dirs = [Path(d) for d in example_dirs if d]
        self._encoder = encoder
        self.library_path = Path(library)
        self._agent = None
        self._used = None  # fingerprints of the last run, for demo export

    # -- shared objects
    def agent(self):
        if self._agent is None:
            from tfl_agent.agent.unified_pipeline import TFLAgent
            self._agent = TFLAgent(self.library_path, encoder=self._encoder or pinned_encoder())
        return self._agent

    def keys_available(self):
        return bool(self.deepseek_key) and bool(self.gemini_key)

    def deepseek_remaining(self):
        d = self.cache_dir / "DeepSeek"
        return DEEPSEEK_LIFETIME_CAP - (len(list(d.glob("*.attempt.json"))) if d.is_dir() else 0)

    # -- main entry
    def run(self, pdf_path, targets, body_pages, mode="replay", study_id=None, deepseek_key=None,
            gemini_key=None, progress=None):
        """targets: list of (table_number, title). Returns a JSON-serializable run dict."""
        from tfl_agent.agent.unified_pipeline import ResponseExecutor, finish_prepared
        from tfl_agent.agent.extraction_v2 import upgrade_plan
        from tfl_agent.agent.validation_v2 import GeminiReviewer, validate_v2
        from tfl_agent.agent.study_profile import extract_profile
        from tfl_agent.agent.draft_shell_generation import generate_editable_draft
        from tfl_agent.agent.convention_kb import load_convention_kb
        from tfl_agent.tools.generic_library import load_generic_library

        step = progress or (lambda frac, desc="": None)
        if not targets:
            raise ValueError("Choose or type at least one target table.")
        if len(targets) > MAX_TABLES_PER_RUN:
            raise ValueError(f"At most {MAX_TABLES_PER_RUN} tables per run.")
        for num, title in targets:
            if not re.fullmatch(r"\d+(?:\.\d+)*", num) or not title.strip():
                raise ValueError(f"Bad target: {num!r} {title!r} (need a numeric table number and a title)")
        lo, hi = int(body_pages[0]), int(body_pages[1])
        n_pages = pdf_page_count(pdf_path)
        if not (1 <= lo <= hi <= n_pages):
            raise ValueError(f"Body pages must satisfy 1 <= first <= last <= {n_pages}.")
        live = mode == "live"
        ds_key = deepseek_key or self.deepseek_key
        gm_key = gemini_key or self.gemini_key
        if live and not (ds_key and gm_key):
            raise ValueError("Live mode needs both a DeepSeek and a Gemini API key.")

        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        run_dir = self.out_dir / f"run_{run_id}"
        run_dir.mkdir(parents=True, exist_ok=False)
        study_id = study_id or _safe(Path(pdf_path).stem)
        t0 = time.perf_counter()

        index = index_cache_dirs(self.replay_dirs)
        executor = ResponseExecutor(
            self.cache_dir / "DeepSeek", frozen=frozen_records(index), authorized=live,
            max_new_attempts=DEEPSEEK_LIFETIME_CAP if live else 0, api_key=ds_key if live else None)
        n = len(targets)
        profiler = ReplayReviewer(GeminiReviewer(self.cache_dir / "Gemini_Profile", authorized=live,
                                                 key=gm_key if live else None, model=self.review_model,
                                                 cap=2), index)
        reviewer = ReplayReviewer(GeminiReviewer(self.cache_dir / "Gemini_Reviewer", authorized=live,
                                                 key=gm_key if live else None, model=self.review_model,
                                                 cap=n + 2), index)
        step(0.02, "Loading retrieval model and template library")
        agent = self.agent()
        library = load_generic_library(self.library_path)
        kb = load_convention_kb()

        tables, deepseek_used = [], []
        profile, records = None, None
        for i, (num, title) in enumerate(targets):
            base = 0.05 + 0.9 * i / n
            row = {"table": num, "title": title, "status": "failed", "dir": None}
            d = run_dir / f"{_safe(num)}"
            row["dir"] = str(d)
            try:
                step(base, f"[{i + 1}/{n}] Retrieving SAP evidence for Table {num}")
                plan = agent.prepare(pdf_path, title, body_pages=(lo, hi), study_id=study_id, entry_id=num)
                plan = upgrade_plan(plan)
                _save(d / "Prepared_Plan.json", plan)
                if records is None:
                    key = (plan["sap_sha256"], (lo, hi))
                    records = agent._study_cache[key][0]
                if profile is None:
                    step(base + 0.1 / n, "Extracting the study profile (arms, visits, analysis sets)")
                    profile = extract_profile(study_id, records, profiler)
                    _save(run_dir / "Study_Profile.json", profile)
                step(base + 0.3 / n, f"[{i + 1}/{n}] Template matching + specification extraction (DeepSeek)")
                result = finish_prepared(plan, executor)
                _save(d / "Agent_Result.json", result)
                for k in ("matching", "specification"):
                    deepseek_used.append(result["requests"][0 if k == "matching" else 1]["fingerprint"])
                row.update(template=result["recommended_template"], stage_status=result["stage_status"],
                           cache_sources={k: v.get("cache_source") or v.get("status") for k, v in result["responses"].items()},
                           raw_claims=len(result["claim_audit"]))
                if not result["complete_candidate_pipeline"]:
                    reasons = {k: (v.get("reason") or v.get("status")) for k, v in result["responses"].items()}
                    row.update(status="incomplete", error="No complete DeepSeek result: " + json.dumps(reasons))
                    row["claims"] = claim_rows(result)
                    row["evidence"] = evidence_rows(result)
                    tables.append(row)
                    continue
                step(base + 0.6 / n, f"[{i + 1}/{n}] Validation v2 (Gemini reviewer)")
                v2, rep = validate_v2(result, reviewer)
                _save(d / "Agent_Result_v2.json", v2)
                _save(d / "Validation_Report.json", rep)
                step(base + 0.8 / n, f"[{i + 1}/{n}] Mapping to the template and rendering the DOCX shell")
                g = generate_editable_draft(v2, library, d / "Shell", kb=kb, enhanced=True, profile=profile)
                spec = json.loads((d / "Shell" / "Adapted_Shell_Spec.json").read_text(encoding="utf-8"))
                docx = d / "Shell" / g["file"]
                row.update(status="shell_generated", docx=str(docx), shell_html=docx_to_html(docx),
                           review_status=rep.get("review_status"), kept_claims=rep.get("v2_retained"),
                           review_issues=g["unresolved_or_review_issues"], kb_defaults=g.get("convention_defaults_used"),
                           claims=claim_rows(v2), evidence=evidence_rows(v2), issues=issue_rows(spec))
            except Exception as exc:
                row.update(status="failed", error=f"{type(exc).__name__}: {exc}")
                (d).mkdir(parents=True, exist_ok=True)
                (d / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
            tables.append(row)

        summary = {"run_id": run_id, "mode": mode, "study_id": study_id, "sap": Path(pdf_path).name,
                   "body_pages": [lo, hi], "seconds": round(time.perf_counter() - t0, 1),
                   "new_calls": {"deepseek": executor.new_attempts, "gemini_profile": profiler.new_attempts,
                                 "gemini_reviewer": reviewer.new_attempts},
                   "stops": {"deepseek": executor.stop_reason, "gemini": profiler.stop or reviewer.stop},
                   "replay_sources": [str(p) for p in self.replay_dirs if p.is_dir()],
                   "replay_responses_indexed": len(index),
                   "tables": [{k: v for k, v in t.items() if k not in ("shell_html", "claims", "evidence", "issues")}
                              for t in tables]}
        _save(run_dir / "Run_Summary.json", summary)
        step(0.97, "Packing outputs")
        zip_path = Path(shutil.make_archive(str(run_dir), "zip", root_dir=run_dir))
        self._used = {"study_id": study_id, "deepseek": deepseek_used,
                      "gemini": profiler.used + reviewer.used, "index": index}
        step(1.0, "Done")
        return {"summary": summary, "tables": tables, "profile": _profile_view(profile), "zip": str(zip_path),
                "run_dir": str(run_dir)}

    def export_demo_cache(self, dest=None):
        """Copy the LLM responses used by the last run into dest (default: <repo>/demo_cache/<study>).
        Commit that folder and anyone can replay the same run with no API key."""
        if not self._used:
            raise ValueError("Run the pipeline first.")
        u = self._used
        dest = Path(dest) if dest else DEMO_CACHE / _safe(u["study_id"])
        own = index_cache_dirs([self.cache_dir])
        copied, missing = 0, 0
        for kind in ("deepseek", "gemini"):
            (dest / kind).mkdir(parents=True, exist_ok=True)
            for fp in dict.fromkeys(u[kind]):
                src = own.get(fp) or u["index"].get(fp)
                if src is None:
                    missing += 1
                    continue
                rec = json.loads(Path(src).read_text(encoding="utf-8"))
                if rec.get("status") != "response_received":
                    missing += 1
                    continue
                shutil.copy2(src, dest / kind / Path(src).name)
                copied += 1
        _save(dest / "README.json", {"study_id": u["study_id"], "responses": copied,
                                     "note": "LLM responses (no API keys) for replay mode."})
        # A ZIP next to the run outputs, so it can be taken off Colab and committed to demo_cache/.
        zip_path = shutil.make_archive(str(self.out_dir / f"demo_cache_{_safe(u['study_id'])}"), "zip",
                                       root_dir=dest.parent, base_dir=dest.name)
        return {"dest": str(dest), "zip": zip_path, "copied": copied, "missing_or_failed": missing}


def _profile_view(profile):
    if not profile:
        return None
    keep = ("status", "display_groups", "total_label", "analysis_sets", "visits", "dropped_items")
    return {k: profile.get(k) for k in keep if k in profile}
