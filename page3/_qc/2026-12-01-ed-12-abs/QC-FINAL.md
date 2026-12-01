# ABS final QC (1 Dec 2026, Asus)

- Master `anti lock brakes.mp4`: 41.27 s, 1080x1920, 30 fps, H.264, 210,677,734 B, sha256 3ad0ce5ea420ce19…
- FB copy `anti lock brakes fb.mp4`: HEVC, 9,671,361 B (9.67 MB), sha256 c16861b39d83ae97…
- Grade: eq saturation 1.55 over the EEVEE master (the ungraded master is kept in the workdir).
- qc_full: **PASS**. -14.3 LUFS, true peak -1.3 dB, WER 0.018, lead 0.15 s, tail 0.9 s, no mouth noise. Both sheets viewed frame by frame.
- Duration: 41.27 s, at least 40 s (pipeline/qc_duration.py OK).
- qc_v2: mid-band spikes at f494-514 with overlay-caused = 0. These come from the spinning tone-ring teeth and the signal pulses in the 3D; checked frame by frame, no fault.
- Fixes after the first full render: the sensor camera no longer brushes the tyre (probe every 2 frames: PASS); the sensor label waits for "heading" so it only shows once the sensor is visible; the release x-ray marks are now semi-transparent (no yellow shards).
- lookgate compare: **look and motion all PASS** (sat_mean -1.31 after the grade). Overall verdict WARN on pacing only: words/s -1.69/-1.73, hook_words -1.79, words_first_3s -2.12. These are fixed by the verbatim 4-word hook ("That wheel just stopped. The car didn't.") and the 0.6 s beat gaps needed for the 40 s floor. Pacing metrics never FAIL by design.
- Covers (layout C, `ed_c`; rotation: Five bars A, 1 Dec 20:30 → traffic light B, 2 Dec 01:00 → ABS C):
  - A, hook frame f60 (wheel + cone): "That wheel stopped." / "THE CAR DIDN'T". **Pick.**
  - B, release cutaway f230: "Your brakes let go" / "ON PURPOSE".
