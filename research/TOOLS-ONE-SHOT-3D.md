# Faster production for one-shot 3D explainer reels: tools research

Researched 30 Nov 2026 (MYT). The goal is to match Mildly Elsewhere (ME)-style one-take 3D explainers, 60–90 s and 9:16, without our 5 h Cycles render per reel.

**Evidence tags**
- **[P]** Primary: a vendor or platform page I fetched, or something I observed directly.
- **[S]** Secondary: a third-party blog, an aggregator or a search snippet.
- **[I]** Inferred: my own reasoning or arithmetic.

Most prices are [S]. They come from resellers and change monthly, so re-check them before spending.

---

## 1. What ME and similar pages actually use

| Finding | Tag | Source |
|---|---|---|
| ME's tools (Blender, AI video or other) **can't be determined from public sources**. I found no interview, Reddit thread or job post. Our own frame study reached the same conclusion: "penggunaan AI … tidak dapat ditentukan". | P | `research/mildly-elsewhere-13/KAJIAN.md`; searches returned nothing |
| ME's YouTube channel **joined 9 Sep 2026** and has **190 videos, 116K subscribers and 234M views**, plus 8–13 min long-form videos. That is about 2.3 uploads a day. Some may be backlog re-uploads from TikTok or FB. | P (observed) / I (rate) | youtube.com/@MildlyElsewhere/about |
| The dry-dock Short (15.9M views, 15 Nov 2026) says "This 3D animation is a simplified picture…". Its "How this was made" panel shows only "Auto-dubbed", with **no altered/synthetic disclosure**. That is weak evidence either way, because stylised content needn't be labelled. | P (observed) | youtube.com/watch?v=2nU7GyV7rhU |
| The "how to make viral 3D animation" tutorial genre shows **Claude script + Seedance 2.0** recreating the "Fern" 3D documentary style (12 Jul 2026). | P | youtube.com/watch?v=2PYfV90AQFo (description) |
| **3D previs → AI render** is now an established method. A rough 3D animation is fed as a motion reference into Kling 4.0 or Seedance 2.5 to "lock in exact camera trajectories, object speeds, and staging". | P | youtube.com/watch?v=ZuAWE_1uCAI (description) |
| ByteDance has an official **Dreamina "Clay Renderer" Blender plugin**. It renders a clay video of the Blender scene and uploads it to Dreamina in one click, where Seedance 2.5 uses it as a reference. | S (a competitor's blog, 24 Nov 2026) | intangible.ai/blog/blender-seedance-vs-intangible |
| Flick's workflow: block the shot in Blender, then restyle the first frame with an image model, then run Seedance Omni Reference with the styled frame as the start frame and the Blender clip as the video reference. It says Kling O3 "follows Blender motion references well". | S | flick.art/blog/blender-ai-filmmaking |
| **Blockout** is an open-source previs app (Apache-2.0) for Mac and Windows. It exports a reference video, a depth pass, stills and a prompt for Seedance, Veo, Kling, LTX and Wan. | P | github.com/wassermanproductions/blockout |
| Faceless documentary channels use single long **Kling V3 Pro** takes ("one-take 45-second explainers") in place of stitched 8 s clips. | S | versely.studio/blog/faceless-documentary-channel-ai-workflow-2026 |

**[I] Conclusion.** It is plausible, though unproven, that the high-volume look-alike pages use one of two methods. One is AI video models with frame chaining or long single passes. The other is a 3D layout rendered by AI. Both are now publicly taught, and either makes 2+ reels a day per creator practical. Team sizes are unknown, so hand-rendering can't be ruled out. Nothing I found concerns those specific pages or ME.

---

## 2. Tool landscape (state at Nov 2026)

### 2a. AI video models

| Model | Single pass | Continuity tools | Motion/camera from our 3D | Price (720p / 1080p per s) | Notes |
|---|---|---|---|---|---|
| **Kling 4.0** (launched 15 Oct 2026, API from 21 Oct) [S] | **3–30 s**; `aspect_ratio` includes **9:16** [P] | **One fal call accepts all of these together** [P]: `start_image_url`, up to 8 `middle_image_urls`, `end_image_url`, and up to 5 `video_urls` (each 3–30 s, 30 s total) | Reference-to-video with `@Video1` [P]; video-edit takes a 3–30 s source [S] | **fal** [P]: without video $0.157 / $0.235. With a reference video, $0.094 / $0.141 per *billable* s, where billable = input + output (min 2× output). That makes a 30 s output with a 30 s reference **$5.64 / $8.46**, or ≈ $0.19 / $0.28 per output s. Segmind is higher, $0.266 / $0.398 [S]. | fal.ai/models/kling/v4/reference-to-video/llms.txt [P]; kling.ai/blog/kling-4-vs-3 [P]; blog.segmind.com [S] |
| Kling 3.0 / O3 Omni | 3–15 s [S] | Start + end frame (`image_tail`); multi-shot [S] | Omni reference video 3–10 s, "base" (edit) or "feature" (camera/style) mode [S] | About $0.084–0.168 [S] | replicate.com/kwaivgi/kling-v3-omni-video |
| **Seedance 2.5** (ByteDance, Jul 2026) [S] | **4–30 s**, **480p/720p only** [S]. 9:16 not confirmed in what I read. API reportedly pre-release, so Dreamina UI only [S] | First/last frame; up to 50 references (10 videos) [S] | Clay video as reference; official Blender plugin [S] | fal about $0.473 at 720p [S]. Dreamina Basic is $15/mo for 1,575 credits at 37 credits/s ≈ **42 s/month ≈ $0.35/s** at renewal [P page + I] | fal.ai/learn/devs/seedance-2-5-vs-seedance-2-0; dreamina.capcut.com pricing |
| Seedance 2.0 (Feb 2026) | 4–15 s, up to 4K [S] | First/last frame; 12 references [S] | `@Video` camera-move replication [S] | fal $0.303 / $0.682 [S] | One 10 s generation takes 3–5 min [S] |
| **Gemini Omni 1.2 Flash** (Google, GA 5 Nov 2026) | 3–15 s [P]. 9:16 not stated (only "switch aspect ratio") [P] | First/last keyframe interpolation; clip extension; reference images; motion clips ≤3 s [P] | Weak (only a 3 s motion reference) | **$0.07 at 720p** [P]; drafts at 360p/720p, then upscale to 1080p/4K [P] | SynthID watermark [P]. blog.google … introducing-gemini-omni-1-2-flash |
| Veo 3.1 | — | — | — | — | **Gemini API preview shut down** [P, aistudio.google.com/docs/video]. Vertex still extends 1–30 s Veo videos [S, snippet of docs.cloud.google.com extend-a-veo-video]. Treat the old $0.40/s quotes as stale. |
| Runway Aleph 2.0 (video-to-video restyle) | Up to 30 s at 1080p [S] | Keeps the source's camera move and timing [S] | Restyle our clay or EEVEE render | About $0.28/s (28 credits/s) [S] | A Runway help-page snippet lists 5 s at 15 credits/s (older Aleph) [S]. Conflicting. |
| Luma Ray 3.2 Modify | 5/10 s outputs [S] | Up to 64 keyframes [S] | V2V restyle preserving motion [S] | 5 s costs 180–720 credits [S] | Clip length is the limiting factor |
| Sora 2 | — | — | — | — | Reportedly the app ended in Apr 2026 and the API on 24 Sep 2026 [S, a single blog: pranavarya.com]. Do not plan on it. |
| Wan 2.2 (open, local) | — | VACE/Fun Control takes depth and pose video [S] | Yes | Free | Needs **≥5–6 GB VRAM at Q4** [S], with 24 GB suggested [S]. **Our 4 GB RTX laptops can't run it.** The M2 Pro is untested. |
| Higgsfield, OpenArt (aggregators), Kling's own app | See **Pricing re-check** at the end of this file | | | | |
| Hailuo/MiniMax, Genie, LTX | Not researched this pass | | | | |

### 2b. Chaining a 60–90 s "one take" [S/I]

- **Last-frame seeding.** Extract the final frame and use it as the next clip's first frame, so the seam is a shared real frame (fxi.studio/tutorials/frame-chaining-ai-video [S]).
  - Drift (colour, scale, detail) accumulates with each segment, and boundary-only methods "know" nothing about camera travel (invideo FAQ [S]).
- **Segment counts for 80 s [I].**
  - Kling 4.0 or Seedance 2.5 at 30 s: **3 segments, 2 seams**.
  - Seedance 2.0, Kling 3.0 or Omni Flash at 15 s: **6 segments, 5 seams**.
- **Hiding seams [I].** Put seams where ME's grammar already gives cover: a camera passing *through* a wall, pipe or ground, a whip, or a scale jump into an x-ray.
  - Our Blender layout already plans these. A depth or clay reference keeps camera speed continuous across a seam.
- **Prompting [S].** Seedance executes "a single clear move far better than a stacked combo". So the camera path should come from the 3D reference, not from the text.

### 2c. Factual and mechanism accuracy [I, consistent with S]

- Text-to-video and keyframe-only chaining invent mechanics: wrong valve directions, water flowing uphill, gears that don't mesh, and garbled labels.
  - Even Google notes accurate text rendering is "an open problem" (implicator.ai on Omni 1.1 [S]).
- **Only a 3D layout used as a motion reference (or V2V restyle) holds the mechanism.** Our Blender scene stays the source of truth.
- **Labels, numbers and captions must stay in our compositing pass**, never in AI pixels.
- Every AI segment then needs a beat-by-beat mechanism check against the storyboard. This is a new QC step.

### 2d. 3D-side accelerators

| Tool | Use for us | Status |
|---|---|---|
| World Labs Marble | Generate static environments and export splats/GLB to Blender. HQ mesh costs $2.80 over the API. Commercial rights on Pro (about $35/mo) [S] | Possible environment shortcut. Static only [S]. |
| Tripo / Meshy / Hunyuan3D | Image-to-3D props | Tripo: commercial use for assets made during the subscription [S, vendor]. **The Hunyuan3D 2.1 community licence excludes the EU, UK and South Korea** [S]. Whether that matters for our UK audience is my inference, so check before use [I]. Mesh quality untested. |
| Unreal Engine 5 | Real-time final pixels | On Mac, **Lumen is software ray tracing only** (lower quality) [S, Epic blog snippet]. 4 GB laptops are unsuitable [I]. Learning cost is high. Not recommended now. |
| Topaz Video (upscale/interpolation) | 720p AI output → 1080×1920 | About $299/yr or $39–59/mo; M1+/16 GB minimum [S] |
| BlenderKit, Poly Haven, KitBash3D, Fab licence, C4D/Redshift/Octane, Houdini, Spline, Rodin | — | Not researched this pass |

---

## 3. Platform policy and labelling (2026)

| Platform | Rule | Tag | Source |
|---|---|---|---|
| YouTube | The Jul 2026 clarification has 3 demonetised buckets. One is "Generic or Repetitive": "AI-generated content made with generic or unoriginal templates giving the impression of mass production", including "characters … put in the same situation over and over". **Judged at channel level**, AI or not. | S | tubefilter.com 2026/07/13; techcrunch 2026/07/20 |
| YouTube | Disclosure is required for realistic AI content. Since May 2026, auto-detection labels "significant photorealistic AI use". Stylised or animated content gets a description-only label. YouTube says the label does **not** affect recommendations or monetisation. | S | support.google.com/youtube/answer/14328491; blog.youtube (27 May 2026) |
| Meta | An AI-info label may be required for photorealistic video. A "cartoon-style" landscape does not need one. There "may be penalties" for missing labels. | S (help-page snippet) | meta.com/help/artificial-intelligence/1783222608822690 |
| Meta | The unoriginal-content crackdown (Jul 2025) targets reuse of others' work. "Original" means "filmed or produced directly by a creator". Duplicates are deprioritised. No AI-specific ban was found. | S | tubefilter 2025/07/15, 2026/03/14 |

**[I] Our risk.**
- Labelling is already handled: we set `is_ai_generated=true` on every FB upload.
- The real risk is **template sameness** at 3–5 reels a day per Page: the same rig, the same "hole becomes X" formula and the same voice.
  - YouTube's channel-level review is the exposure.
  - Mitigations: our per-Page research, distinct mechanisms, the rotation of story structures and voices we already run, and AI as the renderer rather than the author.
- A switch to photorealistic AI pixels will trigger YouTube's prominent overlay label on Shorts. Stylised looks are labelled more quietly.

**Licences [S].**
- Kling: paid plans grant commercial use. Free output is non-commercial and watermarked.
- Gemini Omni: GA "for your production needs", with a SynthID watermark.
- Seedance/Dreamina: commercial terms weren't found. **Verify before use.**

---

## 4. Recommendation

### Pipeline A (primary): Blender layout → AI render ("clay-to-final")

1. **Script, storyboard and mechanism** stay as now. The Blender Python scene builds the geometry, mechanism animation and the **one continuous camera**, with seams planned at pass-through or whip moments.
2. **Fast reference render.** Render Workbench or EEVEE clay plus a depth pass at 1080×1920 (or 720×1280). Est. 10–40 min on the M2 Pro, versus 5 h for Cycles [I]. The 4 GB laptops can do this too.
3. **Style keyframe.** Restyle the first frame of each segment from our hero frame using `tools/gen_image.py`.
4. **Generate with Kling 4.0 reference-to-video on fal**, `aspect_ratio: "9:16"`.
   - Inputs: `video_urls=[clay segment]`, `start_image_url` = styled still (for segment 2 onward, the previous segment's real last frame), optional `end_image_url` or `middle_image_urls` from styled Blender frames.
   - The fal schema confirms all of these inputs can go in one call [P]. *Whether Kling actually follows a 30 s clay reference's camera path closely is **untested**.* The guides I found recommend 3–8 s single-move references [S], so this is **pilot gate #1**.
   - Fallback: shorter 10–15 s segments (5–8 seams), or Seedance 2.5 via Dreamina + Clay Renderer. Dreamina is a manual UI, not an API.
   - That is 3 segments (30 + 30 + 20 s) for 80 s.
5. **Finish.** Upscale with Topaz if the output is 720p, then use our existing compositor for narration, captions, labels, the watermark, the HEVC FB copy and `qc_v2`/`qc_full`.

**Cost [I, from fal rates [P]; ×2 retry multiplier is an assumption; no native audio].** Kling's billable seconds are 2× output when the reference length equals the output length.

| Model | Per 80 s pass | Per reel (×2 retries) |
|---|---|---|
| Kling 4.0 with reference video, 720p (+ Topaz) | $15 | **≈ $30** |
| Kling 4.0 with reference video, 1080p | $23 | **≈ $45** |
| Seedance 2.5, 720p (Dreamina/fal) | $28–38 | **≈ $56–76**, plus upscale |

> **Re-check (30 Nov):** the $30–45 figures above are arithmetically right for fal at 80 s × 2 tries. At **90 s × 2.5 tries** the same fal rates give **≈ $42 (720p) / $63 (1080p)** per reel, and **≈ $11–17k/month** at 270 reels. Cheaper routes exist (Higgsfield API, Kling's own app); see **Pricing re-check** at the end of this file.

**Cadence check [I].** About 9 reels a day across WJH, SME and ED at $30–45 each is **≈ $270–400/day (≈ $8–12k/month)**. Pipeline A should therefore go first to the Pages and reels that earn the most, or to the mechanism beats only. Simple beats would stay on EEVEE.

**Time [I].** About 1–2 h layout, 0.5 h reference render, 0.5–1.5 h generation and review, and 0.5 h compositing and QC: **≈ 3–4 h of wall time, mostly parallel**. The Kling and fal route can be scripted from Python on any of our machines. The Dreamina route can't.

### Pipeline B (cheap/volume): AI keyframes → first/last-frame chaining

1. Generate 6–10 keyframe stills for the beats, using style references.
2. Interpolate them with **Kling 4.0** (`start`/`middle`/`end` images, no video, 30 s) or **Gemini Omni 1.2 Flash** (15 s; 9:16 unconfirmed).
3. **Cost** [I, same ×2 assumption]:

   | Model | Per 80 s pass | Per reel |
   |---|---|---|
   | Omni, 720p | $5.60 | **≈ $11** |
   | Kling 4.0, 720p | $12.60 | **≈ $25** |
   | Kling 4.0, 1080p | $18.80 | **≈ $38** |

4. **Mechanism risk is high.** Use it only for WJH-style news explainers, establishing or transition shots, or segments with no moving mechanism. Never use it for the core SME, ED or DBT cutaway.

Don't move to UE5 or to local Wan on the current hardware.

### Pilot (≈ $60–80 cap; needs Irfan's go-ahead for any paid account or API key; quote first per AGENTS.md)

The estimate [I] covers four items:
- Kling arm: 30 s at 1080p is $8.46 per try, so about $17 for two tries.
- Dreamina Basic: $15.
- Omni: about $2.
- The winner's full 80 s build: $23–45.

1. **Pick one finished reel** that already has a locked script, narration and Blender scene (for example an ED reel). Keep the audio and captions identical.
2. **Take one 30 s segment containing a mechanism and a pass-through seam.** Render clay + depth plus the styled first frame.
3. **Run three arms on that segment.**
   - (a) Kling 4.0 reference-to-video, 1080p, 9:16, with a 30 s clay `@Video1` and a styled start frame. **Gate #1:** does it track the reference camera path? If not, retry with a 10 s reference.
   - (b) Seedance 2.5 (Dreamina, with clay reference).
   - (c) Gemini Omni 1.2 Flash, first/last frame only (the Pipeline B control).
   - Optional: (d) Runway Aleph or Kling 4.0 video-edit restyle of the EEVEE render.
4. **Score each arm.**
   - Mechanism fidelity beat-by-beat against the storyboard (pass/fail per beat).
   - Camera-path match to the reference.
   - Seam visibility at the joins.
   - Flicker or morphing.
   - Stray AI text.
   - 1080×1920 sharpness after upscale.
   - Phone-size side-by-side against the current Cycles render and an ME reference.
   - Logged $ and wall time.
5. **Build the winner to the full 80 s**, run `qc_v2`, `qc_full` and the full-sheet review, and post it only after Irfan approves. The reel-3d-quality skill currently mandates Cycles, so changing it needs his sign-off.

**Pass criteria [I].**
- Zero mechanism errors.
- No visible seam at phone size.
- Under $75 per reel.
- Under 4 h per reel.
- Judged at least as good as the current Cycles output.

---

## Pricing re-check (Higgsfield / OpenArt / Kling direct)

Re-checked 30 Nov 2026 (MYT). Tags as above: **[P]** page fetched or read in the browser today, **[S]** third-party, **[I]** my arithmetic.

**Assumptions [I].** One reel = **90 s** of Kling 4.0 output (3 × 30 s segments). 1× = 90 generated s; **2.5× = 225 s**; **270 reels/month at 2.5× = 60,750 s/month**. "Ref" = Pipeline A, a clay video reference ≤ output length. "Frames" = Pipeline B, start/middle/end images only. Subscription costs use **renewal (non-promo) prices** unless marked.

### What each platform charges for Kling 4.0

**fal.ai [P]** (fal.ai/models/kling/v4/reference-to-video/llms.txt)
- Frames: $0.157 / $0.235 per s (720p / 1080p).
- Ref: $0.094 / $0.141 per *billable* s, billable = input + output, minimum 2× output. So **$0.188 / $0.282 per output s**.
- One call takes `start_image_url`, `middle_image_urls`, `end_image_url`, `video_urls`, `aspect_ratio: 9:16`, 3–30 s, 720p/1080p/4K. REST API.

**Kling direct API [P]** (kling.ai/dev/pricing, read in the browser)
- Rate per unit: 1.0 / 1.5 units/s (720p / 1080p) without input video. With input video, 0.6 / 0.9 units/s, and billed duration = output × 2 when the input is no longer than the output.
- Packs: $500 for 3,250 units ($0.154/unit); $2,000 for 13,135; $8,000 for 53,640 ($0.149). Each lasts 180 days and gives 20 concurrency.
- Trial pack: $10 for 64 units (−10% on the first buy), 30 days, at most 5 buys. That is enough for the pilot.
- At $0.154/unit: frames $0.154 / $0.231 per s; ref **$0.185 / $0.277 per output s**. This is the same as fal; the $8k pack saves about 3%.

**Higgsfield API [P]** (open.higgsfield.ai/models/kling-video/v4.0/{image,reference}-to-video/playground)
- Pay-per-generation from a prepaid balance; no subscription needed.
- Kling 4.0 image-to-video: **$0.1257 / $0.1879 per output s**.
- Kling 4.0 reference-to-video "with video input": **$0.1544 / $0.2336 per output s**. The page says "per output second" for 720p/1080p; only 4K uses an input + output formula.
- **Not documented on that page:** start/end-frame parameters and 9:16. Higgsfield's web Kling 4.0 has them [P, higgsfield.ai/blog/kling-4-0-on-higgsfield], but check the API schema in the pilot.
- Cheaper Kling versions on the same API [P], all limited to ≤15 s segments:
  - Kling O3 video reference: $0.0945–0.1263/s.
  - Kling 3.0 Motion Control: $0.092–0.119/s.
  - Kling 3.0 Standard: $0.071–0.107/s.
  - Kling 2.5 Turbo: $0.03–0.05/s.

**Higgsfield web subscription [P plans / S+P credits]** (higgsfield.ai/pricing.md)
- Plans:
  - Starter: $19/mo, 270 credits.
  - Plus: $59/mo, 1,200 credits.
  - Ultra 3,000: $129/mo.
  - Ultra 6,000: $250/mo.
  - Ultra 9,000: **$375/mo**.
  - Black-Friday annual prices (ending **1 Dec 00:00 UTC**): Ultra 9,000 at $99/mo, billed $1,188 up front; Plus at $30/mo.
- Kling 4.0 credits per second, from three conflicting readings:
  - 2.5 / 3.75 (720p / 1080p) [S, aliteq.com, read 22 Nov].
  - 2.75 / 4 [P, Higgsfield's own pricing table, 20 Oct].
  - 5 / 7.5 [P, FAQ on the same Higgsfield page].
  - The page warns that cost "may vary with the number of reference inputs". Treat the reference-video cost as a **floor**.
- **No plan makes Kling 4.0 unlimited** [S, a Higgsfield FAQ quoted by openart.ai]. The only "unlimited" Kling offer is **Kling 3.0** on Scale annual (business): 7 days only, 720p ≤15 s or 1080p ≤10 s, one job at a time per member [P].
- Unlimited and free generations work on the web only, not via MCP/CLI [P].
- The pricing page says use is for "personal, human use only… automation tools… prohibited" [P].
- Commercial use is allowed for all users and paid plans remove the watermark [P, Higgsfield help centre "who owns my generations"]. Your content is used for training unless you are on Enterprise [P].

**OpenArt [P plans / P-ish single price]** (openart.ai/pricing; openart.ai/alternatives/openart-vs-higgsfield)
- Plans (monthly price):
  - Starter: $14, 4,000 credits, no commercial use.
  - Plus: $34, 12,000 credits.
  - Pro: $56, 24,000 credits.
  - Wonder: $240, 106,000 credits.
  - Annual prices are $11–24–36–144, but the page's structured data shows different figures.
- OpenArt publishes no per-credit rate for Kling 4.0.
- Its own comparison page prices **Kling 4.0, 5 s at 720p on Pro, at $1.40 (≈ $0.28/s, ≈ 120 credits/s)**. 1080p is not published; I assume ×1.5 (≈ $0.42/s) [I].
- A "Kling 4.0 50% off for Pro/Wonder" promo **ended 30 Nov**. It is unknown whether the $1.40 includes it.
- Kling 4.0 is available: 3–30 s, up to 1080p, ≤10 keyframes (first/last), ≤5 reference videos (≤30 s total), and video edit [P, openart.ai/ai-model/kling-4-0]. 9:16 is not stated.
- There is no unlimited tier.
- Commercial use on Plus and above [P].
- Access is through the web plus MCP/CLI, which spend the same credits. There is no documented REST API.

**Kling's own app [P plans, I credit rate]** (kling.ai/app/membership/membership-plan, read in the browser)
- Plans (renewal monthly / yearly):
  - Standard: $8.80 / $79.20, 660 credits/mo.
  - Pro: $32.56 / $293.04, 3,000 credits/mo.
  - Premier 18K: $181.99 / $1,639.99, 18,000 credits/mo.
  - **Ultra+: $544.99 / $4,902.99, 57,000 credits/mo.**
  - Current promos: −35% for the first 3 months, or −50% for the first year.
- Every paid tier includes 1080p/4K, no watermark, **"Generated content is for commercial use"**, and unlimited queued tasks.
- Kling 4.0 credit cost is not published as a table. The plan cards say **"Kling 4.0 720p as low as $0.035/s" (Pro) / "$0.033/s" (Premier)** [P]. At those cards' credit prices that is **≈ 6 credits/s at 720p**, so **≈ 9 credits/s at 1080p** [I, API ratio 1.5×; matches callirra.com's 6 / 8.9 [S]].
- Reference-video surcharge: assumed **×1.2**, the API's ratio [I]. Older sources quoting 10 / 15 credits/s [S] would make the app costs below about 1.7× higher.
- Kling 4.0 supports Omni Reference (≤5 videos, ≤30 s total), first/last or ≤10 keyframes, 3–30 s, **9:16**, and 720p/1080p/4K [P, kling.ai/quickstart/kling-4-model-user-guide].
- **Web UI only.** The API is the separate pack product above.

### Comparison: Kling 4.0, 90 s reel

**1080p with clay reference (Pipeline A)**

| Route | $/output s | (b) 1 reel, 1× | (c) 1 reel, 2.5× | (d) 270/month at 2.5× | Tag |
|---|---|---|---|---|---|
| fal | 0.282 | $25 | $63 | $17.1k | P / I |
| Kling direct API ($500 pack) | 0.277 | $25 | $62 | $16.8k | P / I |
| **Higgsfield API** | **0.234** | **$21** | **$53** | **$14.2k** | P / I |
| OpenArt Pro (1080p inferred) | ≈0.42 | ≈$38 | ≈$95 | ≈$25k; Wonder holds ≈2.6 reels | S-P / I |
| Higgsfield Ultra 9,000, monthly | 0.16–0.31 (floor) | $14–28 | $35–70 | Caps at ≈11 reels per seat, so 25–51 seats ≈ $9.5–19k | P / S / I |
| Higgsfield Ultra 9,000, BF annual (sale ends 1 Dec) | 0.04–0.08 (floor) | $4–7 | $9–19 | Same seat cap ≈ $2.5–5k plus $30–60k up front. ToS bars automation | P / I |
| **Kling app, Ultra+ yearly renewal** | **≈0.077** | **≈$7** | **≈$17** | ≈ **$4.7k**; one Ultra+ holds ≈23 reels, so needs ≈12 | P / I |
| Kling app, Ultra+ monthly | ≈0.103 | ≈$9 | ≈$23 | ≈$6.3k | P / I |

**Other variants at 2.5× per reel [I]**

| Variant | fal | Kling API | Higgsfield API | Kling app (Ultra+ yearly) |
|---|---|---|---|---|
| 720p + reference (Topaz upscale extra) | $42 | $42 | **$35** | ≈$12 |
| 1080p, frames only | $53 | $52 | **$42** | ≈$15 |
| 720p, frames only | $35 | $35 | **$28** | ≈$10 |

- **Kling O3** video reference via the Higgsfield API, $0.09–0.13/s, is **≈ $21–28/reel at 2.5×**. It is limited to 15 s segments, so 6 segments and 5 seams.
- **Per generated second (a)** is in the first column of the 1080p table. The 720p reference rates are fal $0.188, Kling API $0.185, Higgsfield API $0.154 and Kling app ≈ $0.052.

### Bottom line [I]

1. **The earlier $30–45 was not wrong.** It reproduces from fal's real rates (80 s × 2). At 90 s × 2.5, fal is **$42 (720p) to $63 (1080p)** per reel. No API reseller sells Kling 4.0 much below **$0.13–0.16/s**. Reference-video billing roughly doubles the seconds on fal and Kling direct.
2. **Cheapest automatable route:** the **Higgsfield API**.
   - Reference video: **$35/reel at 720p** or **$53 at 1080p**, about 17–20% under fal and Kling direct.
   - Frames only: $28–42.
   - Before committing, verify that its endpoint accepts a start frame and 9:16.
3. **Cheapest per reel overall:** Kling's own app on Ultra+, **≈ $12–17/reel** at 2.5×. This depends on an inferred credit rate, so confirm it on the Generate button first.
   - It is web-only and manual: about 2,000 generations a month for 270 reels.
   - One Ultra+ plan covers only about 23 reels a month, so 270 reels need ≈ $4.7k/month.
   - It suits a pilot or the few highest-value reels, not 9 a day.
4. **Higgsfield web plans** are cheap per credit but are not viable at our scale.
   - Kling 4.0 is never unlimited there.
   - Credits cap at about 11 reels per Ultra seat.
   - The ToS bars automation.
5. **OpenArt** is the most expensive Kling 4.0 route found. Skip it.
6. **Pilot:** start with the Kling API $10 trial pack (64 units ≈ a 30 s 1080p reference run plus change). Make one Higgsfield API top-up and one Kling app Pro month (promo $24) to read the real credit cost on the Generate button.

---

## Cheaper / unlimited alternatives (re-check 30 Nov)

Re-checked 30 Nov 2026, about 16:00 MYT. The tags are the same as above:
- **[P]** means the page was fetched today.
- **[S]** means search summaries, third-party blogs or vendor marketing.
- **[I]** means my own arithmetic or inference.

Irfan said Kling 4.0 at ≈ $12–17/reel (app) and $35–63/reel (API) is too expensive, so this section looks for options that are much cheaper or genuinely unlimited.

### Assumptions [I]

- **Per reel:** one reel is 90 s. At 2.5× retries that is **225 generated s/reel**. **270 reels/month is 60,750 s/month**: ≈ 200 ten-second or 400 five-second clips **per day**.
- **Arithmetic:** cost per reel = $/s × 225, and cost per month = cost per reel × 270.
- **Unlimited plans:** cost per reel = seats needed × price ÷ 270. Seats are set by concurrency, queue speed and any daily cap.
- **Quality tier** comes from the **Artificial Analysis image-to-video leaderboard v2.1**, read today [P, artificialanalysis.ai/video/leaderboard/image-to-video].
  - **Kling 4.0 = Elo 1136.** For scale, a +136 Elo gap means the better model wins ≈ 69% of blind comparisons.
  - "≈ Kling 4.0" means within ±30 Elo. "Below" means 50–150 lower. "Far below" means more than 150 lower.
- **"Control"** means what our Blender layout can steer:
  - start/end frame (**FL**)
  - reference video, i.e. the clay or depth camera path (**Ref**)
  - **9:16** output
- **Mechanism risk (see 2c):** frames-only routes (FL without Ref) invent motion between keyframes. They suit WJH, establishing and transition beats, not the core SME/ED mechanism beats.

### The big change since the Kling research: the MiniMax H3 family

MiniMax H3 (open weights, Aug 2026) and models post-trained from it now sit **level with Kling 4.0 at roughly a quarter to a seventh of the price**.

AA v2.1 leaderboard, read today [P]:

| Model | Elo | AA price | Per second |
|---|---|---|---|
| MAGI-2 (Sand.ai, 24 Nov 2026) | 1163 | $4.80/min | $0.08/s |
| Seedance 2.5 | 1158 | $34.12/min | |
| Boreal-H3 (Creatify) | 1142 | $2.42/min | |
| Kling 4.0 | 1136 | $12.60/min | |
| MiniMax H3 768p | 1134 | | $0.08/s |
| H3 Max | 1116 | | |
| Pika H3 Flex | 1116 | $2.10/min | |
| Wan 3.0 | 1110 | | |
| Gemini Omni Flash 1.2 | 1085 | | |
| PixVerse V6 Max | 1051 | | |
| Grok Imagine 1.5 | 1047 | | |
| Vidu Q4 Preview | 1027 | | |
| Kling 3.0 Pro (anchor) | 1000 | | |
| Veo 3.1 Lite / Fast | 931–932 | | |
| Vidu Q3 Pro | 927 | | |
| LTX-2.5 | 912–915 | | |
| LTX-2.3 | 830–837 | | |

- MAGI-2 sits statistically tied with Seedance 2.5 at the top.
- Wan 2.2, HunyuanVideo 1.5, Hailuo 02/2.3, Luma Ray 3.x and Runway are not on the current board. My estimate is the Veo Lite / Kling 3.0 tier or below [I].

### A. Unlimited or relaxed subscriptions

None of these makes a *current flagship* unlimited. Every "unlimited" lane is an older model, a relaxed queue, a first-year promo or a short window.

| Option | Price | Is "unlimited" real? | Max clip / res / 9:16 / FL / Ref | Tier vs Kling 4.0 | Commercial / API | Per reel @2.5× → 270/mo |
|---|---|---|---|---|---|---|
| **Adobe Firefly Pro Plus** (individual) | $49.99/mo; 6 months at $19.99 promo, **ends 6 Dec** [P, adobe.com/products/firefly/plans.html] | **First year only**, then credits. Covers "select models", which the plans page doesn't name. Adobe's help page (13 Oct) names **Kling 2.5 Turbo** for Pro Plus. **Veo 3.1 Fast, Kling 3.0 Std 720p and Luma Ray 3.14** go to Premium [S, helpx.adobe.com current-firefly-promotions, 403 to fetch]. Adobe "may queue or slow" under demand. Web and mobile only. 6 concurrent [P]. | Kling 2.5 Turbo: ≈10 s, FL yes, 9:16 yes [I from Kling's spec]; no Ref | Below (Kling 3.x tier or lower) [I] | Commercial yes [P]. **UI only.** | ≈ $0.2–2 [I]: 1–10 seats, depending on throttling, about 200 generations a day by hand |
| **Adobe Firefly Premium** | $199.99/mo; teams listing [P], individual price [S] | Same 12-month promo for Veo 3.1 Fast, Kling 3.0 Std 720p and Ray 3.14 [S]. Veo 3.1 Fast is **reported to retire 5 Dec** in Flow [S]; whether Firefly keeps it is unknown. | 720p; FL on Kling 3.0 [I] | Kling 3.0 Std ≈ 1000, so below | Yes / UI | ≈ $1–7 [I] |
| **Google AI Ultra 20x → Flow** | $199.99/mo, 25,000 Flow credits [S, costgoat.com/pricing/google-flow; aliteq.com] | **Veo 3.1 Lite at 0 credits**, at lower priority, for Ultra 20x only [S]; throughput isn't guaranteed. Credits for everything else, no rollover. | Veo Lite: 4–8 s clips plus extend [S]. **Omni Flash 1.2** ≈ 3 credits/s at 720p [S, figures conflict] | Veo Lite 931 (far below); Omni Flash 1085 (below) | Commercial per Google terms [I]; SynthID. **UI only** | **Omni Flash ≈ $5.40** [I]: 25k ÷ 675 credits/reel ≈ 37 reels per seat, so ≈ 7–8 seats, **≈ $1.5k/mo**. **Veo Lite ≈ $0.75–2** [I]: 1–3 seats, if the queue keeps up. |
| **Hailuo Max** | $199.99/mo; $184/mo annual [S] | Official terms (14 Jul 2025): **unlimited only on Hailuo 01/02 in Relax Mode** [P, hailuoai.video/doc/payment-policy.html]. Blogs claim Hailuo 2.3 is also unlimited; unverified [S]. H3 is on credits. Account sharing is banned [P]. | 02: 6–10 s, 768p/1080p 6 s [S]; FL yes [S] | Far below | Users keep the IP and commercial rights [P]. UI only. | ≈ $0.75–2.25 [I], 1–3 seats, **but at Hailuo 02 quality** |
| **Magnific (ex-Freepik) Premium+** | MYR 178/mo, or MYR 133.5/mo annual (≈ $40/$30) [P, magnific.com/pricing] | **Conflict.** Blogs say Kling 2.5 (720p), Hailuo 2.3/2.3 Fast (768p) and Seedance 1.5 Pro Draft are unlimited on annual billing. After a fair-use allowance generation runs **one at a time**, and automation and resale are banned [S, oakgen.ai; higgsfield.ai blog]. **The pricing page today lists no unlimited video model**, only a Relax option on some models [P]. Black Friday ends **1 Dec 08:00 CET**. | 720–768p | Below | Commercial AI licence [P]. UI only. | Unknown. Don't buy for "unlimited" until the account page confirms it. |
| **Vidu Max/Ultimate** | $99/mo; $79/mo annual [S] | **Off-peak lane only.** Two sources report a **200 videos/day cap** [S]. Models and resolution aren't stated; pricing page didn't render [P-fail]. | Q3: ≤16 s; Q4 Preview; FL and reference routes [S] | Q3 Pro 927 (far below); Q4 1027 (below) | UI | ≈ $0.3–0.7 [I] **if** off-peak covers Q3 720p: one seat could cover about 80% of our seconds |
| **Leonardo Ultimate** | $60/mo [S] | Relaxed-speed unlimited on Motion 2.0, Hailuo 2.3 and Wan 2.6, per one source; the list is inconsistent [S] | ≤10 s, 720p [I] | Below | UI | Unknown queue, likely ≈ $1–3 [I] |
| **Pollo AI Ultra** | $129/mo; $99/mo annual [S] | **7-day windows only** on Wan 3.0, MiniMax H3 and Pollo 2.5. Speed cut at high traffic [S]. | | H3 ≈ Kling 4.0 during a window | UI | Not a standing plan |
| **Higgsfield Ultra** | $129; $99/mo annual [S] | No current video model is unlimited. 7-day Kling 3.0 windows (annual) and per-model passes from $7. One video job at a time, ≤15 s. ToS bars automation (see above). | | | Commercial yes | Not viable (see previous section) |
| **Midjourney Pro/Mega** | $60 / $120 [S] | Relax queue is real-unlimited, but **SD 480p only**. HD uses Fast hours. 3 concurrent Relax jobs. | 5 s, extend to 21 s; image-to-video; no Ref [S] | Not ranked; 480p | Commercial on paid plans [S]. No API. | ≈ $0.2–0.5 [I], but **unusable at 480p** |
| **Runway Unlimited** | was $95; $76/mo annual | **Closed to new subscribers 1 Jun 2026. Legacy access ends today, 30 Nov 2026** [S, two sources]. Gen-4.5 is 12–25 credits/s. | | | | Gone |
| **Luma** (Plus/Pro/Ultra $30/$90/$300) | 10k/40k/150k credits [S] | **No relaxed mode** in the 2026 line-up [S]. Ray 3.2 720p ≈ 100 credits per 5 s; 1080p ≈ 4× that [S]. | 5/10 s; Ray 3.2 **Modify** = V2V that keeps motion [S] | Not ranked | API (legacy) | Ultra 720p ≈ $0.04/s, so **≈ $9 / $2.4k**; 1080p ≈ $36 [I] |
| **Pika** (Starter/Creator/Fancy $10/$35/$95) | Fancy: 8,550+ credits [P, pika.art/pricing] | Not unlimited. **H3 Flex = 10 credits per 5 s at 768p** [P]. A launch "free gens per day" promo has an unclear end [S]. | 3–15 s, drafts 480/768p, finishes to 4K; 12 references (3 video); **9:16 and first/last frame** [P, pika.art/pika-h3-flex] | **1116 (≈ Kling 4.0)** | Commercial on paid plans [P]. API at dev.pika.art. | **≈ $5.0 (Fancy credits) to $7.5 (packs) → $1.35–2.0k** [I] |
| **Kling app** (Kuaishou) | See the previous section | No unlimited tier. "Unlimited queued tasks" means waiting jobs, not free generations. | | | | ≈ $12–17 (Kling 4.0) |
| **Dreamina / CapCut** (Seedance) | $15/mo Basic [S, dreamina.capcut.com/seedance/seedance-price] | Dreamina itself says the plan is **not unlimited** [S]. A $5 seven-day "unlimited" promo for CapCut Pro is unconfirmed. | Seedance 2.5 480/720p | 1158, the top tier | **Commercial terms unclear** [S]. UI and CLI. | ≈ $79 at 37 credits/s [I]. Too expensive. |
| **Grok Imagine** (SuperGrok $30/mo, Heavy) | [S] | Quota isn't published; it is a shared weekly allowance [S]. | ≤15 s, up to 1080p on v1.5 [S] | 1047 (below) | Terms unclear. API exists. | Unknown in the app; API rates in section B |
| **Meta AI / Vibes** | Free [S] | No published quota, **no API and no blanket commercial licence** [S]. ≤10 s [S, Meta help]. | | Not ranked | | Not usable for monetised Pages |
| **Krea** (Pro $35, Max) | [S] | Unlimited relaxed covers **Krea's in-house models only** | | | | No |
| **LTX Studio** ($15/$35/$125) | Credits [S] | Not unlimited. Commercial use from the $35 Standard plan. | LTX-2.x | 830–915 (far below) | UI; separate API | ≈ $7–14 [I] |
| **PixVerse** | Plans; API from $10 per 1,000 credits [S] | The official page says "unlimited" labels cover **specified models/modes only** [S, pixverse.ai/en/ai-info-page] | V6: ≤10 s [I] | V6 933; V6 Max 1051 | API yes | V6 720p ≈ $0.04–0.09/s → ≈ $9–20 [S/I] |
| **Tongyi Wanxiang** (Alibaba app), **Hedra**, **ImagineArt** | — | Nothing current found. ImagineArt is $13/mo entry [S]. Hedra is talking-head focused [I]. | | | | Not assessed |

**Takeaways from A [I]**
- The **only near-free routes at volume are Flow's Veo 3.1 Lite (0 credits on Ultra 20x), Hailuo Max Relax (Hailuo 02), Vidu off-peak (Q3) and Adobe's first-year Kling 2.5 Turbo / Kling 3.0 Std**.
  - All of them are **UI-only** and sit **≥ 100–200 Elo below Kling 4.0**.
  - At 200+ generations a day they need a human operator, and several bar automation or non-personal use.
- **Adobe Firefly Pro Plus at the promo price** ($19.99/mo, buy by 6 Dec) is the cheapest *legitimate* trial of "unlimited". It is worth one seat for B-roll and transition beats.

### B. Cheap pay-per-second APIs (automatable from Python)

| API | $/s (720–768p / 1080p) | Clip / 9:16 / FL / Ref | Tier | Per reel @2.5× (768p / 1080p) | 270/mo |
|---|---|---|---|---|---|
| **fal MiniMax H3 Max** (image-to-video) | **$0.08 / $0.16** standard since 16 Nov; it was 30–35% off before then [P, fal.ai/models/minimax/h3-max/image-to-video/llms.txt] | 0.92–15 s; canvas follows the start image, so a 9:16 start frame gives 9:16 output; **`end_image_url`** [P]. 1080p is a latent refine of 768p [P]. | 1116 (≈ Kling 4.0) | $18 / $36 | $4.9k / $9.7k |
| **fal H3 Max Turbo** | **$0.04 / $0.08**, 480p $0.025 [P, landing page fal.ai/minimax-h3-max] | The Turbo endpoint schema wasn't found (its llms.txt returned 404). Assume it matches Max [I]. | Turbo isn't on the v2.1 board. In September it led the board's with-audio list [P, fal claim]. Treat it as ≈ Kling 4.0 [I]. | **$9 / $18** | **$2.4k / $4.9k** |
| fal H3 Max **reference-to-video** | $0.08 / $0.16 **plus reference tokens**: 4,096 free, then $0.02 per 1,000 [P, fal.ai/models/minimax/h3-max/reference-to-video/llms.txt] | ≤15 s; 9:16; **start, middle and end frame plus ≤15 s of reference video** in one call [P]. Camera-path transfer is not documented [P]. | ≈ Kling 4.0 | **≈ $29–47 at 768p** [I]. A 15 s clay reference ≈ 100k tokens ≈ +$1.9 per call, using the recast page's ≈ 6,750 tokens per input second [P, fal recast]. A low-res, low-fps reference may cost less. | ≈ $8–13k |
| **Boreal-H3** (Creatify API, `model: boreal-h3`) | **$0.04 at 768p**, $0.12 at 1088p, $0.26 at 2K [P, labs.creatify.ai/models/boreal-h3]. That is 0.4 / 1.2 / 2.6 credits/s [P, docs.creatify.ai/api-reference/boreal/post-boreal], so 1 credit ≈ $0.10 [I]. **Launch price** (50% off H3's $0.08 list), no end date [P/S]. | 5–15 s, whole seconds. `aspect_ratio` is "auto" only and **follows the first image**, so a 9:16 start frame gives 9:16. **`image_url` plus `end_image_url`.** **Reference video billed at +0.4 credits/s (768p) of reference length, capped at 15 s; the first 5 images free** [P]. | **1142 (≥ Kling 4.0)**. Post-trained for ads. | Frames: **$9** at launch, $18 at list. **With a 15 s clay reference per 15 s clip: $0.08/s, so ≈ $18** [I from P] | $2.4k / $4.9k |
| **Pika H3 Flex API** | Regular / launch per output second: 480p $0.02/$0.01, **768p $0.04/$0.02**, 1080p $0.07/$0.035 [P, pika.art/pika-h3-flex] | 3–15 s; **9:16 and first/last-frame keyframes supported** [P]; native 480/768p, with upscaling Pika-hosted. Reference-to-video costs **$0.12/s at 768p regular ($0.06 launch) on input plus output seconds** [P]. Open weights on Hugging Face [P]. | 1116 | Frames: **$9** regular ($4.50 launch) / $15.75 at 1080p. With a 15 s reference: ≈ $54 regular, $27 launch [I] | $2.4k / $4.3k |
| **MAGI-2** (Sand.ai) | **$0.08 at 1080p** [S, dataconomy.com 26 Nov; maverickframe.com] | **4–30 s**, 1080p/25 fps; 21:9–9:16; start plus optional end frame (on Higgsfield); 5 videos ≤30 s of reference; video edit [S]. Sand.ai top-up reported not yet open. Higgsfield API allows **1 concurrent job per account** [S]. | **1163, top of the board** | **$18 native 1080p** | **$4.9k** |
| MiniMax H3 direct / Atlas | $0.08 at 768p list; Atlas advertises "from $0.02/s" developer promo [S] | as H3 | 1134 | $18 (list) | $4.9k |
| Hailuo 2.3 Fast API | $0.032/s at 768p ($0.19 per 6 s, $0.32 per 10 s) [S, MiniMax legacy V1 rate card via puter.com] | 6/10 s; FL [S] | Far below | $7.20 | $1.9k |
| Grok Imagine 1.5 **Lite** / 1.5 | Lite: $0.03 at 720p, $0.14 at 1080p. 1.5: $0.14 / $0.25 [S, docs.x.ai snippets] | ≤15 s; first frame | Lite 993 / 1.5 1047 | Lite $6.75; 1.5 $31.50 | $1.8k / $8.5k |
| Gemini Omni 1.2 Flash API | **$0.07 at 720p**, $0.104 at 1080p [S; the earlier [P] in 2a agrees] | 3–15 s; FL; 3 s motion reference | 1085 | $15.75 / $23.40 | $4.3k / $6.3k |
| Wan 2.6 / 2.7 (fal) | $0.10 / $0.15 [S, fal model pages] | ≤15 s; FL on 2.7 [S] | Not ranked (below Wan 3.0's 1110) | $22.50 / $33.75 | $6.1k / $9.1k |
| Wan 3.0 Prime (fal) | $0.14 / $0.28 [S] | | 1110 | $31.50 / $63 | — |
| **Wan 2.2 i2v fast** (Replicate / Pruna) | ≈ **$0.022/s** ($0.11 per 5 s at 720p); $0.05 per 5 s at 480p [S, pruna.ai; replicate.com/blog/wan-22] | 5 s; FL via Wan 2.2 FLF2V [S] | Far below (≈ Kling 2.x) [I] | **$4.95** | $1.3k |
| **Wan VACE 14B on fal** (depth/pose control) | **$0.08 at 720p**, $0.04 at 480p; seconds counted at 16 fps [P, fal.ai/models/fal-ai/wan-vace-14b]. **Removed 4 Jan 2027** [P]. Wan 2.2 VACE Fun A14B reframe is $0.10 at 720p; the depth endpoint rate wasn't shown [S]. | 81 frames ≈ 5 s; **follows a Blender depth pass, so it keeps our camera path** [S, dev.to Blender-to-Wan article] | Far below Kling 4.0 in looks, **but camera-locked** | $18 | $4.9k |
| LTX-2.3 Fast / Pro API | ≈ $0.03–0.06/s [S] | LTX has **Union Control IC-LoRA** (depth, pose, edges) [S, docs.ltx.io] | 830–837 | $6.75–13.50 | $1.8–3.6k |
| Seedance 2.5 Flash (fal) | $0.30 at 720p [S] | 4–30 s; FL | 1132 | $68 | Too expensive |
| Seedance 1.0 Pro Fast (BytePlus) | ≈ $0.048/s at 1080p (token-priced, ≈ $0.24 per 5 s) [S] | | Old | ≈ $11 | $2.9k |
| Vidu Q4 Preview / Q3 API | ≈ $0.095/s at 720p; Q3 Pro $0.10 [S] | start/end and reference routes [S] | 1027 / 927 | ≈ $21 | $5.8k |
| Kling 2.5 Turbo (Higgsfield API) | $0.03–0.05 [P, earlier section] | ≤10 s; FL | Below | $7–11 | $1.9–3.0k |

**Commercial rights for the shortlisted APIs**
- **fal:** "Content generated through the fal.ai API can be used in commercial projects" [P, fal H3 Max page].
- **Pika:** commercial licence on paid plans [P, pika.art/pricing]. The H3 Flex page doesn't address API terms [P], so this is **unknown for the API**. Check dev.pika.art terms.
- **Creatify (Boreal-H3):** links its ToS only [P], so **unknown**.
- **MAGI-2 (Sand.ai, Higgsfield):** each route has its own terms [S]. Higgsfield allows commercial use (see above) and **trains on your content** unless you are on Enterprise [P, earlier].
- **xAI and Google Gemini API:** not checked.

**Not found**
- **Seedance 1.0 Lite:** no current price on BytePlus or fal.
- **Wan 2.5 and later open weights: conflicting.** One roundup says Wan 3.0 has no downloadable weights; another mentions an "open community tier" [S]. Wan 2.5's licence is described as "open-ish" [S]. Treat **Wan 2.2 (Apache-2.0)** as the latest confirmed open Wan.

### C. Self-hosted open models (no per-clip fee)

**On our own hardware [P/S/I]**
- **RTX 3050 Ti, 4 GB (Dell, Asus): not viable for production.**
  - The best fit is **Wan 2.1 VACE 1.3B at 832×480**. Its depth-guided Blender pipeline was measured on a 6 GB RTX 4050 (32 GB RAM) at **3.7 GB peak for a 2 s clip, 4.7 GB for 5 s, ≈ 15 min per 5 s**. 10 s takes ≈ 45 min [P, github.com/arasarkan/blender-wan-6gb].
  - On 4 GB, only ≈ 2 s windows might fit, at 480p. A reel at 2.5× would take **≈ 11 h+ per reel per laptop** [I]. WanGP says "as little as 4 GB" for select models [S, github.com/deepbeepmeep/WanGP].
  - Status: **possible at 480p for tests, untested.** This refines the earlier "can't run it" line in 2a; it does not reverse it for production.
- **M2 Pro Mac: not measured.**
  - LTX-2 produced NaN or unusable output on MPS in one M1 Max test.
  - Wan 2.2 14B GGUF took **82 min per 2 s clip** on an M1 Max 64 GB [S, lilting.ch].
  - Another guide measured 49 frames of Wan in ≈ 7 min at 1280×704, hardware unclear [S, voyager.so].
  - PyTorch 2.15 (28 Oct 2026) added MPS FP8 [S].
  - The Mac also runs the Cycles queue. **Not viable for 9 reels a day [I].** Worth one 5B test only.

**On rented cloud GPUs**
- Prices [S], third-party aggregators dated 16–21 Nov:
  - RunPod community: 4090 $0.34/h, 5090 $0.69/h, H100 PCIe $1.99/h.
  - Vast.ai median: 4090 $0.50/h, 5090 $0.63/h, H100 SXM $1.93/h.
- Per-reel figures **exclude** setup, storage, idle time and the model download (≈ 11–62 GB).

| Model (licence) | VRAM / GPU | Speed (5–10 s clip) | Tier / control | Per reel @2.5× | 270/mo (GPU-h) |
|---|---|---|---|---|---|
| **Wan 2.2 14B + VACE/Fun Control (depth) + LightX2V 4-step** (Apache-2.0 [S]) | 24–32 GB (4090/5090) | LightX2V claims **22–27 s for a 720p clip on a 5090** with NVFP4 and sparse attention [S, aoyii.com]. Another source gives ≈ 38 s for 4-step quantised 720p [S]. Assume **1–2 min with control and overhead** [I]. | Far below Kling 4.0 in looks. **Follows our Blender camera and mechanism exactly** (depth-locked). 5 s windows, so ≈ 18 per 90 s, with seams in-window [I]. | **≈ $0.5–1.5** [I]: 45 clips × 1–2 min on a $0.69/h 5090 | ≈ $150–400 (≈ 200–600 GPU-h) [I] |
| **MiniMax H3 open weights** (H3 Community Licence) | Pruned INT8 DiT ≈ 20 GB on an RTX PRO 6000; NVFP4 ≈ 12 GB on Blackwell [S, github.com/iSk2y/awesome-minimax-h3]. "24 GB comfortable" [S]. | One RTX 4090 test with raw weights: **20 s at 608×352 in ≈ 6 min, and 960×544 in ≈ 24 min** [S, minimaxh3.co]. The same source reports "≈ 46 GB peak" on a 24 GB card, which is impossible, so treat its numbers loosely. So ≈ 20–25 min per 10 s 768p 9:16 clip without the Turbo LoRA; the LoRA should cut it substantially (unmeasured) [I]. | **≈ Kling 4.0 (1134)**. **FL2VA and Ref2VA checkpoints** (9 images, 3 videos) [P, RunPod blog]. 768p native, 4–15 s, 9:16 [P]. | **≈ $3–6** without Turbo (≈ 9 GPU-h/reel) [I]; ≈ $1–2 with Turbo if 4× faster [I] | ≈ $0.8–1.7k (≈ 2,400 GPU-h, i.e. 3–4 GPUs running 24/7) [I] |
| LTX-2.3 / 2.5 + IC-LoRA Union Control (LTX licence: free under $10M ARR [S]) | 24–32 GB | 5090: **4 s at 720p in ≈ 25 s** (base, NVIDIA) [S]; with control, slower | 830–915 (far below); depth-controllable | ≈ $0.3–0.8 [I] | ≈ $100–200 [I] |
| HunyuanVideo 1.5, 8.3B (Tencent Community Licence) | ≥ 14 GB with offload [S] | 480p image-to-video ≈ 75 s, distilled, on a 4090; 720p ≈ 1–2 min distilled [S] | Not ranked; mid-tier [I] | ≈ $0.5–1 [I] | ≈ $150–300 [I] |
| CogVideoX 1.5 5B | 12 GB | ≈ 8 min per 5 s at 720×480 on a 4090 [S] | Obsolete | — | Skip |

**Licence flags**
- **MiniMax H3 Community Licence** (dated 2 Aug 2026 [S]):
  - Its "Applicable Territory" is worldwide **except the US, EU, UK and South Korea**.
  - It is **free commercial use under $20M annual revenue** [S, rits.shanghai.nyu.edu; support.comfy.org].
  - Running it in Malaysia appears to be inside the territory. Whether **distributing outputs to US/UK viewers** counts as "use" in an excluded territory is **unclear**. **Read the licence (platform.minimax.io/h3-license) before self-hosting H3** [I].
  - Hosted H3 through fal, Creatify or Pika avoids this question. fal says its API output is commercial-use [P].
- **Tencent community licences have historically excluded the EU, UK and South Korea** [I]. Check before using HunyuanVideo for a UK audience.

### Hybrid pricing (90 s reel, 2.5× retries) [I]

| Mix | Cheap part | Hero part | Per reel | 270/mo |
|---|---|---|---|---|
| **H1:** H3 Turbo or Boreal-H3 frames at 768p for 70 s + **Kling 4.0 app** (Ultra+, ≈ $0.077/s at 1080p with reference) for 20 s | 175 s × $0.04 = $7.00 | 50 s × $0.077 = $3.85 | **≈ $11** | ≈ $2.9k, plus ≈ 3 Ultra+ seats for capacity; Kling stays manual |
| **H2:** same cheap part for 60 s + **Kling 4.0 via Higgsfield API** ($0.234/s at 1080p with reference) for 30 s | 150 s × $0.04 = $6.00 | 75 s × $0.234 = $17.55 | **≈ $23.5** | ≈ $6.4k |
| **H3:** Wan 2.2 VACE depth (self-hosted 5090) for 40 s of mechanism beats + H3 frames for the other 50 s | 100 s ≈ $0.6 | 125 s × $0.04 = $5.00 | **≈ $6** | ≈ $1.6k |
| **H4:** **Boreal-H3 with a 15 s clay reference** on every clip (Pipeline A, single model) | 225 s × ($0.04 output + $0.04 reference) | — | **≈ $18** at launch price; ≈ $27 at list | ≈ $4.9k |
| **H5:** MAGI-2 1080p for the whole reel | — | 225 s × $0.08 | **$18** | $4.9k |

- All 768p output needs an upscale to 1080×1920, either Topaz or the 1080p refine at 2× the cost.
- **Unproven: look continuity across models.** These are one-take reels, and swapping models mid-shot changes texture, lighting response and motion feel at the seam.
  - H1–H3 also put the mechanism beats on a different, and in H3's case lower-tier, model from everything around them.
  - **Make it a pilot gate:** a model switch at a pass-through or whip seam must be invisible at phone size. If it isn't, use a single-model reel (H4 or H5).

### Ranking: the top 5 by cost per reel at acceptable quality

Acceptable quality means Elo within about 30 of Kling 4.0, at least 768p, and 9:16 with start/end frames.

The list is ordered by **verified, automatable** cost. Unmeasured or UI-only figures are noted under each entry.

1. **Boreal-H3** through the Creatify API, 768p: **$9/reel** frames-only, or **≈ $18 with a clay reference video**. ≈ $2.4k / $4.9k per month. **Elo 1142.**
   - Confirmed: API, start/end frame, 9:16 via the start image, and reference billing [P].
   - It is on a launch price with no end date; at list the cost doubles. Commercial terms unknown.
2. **Pika H3 Flex** API, 768p: **$9/reel** at regular price, $4.50 at launch price. Elo 1116.
   - 9:16 and first/last frame confirmed [P].
   - Through the UI on Fancy credits it is ≈ $5, but that needs ≈ 14 seats. Pack credits (≈ $7.50) can't be used on the API [P].
   - Reference video is expensive (≈ $27–54/reel). API commercial terms unknown.
3. **fal H3 Max Turbo**, 768p: **$9/reel** [P, landing-page price]. The tier is [I].
   - The endpoint schema is unverified. The verified **fal H3 Max** endpoint is $18 [P].
   - fal states commercial use is allowed.
4. **MAGI-2**, 1080p native: **$18/reel**, $4.9k/mo. **Best quality (Elo 1163)**; 30 s clips mean fewer seams.
   - All [S]. Access and concurrency are limited (1 job at a time on Higgsfield).
5. **Self-hosted MiniMax H3** on a rented 4090/5090: **≈ $1–6/reel** [I, unmeasured]. Needs 3–4 GPUs running 24/7.
   - Licence question over the US/UK audience.

**Cheaper, but outside "acceptable"**
- **Wan 2.2 VACE depth, self-hosted: ≈ $1/reel.** It is the only route **locked to our Blender camera and mechanism**.
- **Flow on Ultra 20x:** Omni Flash ≈ $5.40/reel (Elo 1085); Veo Lite at about $0 marginal cost (Elo 931). UI-only.
- **Adobe Firefly Pro Plus:** unlimited Kling 2.5 Turbo for a year. UI-only.

### Bottom line [I]

- **Yes, much cheaper exists.** The MiniMax H3 family gives **Kling 4.0-level quality at $0.04/s (768p)**, so **$9/reel and ≈ $2.4k/month for 270, verified and automatable**. Compare ≈ $12–17 for the Kling app (manual) and $35–63 for the Kling API.
- **With a camera reference it is still cheaper.** Boreal-H3 bills the reference at the output rate, so **Pipeline A (clay reference) costs ≈ $18/reel at 768p**. That beats Kling's API by 2–3×. It roughly matches Kling's manual app, but this one is scriptable. fal's H3 reference-to-video, by contrast, bills in tokens. My estimate of ≈ $29–47 for it is unverified.
- **No genuinely unlimited plan at Kling 4.0 quality exists.** Every "unlimited" lane is one of these:
  - an older model: Hailuo 02, Kling 2.5 or 3.0 Std, Veo Lite, Midjourney SD, Vidu Q3
  - a relaxed or off-peak queue
  - a first-year promo or a 7-day window

  All of them are UI-only, and several bar automation.
- **Recommendation**
  - **Default to a single model per reel:** Boreal-H3 with clay reference (H4, ≈ $18), or with frames-only beats where the mechanism allows (≈ $9–14).
  - **A hybrid (H1/H3, ≈ $6–11) works on price.** Adopt it only if the pilot shows that model switches at seams are invisible.
  - **Keep Kling 4.0 for hero shots** only where H3 fails the look or mechanism check.
- **Pilot first (≈ $15–25, needs Irfan's go-ahead to open accounts and keys):**
  - Run one 30 s segment through:
    - Boreal-H3 with a 15 s clay reference
    - fal H3 Max or Turbo with frames only
    - Pika H3 Flex
    - MAGI-2, via Higgsfield
    - a RunPod 5090 Wan 2.2 VACE depth run
  - Score them with the existing gate: mechanism, seams, flicker, phone-size look, and **cross-model continuity**.
  - **Gate #1 still applies:** does H3 actually follow the clay camera path?
- **Dates to act on:**
  - Adobe Pro Plus promo ends **6 Dec**.
  - Higgsfield and Magnific Black Friday deals end **1 Dec**.
  - Veo 3.1 Fast/Quality are reported to retire in Flow on **5 Dec**.
  - fal Wan VACE 14B is removed **4 Jan 2027**.
  - Runway Unlimited legacy access ends **today**.
  - Boreal-H3 and Pika launch prices have no end date.
