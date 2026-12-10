"""Clinical Convention KB: domain defaults for table shells (ICH E3 / FDA ST&F style).

Used only at draft-shell generation time, never in SAP extraction. A default fills a
shell element only when no SAP candidate exists for it, and it is always marked as a
convention default ([DEFAULT]) in the spec, the audit and the visible Word text.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

DEFAULT_KB_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "clinical_convention_kb.yaml"
STRENGTH_RANK = {"standard": 0, "common": 1, "optional": 2}
DEFAULT_MARK = "[DEFAULT] "


class ConventionKB:
    def __init__(self, data, sha256=None, path=None):
        if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
            raise ValueError("Convention KB needs an entries list")
        self.data = data
        self.entries = data["entries"]
        self.global_conventions = data.get("global_conventions", [])
        self.global_footnotes = data.get("global_footnotes", [])
        self.version = str(data.get("version", "unknown"))
        self.sha256 = sha256
        self.path = str(path) if path else None
        for i, e in enumerate(self.entries):
            if not e.get("family") or not e.get("topic"):
                raise ValueError(f"KB entry {i} needs family and topic")
            e.setdefault("id", f'{e["family"]}::{e["topic"]}')

    def match(self, family, title):
        """Pick the entry by title trigger hits.

        Order: same-family trigger hit > other-family trigger hit (e.g. a reactogenicity
        title matched to a response-rate template) > sole family entry > None.
        Returns (entry, basis).
        """
        t = str(title)

        def best(entries):
            scored = [(sum(bool(re.search(p, t, re.I)) for p in e.get("triggers", [])), e) for e in entries]
            scored = [x for x in scored if x[0]]
            if not scored:
                return None, None
            scored.sort(key=lambda x: -x[0])
            if len(scored) > 1 and scored[0][0] == scored[1][0]:
                return None, "ambiguous_title_triggers"
            return scored[0][1], "title_trigger"

        cands = [e for e in self.entries if e["family"] == family]
        e, basis = best(cands)
        if e is not None:
            return e, basis
        if basis == "ambiguous_title_triggers":
            return None, basis
        e, basis2 = best([x for x in self.entries if x["family"] != family])
        if e is not None:
            return e, "cross_family_title_trigger"
        if len(cands) == 1:
            return cands[0], "sole_family_entry"
        return None, "no_family_entry" if not cands else "no_title_trigger"


def load_convention_kb(path=None):
    p = Path(path) if path else DEFAULT_KB_PATH
    raw = p.read_bytes()
    return ConventionKB(yaml.safe_load(raw), hashlib.sha256(raw).hexdigest(), p)


def keep(item, min_strength="common"):
    return STRENGTH_RANK.get(item.get("strength", "common"), 1) <= STRENGTH_RANK[min_strength]


def kb_rows(entry, min_strength="common", comparative=False):
    """Concrete default rows: skips <placeholder> rows and comparison-only rows
    unless the design is comparative. Categorical a / b / c labels are split."""
    out = []
    for r in (entry or {}).get("rows", []):
        label = str(r.get("label", ""))
        if not keep(r, min_strength) or "<" in label or r.get("per_timepoint"):
            continue
        if r.get("only_if") == "comparative design" and not comparative:
            continue
        head, _, body = label.rpartition(": ")
        parts = body.split(" / ")
        if (r.get("kind") == "categorical" and len(parts) > 1 and r.get("indent", 0) >= 1
                and all(x.count("(") == x.count(")") for x in parts)):
            ind = r.get("indent", 0)
            if head:  # "Baseline: Low / Normal / High" -> header + indented categories
                out.append(dict(r, label=head.strip(), kind="header"))
                ind += 1
            for part in parts:
                out.append(dict(r, label=part.strip(), indent=ind))
        else:
            out.append(dict(r))
    return out


def kb_timepoint_rows(entry, min_strength="common"):
    return [dict(r) for r in (entry or {}).get("rows", []) if r.get("per_timepoint") and keep(r, min_strength)]


def kb_footnotes(entry, min_strength="common", comparative=False):
    out = []
    for f in (entry or {}).get("footnotes", []):
        if not keep(f, min_strength):
            continue
        cond = f.get("only_if")
        if cond == "comparative design" and not comparative:
            continue
        if cond and cond != "comparative design":
            # Conditional notes (e.g. severity) need an explicit cue; leave to review.
            continue
        out.append(f["text"])
    return out


def kb_global_footnotes(kb, family, population=None):
    """Abbreviation footnotes for this table family, with the population name filled in."""
    pop = re.sub(r"^\[[A-Z ]+\]\s*", "", str(population or "")).strip().rstrip(".")
    if not pop or len(pop.split()) > 6:
        pop = "analysis population"  # a long definition is not a set name
    out = []
    for f in getattr(kb, "global_footnotes", []) or []:
        fams = f.get("only_families")
        if fams and family not in fams:
            continue
        out.append(f["text"].replace("{population}", pop))
    return out


def kb_total_default(entry):
    """True when the entry's default column layout includes a Total column."""
    cols = (entry or {}).get("columns", {})
    return bool(re.search(r"\bTotal\b", str(cols.get("layout", "")))) and keep(cols, "common")


def kb_statistics(entry, kind):
    return list(((entry or {}).get("statistics") or {}).get(kind, []))


# Which SAP claim fields already cover a default footnote's topic.
FOOTNOTE_COVERAGE = [
    (re.compile(r"percentages? (?:are|is) based|denominator", re.I), "denominator"),
    (re.compile(r"meddra|who drug|coded", re.I), "footnotes"),
    (re.compile(r"\bCI\b|confidence|clopper|brookmeyer|newcombe", re.I), "confidence_intervals"),
    (re.compile(r"missing|imputation|non-responder", re.I), "missing_data"),
    (re.compile(r"ancova|mmrm|cox|model|cochran|log-rank|kaplan", re.I), "analysis_methods"),
]


def footnote_covered(text, claims):
    """A default note is skipped when a candidate SAP claim of the same topic exists."""
    fields = {c["field"] for c in claims}
    for pat, field in FOOTNOTE_COVERAGE:
        if pat.search(text) and field in fields:
            if field != "footnotes":
                return True
            # footnote claims only cover the dictionary note when they mention it.
            if any(pat.search(str(c.get("value", ""))) for c in claims if c["field"] == "footnotes"):
                return True
    return False
