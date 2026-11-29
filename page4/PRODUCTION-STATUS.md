# Produksi BM v2 · 28 November 2026

**2026-11-29 11:24 MYT · Irfan meluluskan kedua-dua pilot BM v2** untuk render akhir, QC dan penerbitan. KBD pengisar kayuh (Fenrir, 83 s) dan DBT kolam takungan (Sadaltager, 84 s) menunggu giliran Metal Mac. Belum ada tempahan Facebook yang disahkan. Mulai reel kedua, ikut arahan 13 rujukan dalam STYLE.md setiap Page.

| Pilot | Tempoh dan bingkai master | Fail semakan | Sampul A |
|---|---|---|---|
| Kita Buat Dia | 83.00 s · 1,992 | [Preview Fenrir](kita-buat-dia/pilot_sme01/production/v2/KBD-BM-v2-360p.mp4) · [SRT BM](kita-buat-dia/pilot_sme01/production/v2/audio-gemini/sari-kata.srt) · [Suara panduan](kita-buat-dia/pilot_sme01/production/v2/KBD-BM-v2-360p-panduan.mp4) · [Skrip](kita-buat-dia/pilot_sme01/production/SKRIP-BM-v2.md) | [Pelan Turbin](kita-buat-dia/pilot_sme01/production/v2/sampul-A.jpg) |
| Di Belakang Tabir | 84.00 s · 2,016 | [MP4](di-belakang-tabir/pilot_ed01/production/v2/DBT-BM-v2-360p.mp4) · [SRT BM](di-belakang-tabir/pilot_ed01/production/v2/audio-gemini/sari-kata.srt) · [Skrip](di-belakang-tabir/pilot_ed01/production/SKRIP-BM-v2.md) | [Selak C4b](di-belakang-tabir/pilot_ed01/production/v2/sampul-A.jpg) |

## Rakaman dan projek Google

Di Mac, rakaman Gemini menggunakan akses CLI Free melalui Keychain. Sari kata rakaman sebenar dijajarkan dengan Whisper. Fail suara panduan setempat menggunakan eSpeak NG.

| Pilot | Suara panduan | Suara Gemini untuk master | Fail env digunakan | Projek kuota Google digunakan |
|---|---|---|---|---|
| KBD | ms+m3 | Fenrir · gemini-3.8-flash-tts | Tiada | Gemini CLI Free (configured Keychain credential; project ID unverified) | <!-- audio-KBD -->
| DBT | ms+m1 | Sadaltager · gemini-3.8-flash-tts | Tiada | di-belakang-tabir | <!-- audio-DBT -->

## Bahan penerbitan pilot

| Pilot | Kapsyen dan soalan komen | Pilihan sampul A pada saiz telefon |
|---|---|---|
| DBT | [Kolam takungan](di-belakang-tabir/pilot_ed01/production/v2/kolam%20takungan.post.md) | Pilihan 1 “Hujan dah reda. AIR DARI MANA?” membiarkan air di mulut paip jelas. [Pilihan 2](di-belakang-tabir/pilot_ed01/production/v2/sampul-A-pilihan-2.jpg) menggunakan tiga baris di atas paip. |
| KBD | [Pengisar kayuh](kita-buat-dia/pilot_sme01/production/v2/pengisar%20kayuh.post.md) | Pilihan 1 “Kisar tembikai GUNA KAKI?” menunjukkan buah yang dikisar serta kaki Bar. [Pilihan 2](kita-buat-dia/pilot_sme01/production/v2/sampul-A-pilihan-2.jpg) menonjolkan hasil jus. |

Kedua-dua pilihan menggunakan bingkai pilot dan aset branding_v3. Semak semula sampul dengan bingkai master. Teks Facebook sedia sebagai draf untuk semakan pilot akhir. Pada 2026-11-28 17:11 MYT, Meta Business Suite memaparkan nama Page dan butang Create Reel bagi DBT (1455488984316806) serta KBD (1501607803030816). Klien Graph khusus kedua-dua Page masih belum disahkan. Kelulusan Irfan untuk pilot direkodkan di atas.

## Render dan pemasangan penuh oleh Chief

Jalankan dari akar repo. Mac ini menggunakan Gemini CLI Free melalui Keychain. Rakaman yang sudah lulus semakan pertuturan digunakan semula. Fail `audio-gemini/cues.json` merekodkan suara, model, kaedah akses dan cap jari skrip. ID projek bil tidak dapat disahkan daripada Keychain. Jika menggunakan projek kuota tertentu, ganti `--keychain-project` dengan `--project "ID_PROJEK"`.

