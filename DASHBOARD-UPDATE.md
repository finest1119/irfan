# Updating the posting-status dashboard

Dashboard: https://claude.ai/artifact/WmZyrmitcETcMDhMMhaAww ("Status Posting Page")
Rows live in the collection `data/status/posts`. There is one document per video, and `doc_id` is the row id
(e.g. `wjh-2026-11-26-2`, `sme-build-01`). Only editors can write rows, and anyone who can open the dashboard can read them.

**Rule:** write a row only when its status changes. Going from "scheduled" to "posted" happens automatically:
the page shows "posted (on schedule)" once `post_time_myt` has passed. All values are in English (since 25 Nov);
never write the old Malay values. Never touch `files/`, `dash/` or `datasets/`.

## Change an existing row (pin the version)
1. `ArtifactData {action:"get", url, collection:"data/status/posts", doc_id:"wjh-2026-11-27-1"}`, which gives you `version`.
2. `ArtifactData {action:"update", url, collection:"data/status/posts", doc_id:"wjh-2026-11-27-1", if_version:<version>,
   data:{status:"building", topic:"...", updated_at:"2026-11-26 14:05"}}`. Send only the fields that changed, plus `updated_at`.

## Add a new video
`ArtifactData {action:"set", url, collection:"data/status/posts", doc_id:"wjh-2026-11-28-1", data:{...all fields}}` (no if_version).
Keep the existing `kbd` storage prefix for Anak Jati Kedah (AJK), including its agent document. Preserve historical row IDs.
Id pattern: `<wjh|sme|ed|dbt|kbd>-<calendar day YYYY-MM-DD>-<slot n>`.

## Fields
- `page`: "What Just Happened" | "Self-Made Engineer" | "Everyday Decoded" | "Di Belakang Tabir" | "Anak Jati Kedah"
- `slot`: e.g. "Thu 26 #2" · `topic` · `note` (short, in English, no personal data). A row with no topic yet uses `topic:"(not chosen yet)"`
- `post_time_myt`: "YYYY-MM-DD HH:MM" in Malaysia time (UTC+8), or "" when there is no date yet
- `status`: "planned" | "research/script" | "building" | "QC" | "scheduled" | "posted" | "failed"
- `story`: "not yet" | "shared" · `comment`: "not yet" | "commented"
- `reel_url`: https only, `https://www.facebook.com/reel/<video_id>`. You can fill it when you schedule a video:
  the link only shows once the row counts as posted.
- `updated_at`: "YYYY-MM-DD HH:MM" MYT

Update `story` and `comment` when they are done (same update call). Never write tokens, .env values or emails.

## Agent status ("Agents now" section)
Each agent keeps one document in `data/status/agents`: `wjh`, `sme`, `ed`, `dbt`, `kbd`, `chief`. Write ONLY your own.

**Irfan watches the dashboard all day (30 Nov 2026): it must always be current.** The Mac task `dashboard-sync` re-syncs every 30 min from the logs and Facebook read-back.

**Rule:** update only when your task changes: you start a task, finish it, or get blocked/start waiting.
Never update continuously or for progress ticks (saves tokens). A "working" doc older than 3 h shows as "stale".

1. `ArtifactData {action:"get", url, collection:"data/status/agents", doc_id:"sme"}`, which gives you `version`.
2. `ArtifactData {action:"update", url, collection:"data/status/agents", doc_id:"sme", if_version:<version>,
   data:{activity:"Dell rendering Build #2 full video", state:"working", eta:"~15:00 MYT", updated_at:"2026-11-26 13:40"}}`.
   If the write fails on version, get again and redo it.

Fields you update:
- `activity`: one short English sentence (e.g. "Rendering Build #1 — 1,400/2,571 frames")
- `state`: "rendering" (a render job is running) | "working" (any other work) | "waiting" | "idle" | "blocked" | "paused" (Irfan 30 Nov 2026)
- `eta`: short text like "~12:30 MYT", or "" when none
- `updated_at`: "YYYY-MM-DD HH:MM" MYT (always set it)

Leave `agent`, `page`, `machine` as they are. No tokens, paths with secrets, or personal data in `activity`.
