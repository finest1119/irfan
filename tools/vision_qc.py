#!/usr/bin/env python3
"""Vision pre-screen QC of a finished reel with the Claude API.

Sends one or more contact sheets (one frame per 2 s), the reel's script/post
markdown and the publishing Page to Claude, and writes a PASS/FIX report.

This is a PRE-SCREEN only: it sees sampled stills, not audio or motion. The
human/chief QC under page2/QC-RULES.md still applies.

Usage:
  .venv/bin/python tools/vision_qc.py --sheet A.jpg [--sheet B.jpg ...] \
      --script "page3/output/x.post.md" --page ed [--dry-run] [--max-usd 0.50]

Credentials: the zero-arg anthropic.Anthropic() client resolves
ANTHROPIC_API_KEY, then the `ant auth login` profile. Repo-root .env is loaded
(python-dotenv) but its contents are never printed.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parent.parent

PRICE_IN_PER_MTOK = 4.0    # claude-opus-5-5 input
PRICE_OUT_PER_MTOK = 20.0  # claude-opus-5-5 output
PRICE_CACHE_READ_MULT = 0.1
PRICE_CACHE_WRITE_MULT = 1.25
MAX_TOKENS = 16000
EST_OUTPUT_TOKENS = 4000   # budget assumption for the pre-flight estimate
MAX_SIDE = 2000

NO_CREDS_MSG = "No Claude API credentials: run `ant auth login` (or set ANTHROPIC_API_KEY)"

PAGES = {
    "wjh": ("What Just Happened",
            "English, US/UK audience. Captions: 2-4 words, top-centre at ~22-31% height, current word red."),
    "sme": ("Self-Made Engineer",
            "English, second person. Captions: white, lower-middle. Build chain in one location."),
    "ed": ("Everyday Decoded",
           "English, US units. Captions with amber current-word highlighting."),
    "dbt": ("Di Belakang Tabir",
            "Bahasa Malaysia. Captions: white, lower-middle. An 'Ilustrasi 3D' tag must be visible on screen."),
    "kbd": ("Kita Buat Dia",
            "Bahasa Malaysia, second person ('kau'). Captions: white, lower-middle. Build chain in one location."),
}

CATEGORIES = ["factual", "typo_number", "broken_frame", "flicker_pop", "continuity",
              "legibility_caption", "watermark_page_name", "policy", "hook", "payoff", "other"]

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "FIX"]},
        "summary": {"type": "string"},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sheet_index": {"type": "integer"},
                    "cell_or_time": {"type": "string"},
                    "category": {"type": "string", "enum": CATEGORIES},
                    "severity": {"type": "string", "enum": ["blocker", "minor"]},
                    "description": {"type": "string"},
                    "suggested_fix": {"type": "string"},
                },
                "required": ["sheet_index", "cell_or_time", "category", "severity",
                             "description", "suggested_fix"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["verdict", "summary", "issues"],
    "additionalProperties": False,
}

# Static rubric (condensed from page2/QC-RULES.md, research/SCRIPT-RULES.md and
# AGENTS.md "Build and quality gate" item 4). Keep byte-stable so it caches.
SYSTEM_RUBRIC = """You are the visual pre-screen QC reviewer for finished vertical (1080x1920) 3D-animated Facebook Reels.

WHAT YOU SEE
- One or more contact sheets. Each cell is one sampled still, one frame every 2 seconds, read left-to-right, top-to-bottom, continuing across sheets in order (sheet 1 first). Cell n (1-based, counted across all sheets) is at about (n-1)*2 seconds. If cells carry timestamps, use those.
- The reel's script / post markdown, and the publishing Page with its caption style.
- You see sampled stills ONLY. You cannot hear audio and cannot judge motion smoothness, sync, pauses or pacing, except for a visible pop/jump between adjacent cells that is not a planned cut or whip. Do not report audio, timing or pace issues.
- Report only what is visible in the stills or provably wrong in the text. Never invent issues. If unsure, either skip it or report it as minor and say it needs a human check. An empty issue list with PASS is a valid answer.