```sh
python3 -B page4/reel_v4_audio.py KBD --source gemini --keychain-project
python3 -B page4/reel_v4_audio.py DBT --source gemini --keychain-project

python3 -B page4/kita-buat-dia/pilot_sme01/build_sme01_v4.py
.venv/bin/python -B page4/assemble_v4.py KBD

python3 -B page4/di-belakang-tabir/pilot_ed01/build_ed01_v4.py
.venv/bin/python -B page4/assemble_v4.py DBT
```

Setiap pembina menghasilkan satu PNG bagi setiap bingkai di `out_v4/full/frames/`. Cycles menggunakan Metal dan CPU apabila tersedia, dengan 72 sampel adaptif, AgX, motion blur dan OpenImageDenoise. Ulang perintah yang sama untuk menyambung bingkai yang tertinggal. Pemasangan menulis `KBD-BM-v2-1080p.mp4` atau `DBT-BM-v2-1080p.mp4` ke `production/v2/` pilot berkenaan, dengan trek audio berlabel BM dan sampul A daripada bingkai master.

Untuk menyemak suara Gemini sebaik sahaja rakaman siap, guna semula gambar pratonton dengan `.venv/bin/python -B page4/assemble_v4.py KBD --preview` dan `.venv/bin/python -B page4/assemble_v4.py DBT --preview`. Setiap perintah menghasilkan MP4 `360p` berserta sari kata yang diselaraskan dengan rakaman sebenar.

## Semakan gambar dan bunyi

**DBT · 2026-11-28 18:06 MYT.** Preview gambar 360 × 640 dengan suara panduan berdurasi 84.00 saat dan mengandungi 2,016 bingkai. Semakan meliputi 42 bingkai sepanjang reel serta 14 bingkai khusus. Pada 22–26 s air masuk melalui pembetung dan kamera beralih ke tolok. Pada 69–77 s, garis basah di atas paras semasa menunjukkan air sudah surut, dan paip bawah masih mengalir. Tulisan pada tolok lebih mudah dibaca dalam syot rapat. Dua rakaman Sadaltager tersimpan. Percubaan pada 17:50 MYT mengesahkan had harian; masa reset seterusnya 29 Nov 16:00 MYT. [Jadual kuota Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)

**KBD · 2026-11-28 17:28 MYT.** Preview Fenrir 360p siap. Fail H.264/AAC berdurasi 83.00 saat dengan 1,992 bingkai dan 86 kad sari kata. Semakan pada saiz telefon meliputi 42 bingkai sepanjang reel dan 12 bingkai khusus untuk penggelek. Sekitar 24.5–25.5 s, tangan Bar menanggalkan penggelek licin dan memasang penggelek getah ketika tanda aci pegun. Pada 27–29.6 s, tanda putih kembali berputar dalam sudut rapat yang sepadan dengan ujian awal. Render penuh masih menunggu giliran WJH.

Kedua-dua pratonton menggunakan gambar Cycles 360 × 640 pada lapan sampel gerakan sesaat, dengan kad suara dan eksport H.264 pada 24 fps. Master menghasilkan gambar berasingan untuk setiap bingkai 24 fps. Sampul Layout A berukuran 1080 × 1920. Pratonton menggunakan bingkai hero 540 × 960 untuk sampul, manakala pemasangan penuh mengambil bingkai hero 1080 × 1920.

| Eksport 360p | Gambar / audio bermula | Tempoh gambar / audio | Bingkai video dinyahkod | Audio AAC BM · 48 kHz |
|---|---|---|---:|---|
| KBD | 0.00 / 0.00 s | 83.00 / 83.00 s | 1,992 | −17.14 LUFS · −1.20 dBTP |
| DBT · suara panduan | 0.00 / 0.00 s | 84.00 / 84.00 s | 2,016 | −17.43 LUFS · −1.26 dBTP |

