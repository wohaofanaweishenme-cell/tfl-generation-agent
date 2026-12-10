"""Evidence-grounded *draft* Shell Spec v3.0 adapter and editable DOCX generator.

Read-only approved generic library; no additional model calls or source shells.
Candidate claims are not independently validated clinical requirements.
The adapter preserves this distinction in the spec, audit and visible Word text.
"""
from __future__ import annotations
import copy
import re
import subprocess
import sys
from pathlib import Path
from collections import Counter
from tfl_agent.agent.unified_pipeline import write_json, read_json, sha_file

VERSION = "draft-shell-v1"
UNKNOWN_KIND = "draft_unknown"
FAMILIES = {
    "TBL_VARIABLE_SUMMARY", "TBL_CRITERION_COUNTS", "TBL_CODED_TERM_HIERARCHY",
    "TBL_PARAMETER_BY_VISIT", "TBL_RESPONSE_RATE", "TBL_TIME_TO_EVENT",
    "TBL_CONTINUOUS_COMPARISON", "TBL_SHIFT_CROSSTAB",
    "TBL_TIMEPOINT_STATISTICS_COLUMNS",
}

def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", str(text).casefold()))

def tidy(text):
    return " ".join(str(text).split())

def unique(xs):
    return list(dict.fromkeys(xs))

def candidate_claims(result):
    """Recheck literal support. Never promote review-only or rejected claims."""
    chunks = {c["chunk_id"]: c for c in result["source_chunks"]}
    out = []
    # validation_v2 may add reviewer group labels (derived_claims) and accept
    # normalized values (literal_relaxed); the quote must still be located verbatim.
    for c in list(result["claim_audit"]) + list(result.get("derived_claims") or []):
        if c.get("rule_route") != "unverified_candidate" or not c.get("exact_match") or not c.get("literal_support"):
            continue
        v, q = c.get("value"), c.get("exact_quote")
        if not isinstance(v, str) or not v.strip() or not isinstance(q, str) or (v not in q and not c.get("literal_relaxed")):
            continue
        if c.get("source") == "title":
            if q not in result["target"]["title"]:
                continue
        elif c.get("source") == "sap":
            if q not in chunks.get(c.get("chunk_id"), {}).get("text", "") or not c.get("source_spans"):
                continue
        else:
            continue
        out.append(c)
    return out

def choose_layout_preset(library, tid, result):
    """An owned proposed preset, a unique title alias hit, or sole family preset.
    Never present this layout choice as a confirmed study-specific preset.
    """
    owned = library.templates[tid]["presets"]
    proposal = result.get("proposed_preset")
    if proposal and any(p["preset_id"] == proposal for p in owned):
        return proposal, "agent_proposed_unconfirmed"
    if len(owned) == 1:
        return owned[0]["preset_id"], "sole_family_layout_unconfirmed"
    title = " " + norm(result["target"]["title"]) + " "
    hits = []
    for p in owned:
        terms = [p["name"], *p.get("aliases", []), *p.get("keywords", [])]
        if any(len(norm(t)) >= 6 and (" " + norm(t) + " ") in title for t in terms):
            hits.append(p["preset_id"])
    if len(hits) == 1:
        return hits[0], "unique_title_layout_cue_unconfirmed"
    return None, "no_unique_preset"

def statistic_kind(text, style):
    """Map only explicit statistic labels, not a vague mention of a method."""
    key = norm(text)
    aliases = {
        "number": "n", "count": "n", "counts": "n",
        "number and percentage": "n_pct", "number and percent": "n_pct",
        "n percent": "n_pct", "n percentage": "n_pct", "n pct": "n_pct",
        "percentage": "pct", "percent": "pct",
        "standard deviation": "sd", "mean and standard deviation": "mean_sd",
        "mean sd": "mean_sd", "standard error": "se",
        "minimum and maximum": "min_max", "min max": "min_max",
        "first and third quartiles": "q1_q3", "q1 q3": "q1_q3",
        "number of events": "events", "p value": "p_value",
    }
    if tidy(text) == "%":
        return "pct"
    if re.fullmatch(r"n\s*\(\s*%\s*\)", tidy(text), re.I):
        return "n_pct"
    for k,v in style["statistic_formats"].items():
        if key and key == norm(v["label"]):
            return k
    return aliases.get(key)

# SAP sentences that describe statistics or methods, not a table row (enhanced mode only).
DESCRIPTIVE_RE = re.compile(r"\b(?:mean|standard deviation|median|quartiles?|minimum|maximum|frequenc\w*|percentages?|"
                            r"proportions?|confidence intervals?|descriptive statistics|imputation|non-missing|"
                            r"filled and missing|overall and by subgroup|section \d)\b|^each\b", re.I)
PHRASE_STATS = [(r"\bmean\b.*\b(?:standard deviation|sd)\b", "mean_sd"), (r"\bmedian\b", "median"),
                (r"\bquartiles?\b|\bq1\b", "q1_q3"), (r"\bminimum\b.*\bmaximum\b|\bmin\b.*\bmax\b", "min_max"),
                (r"\b(?:frequenc\w*|numbers?|counts?) and (?:percentages?|proportions?|percent)\b", "n_pct"),
                (r"\b95\s*%\s*(?:exact\s+)?(?:clopper-pearson\s+)?(?:ci|confidence interval)\b", "ci")]


def phrase_stat_keys(text):
    """Statistic keys named inside a descriptive SAP sentence (enhanced mode)."""
    t = tidy(text).casefold()
    return [k for rx, k in PHRASE_STATS if re.search(rx, t)]


