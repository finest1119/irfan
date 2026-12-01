# Scene-matched sound effects for all five Pages · plan and prototype

**Status:** prototype built 1 Dec 2026. Nothing in the live pipelines calls it yet, and no booked file was changed.

**Owner request (Irfan):** every reel on every Page (WJH, ED, SME, DBT, KBD) gets background sound that matches what is on screen, as in the Mildly Elsewhere references. Hammering is heard as a hammer, wind as a whoosh, flowing water as water.

**Reference study:** `research/mildly-elsewhere-13/PANDUAN-PRODUKSI.md` ("Bunyi") asks for three things. A contact sound plays when objects actually touch. A motor sound plays when the load changes. An ambience bed joins two angles of the same place. The voice stays centred and clear in mono. The reference mixes measure a median of −14.16 LUFS with LRA 2.7 LU (`KAJIAN.md`).

## 1. What was built

`pipeline/quality/sfx.py` uses stdlib, numpy and ffmpeg only. `--selftest` passes.

### Library

The library holds 23 procedurally synthesised kinds. It uses no samples, so there are no licence, attribution or download issues, and every sound is seeded and deterministic.

| Group | Kinds |
|---|---|
| Ambience beds | `air`, `room`, `wind`, `waves`, `water_flow`, `rain`, `crowd_murmur`, `hum` |
| Motion | `whoosh` (band sweep), `whip` (short whoosh), `riser` |
| Machines | `rocket_roar`, `engine`, `hydraulic` (servo/arm whine with end clunk), `pressure_hiss`, `rumble`, `crackle` (fire/plasma) |
| Contact | `metal_clank` (modal), `hammer` (N hits), `impact` (pitch-drop thud), `click` (N ticks), `beep`, `splash` |

- Each sound is normalised to a fixed K-weighted active RMS.
- A cue's `gain_db` is therefore relative to the narration: 0 dB means as loud as the voice.

### Cue sheet

The cue sheet lives in `episodes/<ep>/sfx.json`, or under an `"sfx"` key in `episode.json`. Settings from the sidecar win; `beds` and `cues` from both sources are concatenated.

- **Format:** `{t | beat+word(+nth,+offset) | beat+offset, dur, kind, gain_db, pan, fade, duck, seed, params}`.
- **Word anchors:** builders anchor to the narration (for example `"beat": "flip", "word": "relight"`), so cues follow a re-recorded take automatically.
- **Auto mode:** `"auto": true` runs the suggester, and manual cues replace auto cues with the same id. `"disable": [ids]` drops auto cues.

### Suggester

The suggester (`sfx.py suggest`) works from three inputs:

- **Beds:** one bed per beat, chosen by bed keywords (EN and BM). Consecutive beats with the same bed are merged. A Page default fills the rest: WJH and DBT `air`; SME, ED and KBD `room`.
- **Spot cues:** spot keywords (EN and BM) are matched against `captions.json` word times, at most 4 per beat with a 1.6 s same-kind gap.
- **Whips:** whoosh or whip cues are added from an explicit whip list or from the SME/ED oneshot `camera_speed.json` `whoosh` list. That list already exists, but nothing consumes it yet.

Run on Starship, it proposes 5 beds and 24 cues. Most are right; roughly a quarter fire on abstract words, such as "launch site", "heat shield" or "Why catch it?". The suggester is therefore a first draft that builders prune. It is not a final sheet.

### Mixer

The mixer (`sfx.py mix`) runs in this order:

1. **Duck:** a voice-activity envelope (10 ms frames, 150 ms hold, 40/300 ms attack/release) ducks every cue by `duck_db × duck`. The default is −8 dB. The SFX stem is high-passed at `sub_cut_hz` (default 60 Hz), per the calibration in §2a.
2. **Guard:** the SFX stem is kept ≥ `min_margin_db` (8 dB) under the voice in every 400 ms speech window, and under the voice level in gaps.
3. **Level:** gain, then `alimiter` at 4× oversampling to −2 dBFS, then re-measure and correct, which is the house pattern.
4. **Output:** it writes `mix.wav`, `sfx_stem.wav`, `sfx_resolved.json` and `sfx_stats.json`. With `--video` it muxes a copy using `-c:v copy` and mono AAC 192k.

