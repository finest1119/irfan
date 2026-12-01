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