def sentence_of(claim, chunks):
    """The whole SAP sentence around a claim's verbatim quote (falls back to the quote)."""
    q = tidy(claim.get("exact_quote") or claim.get("value") or "")
    text = next((c.get("text") for c in chunks if c.get("chunk_id") == claim.get("chunk_id")), None)
    if not text or not q:
        return q
    flat = " ".join(str(text).split())
    i = flat.find(q)
    if i < 0:
        return q
    starts = [m.end() for m in re.finditer(r"(?:[.;:!?]\s+|^)(?=[A-Z(])", flat[:i + 1])]
    start = max([s for s in starts if s <= i] or [0])
    m = re.search(r"[.!?](?=\s+[A-Z(]|\s*$)", flat[i + len(q) - 1:])
    end = i + len(q) - 1 + m.end() if m else len(flat)
    sent = flat[start:end].strip()
    return sent if len(sent) <= 260 else q


def descriptive(text):
    return bool(DESCRIPTIVE_RE.search(tidy(text)))


GENERIC_GROUPS = {"treatment","treatment group","treatment groups","group","groups","cohort","cohorts",
                  "each group","each treatment group","by treatment group","overall","total","all subjects","all patients"}
TOTAL_RE = re.compile(r"\b(?:total|overall|all (?:participants|subjects|patients|randomi[sz]ed)|combined)\b", re.I)
NO_TOTAL_RE = re.compile(r"\b(?:no|without)\s+(?:an?\s+)?(?:total|overall)\b", re.I)
GROUP_SPLIT = re.compile(r"\s*(?:,|;|\band\b|\bversus\b|\bvs\.?)\s*", re.I)

SYNONYMS = {"subject": "participant", "patient": "participant", "enrolled": "randomized",
            "randomised": "randomized", "failure": "fail", "discontinuation": "discontinued"}

LABEL_STOP = {"participant", "subject", "patient", "with", "of", "the", "number", "any", "a", "an"}

def label_key(text):
    """Normalized label: no parenthetical units, crude singular form."""
    words = norm(re.sub(r"\([^)]*\)", " ", str(text))).replace("body mass index", "bmi").split()
    words = [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words]
    return [SYNONYMS.get(w, w) for w in words if w not in LABEL_STOP]

def same_label(a, b, fuzzy=False):
    """Exact normalized match; with fuzzy, also unit/plural-insensitive match and
    a token subset that differs by at most one word (e.g. 'Completed' / 'Completed study')."""
    if norm(a) and norm(a) == norm(b):
        return True
    if not fuzzy:
        return False
    x, y = label_key(a), label_key(b)
    if not x or not y:
        return False
    if x == y:
        return True
    sx, sy = set(x), set(y)
    small, big = (sx, sy) if len(sx) <= len(sy) else (sy, sx)
    return small <= big and len(big - small) <= 1 and any(len(w) >= 3 for w in small)

def kb_kind(item, style):
    """Statistic format for a KB row (library style IDs only)."""
    label, kind = str(item.get("label", "")), item.get("kind")
    if kind == "header":
        return "header"
    if kind in ("count", "categorical"):
        return "n" if re.match(r"screen", label, re.I) else "n_pct"
    low = label.casefold()
    for pat, k in ((r"p-value", "p_value"), (r"ls mean", "lsm_se"), (r"median.*ci", "median_ci"),
                   (r"rate.*ci", "rate_ci"), (r"ci\)", "estimate_ci"), (r"95% ci", "ci"),
                   (r"mean \(sd\)", "mean_sd")):
        if re.search(pat, low) and k in style["statistic_formats"]:
            return k
    return UNKNOWN_KIND

def profile_claim(item, idx, field):
    return {"claim_index": idx, "field": "study_profile." + field, "value": item["label"], "source": "sap",
            "chunk_id": item["chunk_id"], "exact_quote": item["quote"],
            "source_spans": [{"page": p} for p in (item.get("pages") or [])], "profile": True}