### Other commands

`sfx.py audition KIND -o x.wav` renders one sound, and `sfx.py measure FILE` runs ebur128. `sfx.py refcheck FILE` compares a finished reel with the Mildly Elsewhere reference ranges (§2a).

## 2. Demo · WJH Starship catch

- **Cue sheet:** `episodes/2026-12-02-1-starship-catch/sfx.json`, hand-tuned with 3 beds and 25 cues.
  - Event times come from `Descent` in `starship_catch_world.py`: engines in the hook, arms closing at 4.95 s, settle clank at 6.82 s, arms opening at 12.47 s, whip up from 12.5 s, plasma roar and crackle under the glow, three flap-trim servos, whip down from 38.25 s, relight thump and landing burn anchored to the word "relight", the flip swing, sand blast, arms closing at 57.68 s, clank at 60.42 s, ghost-leg whoosh, cargo winch clicks, and the outro arms and relight.
  - Whip and relight times were checked against frames of the booked mp4.
- **Output:** `output/starship-catch/sfx_demo/Starship catch SFX demo.mp4`, which is the video stream copied with new mono audio. Stems and stats are in the same folder.
- **Rebuild:** `python pipeline/quality/sfx.py mix episodes/2026-12-02-1-starship-catch/episode.json output/starship-catch --out-dir output/starship-catch/sfx_demo --video "output/Starship catch.mp4" --out-video "output/starship-catch/sfx_demo/Starship catch SFX demo.mp4"` takes about 2.5 min on the Mac.
- **Measured on the final mp4:**

  | Measure | Value |
  |---|---|
  | Integrated loudness, ebur128 | −14.1 LUFS |
  | Integrated loudness, loudnorm | −14.1 LUFS |
  | True peak | −1.8 dBTP |
  | LRA | 2.8–2.9 LU |
  | SFX stem vs voice (K-weighted active level) | −21.4 dB |
  | Hits (clanks, whips) at the event | about −15 dB vs the voice |
  | Smallest speech margin | 8.0 dB (0 windows under) |
  | `refcheck` vs the 13 references | all four in range: gap −21.7, floor −32.7, sub under speech −40.2, 0 dips |

- **Booked files untouched:** `output/Starship catch.mp4` and `output/Starship catch fb.mp4` have the same sha1 before and after.
- **Not yet done:**
  - Nobody has listened to it.
  - The levels were set by measurement only.
  - Low-frequency roar below ~100 Hz will not play on phone speakers. The 90–450 Hz layer carries the sound there, but this must be checked on a phone.

## 2a. Calibration against the 13 Mildly Elsewhere reels (measured 1 Dec 2026)

**Source:** the 13 Facebook copies (`fb_<id>.mp4`, held in the session scratchpad, not in the repo). The analysis scripts and extracted numbers also stay in the scratchpad.

**Method limits:**

- There are no stems, and every reel is effectively mono: the L−R side channel sits 31–180 dB under the mid. Mid/side separation is therefore impossible, and every figure below is an estimate from the mixed audio.
- **Speech frames:** the 250–3500 Hz level is within 10 dB of its 90th percentile.
- **Gap frames:** that level is more than 22 dB down.
- **Levels:** K-weighted, 50 ms frames, relative to the narration's level in speech frames.
- **Controls:** our booked voice-only Starship master and the SFX demo were measured with the same script.

