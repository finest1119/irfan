# Anak Jati Kedah rebrand · Mac · 3 December 2026

**The AJK production assets are ready. Facebook still shows Kita Buat Dia.** Graph confirmed Page ID 1501607803030816 before the writes and returned the following state after them. [Before-state record](../../page5/STATE-BEFORE-AJK.md)

| Facebook field | Verified result |
| --- | --- |
| Name and username | Graph refused both writes (HTTP 400). Final read-back returned Kita Buat Dia and @kitabuatdiamy. |
| About, description and category | Both text writes returned HTTP 400. About still contains the original Bar bio, description has no value, category is Education. The about error named `pages_manage_metadata`. |
| Profile picture | Uploaded as unpublished photo 122096406471574590. The retrieved 1080 × 1080 image matched the new avatar. Applying it required `pages_manage_metadata`. The active profile image matched its before-state digest. |
| Cover | Uploaded as unpublished photo 122096409675574590. The retrieved 1640 × 624 image matched the new cover. Applying it required `pages_manage_metadata`. The active cover still has ID 122093435895574590 and its original digest. |

## Langkah manual · Mac Irfan, Chrome, Facebook

1. Klik gambar profil → **See all profiles** → **Kita Buat Dia**. Pastikan Page ID 1501607803030816.
2. **Nama:** Gambar profil Page → **Settings & privacy → Settings → Page setup → Name → Edit**. Isi **Anak Jati Kedah** → **Review change** → masukkan kata laluan terus dalam Facebook → **Request change**. Semak nama pada profil selepas Meta meluluskan.
3. **Username:** Pada **Settings → Page setup → Name**, pilih **Username → Edit**. Cuba `anakjatikedah`, kemudian `anakjatikedah.my` dan `ajk.laman` jika perlu. Tunggu Facebook mengesahkan ketersediaan → **Save changes**. Buka semula pautan awam dengan handle yang disimpan. Ketersediaan belum disahkan.
4. **Bio:** Buka profil Page → **Edit bio** di Intro (atau **Edit Page → Bio**) → tampal **Bar buat projek laman, kebun, ternak ayam & itik, dan DIY luar rumah. Ilustrasi 3D.** → **Save**. Jika **About → Edit Page info → Additional information** tersedia, simpan ayat yang sama di situ. Buka semula profil dan semak.
5. **Gambar profil:** Profil Page → ikon kamera pada gambar profil → **Upload photo** → pilih [avatar.png](../../branding/ajk/avatar.png) → kekalkan tengah → **Save**.
6. **Cover:** Profil Page → **Edit cover photo → Upload photo** → pilih [cover.png](../../branding/ajk/cover.png) → pusatkan Bar dan tajuk → **Save changes**. Muat semula profil dan periksa kedua-dua gambar pada desktop dan telefon.

## Production handoff

- [AJK production bible](../AJK-STYLE.md) · [Reusable Blender kit](../../pipeline/quality/ajk_kit.py). The bible includes Bar v4, the BM voice and caption treatment, gates, 20 sourced project leads and Shopee categories.
- Three original 1080 × 1920 EEVEE tests show the [yard wide](../../branding/ajk/yard-wide.png), [coop cutaway](../../branding/ajk/coop-cutaway.png) and [Bar close-up](../../branding/ajk/bar-close.png). The avatar was checked at 40 px and the cover in a centred 16:9 mobile crop.
- **Pilot 1 — Hujan lebat, jerami kering.** The 12-shot BM script follows roof water to the coop doorway, then shows a raised floor and a redirected outlet. The planned 131-second story ends with the same measured pour and a fresh tray of straw. The physical test and pilot approvals are pending.
- Updated [operating rules](../../AGENTS.md), [Page records](../../page4/PAGES-CREATED.md), [dashboard instructions](../../DASHBOARD-UPDATE.md) and [thumbnail direction](../../branding/THUMBNAIL-STYLE.md). The dashboard retains its existing `kbd` storage keys.
- Reel activity: none. Git commits and pushes: none.
