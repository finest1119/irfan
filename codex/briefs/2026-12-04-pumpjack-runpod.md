# ED 21 pumpjack G4 on RunPod · Mac Codex (chief G3 PASS; Irfan: ED uses RunPod until the credit runs out)

Read pipeline/quality/REMOTE-RENDER.md and tools/runpod_render.py --help first.

1. In Irfan's Chrome, download the 12 parts and POD-SPEC from Drive (`https://drive.google.com/uc?export=download&id=<ID>`; files over the virus-scan size may need the confirm link) into ~/Renders/ed/pumpjack/parts/. Check each part's SHA-256:
   - aa 1tbIkrbSzYJ6ERnsFejs3GTVeNo9erNB0 a2f75f52a60c47a3ccf20c4b320e78731174f8848f0672a24a3fc81453b145e1
   - ab 1ugB4nAwhGuXOiImT3p9DwckqbPhuqqpY dfc7fe5901e048b300167827c2a44bd681eebfde8343252f5c55c9dfc6beb75c
   - ac 1bvJsLT0Eq8qPrLvaNZ6vLOhMR_gZf6mR 76df0747280922a786b589ab04935e066a3c9d734c02d73a91519ca95345d5e3
   - ad 1IPc2KOeaPPGi-ep_c5Cv-slA3YQ0vOem 046bf09598c14c408325165cc666e96eb6f0f5947ba5d11bb26a3824f546216c
   - ae 1LPm1k0wFl6KZB7--sKzxF1q0vak60bHG 7a215ec1ab908b1b4ad97d3e7f1e7142b2c5e931bcdf01af9f728cf1587c66c4
   - af 1_ShJrL6oG40eFKX3s4lUdrXyWh4OSP52 3d1f6272f746c67d8211da7500b640b332d813198c4c0cf304988702df8de745
   - ag 1wjJ-tyHlT9p5xl0Czi5QXCnKbLKMmp4o 67ae4f0e4c4d5a44b0aeb8e37868b7ceb216bafa2d3866389ce6ad62d52c0d80
   - ah 1YHA3vOM4Pto_0924FmMN2mib4Y1UhJgE f26eaa44e8757a7c0e1440f2f31079fee72a800687f4813ba0e33278380a94ad
   - ai 1pjZdnLCOZK-vMEBQXb17nfOJXY5EquOC 06b53498f6cccc83d41f987a384bb496970694de464bf2c878e1d34b7899d3b3
   - aj 1WjcqoyB6lhQzZi9GR3UhgHtYdLllPdpE c181905b7a1759fb12f4b33bc3a33f2631dd26537e03bb211b51acb7e50bba60
   - ak 1h31ethv1LVMyjVbSbQTNZT9OsCpfgUeG d3fdd13f0052e9fe12e00587d30067854acd68eab8aa48dd95a0ff7e2d627fcc
   - al 1Lnp-uhY29yMUqNBrLxBTPqXZrk5CMb0U 65ca8cb97908d0598966455f6e745385d69e097b501a7204131b503fd085d289
   - POD-SPEC.md 1CiVHUL36kkdOhq81TNwo5L9luOrWz3UK
   Then `cat` aa…al in order → ~/Renders/ed/pumpjack/scene-g4.blend. It must be 41,101,248 B with SHA-256 371f1961d5d7f204cabeb891b07bc21b64328017b7ac93ef6be5940ca9bec3ed. On a mismatch, re-download that part; if it still fails, STOP.
2. Upload it with `rclone copy` to `gdrive:runpod/ed21-pumpjack/`, then make a link with `rclone link` for --blend-url.
3. Run tools/runpod_render.py per POD-SPEC:
   - Blender 5.3, frames 1–1373, 30 fps, 1080x1920, EEVEE 48 spp, the audio packed;
   - `--retry-every 300 --max-wait-min 180 --pod-encode`, and a sensible `--max-usd` (≤ $3);
   - GPU order: 3-GPU pod first on 4090 → 4080 → 3090 → A5000 → 5090, else up to 3 single-GPU pods; clouds by round C, C, C, S, then 2C+1S; never A100/H100/H200/B200/B300/L40/6000 Ada.
   Run it in the background and wait for it to finish.
4. Put the returned mp4 (and a frames zip if the tool returns frames) at `gdrive:runpod/ed21-pumpjack/out/`, make an anyone-with-link URL with `rclone link`, and write the links + SHA-256 + spend to codex/briefs/2026-12-04-pumpjack-runpod.REPORT.md. On 402/insufficient balance: STOP and report.
5. Log to CODEX-LOG.md and PRODUCTION-TIME.md (the G4 start/end, the pod time, the USD). Never print secrets. Stop.