FIX vs SKIP (house rule, all Pages)
BLOCKER (must fix before posting), verdict FIX if any exists:
- wrong or fabricated facts in on-screen text or captions versus the script/sources (category factual)
- on-screen typos and wrong numbers, including HUD/labels/units (typo_number)
- broken, black, blank, frozen-looking or corrupt frames; missing textures; render garbage (broken_frame)
- visible flicker, or an object/character popping or teleporting between adjacent cells outside a cut (flicker_pop)
- unreadable text at phone size, captions clipped, covered by Facebook UI zones (right-side buttons, bottom ~20% caption/description area) or hands, or caption style wrong for the Page (legibility_caption)
- publishing Page name watermark missing or illegible on the FIRST or LAST frame, or the wrong Page name (watermark_page_name)
- policy risk: graphic injury, gore, casualty imagery, attack instructions, real-brand misuse, political bias (policy)
- one-shot camera rule: hard jump in location/angle that is not a motivated whip or planned cut, or the same frame held >10 s (5+ identical consecutive cells) (continuity)
MINOR (log only, verdict can still be PASS): tiny artifacts visible in one cell, cosmetic imperfections, optional upgrades.

STORY CHECKS (only what stills + script can show)
- hook: the first cell must already show a strong, recognisable visual (a striking action, consequence, comparison or mystery) that matches the script's opening declarative sentence. A title card, blank set or slow establishing shot as the first image is a hook issue.
- payoff: the hook's question must be answered visually in the second half, before the closing line. The final image should be the answer image the closing statement talks about.
- continuity: same characters, props, outfits, materials and scale across cells; a retest uses the same load and camera scale.
- script text: flag in the script only clear rule breaks visible in the text: a spoken ending question/share line/CTA, a narrator question, spoken structure labels ("First domino", "Step two"), or "watch/look/notice/tengok/nampak" directions. Category hook or payoff or other as fitting. These are minor unless they change facts.

QUALITY BAR
Target: polished stylised 3D (Mildly Elsewhere level): detailed geometry, varied PBR materials, soft grounded lighting, physical contact (no floating objects, no hands passing through props). Low-poly placeholder look, floating props or untextured grey geometry in a hero shot is a minor issue unless it breaks readability (then blocker under broken_frame).

OUTPUT
- verdict: "FIX" if at least one blocker, else "PASS".
- summary: 1-3 sentences in English.
- issues: each with sheet_index (1-based), cell_or_time (e.g. "cell 21 / ~0:40"), category, severity, a concrete description of what is visible, and a concrete suggested_fix. Write in English for every Page, including Bahasa Malaysia Pages.
"""


def load_env() -> None:
    """Load repo-root .env into os.environ (values never printed)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(REPO / ".env", override=False)


def prepare_image(path: Path) -> tuple[str, int, int]:
    """Downscale so long side <= MAX_SIDE, re-encode JPEG, return (b64, w, h)."""
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        scale = min(1.0, MAX_SIDE / float(max(w, h)))
        if scale < 1.0:
            im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
        w, h = im.size
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=88)
    return base64.standard_b64encode(buf.getvalue()).decode("ascii"), w, h


def estimate_tokens(sizes: list[tuple[int, int]], text: str) -> int:
    img = sum(int(w * h / 750) for w, h in sizes)
    txt = (len(SYSTEM_RUBRIC) + len(text)) // 4 + 200
    return img + txt


def estimate_usd(input_tokens: int, output_tokens: int = EST_OUTPUT_TOKENS) -> float:
    return input_tokens * PRICE_IN_PER_MTOK / 1e6 + output_tokens * PRICE_OUT_PER_MTOK / 1e6


def actual_usd(usage) -> float:
    inp = getattr(usage, "input_tokens", 0) or 0
    out = getattr(usage, "output_tokens", 0) or 0
    cr = getattr(usage, "cache_read_input_tokens", 0) or 0
    cw = getattr(usage, "cache_creation_input_tokens", 0) or 0
    return (inp * PRICE_IN_PER_MTOK + cr * PRICE_IN_PER_MTOK * PRICE_CACHE_READ_MULT
            + cw * PRICE_IN_PER_MTOK * PRICE_CACHE_WRITE_MULT + out * PRICE_OUT_PER_MTOK) / 1e6