| Measure | 13 references, median (range) | Voice-only control | SFX demo (v3) |
|---|---|---|---|
| Sound between phrases, strict gate (speech band > 22 dB down). This is a **bound**: louder gaps are excluded by the gate. | **−22.6 dB** (−27.6 … −20.6) | −32.7 | −21.7 (true value from the demo stems: −21.8) |
| Sound between phrases, loose gate (speech band > 15 dB down; includes some voice tails) | **−16.4 dB** (−19.2 … −15.2) | — | −18.8 |
| Quietest 2 % of the reel (floor vs voice) | **−30.6 dB** (−38.4 … −22.3) | −128.6 (digital silence) | −32.7 |
| Near-silences ≥ 0.3 s below −35 dB | **0** in 9 of 13 reels (max 3) | 17 | 0 |
| 25–65 Hz energy under speech vs voice | **−40 dB** (−42.6 … −23.5) | −44.8 | −40.2 (v1 demo was −30.7, too boomy) |
| Share of the reel that is a gap | 18 % (6–27 %) | 32 % | 26 % |
| Music | No sustained tonal lines in spectrograms of two reels. Gaps are too short (< 1 s) for a tonal test. **No evidence of a music bed**; if one exists it is far under the SFX. | — | none |
| Stereo | Effectively mono on Facebook | mono | mono |

**What this means for the defaults (applied in `sfx.py`):**

1. **The bed is continuous.** The references never fall silent: the floor is about −31 dB under the voice, and there are almost no dips. Every reel therefore gets a bed for its whole length, and the suggester always places one per beat. Bed defaults were raised by 2–5 dB (`air` −26, `room` −28, `waves` −24, `hum` −28).
2. **Between phrases, SFX and bed sit roughly 16–22 dB under the voice**, depending on the gate. The demo is within about 2.5 dB of the references on both gates, slightly quieter on the loose one. It was not raised further, because nobody has listened yet. Hits land about 15 dB under the voice at the event.
3. **Little sub-bass.** The first demo carried about 10 dB more 25–65 Hz energy under speech than the references. The stem is now high-passed at 60 Hz (`sub_cut_hz`). Roar and rumble keep their 90–450 Hz body, which is also what a phone plays.
4. **No music by default.** Music stays an opt-in decision (§6).

**Not measurable from mixed mono:**

- **SFX level while the narrator speaks, and duck depth:** voice and SFX cannot be separated in a mono mix. `duck_db −8` comes from the brief's −8 to −12 range, not from the references. In the demo, where the stems exist, the true SFX level while speaking is a median of −20.9 dB under the voice.

- **Cue density (cues per 10 s):** onset detection on the mix is dominated by the narration. Even on our voice-only control it fired about 42 times per 10 s of gap.
- **Sync of SFX to whips and actions:** audio onsets fell within ±0.2 s of picture events (scene-score peaks) in 42–100 % of events, against a 54–77 % random baseline, so the test cannot separate sync from chance.

The density and sync targets therefore come from the study text rather than from measurement:

- A contact sound on the contact frame.
- A motor sound while the load changes.
- One bed per location.
- A whoosh on each whip.

On that basis, the Starship demo carries about 2.9 spot cues per 10 s and 1 bed. A listening pass on 2–3 reference reels with picture would settle density, and it is cheap for a human.

**QC use:** `sfx.py refcheck FINAL.mp4` is **warn-only**. It is a mixed-mono heuristic from 13 reels with one narrator style, and its speech gate and 25–65 Hz band will shift with other voices (Fenrir, the BM voices). The voice-only master fails all four checks, but it fails the sub-band check by only 0.2 dB. Hard fails come from the stems (§5.2).

## 3. Hook points per pipeline (integration, after Irfan approves)

Each Page adds a sheet, calls the mixer once after the voice is final, and uses `mix.wav` wherever the voice WAV is used today. Pass `voice=` explicitly, because the default is `audio/voice_norm.wav`.

