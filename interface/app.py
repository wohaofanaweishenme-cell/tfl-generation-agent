"""Gradio interface for the TFL shell generation agent.

Launch from Colab (notebook 36) or locally:

    python -m interface.app --out ./App_Outputs --replay demo_cache

Keys for live mode are read from the environment (DEEPSEEK_API_KEY, GEMINI_API_KEY) or
typed into the password boxes; they are kept in memory only.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from interface.pipeline import (Backend, example_study, find_example_pdf, parse_targets, pdf_page_count,
                                MAX_TABLES_PER_RUN, DEEPSEEK_LIFETIME_CAP, DEMO_CACHE)

EXAMPLE_LABEL = "Bundled example: RP6530-2101 (Tenalisib, NCT05021900)"
UPLOAD_LABEL = "Upload my own SAP PDF"
REPLAY_LABEL = "Replay (no API calls, cached responses only)"
LIVE_LABEL = "Live (DeepSeek + Gemini API calls)"

INTRO = """# TFL Shell Generation Agent
Turns a clinical **Statistical Analysis Plan (SAP)** into draft **table shells** (editable Word tables),
with every cell traced back to a verbatim SAP quote.

**Pipeline:** SAP body pages → hybrid retrieval (BGE + BM25) → DeepSeek template matching + specification
extraction → validation v2 (Gemini reviewer) → study profile → clinical convention KB + template mapping → DOCX shell.

**How to use:** 1) pick the bundled example or upload a SAP PDF, 2) choose target tables, 3) pick a mode, 4) press **Run**.
Replay mode needs no API key: it reuses saved model responses (retrieval still runs live).