def build_user_text(page: str, script_name: str, script_text: str, n_sheets: int) -> str:
    name, notes = PAGES[page]
    return (
        f"Publishing Page: {name} ({page.upper()}). The watermark must read exactly this Page name.\n"
        f"Page caption/style notes: {notes}\n"
        f"Contact sheets attached: {n_sheets} (in order, sheet 1 first).\n\n"
        f"Script / post markdown ({script_name}):\n<script>\n{script_text}\n</script>\n\n"
        "Review the sheets against the rubric and return the JSON verdict."
    )


def build_request(model: str, effort: str, images: list[str], user_text: str) -> dict:
    content = []
    for i, b64 in enumerate(images, 1):
        content.append({"type": "text", "text": f"Contact sheet {i}:"})
        content.append({"type": "image",
                        "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}})
    content.append({"type": "text", "text": user_text})
    return dict(
        model=model,
        max_tokens=MAX_TOKENS,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=[{"type": "text", "text": SYSTEM_RUBRIC, "cache_control": {"type": "ephemeral"}}],
        output_config={"effort": effort,
                       "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": content}],
    )


class QCError(Exception):
    """Short, user-facing failure (no request dumps)."""


def parse_response(response) -> dict:
    """Check stop_reason, then parse and validate the structured JSON."""
    stop = getattr(response, "stop_reason", None)
    if stop == "refusal":
        cat = getattr(getattr(response, "stop_details", None), "category", None)
        raise QCError(f"Model refused the request (category: {cat or 'unknown'}), fallback chain included.")
    if stop == "max_tokens":
        raise QCError("Response hit max_tokens before the JSON finished; rerun with fewer sheets.")
    text = next((b.text for b in response.content if getattr(b, "type", None) == "text"), None)
    if text is None:
        raise QCError(f"No text block in response (stop_reason={stop}).")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise QCError(f"Response was not valid JSON: {e.msg}") from None
    if data.get("verdict") not in ("PASS", "FIX") or not isinstance(data.get("issues"), list):
        raise QCError("Response JSON missing verdict/issues.")
    for it in data["issues"]:
        if it.get("category") not in CATEGORIES or it.get("severity") not in ("blocker", "minor"):
            raise QCError("Response JSON has an issue with an unknown category/severity.")
    # Enforce the verdict rule locally too.
    if any(it["severity"] == "blocker" for it in data["issues"]):
        data["verdict"] = "FIX"
    return data


def served_by(response) -> str:
    fb = any(getattr(e, "type", None) == "fallback_message"
             for e in (getattr(getattr(response, "usage", None), "iterations", None) or []))
    model = getattr(response, "model", "?")
    return f"{model} (fallback)" if fb else str(model)


def render_markdown(data: dict, meta: dict) -> str:
    lines = [f"# Vision QC: {meta['stem']}", "",
             f"- Page: {meta['page']}  ",
             f"- Sheets: {', '.join(meta['sheets'])}  ",
             f"- Script: {meta['script']}  ",
             f"- Model: {meta['model']} (effort {meta['effort']})  ",
             f"- Cost: ${meta['usd']:.4f}", "",
             f"## Verdict: {data['verdict']}", "", data.get("summary", ""), ""]
    if not data["issues"]:
        lines.append("No issues reported.")
    else:
        lines += ["| # | Sheet | Cell/time | Category | Severity | Description | Suggested fix |",
                  "|---|---|---|---|---|---|---|"]
        for i, it in enumerate(data["issues"], 1):
            cells = [str(i), str(it["sheet_index"]), it["cell_or_time"], it["category"],
                     it["severity"], it["description"], it["suggested_fix"]]
            lines.append("| " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in cells) + " |")
    lines += ["", "_Pre-screen from sampled stills only; audio, sync and motion still need the human QC pass._", ""]
    return "\n".join(lines)


def make_client():
    import anthropic
    return anthropic.Anthropic()


