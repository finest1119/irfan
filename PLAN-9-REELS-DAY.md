# Plan: 9 reels/day (Irfan target, 2 Dec 2026)

Target per day: **ED 5, WJH 2, KBD 1, DBT 1** + auto YouTube Shorts for ED and WJH. Machines: Mac (M2 Pro), Dell G15, Asus ROG (both RTX 4 GB VRAM), RunPod (community only, per Irfan).

## Proposed allocation
| Machine | Reels/day | Notes |
|---|---|---|
| RunPod community (4090) | ED ×2 | EEVEE ~1 s/frame → ~2,000-frame reel ≈ 35–45 min on 1 GPU; ~$1–2/reel. Community pods often fail (no SSH/capacity, 1 Dec) → retry loop + daily cap. Irfan asked for 1; recommend 2 to close the ED gap. |
| Mac | WJH ×2 + ED ×1 | EEVEE 2.5–8 s/frame → 2–5 h per reel. Also chief QC, YouTube uploader, comments. Tight; fallback = move ED to RunPod. |
| Asus | ED ×2 | Speed to be benchmarked (4 GB VRAM). |
| Dell | KBD ×1 + DBT ×1 | Speed to be benchmarked. |

## Real bottlenecks (not rendering)
1. **Pre-production:** 9 new Blender worlds/day (facts, script, shot list, build, animatic). Only possible with the anim_lib modules + asset stock + Codex building. Claude only directs/QC (token budget).
2. **Quality bar:** Irfan paused all Pages until animation matches ME. Scale only after the Animation SOP passes (pool-pop test reel).
3. **YouTube quota:** an upload costs 1,600 units; default 10,000/day → max ~6 uploads/day. 7 Shorts/day (ED 5 + WJH 2) needs the quota increase (form pending at Google).
4. **FB slots:** ED 5/day fits the AGENTS.md 5-slot ramp (≥2.5 h apart). WJH 2/day (currently 3 slots: pick 2).
5. **Disk:** Mac 45 GB free; frames must be deleted after the FB copy is verified.

## Ramp
- **Phase 0 (this week):** Animation SOP steps 1–4 + pool-pop reel. Codex runs the same 100-frame benchmark on Mac/Dell/Asus/RunPod to get real s/frame.
- **Phase 1 (after Irfan approves quality) — Irfan 2 Dec:** 7/day = ED 4 (RunPod 2 + Asus 2), WJH 1 (Mac), KBD 1 + DBT 1 (Dell).
- **Phase 2 — Irfan 2 Dec:** 9/day = ED 5 (RunPod 2, Asus 2, Mac 1), WJH 2 (Mac), KBD 1 + DBT 1 (Dell). Same as the original target.
- **Phase 3:** the original target (= Phase 2), held steady + YouTube quota approved. Move to the next phase only after ~3 days of on-time delivery that passes QC.
- **RunPod: 2 ED/day approved by Irfan (community only).**

## Division of labour
Codex (big quota): builds, renders, RunPod orchestration, QC scripts, thumbnails, post.md, booking, YouTube uploader. Claude (Sonnet/Opus, thin): topic/facts/script, storyboard + animatic gate review, final QC sheet, reports. Never-idle rule + watchdog re-enabled at Phase 1.