> Research prototype. Shells are *drafts*, not clinically validated; open review questions are listed per table.
"""

CLAIM_COLS = ["field", "value", "kept", "confidence", "status", "source", "chunk", "pages", "quote"]
EVID_COLS = ["chunk", "role", "section", "pages", "text"]
ISSUE_COLS = ["id", "element", "kind", "question"]


def _table_label(t):
    return f"Table {t['table']}: {t['title']}"


def _status_md(run):
    s = run["summary"]
    nc = s["new_calls"]
    lines = [f"### Run {s['run_id']} ({'live' if s['mode'] == 'live' else 'replay'})",
             f"SAP `{s['sap']}`, body pages {s['body_pages'][0]}–{s['body_pages'][1]}, {s['seconds']} s. "
             f"New API calls: DeepSeek {nc['deepseek']}, Gemini {nc['gemini_profile'] + nc['gemini_reviewer']}.",
             "", "| Table | Status | Template | Kept claims | Review questions |", "|---|---|---|---|---|"]
    for t in run["tables"]:
        lines.append(f"| {t['table']} | {t['status']} | {t.get('template') or '-'} | "
                     f"{t.get('kept_claims', '-')} | {t.get('review_issues', '-')} |")
    errs = [t for t in run["tables"] if t.get("error")]
    if errs:
        lines += [""] + [f"- **{t['table']}**: {t['error'][:400]}" for t in errs]
        if s["mode"] == "replay":
            lines += ["", "_In replay mode a table fails when its model responses are not in the cache "
                          "(e.g. a new title, other body pages, or another SAP). Use live mode for those._"]
    stops = {k: v for k, v in s["stops"].items() if v}
    if stops:
        lines.append(f"\nStopped early: {stops}")
    return "\n".join(lines)


def _views(run, label):
    import pandas as pd
    empty = (("<p><i>No shell.</i></p>", pd.DataFrame(columns=CLAIM_COLS), pd.DataFrame(columns=EVID_COLS),
              pd.DataFrame(columns=ISSUE_COLS), None))
    if not run:
        return empty
    t = next((x for x in run["tables"] if _table_label(x) == label), None)
    if t is None:
        return empty
    html = t.get("shell_html") or f"<p><b>No shell generated.</b> {t.get('error', '')}</p>"
    return (html, pd.DataFrame(t.get("claims") or [], columns=CLAIM_COLS),
            pd.DataFrame(t.get("evidence") or [], columns=EVID_COLS),
            pd.DataFrame(t.get("issues") or [], columns=ISSUE_COLS), t.get("docx"))


def build_ui(backend: Backend):
    import gradio as gr
    ex = example_study()
    ex_choices = [f"{num} | {title}" for num, title in ex["targets"]]

    with gr.Blocks(title="TFL Shell Generation Agent") as demo:
        run_state = gr.State(None)
        gr.Markdown(INTRO)
        with gr.Row():
            with gr.Column(scale=5):
                source = gr.Radio([EXAMPLE_LABEL, UPLOAD_LABEL], value=EXAMPLE_LABEL, label="1. SAP")
                upload = gr.File(label="SAP PDF", file_types=[".pdf"], visible=False)
                with gr.Row():
                    first = gr.Number(value=ex["body_pages"][0], precision=0, label="First body page")
                    last = gr.Number(value=ex["body_pages"][1], precision=0, label="Last body page")
                gr.Markdown("<small>Only these PDF pages are read. Leave out the table of contents and any mock "
                            "shells so the agent cannot copy them.</small>")
                ex_targets = gr.CheckboxGroup(ex_choices, value=ex_choices[:2], label="2. Target tables (example study)")
                custom = gr.Textbox(lines=3, label="…or type targets, one per line: number | title",
                                    placeholder="14.2.1 | Summary of Overall Survival – ITT Analysis Set")
                mode = gr.Radio([REPLAY_LABEL, LIVE_LABEL], value=REPLAY_LABEL, label="3. Mode")
                with gr.Accordion("API keys (live mode only; kept in memory, never saved)", open=False):
                    gr.Markdown("Keys found at launch: " + ("yes" if backend.keys_available() else "no") +
                                f". DeepSeek calls left in this app's cache budget: {backend.deepseek_remaining()} "
                                f"of {DEEPSEEK_LIFETIME_CAP}. Each table costs 2 DeepSeek + 1 Gemini calls "
                                "(+1 Gemini per SAP for the study profile).")
                    ds_key = gr.Textbox(type="password", label="DeepSeek API key (optional override)")
                    gm_key = gr.Textbox(type="password", label="Gemini API key (optional override)")
                run_btn = gr.Button("4. Run", variant="primary")
            with gr.Column(scale=7):
                status = gr.Markdown("Ready. Results appear here.")
                table_pick = gr.Dropdown(choices=[], label="Show table", interactive=True)
                with gr.Tabs():
                    with gr.Tab("Generated shell"):
                        shell = gr.HTML()
                    with gr.Tab("Specification claims"):
                        gr.Markdown("<small>Claims extracted from the SAP. <b>kept</b> = used for the shell after "
                                    "validation; <b>quote</b> is verbatim SAP text.</small>")
                        claims = gr.Dataframe(headers=CLAIM_COLS, wrap=True, interactive=False)
                    with gr.Tab("Evidence chunks"):
                        evidence = gr.Dataframe(headers=EVID_COLS, wrap=True, interactive=False)
                    with gr.Tab("Review questions"):
                        issues = gr.Dataframe(headers=ISSUE_COLS, wrap=True, interactive=False)
                    with gr.Tab("Study profile"):
                        profile = gr.JSON()
                    with gr.Tab("Run summary"):
                        summary = gr.JSON()
                with gr.Row():
                    docx_file = gr.File(label="DOCX shell (selected table)")
                    zip_file = gr.File(label="All outputs (ZIP)")
                with gr.Accordion("Save this run as a replay demo", open=False):
                    gr.Markdown("Copies the model responses of the last run into `demo_cache/` in the repository. "
                                "Commit that folder and anyone can replay the run without API keys.")
                    export_btn = gr.Button("Export demo cache")
                    export_out = gr.Markdown()

        def on_source(choice, up):
            is_up = choice == UPLOAD_LABEL
            if is_up:
                n = pdf_page_count(up if isinstance(up, str) else up.name) if up else None
                pages = (gr.update(value=1), gr.update(value=n) if n else gr.update())
            else:  # the example always uses its fixed body pages (no TOC, no mock shells)
                pages = (gr.update(value=ex["body_pages"][0]), gr.update(value=ex["body_pages"][1]))
            return gr.update(visible=is_up), gr.update(visible=not is_up), *pages

        source.change(on_source, [source, upload], [upload, ex_targets, first, last])

        def on_upload(f, src):
            if not f or src != UPLOAD_LABEL:
                return gr.update(), gr.update()
            n = pdf_page_count(f if isinstance(f, str) else f.name)
            return gr.update(value=1), gr.update(value=n)

        upload.change(on_upload, [upload, source], [first, last])

        def on_run(src, up, lo, hi, picked, typed, md, k1, k2, progress=gr.Progress()):
            try:
                typed_targets, bad = parse_targets(typed)
                if bad:
                    raise ValueError("Could not read these lines (use 'number | title'): " + "; ".join(bad))
                if src == EXAMPLE_LABEL:
                    pdf = find_example_pdf(backend.example_dirs, download_dir=backend.out_dir)
                    targets = [tuple(x.split(" | ", 1)) for x in (picked or [])] + typed_targets
                    study_id = ex["study_id"]
                    lo, hi = ex["body_pages"]  # fixed for the example, whatever the page boxes say
                else:
                    if not up:
                        raise ValueError("Upload a SAP PDF first.")
                    pdf = Path(up if isinstance(up, str) else up.name)
                    targets, study_id = typed_targets, None
                    if not targets:
                        raise ValueError("Type at least one target as 'number | title'.")
                run = backend.run(pdf, targets, (lo, hi), mode="live" if md == LIVE_LABEL else "replay",
                                  study_id=study_id, deepseek_key=(k1 or "").strip() or None,
                                  gemini_key=(k2 or "").strip() or None,
                                  progress=lambda f, desc="": progress(f, desc=desc))
            except Exception as exc:
                return (f"**Error:** {type(exc).__name__}: {exc}", gr.update(choices=[], value=None),
                        *_views(None, None), None, None, None, None)
            labels = [_table_label(t) for t in run["tables"]]
            first_ok = next((_table_label(t) for t in run["tables"] if t.get("shell_html")), labels[0])
            return (_status_md(run), gr.update(choices=labels, value=first_ok), *_views(run, first_ok),
                    run["profile"], run["summary"], run["zip"], run)

        run_btn.click(on_run, [source, upload, first, last, ex_targets, custom, mode, ds_key, gm_key],
                      [status, table_pick, shell, claims, evidence, issues, docx_file, profile, summary,
                       zip_file, run_state])
        table_pick.change(lambda r, lab: _views(r, lab), [run_state, table_pick],
                          [shell, claims, evidence, issues, docx_file])

        def on_export():
            try:
                info = backend.export_demo_cache()
                return (f"Saved {info['copied']} responses to `{info['dest']}` and `{info['zip']}` "
                        f"(missing or failed: {info['missing_or_failed']}). Unzip it into `demo_cache/` in the repository and commit.")
            except Exception as exc:
                return f"**Error:** {exc}"

        export_btn.click(on_export, None, export_out)
    return demo


def launch(out_dir, cache_dir=None, replay_dirs=(), example_dirs=(), deepseek_key=None, gemini_key=None,
           share=True, debug=False, **kw):
    """Build the backend and launch Gradio. Returns the Blocks object."""
    replay = [DEMO_CACHE, *replay_dirs]
    backend = Backend(out_dir, cache_dir=cache_dir, replay_dirs=replay, example_dirs=example_dirs,
                      deepseek_key=deepseek_key or os.environ.get("DEEPSEEK_API_KEY"),
                      gemini_key=gemini_key or os.environ.get("GEMINI_API_KEY"))
    demo = build_ui(backend)
    demo.queue(default_concurrency_limit=1)
    demo.launch(share=share, debug=debug, allowed_paths=[str(backend.out_dir)], **kw)
    return demo


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="App_Outputs")
    p.add_argument("--cache", default=None)
    p.add_argument("--replay", action="append", default=[], help="extra cache folder(s) to replay from")
    p.add_argument("--example-dir", action="append", default=[], help="folder(s) holding SAP_001_00.pdf")
    p.add_argument("--share", action="store_true")
    p.add_argument("--port", type=int, default=None)
    a = p.parse_args()
    launch(a.out, a.cache, a.replay, a.example_dir, share=a.share, server_port=a.port)


if __name__ == "__main__":
    main()