| Page | Pipeline | Exact hook | Notes |
|---|---|---|---|
| **WJH** | `pipeline/make_episode.py` v2 | `step_assemble_v2`, right after `voice = normalise_voice(workdir)`: when `episodes/<ep>/sfx.json` or `ep["sfx"]` exists, call `sfx.run_mix(ep_path, workdir, workdir + "/audio/sfx", voice_path=voice)` (it returns stats), then mux `<workdir>/audio/sfx/mix.wav` instead of `voice`. Legacy `step_assemble` keeps its `music` path and gets the same swap of `voice`. | The builder writes `sfx.json` from its motion function's key times (as in the demo). It can start from `sfx.py suggest`. |
| **SME** (Dell) | `page2/tools/oneshot.py` → `make_episode.py` v2 | Same `step_assemble_v2` hook. Pass `--camera WORKDIR/oneshot/camera_speed.json` so the existing `whoosh` list (`whoosh_db`, default −20) becomes whip cues. | Contact sounds are what the SME skill asks for ("put a contact sound on the frame where parts meet"). Each corrective attempt gets a hammer, clank or click. The failed fix gets an impact or a short silence. |
| **ED** (Asus) | `page3/tools/make_episode.py` writes `episode.json` (`"music": None`). The build runs through `pipeline/make_episode.py` v2. | Same hook. `page3/tools/make_episode.py` can emit `"sfx": {"auto": true}` and per-beat `sfx_bed` hints from the script JSON. | Track A camera whips come from the oneshot `camera_speed.json`, as for SME. |
| **DBT / KBD** | `page4/reel_v4_audio.py` `build_audio` (BM pilots) → `page4/assemble_v4.py` muxes `audio-gemini/mix.wav` | Replace the hand-placed `sound_effects()` plus `loudnorm=I=-16:TP=-1.5` in `build_audio` with: write the voice-only WAV, then `sfx.mix()` with a per-pilot sheet (beat+word anchors in BM: `hujan`, `paip`, `longkang`, `tukul`, ...). `assemble_v4.py` needs no change because it already reads `mix.wav`. The v5 master builders must be checked for their own audio path before wiring. | Pilot loudness is −16 LUFS today against the house −14. **Decision needed**, see §6. |

**Order inside each builder:**

1. TTS.
2. Captions (word times).
3. Cue sheet: `suggest`, then the builder edits it against the motion function and camera whips.
4. `mix`.
5. Assemble.
6. FB copy (mono AAC 80k; the mix is already mono).

**Licensed samples later:** add kind `"file"`, with `{"kind": "file", "src": "assets/sfx/<id>.wav", ...}`. Samples load from `assets/sfx/`, verified against a committed `assets/sfx/manifest.json` with `{id, source_url, license, author, sha256}`, in the same style as `library.json`.

- `assets/sfx/` is **not** git-ignored yet. Add these lines to `.gitignore` before any download:
  ```
  assets/sfx/*
  !assets/sfx/manifest.json
  ```

## 4. Draft rule text (not applied; for Irfan or the chief to paste)

**For `.claude/skills/reel-3d-quality/SKILL.md`, as a new section "Sound effects":**

> **Sound effects.** Every reel carries scene-matched SFX under the voice, mixed with `pipeline/quality/sfx.py`.
>
> - Give every visible contact (parts meeting, arms closing, a hammer strike) a contact sound on the contact frame.
> - Give every motor, engine or load change a mechanism sound for as long as it runs.
> - Give every camera whip a whoosh timed to the move.
> - Hold one ambience bed per location, continuous across angles of the same place.
> - Take cue times from the shot's motion function or the narration word they illustrate (`beat` + `word`), not from guesses.
> - The voice stays on top: SFX duck 8–10 dB while the narrator speaks and stay at least 8 dB under the voice in every speech window. The final mix is −14 LUFS ±0.5, true peak ≤ −1 dBTP, mono-safe.
> - Use only synthesised sounds or samples listed in `assets/sfx/manifest.json` with a commercial-safe licence (CC0 or equivalent). Never use non-commercial libraries (e.g. BBC RemArc).
> - Listen through on a phone speaker before release.

