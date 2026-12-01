# QC final: "The Milk That Gets Sent Back" (ED 13)

Target slot: 3 Dec 01:00 MYT = "2026-12-02 12:00" ET. NOT booked yet; waiting for the chief's OK.

## Files
- Master `output/milk sent back.mp4`: 41.10 s, 1080x1920, 30 fps, H.264, 91,130,838 B, sha256 73761e58257d3927…
- FB copy `output/milk sent back fb.mp4`: HEVC, 41.10 s, 9,426,787 B, sha256 691c2968a5998272…
- Thumb `output/milk sent back thumb.jpg` = cover_B (layout A `ed`).

## Gates
- qc_duration (40–150 s): PASS (41.10 s).
- qc_full: Auto checks PASS. LUFS −14.3, true peak −1.6 dB, WER 0.0, no pauses over 1.2 s. Both 2 s sheets viewed (`sheet_01.jpg`, `sheet_02.jpg`).
- qc_v2: overlay-caused spikes 0 on all bands. There are 9 3D-only spikes on the mid band at frames 849–859 (28.3–28.6 s, the divert pan). I inspected frames 847–861 one by one: the camera moves smoothly, and there is no visible flicker.
- lookgate compare --transcribe: look 6/6 PASS, pacing PASS. Motion WARN: still_pct 34.7 and mean_hold 4.67 s, from the slow continuous tracking camera (one camera per beat).
- Probe and check_pops: PASS on all 5 beats (preflight v2).

## Fixes after the first assembly
1. The HOLDING TUBE label jumped across the frame because it was anchored to a fixed point on the tube while the camera tracked the slug. It now rides on an empty that follows the slug, so it stays steady under the stopwatch. Only the anchors were re-exported; there was no re-render.
2. The divert label cue "flow-diversion" was not matched (hyphenated word), so the cue is now "system".
3. lookgate look FAILed (bright and pale stainless). I graded the 3D frames before the overlays: eq saturation 3.0, gamma 0.75, contrast 1.08. The brand amber in the captions and cards is unchanged. Ungraded frames are kept in `frames_v2_ungraded`.

## Known cosmetic notes (logged, not fixed)
- Hook 0–3 s: the small 3D plates (RECORDER, DIVERT, PASTEURIZED) sit behind the card at the top.
- About 29 s: the 3D "DIVERT VALVE" plate is cut at the top edge, and the TWIST card overlaps the PASTEURIZED plate.

## Covers (layout A `ed`; rotation ABS C, then Water Tower C, then milk A)
- cover_A: hook frame (orange divert line to the RAW MILK tank). "This milk made it through." / SENT BACK?
- cover_B (winner): gauge with the needle below the 161 °F mark. "Below 161 °F at the end?" / TURNED BACK

## Chief review (1 Dec)
OK to book. The motion WARN and both cosmetic notes are accepted. Logged, not fixed: at ~0:27 the caption "THE REQUIRED LIMIT" sits over the gauge's 161 °F label.

## Booking
BOOKED via Graph on 1 Dec 2026, ~10:15 MYT: 3 Dec 01:00 MYT ("2026-12-02 12:00" ET; read back 2026-12-02T17:00:00Z). video_id 1706768337552030, post_id 122109910155556485. Uploaded with --chunk-mb 1. The AI label is sent on finish (the post-level #100 is the known harmless error). Cover B is set as preferred. No separate comment task (Mac auto_comment owns it).