- **KBD.** Satu kamera mengikut Bar v3 dari pedal ke pemacu, jag, meja dan gelas. Lima ujian menunjukkan cengkaman penggelek, jajaran sawat, buah membaji bilah, getah penutup dan getaran meja. Kayuhan terhenti ketika Bar menyentuh mesin. Ketukan pembaris dan hujan di atas zink menandakan usikan episod seterusnya.
- **DBT.** Sudut Track A berasingan mengikut titis, daun dan air dalam satu taman. Ulangan pada tolok yang sama membandingkan longkang lebar dengan takungan. Bukaan tinggi, daun, limpahan dan hakisan mempunyai pandangan ujian berlabel. Pendedahan kembali ke paip pembuka.
- **Ranap ED v3.** Dua laporan macOS merekodkan SIGTRAP semasa penilaian mesh dan penulisan PNG. V4 membekukan modifier statik sebelum air dibina, menjalankan animasi natif dalam kelompok dan mengasingkan cubaan semula CPU. Semakan CPU melepasi bingkai 1 hingga 8 berturut-turut dengan shutter master. Dalam simulasi kod keluar 133 selepas bingkai pertama, pembina mengenal pasti PNG kedua yang terpotong dan bingkai ketiga yang hilang, kemudian menyiapkan kedua-duanya melalui cubaan semula CPU. Pengesahan Metal sebenar dibuat pada Mac Chief.
- **Sari kata.** Kesemua 86 kad KBD dan 71 kad DBT muat dalam ruang selamat pada 360p dan 1080p, sehingga dua baris. Perbezaan antara mula kad suara panduan dan bingkai video terdekat maksimum 21 ms. Kad “Getahnya terlipat.” masuk pada 53.82 s ketika Bar memeriksa penutup. Kad “Daun tersangkut di situ.” masuk pada 44.51 s ketika jeriji memintas daun.

Untuk mengulang ujian lapan bingkai pada Metal, jalankan `python3 -B page4/di-belakang-tabir/pilot_ed01/build_ed01_v4.py --preview --head-check` pada Mac Chief. Log menunjukkan peranti Cycles yang dipilih.

[30 topik DBT mengikut jangkaan tarikan](di-belakang-tabir/TOPICS-v2.md)

<details>
<summary>Arkib produksi v1</summary>

# Status produksi · Reel BM pertama

**28 November 2026 (MYT) · Preview untuk semakan Chief.** Setiap pilot kini mempunyai dua babak penerangan tambahan, narasi BM dan sari kata mengikut rakaman. **Peraturan produksi Facebook ialah setiap Reel mesti lebih daripada 60 saat.** Sasaran untuk kedua-dua pilot ini ialah 75–90 saat. Pakej ini menggunakan logo v3 yang diluluskan. Fail MP4 semakan berukuran 360 × 640, 12 fps, dengan suara mono AAC.

## ED-01 · Di Belakang Tabir

[Mainkan preview 78 saat](di-belakang-tabir/pilot_ed01/production/ED-01-preview.mp4) · [Skrip, babak dan sumber](di-belakang-tabir/pilot_ed01/production/SKRIP-BM.md) · [Sari kata BM](di-belakang-tabir/pilot_ed01/production/sari-kata.srt) · [Babak kolam Blender](di-belakang-tabir/pilot_ed01/review/keratan-kolam.blend) · [Nota bina semula](di-belakang-tabir/pilot_ed01/review/REVIEW.md)

**Semakan aliran kolam · 28 November 2026.** Keratan kolam kini menghubungkan tiga pemerhatian dalam narasi BM.

| Saat | Apa yang kelihatan |
| --- | --- |
| 14–20 | Arus berbuih keluar dari mulut longkang dan masuk ke kolam. Syot berikutnya menunjukkan bukaan paip hilir yang lebih kecil sudah melepaskan air. |
| 20–28 | Dengan kamera dan tolok pegun, air naik melintasi beberapa senggatan sehingga sekitar 1.2 m. |
| 28–34.5 | Air surut perlahan pada tolok yang sama. Jalur basah pada dinding kekal di paras puncak. |
| 34.5–37.25 | Air masih keluar dari mulut paip dan jatuh ke salur hilir. |
| 37.25–53.25 | **Babak tambahan.** Anak panah mengukur tinggi permukaan kolam di atas bukaan paip. Apabila beza tinggi berkurang, pancutan memendek. |
| 53.25–69.25 | **Babak tambahan.** Graf model menunjukkan puncak aliran keluar yang lebih rendah dan lebih lewat daripada puncak aliran masuk. |
| 69.25–78 | Kembali kepada pancutan dan aliran ke hilir untuk kesimpulan dan ajakan mengikuti Page. |

