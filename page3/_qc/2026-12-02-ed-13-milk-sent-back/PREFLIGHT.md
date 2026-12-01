# Milk preflight: "The milk that gets sent back"

Episode `page3/episodes/2026-12-02-ed-13-milk-sent-back`, builder `page3/quality/ed_milk.py` (EEVEE, Quality v5:
assetlib concrete_floor_01 / white_plaster_02 / studio_small_08 HDRI). Slot target: 3 Dec 01:00 MYT (2 Dec 12:00 ET).

## Fact gate (PASS, 1 Dec)
Sources: FDA PMO 2023, 21 CFR 1240.61, Oregon ODA HTST Study Guide, CFIA HTST guidance.
- Confirmed: 161 °F / 15 s for milk under 10 % fat without added sweeteners.
- Confirmed: holding time is the fastest particle's flow time at the sealed maximum flow.
- Confirmed: the thermal-limit sensor sits at the holding-tube outlet, and the FDD diverts sub-legal milk back to the constant-level tank.
- Confirmed: holding time is tested (salt conductivity at installation and every 6 months), not measured live.
- Script edits accepted by the chief: hook "made it through the hold" and outro "turned back at the end of the hold" (diversion happens at the tube outlet, not the plant exit).

## Voice
Gemini Sadaltager, transcript-only prompts, beat gaps 0.5 s, voice.wav **41.11 s**. Alignment 96-100 %.

## Beats
| Beat | Picture |
|---|---|
| hook | At the tube outlet: the teal forward line ("FINISHED SIDE") rises and the divert line drops. An orange milk parcel exits the hold, the gauge needle falls into the red, the valve flag turns red, and the parcel turns down the divert line, which lights orange ("BACK TO RAW TANK"). |
| tube | The camera rides with the parcel up the cut-away, upward-sloping serpentine holding tube; a stopwatch beside it fills. |
| flow | The same holding section shown twice, vertically. The slow flow reaches the top with a full teal clock; the fast flow gets there early with the clock short (red). |
| divert | Gauge close-up with teal (legal) and red (sub-legal) zones. The needle drops on "falls", then the camera pulls to the valve as it diverts. |
| outro | Both outcomes: the forward line glows teal and the divert stream glows orange back to the balance tank. Pulls wide over the plant, then lands on the opening valve frame. |

## Gates
probe.py PASS on all 5 beats (min-dist 0.2). The heat-exchanger plates are marked as hanging from the guide bars, the gauge and recorder as line- or wall-mounted, and the pump head now sits on its base. check_pops PASS on all 5 beats (the valve flag colour change is spread over 10 frames).

## v2 (after chief review of v1: "too sparse and abstract")
`preflight_v2.jpg`, 17 stills at 0.5 scale.
1. **Milk reads as milk.** Opaque cream-white product in the glass sight sections. The tracked slug is white with a soft glow and two thin teal marker rings; the rings turn red-orange when it is rejected. Orange is used only for the rejected state (the divert-line light).
2. **Dairy context in the first frame.** The hook opens on the valve and its two labelled ports above a polished stainless **RAW MILK** balance tank (welded seams, sight glass with the milk level, legs). Silo tanks (SILO 1/2, handwheels) sit behind; the plate-heat-exchanger stack and TIMING PUMP (red seal tag) are labelled; granite-tile floor with stainless drains; tiled wainscot.
3. **Pipes.** Brushed anisotropic stainless with tri-clamp fittings (ferrules, band, wing nut) at the joints. Glass only on the holding-tube sight runs, the divert sight section and the flow columns.
4. **Stopwatch.** Crown, cap and pusher, 12 tick marks, a red "15 s" target at 12 o'clock, a sweep hand and a teal fill arc.
5. **Flow beat.** Same layout with the material upgrade (stainless feet and caps, glass sight columns, tri-clamps), labelled SLOW FLOW / FAST FLOW. The fast clock arc is orange.
6. **Depth props.** Ceiling and wall light fixtures, a blue hose coiled by the drain, handwheels, labels (RECORDER, DIVERT VALVE, PASTEURIZED, HOLDING TUBE, HEAT / COOL), and hangers on the holding-tube stand.
Kept unchanged: hook timing, gauge needle into red, valve flag turning red, divert-line light.
Gates: probe PASS on all 5 beats (silo shells marked as leg-supported), check_pops PASS on all 5.