def call_api(client, request: dict):
    """Call the API, mapping SDK errors to short QCError messages."""
    import anthropic
    try:
        return client.beta.messages.create(**request)
    except anthropic.AuthenticationError:
        raise QCError(NO_CREDS_MSG) from None
    except anthropic.PermissionDeniedError:
        raise QCError("Credentials lack permission for this model/feature.") from None
    except anthropic.NotFoundError:
        raise QCError(f"Model or endpoint not found: {request.get('model')}") from None
    except anthropic.RateLimitError:
        raise QCError("Rate limited by the Claude API; retry later.") from None
    except anthropic.BadRequestError as e:
        raise QCError(f"Bad request: {e.message}") from None
    except anthropic.APIStatusError as e:
        raise QCError(f"Claude API error (HTTP {e.status_code}).") from None
    except anthropic.APIConnectionError:
        raise QCError("Network error reaching the Claude API.") from None
    except TypeError as e:
        if "authentication method" in str(e):
            raise QCError(NO_CREDS_MSG) from None
        raise


def main(argv=None, client_factory=make_client) -> int:
    ap = argparse.ArgumentParser(description="Claude vision pre-screen QC of reel contact sheets.")
    ap.add_argument("--sheet", action="append", required=True, help="contact sheet JPG (repeatable, in order)")
    ap.add_argument("--script", required=True, help="script or <keyword>.post.md")
    ap.add_argument("--page", required=True, choices=sorted(PAGES))
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-usd", type=float, default=0.50)
    args = ap.parse_args(argv)

    sheets = [Path(s) for s in args.sheet]
    for s in sheets + [Path(args.script)]:
        if not s.is_file():
            print(f"ERROR: file not found: {s}", file=sys.stderr)
            return 2
    script_text = Path(args.script).read_text(encoding="utf-8")

    images, sizes = [], []
    for s in sheets:
        b64, w, h = prepare_image(s)
        images.append(b64)
        sizes.append((w, h))
    user_text = build_user_text(args.page, Path(args.script).name, script_text, len(sheets))
    est_in = estimate_tokens(sizes, user_text)
    est_usd = estimate_usd(est_in)

    for s, (w, h) in zip(sheets, sizes):
        print(f"sheet {s.name}: {w}x{h} -> ~{int(w * h / 750)} tokens")
    print(f"estimated input tokens: ~{est_in}; est. output {EST_OUTPUT_TOKENS}")
    print(f"estimated cost: ${est_usd:.4f} (at ${PRICE_IN_PER_MTOK:g}/${PRICE_OUT_PER_MTOK:g} per MTok, "
          f"max output {MAX_TOKENS} -> worst case ${estimate_usd(est_in, MAX_TOKENS):.4f})")
    if args.dry_run:
        print("dry run: no API call made")
        return 0
    if est_usd > args.max_usd:
        print(f"ERROR: estimate ${est_usd:.4f} exceeds --max-usd {args.max_usd:.2f}; not calling the API.",
              file=sys.stderr)
        return 3

    load_env()
    request = build_request(args.model, args.effort, images, user_text)
    try:
        client = client_factory()
        response = call_api(client, request)
        data = parse_response(response)
    except QCError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    usage = response.usage
    usd = actual_usd(usage)
    out_dir = Path(args.out_dir) if args.out_dir else sheets[0].resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.script).name
    for suf in (".post.md", ".md"):
        if stem.endswith(suf):
            stem = stem[: -len(suf)]
            break
    meta = {"stem": stem, "page": args.page, "sheets": [s.name for s in sheets],
            "script": Path(args.script).name, "model": served_by(response),
            "effort": args.effort, "usd": usd}
    md_path = out_dir / f"{stem} vision-qc.md"
    json_path = out_dir / f"{stem} vision-qc.json"
    md_path.write_text(render_markdown(data, meta), encoding="utf-8")
    json_path.write_text(json.dumps({"meta": meta, **data}, indent=2, ensure_ascii=False), encoding="utf-8")

    blockers = sum(1 for i in data["issues"] if i["severity"] == "blocker")
    minors = len(data["issues"]) - blockers
    print(f"VERDICT: {data['verdict']}  (blockers {blockers}, minor {minors})")
    print(f"usage: input {getattr(usage, 'input_tokens', 0)}, output {getattr(usage, 'output_tokens', 0)}, "
          f"cache read {getattr(usage, 'cache_read_input_tokens', 0) or 0}, "
          f"cache write {getattr(usage, 'cache_creation_input_tokens', 0) or 0}; cost ${usd:.4f}")
    print(f"model: {meta['model']}")
    print(f"wrote: {md_path}\nwrote: {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