**For `AGENTS.md` › Build and quality gate, step 2 (after "Clean speech joins, ~0.3–0.4 s gaps."):**

> Every reel on every Page has scene-matched SFX: contact sounds on contact frames, mechanism sounds under moving machinery, whooshes on whips and one ambience bed per location. Write `episodes/<ep>/sfx.json` (start from `python pipeline/quality/sfx.py suggest`) and mix with `sfx.py mix`. SFX duck under the voice and stay ≥ 8 dB below it while speaking. Use synthesised or manifest-listed CC0 sounds only.

## 5. QC checks to add (in `qc_full.py` / `qc_v2.py`, later)

1. **SFX present.** Fail if a reel has no `sfx.json` / `ep["sfx"]`, or if any beat has neither a cue nor a bed. Warn, without failing, if `sfx.py refcheck` is out of range.
2. **Voice intelligibility.** Read `sfx_stats.json`. Fail if `speech_windows_under_margin > 0` or `speech_margin_db_min < 6`. Warn if p10 < 10 dB.
3. **No SFX louder than voice.** In gaps, the SFX stem's 400 ms K-weighted level must not exceed the voice's active level; the guard enforces this, and QC re-checks it from the stems.
4. **Sync spot-check.** Run `qc_full` frame sheets with cue markers. For each contact cue, extract the frame at `t` and confirm the contact is visible. This can be added to the sheet view that is already mandatory.
5. **⚠ Existing pause and lead/tail checks must move to the voice stem.** `qc_full.py` finds pauses with `env < 600` (about −35 dBFS) on the final mp4's audio. A continuous ambience bed fills every gap, so the "pause > 1.2 s" check would silently pass. Run it on `audio/voice_norm.wav` (or the voice stem) instead, and keep loudness and true peak on the final mp4.
6. **Loudness.** Unchanged: −14 ±1 LUFS and true peak > −0.5 flagged on the final mp4. `sfx.py` targets −14.0 with a −2 dBFS limiter, so the AAC encode stays ≤ −1.5 dBTP.

## 6. Decisions for Irfan

1. **Listen to the demo** (`output/starship-catch/sfx_demo/Starship catch SFX demo.mp4`) on a phone, against the booked version. The levels now match the Mildly Elsewhere measurements: gaps about 22 dB under the voice, hits about 15 dB under, and the bed never silent. Is the character of the synthesised sounds acceptable? Should anything be more cinematic?
2. **Synthesised only, or add a CC0 sample library?** Synthesis covers whooshes, wind, water, rain, roar, hiss, clicks and beeps well. Real-sounding hammers, clanks, splashes and crowds are better from samples. All of these options need Irfan's approval and download permission, and the licence must be verified on the source page before use:
   - Kenney audio packs (CC0, no account).
   - Sonniss GDC bundles: the terms appear royalty-free commercial, but **verify the current licence text**, and they are large.
   - Freesound filtered to CC0 only: needs a Freesound account and API key, so it is Irfan's call.
   - BBC RemArc stays excluded (non-commercial).
3. **BM pilots at −16 LUFS vs house −14.** `reel_v4_audio.py` normalises to −16 / TP −1.5. Should DBT and KBD move to −14 with the shared mixer?
4. **Rollout order.** Proposed order:
   1. WJH from the next unbooked episode (the hook in `step_assemble_v2` is one call).
   2. SME and ED with the oneshot whip list.
   3. DBT and KBD at the next pilot rebuild.
   Already-booked reels stay as they are unless Irfan wants the Starship demo swapped in before its 21:00 slot. That would be a re-upload on the existing booking, and it needs his explicit go.
5. **Stereo.** All masters are mono today. `pan` is stored in cues but not applied. Should masters stay mono?

## 7. Rollout with a real-sample library (1 Dec 2026)

