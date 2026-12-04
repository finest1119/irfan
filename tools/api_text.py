#!/usr/bin/env python3
"""Draft Page copy. Repeat --input with --batch; collect later with --collect BATCH_ID."""
import argparse
import json
import re
from pathlib import Path

import anthropic

from api_ledger import LEDGER, bound, reserve, send, settle
from chief_review import page_rules
from vision_qc import PAGES, REPO, make_client

TASKS = {
    "post": ("Return publishable Markdown sections ## Facebook caption, ## Engagement comment, "
             "and ## Sources. Put the engagement question only in the comment. WJH exactly eight "
             "relevant hashtags; BM the Page hashtag and one or two topic tags. For AJK use original "
             "Agro Buff-style casual BM to korang and a Shopee materials list. Use only supplied "
             "product links or sources. Leave missing links for editorial review. Never invent URLs."),
    "comments": "Write one specific Page-authored engagement question, without links.",
    "factcheck": ("Check every material claim against FACTS.md. Quote the claim, give supported, "
                  "contradicted or unverified, cite the matching evidence and propose a correction. "
                  "Distinguish any additional web evidence and cite its source URL."),
    "bm-polish": "Rewrite in natural spoken Malaysian Malay. Preserve facts, meaning and shot order.",
}


def write_draft(message, dest):
    if message.stop_reason != "end_turn":
        raise ValueError(f"Incomplete text response ({message.stop_reason})")
    body = "\n\n".join(b.text for b in message.content if b.type == "text")
    if not body.strip():
        raise ValueError("Empty draft")
    dest.write_text(body.rstrip() + "\n")
    print(dest)


def manifest(batch_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", batch_id):
        raise ValueError("Invalid batch ID")
    return LEDGER.parent / f"api-text-{batch_id}.json"


def collect(client, batch_id):
    destinations = json.loads(manifest(batch_id).read_text())
    batch = client.messages.batches.retrieve(batch_id)
    if batch.processing_status != "ended":
        print(f"{batch_id} {batch.processing_status}; collect again after completion")
        return
    errors = []
    for row in client.messages.batches.results(batch_id):
        key = row.custom_id
        result = row.result
        if result.type == "succeeded":
            settle(key, result.message.usage, batch=True)
            try:
                write_draft(result.message, Path(destinations[key]))
            except (ValueError, OSError) as exc:
                errors.append(f"{key} {exc}")
        else:
            settle(key, batch=True, status=result.type)
            errors.append(f"{key} {result.type}")
    if errors:
        raise ValueError("\n".join(errors))


def submit(client, jobs, ceiling):
    requests, destinations = [], {}
    try:
        for request, dest in jobs:
            key = reserve("api_text.batch", request["model"], bound(request, True), ceiling)
            destinations[key] = str(dest.resolve())
            requests.append({"custom_id":key, "params":request})
    except Exception:
        for key in destinations:
            settle(key, status="unsent", batch=True)
        raise
    try:
        batch = client.messages.batches.create(requests=requests)
    except anthropic.APIStatusError as exc:
        if 400 <= exc.status_code < 500 and exc.status_code != 408:
            for key in destinations:
                settle(key, status=f"http_{exc.status_code}", batch=True)
        raise
    print(f"Submitted {batch.id}", flush=True)
    manifest(batch.id).write_text(json.dumps(destinations))
    print(f"Collect with --collect {batch.id}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=TASKS, nargs="?")
    p.add_argument("--page", choices=["wjh","ed","sme","dbt","ajk"])
    p.add_argument("--input", type=Path, action="append")
    p.add_argument("--facts", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--model", choices=["claude-sonnet-5-5","claude-haiku-5-5"], default="claude-sonnet-5-5")
    p.add_argument("--web", action="store_true", help="Allow one web search during factcheck")
    p.add_argument("--max-usd", type=float, help="Per-item ceiling (default 0.30, or 3.00 with --web)")
    p.add_argument("--batch", action="store_true")
    p.add_argument("--collect", metavar="BATCH_ID")
    a = p.parse_args()
    client = make_client().with_options(max_retries=0)
    if a.collect:
        return collect(client, a.collect)
    if not (a.task and a.input and a.page):
        p.error("provide task, --page and --input")
    if len(a.input) > 1 and (not a.batch or a.out):
        p.error("multiple inputs require --batch and individual default output paths")
    if a.web and a.task != "factcheck":
        p.error("--web is for factcheck")
    if a.task == "bm-polish" and a.page not in ("dbt","ajk"):
        p.error("bm-polish requires DBT or AJK")
    rules = f"{PAGES[a.page][0]}\n{page_rules(a.page)}\n{TASKS[a.task]}"
    if a.page == "ajk":
        rules += "\n" + (REPO / "codex/AJK-STYLE.md").read_text()
    jobs = []
    for src in a.input:
        body = src.read_text()
        if a.task == "factcheck":
            body += "\n\nFACTS.md\n" + (a.facts or src.with_name("FACTS.md")).read_text()
        request = dict(model=a.model, max_tokens=3000, system=rules,
                       messages=[{"role":"user","content":[{"type":"text","text":body}]}])
        if a.web:
            request["tools"] = [{"type":"web_search_20250305","name":"web_search","max_uses":1}]
        dest = a.out or src.with_suffix(f".{a.task}.md")
        if dest.resolve() in {path.resolve() for path in a.input}:
            p.error("output overlaps an input")
        jobs.append((request, dest))
    if len({dest.resolve() for _, dest in jobs}) != len(jobs):
        p.error("duplicate batch destination")
    ceiling = a.max_usd if a.max_usd is not None else (3 if a.web else .30)
    if a.batch:
        return submit(client, jobs, ceiling)
    request, dest = jobs[0]
    message, usd = send(client, "api_text." + a.task, request, ceiling)
    write_draft(message, dest)
    print(f"USD {usd:.8f}")


if __name__ == "__main__":
    try:
        main()
    except anthropic.APIError as exc:
        raise SystemExit(f"Anthropic {type(exc).__name__} ({getattr(exc, 'status_code', 'connection')})")
    except (RuntimeError, ValueError, OSError) as exc:
        raise SystemExit(str(exc))