def build_draft_spec(result, library, *, kb=None, enhanced=False, profile=None):
    """Bind only available candidate information. All uncertainty stays visible.

    enhanced=False and kb=None reproduce the frozen baseline adapter exactly.
    enhanced=True relaxes group/Total/row-label mapping; kb (a ConventionKB) adds
    clearly marked clinical-convention defaults where no SAP candidate exists;
    profile (study_profile.extract_profile output) supplies study-level arms, total
    wording, visits and analysis sets, each bound to a verbatim SAP quote.
    """
    if not result.get("complete_candidate_pipeline"):
        raise ValueError("A complete candidate pipeline is required to render a draft")
    tid = result.get("recommended_template")
    if tid not in FAMILIES or tid not in library.templates:
        raise ValueError("No supported candidate table template")
    if result.get("generation_authorized") or result.get("confirmed_template"):
        raise ValueError("Expected unconfirmed candidate pipeline")
    template = library.template(tid)
    pid, preset_basis = choose_layout_preset(library, tid, result)
    preset = library.preset(tid,pid)["defaults"] if pid else {}
    title = result["target"]["title"]
    output_id = str(result["entry_id"])
    if not re.fullmatch(r"\d+(?:\.\d+)*", output_id):
        raise ValueError("A numeric TFL ID is required")
    claims = candidate_claims(result)
    issues, bindings = [], []
    style = copy.deepcopy(library.style)
    # Local draft-only placeholder, not an approved library statistic.
    style["statistic_formats"][UNKNOWN_KIND] = {"label": "[REVIEW: statistic]", "placeholder": "[TBD]"}
    style["page"]["header_left"] = "DRAFT - NOT CLINICALLY VALIDATED"

    def select(field, limit=180):
        return [c for c in claims if c["field"] == field and len(tidy(c["value"])) <= limit]
    def vals(cs):
        return unique(tidy(c["value"]) for c in cs)
    def issue(path, question, kind="missing"):
        qid = f"Q{len(issues)+1:03d}"
        if len(issues) >= 999:
            raise ValueError("Too many draft issues")
        issues.append({"question_id":qid,"element_path":path,"kind":kind,
                       "question":question,"answer":None})
        return qid
    def unresolved(path, hint, value=None):
        qid = issue(path,hint)
        return {"value":value,"source":"unresolved","status":"unresolved",
                "question_id":qid,"note":hint}
    def proposal(path,value,note="Provisional library layout, not a study requirement."):
        issue(path,note,"needs_review")
        return {"value":value,"source":"template_default","status":"needs_review","note":note}
    def approved(value):
        return {"value":value,"source":"template_default","status":"resolved"}
    def bound(path, value, cs):
        assert cs
        bindings.append({"element_path":path,"value":value,"status":"candidate_needs_review",
                         "claim_indices":unique(c["claim_index"] for c in cs),
                         "evidence":[{k:c.get(k) for k in ("claim_index","field","value","source","chunk_id","exact_quote","source_spans")} for c in cs]})
        return {"value":value,"source":"study_setting" if any(c["source"]=="sap" for c in cs) else "content_list",
                "status":"needs_review","note":"Unconfirmed candidate mapped from retained Agent claim(s); see Adaptation_Audit.json."}

    # Clinical convention defaults (only when a KB is supplied).
    from tfl_agent.agent.convention_kb import (kb_global_footnotes, kb_rows, kb_footnotes, kb_total_default, kb_timepoint_rows,
                                               kb_statistics, footnote_covered, DEFAULT_MARK)
    kb_entry, kb_basis = kb.match(tid, title) if kb is not None else (None, "kb_not_supplied")
    kb_used = []
    def default(path, value):
        issue(path, "Clinical convention default (not SAP evidence); confirm for this study.", "needs_review")
        eid = kb_entry["id"] if kb_entry is not None else "global_footnotes"
        kb_used.append({"element_path": path, "value": value, "kb_entry": eid})
        return {"value": value, "source": "template_default", "status": "needs_review",
                "note": "Clinical convention default from KB entry " + eid + "; not SAP evidence."}

    # A literal analysis-set suffix in the caller-provided target is title evidence only.
    # Enhanced mode needs a space before the dash, so 'Treatment-Emergent' is not a suffix.
    lead = r"(?:\s[–—-]\s*|\()" if enhanced else r"(?:[–—-]\s*|\()"
    suffix = re.search(lead+r"([^()–—]+?(?:Analysis Set|Analysis Population|Population|All Patients|All Subjects))\)?\s*$",title,re.I)
    pop = select("analysis_population")
    if suffix:
        population={"value":suffix.group(1).strip(),"source":"content_list","status":"needs_review",
                    "note":"Explicit target-title suffix; not an independent SAP confirmation."}
        bindings.append({"element_path":"population","value":population["value"],"status":"title_candidate_needs_review","evidence":[{"source":"title","exact_quote":suffix.group(1)}]})
    elif len(vals(pop)) == 1:
        population=bound("population",vals(pop)[0],pop)
    elif kb_entry is not None and (kb_entry.get("population") or {}).get("default"):
        population=dict(default("population",kb_entry["population"]["default"]),value=DEFAULT_MARK+kb_entry["population"]["default"])
    else:
        population=unresolved("population","Confirm target analysis population")

    # Do not turn a generic grouping rule or a long arm definition into an arm label.
    generic_groups=GENERIC_GROUPS
    group_claims=[c for c in select("treatment_groups",65)
                  if c["source"]=="sap" and norm(c["value"]) not in generic_groups
                  and len(tidy(c["value"]).split())<=8 and not re.search(r"[,;:=]|\b(?:and|or|will|were|are|by|each|subjects|patients)\b",c["value"],re.I)]
    group_names=vals(group_claims)
    group_support={g:[c for c in group_claims if tidy(c["value"])==g] for g in group_names}
    if enhanced:
        # Split compound arm claims ('Group A, Group B and placebo') into literal parts.
        # Each part stays a substring of its claim value; totals become the Total column.
        group_names,group_support=[],{}
        for c in select("treatment_groups",200)+select("column_requirements",200):
            if c["source"]!="sap":
                continue
            for part in GROUP_SPLIT.split(tidy(c["value"])):
                part=part.strip(" .()")
                if (not part or norm(part) in generic_groups or TOTAL_RE.search(part)
                        or len(part.split())>8 or re.search(r"[:=]|\b(?:will|were|are|is|be|by|each)\b",part,re.I)
                        or re.match(r"(?:with|for|in|of|from|across|among)\b",part,re.I)):
                    continue
                if c["field"]=="column_requirements" and not re.search(r"\b(?:group|arm|cohort|placebo|dose|vaccine|mg|control)\b",part,re.I):
                    continue
                key=next((g for g in group_names if same_label(g,part,True)),None)
                if key is None:
                    group_names.append(part);group_support[part]=[c]
                elif c not in group_support[key]:
                    group_support[key].append(c)
        group_names=group_names[:10]
    prof_groups=[profile_claim(it,30000+i,"display_groups") for i,it in enumerate((profile or {}).get("display_groups") or [])]
    if len(prof_groups)>=2:
        # Study-level arms (verbatim from the design section) replace table-level descriptions.
        extra=[g for g in group_names if not any(same_label(g,p["value"],True) for p in prof_groups)]
        group_names=[p["value"] for p in prof_groups]
        group_support={p["value"]:[p] for p in prof_groups}
        if extra:
            issue("columns.groups","Table-level group text not among study arms: "+"; ".join(extra)[:300],"needs_review")
    groups=[]
    if 0<len(group_names)<=(10 if enhanced else 8):
        for i,g in enumerate(group_names,1):
            groups.append({"id":f"G{i}","label":bound(f"columns.groups[{i-1}].label",g,
                          group_support[g]),"show_n":True})
        # Group names are candidates; completeness and actual display are unknown.
        issue("columns.groups","Confirm complete set of group columns and labels.","needs_review")
    else:
        groups=[{"id":"G1","label":unresolved("columns.groups","Treatment group(s) / cohort(s)"),"show_n":True}]
    total_claims=[c for c in select("column_requirements",90) if c["source"]=="sap"]
    yes=[c for c in total_claims if norm(c["value"]) in {"total column","overall column","all subjects column","all patients column"}]
    no=[c for c in total_claims if norm(c["value"]) in {"no total column","without total column","no overall column"}]
    if enhanced:
        scope=[c for c in select("column_requirements",300)+select("treatment_groups",300) if c["source"]=="sap"]
        no=[c for c in scope if NO_TOTAL_RE.search(c["value"])]
        yes=[c for c in scope if c not in no and TOTAL_RE.search(c["value"])]
    if yes and not no:
        total=bound("columns.total.enabled",True,yes)
    elif no and not yes:
        total=bound("columns.total.enabled",False,no)
    elif not yes and not no and kb_entry is not None and (kb_entry.get("columns") or {}).get("layout"):
        total=default("columns.total.enabled",kb_total_default(kb_entry))
    else:
        total=unresolved("columns.total.enabled","Total column on/off and membership")
    tl=(profile or {}).get("total_label")
    tl_claims=[profile_claim(tl,30900,"total_label")] if tl else []
    if tl_claims and total.get("source")=="unresolved":
        total=bound("columns.total.enabled",True,tl_claims)
    total_label=approved("Total")
    if total.get("value") is True:
        phrase=[c for c in yes if re.search(r"\ball (?:participants|subjects|patients)\b",c["value"],re.I)] if enhanced else []
        if tl_claims:
            total_label=bound("columns.total.label",tl["label"],tl_claims)
        elif phrase:
            m=re.search(r"\ball (?:participants|subjects|patients)\b",phrase[0]["value"],re.I).group(0)
            total_label=bound("columns.total.label",m.title(),phrase)
    stub=template.get("skeleton",{}).get("columns",{}).get("stub_header","Characteristic / statistic")
    stub_slot=default("columns.stub_header",kb_entry["stub_header"]) if kb_entry is not None and kb_entry.get("stub_header") else approved(stub)
    columns={"stub_header":stub_slot,"groups":groups,
             "total":{"enabled":total,"label":total_label}}
    stats=select("statistics",100)
    row_claims=select("row_requirements",100)
    endpoints=select("endpoint",100)
    visits=select("timepoints",80)
    prof_visits=[profile_claim(it,30200+i,"visits") for i,it in enumerate((profile or {}).get("visits") or [])]
    row_values=vals(row_claims)
    stat_keys=unique(k for c in stats if (k:=statistic_kind(c["value"],style)) and k!="header")
    if enhanced:
        # Descriptive sentences ("mean, SD, median ...") feed statistics, never rows.
        stat_keys=unique(stat_keys+[k for c in stats+row_claims for k in phrase_stat_keys(c["value"])
                                    if k in style["statistic_formats"]])
        row_claims=[c for c in row_claims if not descriptive(c["value"])]
        row_values=vals(row_claims)
    def exact_claim(label, cs):
        if enhanced:
            return [c for c in cs if same_label(label,c["value"],True)]
        key=tidy(label).casefold()
        return [c for c in cs if key and tidy(c["value"]).casefold()==key]
    comparative=len(groups)>=2
    def expand_profile_rows(rows):
        """KB rows marked from_profile become a header + one row per profile item."""
        out=[]
        for r in rows:
            f=r.get("from_profile")
            if not f:
                out.append(r);continue
            items=(profile or {}).get(f) or []
            if not items:
                continue
            out.append(dict(r,kind="header",from_profile=None))
            for i,it in enumerate(items):
                out.append(dict(r,label=it["label"],indent=1,kind="count",from_profile=None,
                                profile_item=profile_claim(it,30400+i,f)))
        return out
    kb_all=expand_profile_rows(kb_rows(kb_entry,comparative=comparative)) if kb_entry else []
    profile_expanded=any(r.get("profile_item") for r in kb_all)
    def kb_row_for(label):
        if "[" in str(label):
            return None  # template placeholders like [Analysis set 1] are not convention rows
        return next((r for r in kb_all if same_label(label,r["label"],True)),None)
    def kb_items(used_labels):
        """Default criterion/endpoint rows not already present (fuzzy dedupe)."""
        items=[];parent_new=True;used_labels=list(used_labels)
        for r in kb_all:
            lab=tidy(r["label"])
            if r.get("indent",0)==0:
                parent_new=not any(same_label(lab,u,True) for u in used_labels)
            # Indented defaults are only added under a newly added parent,
            # so they never land under an unrelated preset row.
            if not parent_new or any(same_label(lab,u,True) for u in used_labels):
                continue
            items.append((lab,r))
        return items
    def candidate_label(label, cs, path):
        hit=exact_claim(label,cs)
        return bound(path,tidy(label),hit) if hit else proposal(path,"[REVIEW] "+tidy(label))
    def evidence_list(path,cs,hint):
        values=vals(cs)
        if values and len(values)<=20:
            return bound(path,values,cs)
        return unresolved(path,hint)
    def proposed_list(path,values):
        return proposal(path,["[REVIEW] "+tidy(v) for v in values])
    def row_stats(path, raw, label):
        # Only link a statistic to a named row when the same exact quote
        # includes that row label. Otherwise keep approved layout options as proposals.
        related=[c for c in stats if norm(label) and (" "+norm(label)+" ") in (" "+norm(c["exact_quote"])+" ")]
        keys=unique(k for c in related if (k:=statistic_kind(c["value"],style)) and k!="header")
        if keys:
            return bound(path,keys,related)
        known=[k for k in raw if k in style["statistic_formats"] and k!="header"]
        return proposal(path,known,"Statistic rows are provisional library format suggestions; association to this variable not established.") if known else proposal(path,[UNKNOWN_KIND],"Statistic requirement not established.")
    blocks=[]
    defaults=preset.get("row_blocks",[])
    def block(bt,label,**extra):
        b={"block_id":f"B{len(blocks)+1}","block_type":bt,"label":label,**extra}
        blocks.append(b)
        return b
    def draft_items(raw, field_path, with_kb=True):
        items=[]
        used=set()
        for item in raw:
            # Skip comparison-only rows until comparison structure is explicitly bound.
            if item.get("where") in ("comparison","both"):
                continue
            lab=re.sub(r"\{settings:[^}]+\}","[UNRESOLVED]",item["label"])
            if profile_expanded and re.fullmatch(r"\[[^\]]+\]",tidy(lab)):
                continue  # placeholder rows replaced by verbatim study-profile rows
            hit=exact_claim(lab,row_claims+stats+endpoints)
            if not hit and kb_entry is not None and (
                    kb_basis=="cross_family_title_trigger"
                    or any(same_label(lab,x,True) for x in kb_entry.get("exclude_preset",[]))):
                # Topic-specific convention rows replace the generic layout of another family,
                # and rows the convention marks as out of scope are dropped unless the SAP names them.
                continue
            label=tidy(lab) if hit else "[REVIEW] "+tidy(lab)
            if not hit and "[UNRESOLVED]" not in lab and kb_row_for(lab):
                default(field_path+f"[{len(items)}]",tidy(lab));label=DEFAULT_MARK+tidy(lab)
            kind=item["kind"]
            if kind!="header" and kind not in style["statistic_formats"]:
                kind=UNKNOWN_KIND
            # An exact row label alone does not establish its statistic format.
            if kind!="header" and not any(statistic_kind(c["value"],style)==kind for c in hit):
                # Keep proposal format visible via row label, not a claimed SAP format.
                if not label.startswith(("[REVIEW]",DEFAULT_MARK)):
                    label="[REVIEW FORMAT] "+label
            if hit:
                bound(field_path+f"[{len(items)}]",tidy(lab),hit)
            items.append({"label":label,"indent":item.get("indent",0),"kind":kind,"where":"groups"})
            used.add(norm(lab))
        # Clinical convention default rows (KB), each SAP-bound when a claim matches.
        for lab,r in (kb_items([tidy(re.sub(r"^\[[A-Z ]+\]\s*","",i["label"])) for i in items]) if with_kb else []):
            hit=exact_claim(lab,row_claims+stats+endpoints)
            path=field_path+f"[{len(items)}]"
            if r.get("profile_item"):
                hit=hit or [r["profile_item"]]
            if hit:
                bound(path,lab,hit);label="[CANDIDATE] "+lab
            else:
                default(path,lab);label=DEFAULT_MARK+lab
            items.append({"label":label,"indent":r.get("indent",0),"kind":kb_kind(r,style),"where":"groups"})
            used.add(norm(lab))
        tp=prof_visits or visits
        for r in kb_timepoint_rows(kb_entry) if kb_entry and with_kb else []:
            for v in vals(tp)[:12]:
                lab=tidy(r["label"].replace("visit",v) if "visit" in r["label"] else r["label"]+" "+v)
                bound(field_path+f"[{len(items)}]",lab,[c for c in tp if tidy(c["value"])==v])
                items.append({"label":"[CANDIDATE] "+lab,"indent":r.get("indent",0),"kind":kb_kind(r,style),"where":"groups"})
                used.add(norm(lab))
        # Explicit unbound row/summary claims can be shown as candidate rows,
        # without pretending their statistic format is established.
        for c in row_claims+([c for c in stats if not descriptive(c["value"])] if enhanced else stats):
            label=tidy(c["value"])
            if norm(label) in used or (enhanced and any(same_label(label,u,True) for u in used)):
                continue
            used.add(norm(label))
            k=statistic_kind(label,style) if c["field"]=="statistics" else None
            bound(field_path+f"[{len(items)}]",label,[c])
            items.append({"label":"[CANDIDATE] "+label,"indent":0,
                          "kind":k if k and k!="header" else UNKNOWN_KIND,"where":"groups"})
        if not items:
            items=[{"label":"[UNRESOLVED] Confirm table rows and statistics","indent":0,"kind":UNKNOWN_KIND}]
        issue(field_path,"Confirm all proposed row labels, statistic formats and placement.","needs_review")
        return {"value":items,"source":"template_default","status":"needs_review",
                "note":"Mixed provisional structure and literal candidate rows; see adaptation audit."}

    if tid=="TBL_VARIABLE_SUMMARY":
        used=set()
        for raw in defaults:
            if raw["block_type"] not in ("continuous","categorical"):
                continue
            lab=raw["label"]
            path=f"row_blocks[{len(blocks)}]"
            label=candidate_label(lab,row_claims+endpoints,path+".label")
            used.add(norm(lab))
            # Even if variable name matches, type and row-specific format are provisional.
            if not label["value"].startswith("[REVIEW]"):
                label=dict(label,value="[CANDIDATE] "+label["value"])
            kr=kb_row_for(lab)
            if kr and label["value"].startswith("[REVIEW]"):
                label=dict(default(path+".label",tidy(lab)),value=DEFAULT_MARK+tidy(lab))
            if raw["block_type"]=="continuous":
                st=row_stats(path+".statistics",raw.get("statistics",[]),lab)
                if kr and st["source"]=="template_default":
                    keys=[k for x in kb_statistics(kb_entry,"continuous") if (k:=statistic_kind(x,style)) and k!="header"]
                    st=default(path+".statistics",keys) if keys else st
                b=block("continuous",label,statistics=st)
                if raw.get("unit"):
                    b["unit"]=proposal(path+".unit","[REVIEW] "+raw["unit"])
            else:
                # Category values/cutoffs are not copied as study facts.
                cats=raw.get("categories",[])
                if kr and kr.get("categories") and (not cats or any("[" in str(c) for c in cats)):
                    catslot=default(path+".categories",[tidy(x) for x in kr["categories"]])
                else:
                    catslot=proposed_list(path+".categories",cats or ["Category / levels to confirm"])
                block("categorical",label,categories=catslot,
                      missing_row=unresolved(path+".missing_row","Missing-category display"))
        # Clinical convention default variables (KB) not covered by the preset layout.
        for lab,r in kb_items([b["label"]["value"] for b in blocks]+[tidy(re.sub(r"^\[[A-Z ]+\]\s*","",b["label"]["value"] or "")) for b in blocks]):
            if r.get("kind") not in ("continuous","categorical") or (r["kind"]=="categorical" and not r.get("categories")):
                continue
            path=f"row_blocks[{len(blocks)}]"
            hit=exact_claim(lab,row_claims+endpoints)
            label=dict(bound(path+".label",lab,hit),value="[CANDIDATE] "+lab) if hit else dict(default(path+".label",lab),value=DEFAULT_MARK+lab)
            used.add(norm(lab))
            if r["kind"]=="continuous":
                keys=[k for s in kb_statistics(kb_entry,"continuous") if (k:=statistic_kind(s,style)) and k!="header"] or ["n","mean_sd","median","min_max"]
                block("continuous",label,statistics=default(path+".statistics",keys))
            else:
                cats=r.get("categories") or ["Category / levels to confirm"]
                block("categorical",label,categories=default(path+".categories",[tidy(x) for x in cats]),
                      missing_row=unresolved(path+".missing_row","Missing-category display"))
        extras=[c for c in row_claims if norm(c["value"]) not in used and not (enhanced and any(same_label(c["value"],u,True) for u in used))]
        if extras or not blocks:
            block("criterion",approved("Additional candidate rows"),
                  items=draft_items([],f"row_blocks[{len(blocks)}].items",with_kb=not enhanced))
    elif tid in ("TBL_CRITERION_COUNTS","TBL_TIME_TO_EVENT","TBL_RESPONSE_RATE","TBL_CONTINUOUS_COMPARISON"):
        raw=[item for b in defaults for item in b.get("items",[])]
        bt="criterion" if tid=="TBL_CRITERION_COUNTS" else "endpoint"
        block(bt,approved("Candidate endpoint / criterion rows"),
              items=draft_items(raw,"row_blocks[0].items"))
    elif tid=="TBL_CODED_TERM_HIERARCHY":
        raw=next((b for b in defaults if b["block_type"]=="coded_hierarchy"),{})
        anyrow=next((b for b in defaults if b["block_type"]=="any_row"),None)
        if anyrow:
            block("any_row",candidate_label(anyrow["label"],row_claims,"row_blocks[0].label"))
        path=f"row_blocks[{len(blocks)}]"
        levels=raw.get("levels") or ["Coding level to confirm"]
        block("coded_hierarchy",proposal(path+".label","[REVIEW] Coded terms"),
              levels=proposed_list(path+".levels",levels),
              dictionary=unresolved(path+".dictionary","Coding dictionary and version"))
    elif tid=="TBL_PARAMETER_BY_VISIT":
        raw=next(iter(defaults),{})
        params=evidence_list("row_blocks[0].parameters",row_claims,"Parameters to confirm") if row_values else proposed_list("row_blocks[0].parameters",raw.get("parameters") or ["Parameter to confirm"])
        if params["value"] is None: params["value"]=["[Parameter to confirm]"]
        vs=evidence_list("row_blocks[0].visits",visits or prof_visits,"Visits to confirm")
        if vs["value"] is None: vs["value"]=["[Visit to confirm]"]
        ct=raw.get("cell_type","continuous")
        extras={"parameters":params,"visits":vs,"cell_type":proposal("row_blocks[0].cell_type",ct),
                "change_from_baseline":unresolved("row_blocks[0].change_from_baseline","Whether change-from-baseline rows are required")}
        if ct=="continuous": extras["statistics"]=row_stats("row_blocks[0].statistics",raw.get("statistics",[]),"")
        else: extras["categories"]=proposed_list("row_blocks[0].categories",raw.get("categories") or ["Category to confirm"])
        block("parameter_visit",proposal("row_blocks[0].label","[REVIEW] Parameter by visit"),**extras)
    elif tid=="TBL_SHIFT_CROSSTAB":
        raw=next(iter(defaults),{})
        cats=raw.get("row_categories") or ["Row category to confirm"]
        columns["category_columns"]=proposed_list("columns.category_columns",preset.get("columns",{}).get("category_columns") or ["Column category to confirm"])
        block("crosstab",proposal("row_blocks[0].label","[REVIEW] Shift table"),
              row_variable=proposal("row_blocks[0].row_variable","[REVIEW] "+raw.get("row_variable","Row variable")),
              column_variable=proposal("row_blocks[0].column_variable","[REVIEW] "+raw.get("column_variable","Column variable")),
              row_categories=proposed_list("row_blocks[0].row_categories",cats),
              parameters=proposed_list("row_blocks[0].parameters",raw.get("parameters") or ["Parameter to confirm"]))
    elif tid=="TBL_TIMEPOINT_STATISTICS_COLUMNS":
        raw=next(iter(defaults),{})
        keys=stat_keys or [k for k in preset.get("columns",{}).get("statistic_columns",[]) if k in style["statistic_formats"]] or [UNKNOWN_KIND]
        columns["statistic_columns"]=proposal("columns.statistic_columns",keys,"Column statistic placement unconfirmed; confirm before use.")
        ts=evidence_list("row_blocks[0].timepoints",visits or prof_visits,"Timepoints to confirm")
        if ts["value"] is None: ts["value"]=["[Timepoint to confirm]"]
        block("timepoint_stats",proposal("row_blocks[0].label","[REVIEW] Timepoint summary"),
              parameters=proposed_list("row_blocks[0].parameters",raw.get("parameters") or ["Parameter to confirm"]),timepoints=ts)
    if not blocks:
        raise ValueError("No draft row blocks")

    # Render explicit candidate notes verbatim. Never construct analysis definitions
    # from placeholder syntax or transfer a preset's study-specific rule.
    footnotes=[]
    seen_notes=set()
    for f in ("denominator","confidence_intervals","missing_data","analysis_methods","footnotes"):
        cs=select(f,350)
        if cs and enhanced:
            # One readable note per SAP sentence (the verbatim quote), not a list of fragments.
            for j,c in enumerate(cs):
                q=sentence_of(c,result.get("source_chunks") or [])
                if norm(q) in seen_notes or len(seen_notes)>=8:
                    continue
                seen_notes.add(norm(q))
                q=q if len(q)<=220 else q[:217].rsplit(" ",1)[0]+"..."
                footnotes.append({"id":f"E_{f}_{j}","marker":None,"text":bound(f"footnotes.{f}[{j}]","[CANDIDATE] "+q,[c])})
        elif cs:
            text="[CANDIDATE: "+f.replace("_"," ")+"] "+" | ".join(vals(cs))
            footnotes.append({"id":"E_"+f,"marker":None,"text":bound("footnotes."+f,text,cs)})
    defaults=[t for t in kb_footnotes(kb_entry,comparative=comparative) if not footnote_covered(t,claims)] if kb_entry else []
    for it in (profile or {}).get("coding") or []:
        # Fill dictionary versions from the study profile (verbatim SAP label).
        for key in ("MedDRA","WHO Drug"):
            if key.casefold() in it["label"].casefold() and re.search(r"\d",it["label"]):
                defaults=[re.sub(re.escape(key)+r"(?: Dictionary)? version xx(?:\.x)?",it["label"],t) for t in defaults]
    if kb is not None and enhanced:
        # Abbreviation notes (N, n, Events) unless the SAP already defines them.
        have=" ".join(str((f["text"] or {}).get("value") or "") for f in footnotes)
        for t in kb_global_footnotes(kb,tid,(population or {}).get("value")):
            if re.match(r"N =",t) and re.search(r"\bN\s*=",have):
                continue
            defaults.append(t)
    for i,t in enumerate(defaults,1):
        footnotes.append({"id":f"KB_{i}","marker":None,"text":dict(default(f"footnotes[KB_{i}]",t),value=DEFAULT_MARK+t)})
    for rule in template.get("skeleton",{}).get("footnotes",[]):
        if rule.get("only_if_config"): continue
        if defaults:
            # With convention notes rendered, keep library footnote requirements as review issues only.
            issue("footnotes["+rule["id"]+"]","Confirm "+rule["id"]+" study-specific definition","needs_review")
            continue
        # Explicitly keep unresolved library requirements until independently mapped.
        footnotes.append({"id":rule["id"],"marker":rule.get("marker"),
                          "text":unresolved("footnotes["+rule["id"]+"]","Confirm "+rule["id"]+" study-specific definition")})
    # Preserve every retained claim in a sidecar; only render short relevant notes.
    notes=[{"id":"DRAFT_NOTICE","marker":None,"text":approved(
        "DRAFT - NOT CLINICALLY VALIDATED. [REVIEW] rows/format are template proposals; "
        "[CANDIDATE] values need scope confirmation. "+("[DEFAULT] items are clinical-convention defaults, not SAP evidence. " if kb_used else "")+"All numbers are placeholders. "
        "Group completeness, column layout, variable-specific statistics and missing requirements must be reviewed.")},
        {"id":"DRAFT_LAYOUT","marker":None,"text":approved(
        "Candidate template: "+tid+"; layout preset: "+str(pid or "none")+" ("+preset_basis+"). "
        "No final statistical programming or generation approval.")}]
    # Keep all study-specific gaps explicit, even when a chosen render layout
    # cannot express a required comparison or other library element.
    config={}
    if "comparison" in template.get("config_options",{}):
        config["comparison"]="none"
        issue("columns.comparison_columns","Confirm whether comparison columns/rows are needed; not rendered.","needs_review")
    if tid=="TBL_SHIFT_CROSSTAB": config["layout"]="matrix"
    if enhanced and tid in ("TBL_CRITERION_COUNTS","TBL_RESPONSE_RATE","TBL_CODED_TERM_HIERARCHY") \
            and not columns.get("statistic_columns"):
        row_kinds={i.get("kind") for b in blocks for i in ((b.get("items") or {}).get("value") or [])}
        # Only a target-specific CI (or one named in the title) changes the layout; a study-wide
        # CI rule (e.g. 'binomial proportions get Wilson CIs') does not put a CI in every table.
        ci_cs=[c for c in select("confidence_intervals",350) if c.get("applicability")=="target_specific"]
        if (ci_cs or re.search(r"confidence interval|\b95\s*%\s*CI\b",title,re.I)) and not row_kinds&{"ci","rate_ci","estimate_ci"}:
            config["ci_subcolumn"]=True  # a required CI needs a place in the layout
            issue("columns.groups","Confirm CI sub-column placement under each group.","needs_review")
        ev_cs=[c for c in claims if re.search(r"number of (?:adverse )?events|\bevents?\s*\(E\)|\bevent counts?\b",
                                            str(c.get("value",""))+" "+str(c.get("exact_quote","")),re.I)]
        if tid=="TBL_CODED_TERM_HIERARCHY" and ev_cs:
            config["event_counts"]=True
            issue("columns.groups","Confirm event-count (E) sub-column; SAP mentions event counts.","needs_review")
    for f in template["required_fields"]:
        if f["path"] not in ("title","population"):
            issue(f["path"],"Confirm required library field: "+f["label"],"needs_review")
    pg=style["page"]
    spec={"schema_version":"3.0","output_id":output_id,"output_type":"table",
          "template_id":tid,"template_version":template["version"],"preset_ids":[pid] if pid else [],
          "title":{"value":title,"source":"content_list","status":"resolved"},
          "population":population,"columns":columns,"row_blocks":blocks,"footnotes":footnotes,
          "programming_notes":notes,"config":config,
          "page":{k:pg[k] for k in ("orientation","paper","font","font_size_pt")} | {"include_programming_notes":True},
          "issues":issues,
          "provenance":{"content_list_entry":{"original_tfl_number":output_id,"original_title":title,"output_type":"table","source":"user_selected_target"},
             "template_file_sha256":library.templates[tid]["sha256"],
             "preset_file_sha256":{pid:library.presets[tid,pid]["sha256"]} if pid else {},
             "style_guide_version":style["version"],"study_settings_version":"unconfirmed-agent-candidates-v1",
             "match":{"selected":tid,"candidates":[{"template_id":t} for t in (result.get("matching") or {}).get("rank_prefix",[])],
                      "explanation":"Provisional agent recommendation; not confirmed. "+preset_basis},
             "generated_by":VERSION}}
    audit={"version":VERSION,"status":"unconfirmed_draft","tfl_id":output_id,
           "sap_sha256":result["sap_sha256"],"template_id":tid,"layout_preset":pid,"preset_basis":preset_basis,
           "matching_protocol_valid":result.get("matching_protocol_valid",False),
           "source_claims":claims,"bindings":bindings,"issues":issues,
           "notes":["Only retained literal claims are mapped; mapping is not independent semantic validation.",
                    "Template proposals remain visible and do not establish study-specific requirements.",
                    "The local draft-only statistic placeholder and draft header do not change the approved style guide.",
                    "Some extracted claims may remain only in this audit rather than in the table.",
                    "Comparison columns/rows are not automatically mapped in this initial adapter."],
           "clinical_confirmation":False,"generation_authorized":False,"new_llm_calls":0}
    if enhanced or kb is not None or profile is not None:
        audit["adaptation_mode"]={"enhanced_mapping":bool(enhanced),"convention_kb":kb is not None,
                                  "study_profile":profile is not None}
        audit["study_profile"]={k:(profile or {}).get(k) for k in ("version","study_id","display_groups","total_label",
                                "visits","analysis_sets","coding")} if profile else None
        audit["convention_kb"]={"version":kb.version if kb else None,"sha256":kb.sha256 if kb else None,
                                "entry":kb_entry["id"] if kb_entry else None,"match_basis":kb_basis,
                                "defaults_used":kb_used}
    return spec,audit,style