Irfan decided that every new reel on every Page gets scene-matched SFX, made from real recorded sounds where possible. Synthesis fills any kind with no sample on disk.

### Library

- **List:** `pipeline/quality/sfx_library.json` (committed). Each file carries `kinds`, `role`, `dur`, `bytes`, `sha256`, `source`, `license`, `license_url`, `page`, `author` and, where relevant, `notes`.
- **Audio:** `assets/sfx/<source>/` is git-ignored.
- **Fetch:** `python pipeline/quality/fetch_sfx.py` (`--check` to verify only). It is stdlib-only, runs on Windows and Mac, and is resumable. It checks sha256 and reads only the listed audio members from archives.
- **Sources** (no login, no API key; licence read on each source page):
  - Kenney (CC0)
  - OpenGameArt pages marked CC0
  - Wikimedia Commons files tagged CC0 or public domain with `AttributionRequired=false`
- **Blocked:**
  - BigSoundBank is CC0, but it serves a Cloudflare bot challenge.
  - Sonniss ships as multi-GB archives.
  - Freesound needs an account.

### How `sfx.py` uses it

- Each kind picks a seeded sample, then repitches it ±60 cents and varies the gain by ±1 dB.
- Beds loop with 0.5 s equal-power crossfades.
- Sustained spots (roar, engine, flow) keep their attack, then loop.
- Contact spots start at their onset, and `hammer` repeats 3×.
- Every sound is normalised exactly as before, so `gain_db`, the guard and the levels in §2a are unchanged.
- `sfx_stats.json` reports `sources` (library vs synth per cue).
- Overrides:
  - `SFX_LIBRARY=0` switches to synthesis only.
  - A cue with `"source": "synth"` or `"source": "<id>"` pins that cue.
  - A cue with `{"kind": "file", "params": {"src": ...}}` plays a local file.

### Hooks (live)

| Page | Where | Behaviour |
|---|---|---|
| WJH, SME, ED | `pipeline/make_episode.py` `mix_sfx()` in `step_assemble_v2` (and legacy `step_assemble`) | Mixes `sfx.json`, or `ep["sfx"]` when there is no sidecar. With neither, it writes a suggester draft `episodes/<ep>/sfx.json` for review and mixes that draft. Output goes to `<workdir>/audio/sfx/`. If the mix fails it falls back to voice-only, and QC flags the missing stem. |
| DBT, KBD | `page4/reel_v4_audio.py` `build_audio` → `mix_sfx()` | The cue sheet is `<pilot>/sfx.json`, with beats `b01…` following the script rows; a draft is written when it is missing. Output is −14 LUFS (house), replacing the old −16 LUFS loudnorm. `voice.wav`, `sfx_stem.wav` and `sfx_stats.json` sit next to `mix.wav`. |
| All | `REEL_SFX=0` env, or episode `"sfx": false` / `{"off": true}` | Restores the old voice-only path (page4: the old hand-placed FX at −16 LUFS), for re-assembling already-booked reels. |

### QC (`pipeline/qc_full.py`)

- **Fail if:**
  - no SFX stem is found (unless opted out);
  - the stem is silent;
  - any 400 ms speech window has the SFX within 8 dB of the voice.
- **Pause and lead-silence checks** now run on the voice track (`voice_norm.wav`, or the BM `voice.wav`).
- **Where the stem is found:** `<workdir>/audio/sfx/`. For BM pilots, set `QC_SFX_DIR=<pilot>/v2/audio-gemini`.

### Coverage and open items

- The coverage gaps are listed in the build log. In the Starship demo, `air` stays synthesised.
- **Nobody has listened to the library or the v2 demo yet.** Prune any bad sample by deleting its entry from `sfx_library.json`.
- NASA launch audio (PD-USGov) is included for `rocket_roar`. Each file was checked with Whisper for intelligible speech. Do not imply NASA endorsement.
