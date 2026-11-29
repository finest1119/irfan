# Kalendar produksi empat Page · 1–30 Disember 2026

[Buka kalendar Excel](../../outputs/01a2205f-c8cf-7071-8183-2eae1b05e27d/Kalendar-30-hari.xlsx). Setiap tab boleh ditapis mengikut tarikh, tajuk, gaya atau status. CSV di bawah ialah rekod editorial yang digunakan oleh Chief dan automasi.

| Page | Rekod | Slot mengikut tarikh editorial | Pemilik produksi |
|---|---|---|---|
| Everyday Decoded | [120 episod](ED.csv) | 07:30, 12:00, 17:00, 20:00 Eastern | Asus |
| Self-Made Engineer | [90 binaan](SME.csv) | 07:30, 12:00, 19:00 Eastern | Dell |
| Di Belakang Tabir | [60 episod](DBT.csv) | 12:45 dan 20:45 MYT | Mac |
| Kita Buat Dia | [60 binaan](KBD.csv) | 12:45 dan 20:45 MYT | Mac |

Tarikh mula dipilih supaya semua 30 hari editorial penuh berada selepas tempahan sedia ada yang disahkan pada 29 November. Dalam bulan Disember, 1 Disember 12:00 Eastern bersamaan 2 Disember 01:00 MYT. Excel menunjukkan tarikh dan waktu Malaysia bagi setiap slot. Sasaran editorial mengikut [pelan kapasiti](../PELAN-15-REEL.md). Tempahan sebenar memerlukan master yang lulus QC, kebenaran Page dan resit Facebook. Jika kerja sedia ada siap awal, pemilik boleh menggunakan slot lebih awal yang dibenarkan. Tandakan keluaran asal sekali dan isi slot perancangannya dengan topik bebas.

## Cara pilih gaya

| Page | Keputusan pada peringkat skrip dan storyboard |
|---|---|
| ED | Setiap baris memilih format berdasarkan apa yang menjawab soalan penonton. Ikut aliran untuk proses tersembunyi, samakan keadaan untuk perbandingan, undur dan ulang untuk insiden, atau ubah skala untuk ukuran yang sukar dibayangkan. Bagi mesin berbilang bahagian, tambah komponen ketika fungsinya diperlukan. Contoh brek antikunci pada 1 Disember menunjukkan kenapa sistem melepaskan sedikit tekanan ketika pemandu masih membrek. |
| SME | Setiap binaan mengekalkan masalah, cubaan yang gagal, pembetulan dan ujian semula Bolts. Kolum gaya menentukan penekanan kamera seperti mengikut bahagian bergerak, membuka keratan mekanisme atau memadankan dua ujian. Jaga kesinambungan Musim 1. |
| DBT | Ikut satu benda atau aliran melalui lokasi yang penonton Malaysia kenal. Kolum gaya menentukan bila perlu ikut laluan, bandingkan dua keadaan, atau perlahankan gerakan untuk nampak bahagian tersembunyi. |
| KBD | Struktur Bar v3 kekal “Tapi… Jadi…” dengan ujian semula. Kolum aksi pula menetapkan benda yang sangkut, titik sentuhan dan hasil yang penonton boleh periksa. |

### Pemilihan topik ED

Sebelum isi slot, tulis apa yang penonton nampak dalam tiga saat pertama, apa yang mereka jangka akan berlaku, dan apa yang berlaku sebenarnya. Kenal pasti dua langkah sebab-akibat yang boleh ditunjukkan serta imej penutup yang menjawab persoalan pembukaan. Kalau jawapan habis sebaik sahaja satu komponen dinamakan, cari premis lain. Guna ujian ini pada seluruh kalendar dan setiap tajuk gantian. Contoh 13 Disember ialah rover yang mendarat dengan rodanya sedangkan enjin pendaratannya terbang pergi.

## Bukti tapis · 29 November, sekitar 18:00 MYT

- Graph bagi identiti ED menunjukkan 24 reel terbit dan lapan tempahan. Semakan turut meliputi resit ED dan versi pendek yang telah diganti. Phone Charging, Microwave Turntable, Moka Pot dan tajuk lain yang sudah ditempah dikeluarkan daripada perancangan baharu. Kemas kini selepas audit awal: Traffic Light kemudian disahkan ditempah pada 2 Dis 01:00 MYT, slot kedua 1 Dis ET. Tajuk 5G mengambil slot pertama yang bebas. Water Tower v2 menunggu keputusan Irfan ke atas klip pembukaan.
- Graph bagi identiti SME menunjukkan tiga build terbit dan satu ditempah. Build 01–04 dikeluarkan. Build 05 dan 06 mewakili kerja Dell yang sama.
- Senarai reel terbit Facebook bagi DBT dan KBD masing-masing memulangkan sifar. Tab *Scheduled* Meta Business Suite bagi ID 1455488984316806 dan 1501607803030816 masing-masing menunjukkan *No scheduled posts*. Dua pilot v2 yang diluluskan menjadi slot editorial pertama. Kekalkan giliran render Mac sedia ada.
- Kolum sumber menjejak asal idea. Sahkan dua sumber fakta ketika menyediakan skrip. Rujukan berita lama dalam bank topik memerlukan semakan tarikh sebelum dijadikan pembukaan.

## Semakan isu Malaysia setiap pagi

Automasi **Semakan pagi isu Malaysia untuk DBT dan KBD** berjalan pada 08:15 MYT untuk kedua-dua Page. Gunakan [SOP isu semasa](../../page4/ISU-SEMASA-SOP.md). Tanya sama ada kejadian baru itu mengubah pengalaman harian penonton, sama ada dua sumber berasingan menyokongnya, dan sama ada ada mekanisme yang boleh ditunjukkan sebelum isu luput. Tanpa calon yang kuat, teruskan topik asal.

Jika calon lebih baik, pilih satu baris bebas pada Page yang sesuai. Baca status terkini pemilik, ledger dan Facebook. Simpan baris asal dalam `PERTUKARAN.md` dengan tarikh MYT, kunci tarikh/Page/slot, tajuk asal, tajuk ganti, gaya, sebab dan sumber. Semak log ini sebelum mengulangi perubahan. Ganti dalam CSV Page tersebut dan kekalkan dua baris sehari. Untuk pilot atau kerja yang sudah dituntut, rujuk Chief dan kekalkan baris sedia ada. Selepas 30 Disember, gunakan kalendar bertarikh terkini apabila tersedia.

Eksport semula buku kerja dari akar projek menggunakan Node dalam pakej kebergantungan Codex Desktop:

```sh
"$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node" codex/calendar-30/export.mjs
```