def generate_editable_draft(result, library, out, *, kb=None, enhanced=False, profile=None):
    """Validate the spec, call the existing renderer, and check native Word tables.
    No previous ZIPs and no paid calls. Failure does not fabricate a fallback DOCX.
    """
    from jsonschema import Draft202012Validator
    from docx import Document
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    spec,audit,style=build_draft_spec(result,library,kb=kb,enhanced=enhanced,profile=profile)
    sp=out/"Adapted_Shell_Spec.json"
    ap=out/"Adaptation_Audit.json"
    style_path=out/"Draft_Render_Style.json"
    write_json(sp,spec)
    write_json(ap,audit)
    write_json(style_path,style)
    schema=read_json(library.safe_path("schemas/Shell_Spec.schema.json"))
    errors=list(Draft202012Validator(schema).iter_errors(spec))
    if errors:
        write_json(out/"Shell_Schema_Errors.json",[{"path":list(e.absolute_path),"message":e.message} for e in errors])
        raise ValueError("Adapted shell schema validation failed")
    renderer=library.safe_path("renderer/render_table.py").parent
    target=out/f"Generated_TFL_{spec['output_id']}.docx"
    tmp=out/f"Generated_TFL_{spec['output_id']}.tmp.docx"
    runner="import sys,json; sys.path.insert(0,sys.argv[1]); import render_table; render_table.render(json.load(open(sys.argv[2],encoding='utf-8')),json.load(open(sys.argv[3],encoding='utf-8')),sys.argv[4])"
    proc=subprocess.run([sys.executable,"-c",runner,str(renderer),str(sp),str(style_path),str(tmp)],
                        capture_output=True,text=True,timeout=120)
    if proc.returncode:
        write_json(out/"Render_Failure.json",{"returncode":proc.returncode,"stderr":proc.stderr[-4000:]})
        raise RuntimeError("Library table rendering failed")
    doc=Document(tmp)
    if not doc.tables or len(doc.tables[0].rows)<2 or len(doc.tables[0].columns)<2:
        raise ValueError("Generated document has no usable native Word table")
    texts=[p.text for p in doc.paragraphs]
    if "Table "+spec["output_id"] not in texts or spec["title"]["value"] not in texts:
        raise ValueError("Generated document identity mismatch")
    if not any("DRAFT - NOT CLINICALLY VALIDATED" in s for s in texts):
        raise ValueError("Draft warning missing")
    tmp.replace(target)
    info={"status":"editable_draft_generated","file":target.name,"sha256":sha_file(target),
          "schema_valid":True,"native_word_tables":len(doc.tables),
          "first_table_rows":len(doc.tables[0].rows),"first_table_columns":len(doc.tables[0].columns),
          "unresolved_or_review_issues":len(spec["issues"]),"mapped_evidence_bindings":len(audit["bindings"]),"convention_defaults_used":len(audit.get("convention_kb",{}).get("defaults_used",[])),
          "rendered_study_specific_draft":True,"clinical_confirmation":False,"generation_authorized":False,
          "visual_render_review_complete":False,"new_llm_calls":0}
    write_json(out/"Generation_Summary.json",info)
    return info
