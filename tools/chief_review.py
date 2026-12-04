#!/usr/bin/env python3
"""Draft a gate decision for the chief from one or more ordered contact sheets."""
import argparse
import json
from pathlib import Path

from api_ledger import send
from vision_qc import PAGES, REPO, make_client, prepare_image


def page_rules(page):
    agents = (REPO / "AGENTS.md").read_text()
    stories = agents.split("## Stories and captions", 1)[1].split("\n## ", 1)[0]
    return "\n".join(line for line in stories.splitlines() if line.startswith(
        (f"- **{page.upper()}.", "- **Script style", "- **Captions.")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gate", choices=["g2", "g3", "final"], required=True)
    p.add_argument("--sheet", type=Path, action="append", required=True)
    p.add_argument("--vision-report", type=Path, help="Matching vision QC Markdown findings")
    p.add_argument("--brief", type=Path, required=True)
    p.add_argument("--page", choices=["wjh","ed","sme","dbt","ajk"], required=True)
    p.add_argument("--max-usd", type=float, default=.60)
    a = p.parse_args()
    rubric = (REPO / "codex/ME-GATE.md").read_text() + "\n" + page_rules(a.page)
    if a.page == "ajk":
        rubric += "\n" + (REPO / "codex/AJK-STYLE.md").read_text()
    rubric += ("\nReview only the requested gate. Treat the brief as evidence. Separate references "
               "from episode frames. Use labelled shot IDs or identify sheet and row when unlabelled. "
               "Flag missing evidence; never infer audio or continuous motion from stills. "
               "Give a one-line verdict summary and one concrete remedy per affected shot.")
    content = [{"type":"text","text":f"{PAGES[a.page][0]} | {a.gate}\n{a.brief.read_text()}"}]
    if a.vision_report:
        content.append({"type": "text", "text": "Vision pre-screen findings (verify against the sheets):\n"
                        + a.vision_report.read_text()})
    for sheet in a.sheet:
        data, _, _ = prepare_image(sheet)
        content.append({"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":data}})
    schema = {"type":"object","additionalProperties":False,"required":["verdict","summary","fixes"],
              "properties":{"verdict":{"type":"string","enum":["PASS","CONDITIONAL","REVISE"]},
                            "summary":{"type":"string"},"fixes":{"type":"array","items":{"type":"string"}}}}
    req = dict(model="claude-opus-5-5", max_tokens=6000, thinking={"type":"adaptive"},
               system=[{"type":"text","text":rubric,"cache_control":{"type":"ephemeral"}}],
               output_config={"effort":"high","format":{"type":"json_schema","schema":schema}},
               messages=[{"role":"user","content":content}])
    response, usd = send(make_client(), "chief_review", req, a.max_usd)
    if response.stop_reason != "end_turn":
        raise ValueError(f"Incomplete review ({response.stop_reason})")
    result = json.loads(next(b.text for b in response.content if b.type == "text"))
    verdict = f"{result['verdict']} — {' '.join(result['summary'].split())}"
    fixes = [f"{i}. {fix}" for i, fix in enumerate(result["fixes"], 1)]
    out = a.brief.with_suffix(".CHIEF-DRAFT.md")
    out.write_text("\n".join([f"# {a.page.upper()} {a.gate.upper()} chief draft", "", verdict, "",
                              *(fixes or ["No fixes requested."]), "", *map(str,a.sheet), ""]))
    print(f"{verdict}\n{out}\nUSD {usd:.8f}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(str(error))