Semakan fakta merujuk penerangan Torricelli untuk bukaan yang melepaskan air ke udara, serta contoh hidrograf takungan bagi satu kejadian hujan. Graf menggunakan aliran relatif daripada model ilustrasi. [OpenStax, Teorem Torricelli](https://openstax.org/books/college-physics/pages/12-3-the-most-general-applications-of-bernoullis-equation) · [PUB, Pengurusan air ribut](https://www.pub.gov.sg/Public/KeyInitiatives/Flood-Resilience/Stormwater-Management) · [Georgia DOT, rajah 2.7-8](https://www.dot.ga.gov/PartnerSmart/DesignManuals/Drainage/Stormwater%20Design%20Guide.pdf)

Dalam model, air berada pada kira-kira 0.50 m pada saat ke-20, 1.23 m pada saat ke-28 dan 0.85 m pada saat ke-34. Jalur basah kekal pada paras tertinggi. Sari kata dalam eksport kecil berada di bawah senggatan tolok dan mulut paip.

Pembukaan menggunakan logo A **Selak**, warna identiti C4b, label “Ilustrasi 3D” dan tarikh ramalan JPS. Taman perumahan ialah model generik. Teks isu merujuk ramalan pada 26 November 2026.

## SME-01 · Kita Buat Dia

[Mainkan preview 84 saat](kita-buat-dia/pilot_sme01/production/SME-01-preview.mp4) · [Skrip, babak dan sumber](kita-buat-dia/pilot_sme01/production/SKRIP-BM.md) · [Sari kata BM](kita-buat-dia/pilot_sme01/production/sari-kata.srt) · [Babak pemacu Blender](kita-buat-dia/pilot_sme01/review/friction_drive.blend) · [Nota bina semula](kita-buat-dia/pilot_sme01/review/VISUAL-PREVIEW.md)

**Semakan pertukaran penggelek · 28 November 2026.** Kedua-dua ujian menggunakan syot kayuhan Bar v3 yang sama, diikuti pandangan dekat tayar dan penggelek dari kedudukan kamera yang sama.

| Saat | Apa yang kelihatan |
| --- | --- |
| 14–21 | Bar mengayuh. Dalam pandangan dekat, tanda pada tayar bergerak sementara tanda pada penggelek licin tertinggal. |
| 21–29 | Roda berhenti. Jari Bar menggenggam penggelek licin dan menariknya keluar. Selepas hujung aci kelihatan terdedah, Bar memasukkan penggelek getah beralur, membuka genggaman dan menarik tangannya sebelum roda berpusing semula. |
| 29–34 | Syot kayuhan pertama diulang. Kamera kembali ke tanda tayar dan penggelek pada pembesaran asal supaya cengkaman baharu boleh dibandingkan. Selepas itu kamera menjejaki tali sawat ke pengisar. |
| 36.08–53.08 | **Babak tambahan.** Dua anak panah di titik sentuhan menunjukkan gerakan permukaan tayar dan penggelek yang sehala walaupun arah putaran berlawanan. |
| 53.08–72.08 | **Babak tambahan.** Pembilang menunjukkan 1.00 pusingan tayar dan 5.73 pusingan penggelek dalam model tanpa gelinciran. |
| 72.08–84 | Kembali ke tali sawat, bilah, tuangan dan ajakan mengikuti Page. |

Nisbah dikira daripada jejari model Bar, 0.55 m dan 0.096 m. Semakan menggunakan hubungan antara laju tangen dengan jejari dan laju sudut. [OpenStax, Rotational Variables](https://openstax.org/books/university-physics-volume-1/pages/10-1-rotational-variables) · [Geometri model Bar](kita-buat-dia/pilot_sme01/review/build_cutaway.py)

Semakan pada fail Blender mengesahkan roda dan pemacu kekal pegun sepanjang pertukaran. Dalam eksport akhir, sari kata berada di bawah genggaman Bar. Tiga pasang bingkai yang diperiksa pada syot kayuhan pertama dan kedua menunjukkan kedudukan kaki serta kamera yang sama.

Pembukaan menggunakan logo C **Pelan Turbin**, label “Ilustrasi 3D” dan konteks bertarikh 17 November 2026. Gerai Bar ialah rekaan. Penampilan watak menggunakan aset **Bar v3** yang diluluskan.

## Audio dan sari kata

Kedua-dua preview menggunakan bacaan BM Malaysia oleh suara Achird (Gemini 3.8 Flash TTS), dengan bunyi latar yang dijana secara tempatan. Kad sari kata dipecah berdasarkan frasa BM dan dipadankan dengan masa pertuturan menggunakan Whisper berbilang bahasa. Narasi, termasuk ajakan mengikuti Page, boleh disemak bersama teks dalam MP4. Setiap folder `production/` mengandungi campuran audio dan fail SRT yang boleh disunting. [Skrip pemasangan preview](assemble_pilot_preview.py) menggabungkan gambar asas Blender dengan rajah bergerak, suara, sari kata dan logo v3. Folder `production/sisipan/` menyimpan rakaman suara baharu, bahan audio dan sari kata asal serta masa frasa bagi setiap babak.

Rekod TTS terkumpul ialah 340 token input dan 2,067 token output untuk ED-01, termasuk satu bacaan awal babak paip yang diganti, serta 337 token input dan 1,919 token output untuk SME-01. Amaun bil sebenar belum disahkan.

## Semakan eksport

Kedua-dua MP4 berjaya dinyahkod sepenuhnya. ED-01 mempunyai **936 bingkai dan 52 kad sari kata sepanjang 78.00 saat**. SME-01 mempunyai **1,008 bingkai dan 54 kad sepanjang 84.00 saat**. Kedua-duanya lulus julat 75–90 saat dan syarat melebihi 60 saat. Kedua-dua trek audio AAC 48 kHz sepadan dengan tempoh gambar. Aras bunyi bersepadu ialah −16.5 LUFS untuk ED-01 dan −16.4 LUFS untuk SME-01.

## Perkara khusus untuk semakan Chief

- **ED-01.** Sisipan menggunakan geometri air beranimasi pada 6 fps dalam eksport 12 fps. Untuk semakan telefon, lihat senggatan yang dilintasi air semasa naik dan surut, kemudian titik jatuh pancutan di salur hilir.
- **SME-01.** Pada saiz telefon, semak sama ada jari Bar yang melepaskan penggelek getah dan perbezaan putaran antara dua ujian mudah dilihat. Buah dan tuangan menggunakan geometri beranimasi.
- **Kedua-duanya.** Semak bacaan suara Achird pada ayat sebenar. Sari kata dan visual sudah dipratonton pada skala telefon dalam fail tempatan. Semakan dalam aplikasi Facebook pada peranti fizikal masih terbuka.

## Sempadan kerja dan giliran render

Kerja selepas arahan mengehadkan skop menggunakan CPU untuk preview kecil. Chief memegang giliran render penuh, hanya **selepas set WJH Ahad, 29 November 2026 selesai dan selepas 08:00 MYT**. Render penuh belum dijadualkan. Semak framing, kesinambungan gerakan, sebutan BM dan keterbacaan pada telefon sebelum memuktamadkan babak.

Tiada penerbitan Facebook, token, commit atau push untuk produksi ini.

</details>

**29 Nov 06:34 MYT — DBT.** Percubaan awal untuk rakaman Sadaltager ketiga menerima HTTP 429 (had harian). Dua daripada sembilan rakaman sah tersimpan. Percubaan automatik seterusnya kekal 29 Nov 16:01 MYT.

**Projek Google Cloud khusus · 29 Nov 2026.** Di Belakang Tabir: `di-belakang-tabir`. Kita Buat Dia: `kita-buat-dia`. Kedua-duanya dicipta dalam Cloud Console dengan My Billing Account 2 dipilih. Rakaman sedia ada menggunakan konfigurasi terdahulu; penggunaan TTS dan caj pada projek baharu belum diuji.

**2026-11-29 07:02 MYT** DBT ED-01 menggunakan projek sendiri di-belakang-tabir (My Billing Account 2). Dua rakaman asal diguna semula. Rakaman ketiga lulus pada projek sendiri. Percubaan projek lama pukul 16:01 dibatalkan.

**2026-11-29 07:04 MYT · DBT ED-01** Preview kecil siap di page4/di-belakang-tabir/pilot_ed01/production/v2/DBT-BM-v2-360p.mp4. Suara Sadaltager, 2 rakaman asal dan 7 daripada projek di-belakang-tabir. Semakan eksport lulus bagi 2,016 bingkai, 360×640, video dan audio 84 saat, 71 kad sari kata. Menunggu semakan Irfan.
