# Preflight v1: Five bars and a spinning app (Asus, Claude, 30 Nov)

Stills at f60 / f200 / f400 / f680 / f1000 (hook / radio / queue / server / outro), Cycles OptiX 16 spp fast profile, 0.5 scale, world hometown_usa, stops from page3/scripts/ed-11-five-bars.json. TTS done (37.65 s, all beats aligned, notes "").

Verdict: FAIL (do not full-render).
- f60 hook (hand_phone): blocky "hand" + phone, toy look; NO bars and NO spinner on screen - the hook can't read.
- f200 radio (cell_tower): OK.
- f400 queue (suburb_wide): OK town, but upper half is a bare green plane; no visible "other phones".
- f680 server (data_center): flat white roof + bare grass = bare plane; no server, no two clocks.
- f1000 outro: still on the data-center roof (plan: backout starts late); should be back at the phone.
Needed: phone screen UI (bars + spinner, resolves at end), crowd of phones near the cell, server-room interior (edge_server_room / dc interior) with the two clocks, hand at quality level; then re-preflight.

# Preflight v3 (PASS) - 30 Nov
New reusable kit page3/blender/ed_kit.py (opt-in via episode oneshot.kit; other episodes unchanged): phone screen UI (5 bars, spinner that resolves into the picture at outro +2.6 s), organic metaball hand with skin SSS (thumb on the glass, fingers on the edge), crowd of 34 glowing phones linked to the cell site (queue beat only), server room restyle (dark rack doors + status LEDs, dimmer hall, tray moved up) with a radio clock (teal, stops at server +5.6 s) and server clock (amber, keeps running). Hook has its own close camera (42 mm, 32 cm); server beat moved to edge_server_room; server spark off.
Stills f40 / f200 / f400 / f700 / f1125 = preflight_v3.jpg. Remaining minor: upper part of the queue wide is open fields.
EEVEE vs Cycles (eevee_vs_cycles.jpg: hook + server, Cycles | EEVEE): near-identical; EEVEE ~2 s/frame vs Cycles ~5-6 s -> full render in EEVEE.

# Final QC (30 Nov 07:45 MYT) - EEVEE 1080x1920, 1131 frames
- 37.70 s (master h264 + FB hevc), FB 9.69 MB, -14.3 LUFS, true peak -1.5 dB, WER 0.058. qc_full PASS.
- qc_v2: overlay spikes only at f529-534 = the "OTHER PHONES" tracking label gliding with the camera as it leaves the town (checked 1:1, smooth, no blink) -> false positive, SKIP.
- MUST-FIX found and fixed: (1) outro showed the server room while the voice said the picture loads -> backout now runs f850-939, phone holds 6.4 s, picture resolves at outro +4.5 s; server clock stops at outro +1.2 s, radio clock stopped at server +5.6 s. (2) blocky stand-in body covered the phone in the closing hold -> hidden when the kit hand is on.
- Covers layout A (neighbours moka = B, traffic light = B): A = hook frame (bars + spinner), "Five bars. So why is it" / "STILL LOADING?"; B = queue wide, "Your bars only measure" / "THE RADIO LINK".
