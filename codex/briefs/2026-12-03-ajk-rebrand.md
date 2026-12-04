# Brief: rebrand KBD → Anak Jati Kedah (AJK) and set up its production bible (Codex, Mac)

**Irfan's decision (3 Dec 2026, chat):**
- Rename the Page **Kita Buat Dia (KBD, ID 1501607803030816, `.env.page5`)** to **Anak Jati Kedah**, short form **AJK**.
- Keep **Bar the Builder**, but Bar is now a man who loves working outside his house: gardening, a vegetable plot, raising chickens/ducks (livestock), small-farmer jobs and outdoor DIY in the yard. Everything happens in the laman, around the house or in the kebun.
- **Visual style: follow Agro Buff exactly** (research/agro-buff/KAJIAN.md): stylised cartoon 3D with flat/stepped shading and outlines, rounded green hills, timber house, cross-section cutaways, small character for scale, bright daylight palette.
- **Script, storytelling and speaking style: follow Agro Buff.** That means fast, casual Malaysian BM to "korang", a conditional-promise hook ("Kalau korang…"), the build within 3 s, the working result by ~8 s, then problem → cause → fix chains, and a close on what the household gains. For AJK this **replaces** our house no-question/Tapi-Jadi-only script rules (Irfan's call). Keep: no CTA in the voice, the engagement question in the Page comment, length 40–150 s (Agro Buff runs ~2–2.5 min, so aim ~100–140 s).
- **Projects are our own**, suitable for a Malaysian home yard. Never copy Agro Buff's topics, scenes, characters, wording or assets. Study only.

**Rules:** Never open, print or commit secrets/.env files; use env filenames only. Never print tokens or URLs with tokens. No posting of reels in this brief.

## Part 1 · Page details (do what the API allows)
Use the Page token from `.env.page5` via the repo's Graph helper pattern (as scratchpad ed_fb.py does for ED: import tools/fb_schedule_reel as F, override F.TOKEN/F.PAGE from dotenv_values('.env.page5'), assert PAGE == '1501607803030816').
1. Read current state (read-only): name, username, about/description, category, picture, cover. Save to page5/STATE-BEFORE-AJK.md (no secrets).
2. Design the assets in our own style, matching the AJK look:
   - **Avatar** 1080×1080: Bar's face/hat silhouette or a sprout + chicken mark, legible at 40 px. Text "AJK" optional.
   - **Cover** 1640×624 (mobile safe centre): Bar in his yard with a vegetable bed, a chicken coop, a toolbox, and "Anak Jati Kedah".
   - Render them in Blender in the new style (or tools/gen_image.py if quicker, Codex-first). Save in branding/ajk/.
3. Via Graph: update **about/description** to: "Bar buat projek laman, kebun, ternak ayam & itik, dan DIY luar rumah. Ilustrasi 3D." Upload the **profile picture** and **cover photo**. Verify each by read-back.
4. Try the **name change** via Graph (`name` field). Facebook usually refuses this for Pages. If refused, don't work around it. Write the exact manual steps in the report (Settings → Page setup → Name → "Anak Jati Kedah" → Review → confirm with password). The chief or Irfan does it in his Chrome. Do the same for the **username** (suggest available handles: @anakjatikedah, @anakjatikedah.my, @ajk.laman), with the manual steps.
5. Update repo records (no secrets): AGENTS.md Pages table row (KBD → AJK, watermark "Anak Jati Kedah", Dell, `.env.page5`, windows 09:00–13:00 / 18:30–21:00 MYT, target 2/day once live). Also the KBD mentions in AGENTS.md Stories bullets: replace the KBD-specific style with an **AJK bullet** summarising the above. Update page4/PAGES-CREATED.md and DASHBOARD-UPDATE.md if they list KBD. Add a branding/THUMBNAIL-STYLE.md AJK section (Agro Buff-like cover: bright cartoon frame, short BM hook, yellow/white bold text).

## Part 2 · AJK production bible
Write `codex/AJK-STYLE.md` (≤150 lines), the AJK equivalent of codex/ME-GATE.md, so builds land close first time:
- **Look recipe in Blender** (EEVEE): toon/stepped shading (Shader-to-RGB + ColorRamp constant), Freestyle or inverted-hull outlines, flat-sky gradient + simple cloud cards, low-poly rounded props, the palette (pull hex values from the Agro Buff frames you saved), lighting, render settings, fps 30, 1080×1920. Build a reusable `pipeline/quality/ajk_kit.py` (sky, toon material factory, outline, camera helper, watermark plate "Anak Jati Kedah" + "Ilustrasi 3D") and test-render 3 stills: yard wide, cutaway (e.g. a chicken-coop drinker cross-section), close-up with Bar.
- **Bar v4**: the existing Bar model restyled into the toon look, in farmer/yard clothes (topi, kemeja lusuh, seluar kerja, but getah). Same silhouette.
- **Script template** (BM, our own words) from KAJIAN.md's formula, plus an **example script for pilot 1**.
- **Storyboard template**: 12–16 shots, camera moves like Agro Buff (wide yard → push into the object in ≤3 s, cross-sections, pull back to name the part).
- **Captions**: Agro Buff-style short BM phrases, white with a highlighted key word, lower-middle.
- **Gates**: G0 = Agro Buff frames as the look benchmark (kept private), then G1–G4 + QC as ME-GATE but judged against this style. The chief checks at G2 and final. WhatsApp review via `wa_send_reel.py --review` before booking.
- **Topic backlog**: 20 AJK projects (yard, kebun, chickens, ducks, goats/kambing optional, fish in a tong, compost, rainwater, shade net, DIY coop, egg incubator, irrigation, etc.), each with the hook line, the core mechanism to verify (one reputable source), and a Shopee product category for an affiliate link later.
- **Pilot 1 recommendation**: pick the strongest from the backlog (e.g. a DIY chicken coop that stays dry in the monsoon, or an auto-waterer for ducks) and write its script + 12-shot storyboard.

## Report
Overwrite `codex/briefs/2026-12-03-ajk-rebrand.REPORT.md` (≤40 lines): what changed on Facebook (verified), what needs a manual step (exact clicks), links to the 3 test stills + avatar + cover, AJK-STYLE.md, the pilot-1 pick. Add CODEX-LOG.md rows (MYT). No commit. Stop.
