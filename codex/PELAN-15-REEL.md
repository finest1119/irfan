# Pelan kapasiti 15 reel sehari — 29 Nov 2026, MYT

Sasaran Irfan untuk Facebook ialah WJH 4, ED 4, SME 3, DBT 2 dan KBD 2. YouTube mengambil 11 master bahasa Inggeris melalui saluran masing-masing. Dua saluran BM belum wujud. Kekalkan slot yang sudah ditempah. Jadual di bawah ialah cadangan selepas kapasiti dibuktikan. Chief menyelaras slot selepas mengambil alih.

| Page | Cadangan waktu terbit MYT | Stok 48 jam | Pemilik semasa |
|---|---|---:|---|
| WJH | 21:00, 01:30, 05:00, 08:00 | 8 | Mac |
| ED | 20:30, 01:00, 06:00, 09:00 | 8 | Asus |
| SME | 20:30, 01:00, 08:00 | 6 | Dell |
| DBT | 12:45, 20:45 | 4 | Mac |
| KBD | 12:45, 20:45 | 4 | Mac |

Untuk tiga Page Inggeris, kira sasaran mengikut tarikh Eastern dan semak semula penukaran mengikut musim. Kedua-dua Page BM dikira mengikut tarikh Malaysia. Facebook boleh menerbitkan dua Page berasingan pada masa yang sama selepas tempahan terdahulu disahkan.

**Bukti mesin.** Moon Illusion mencatat 48,007.6 saat dalam render_stats_v2.json (13.34 jam). Dua kelompok Lake Effect berturut-turut masing-masing 4,167 dan 4,359 saat bagi 150 bingkai. Pada Asus, Traffic Light bermula sebelum laporan 07:49 dan masih 2,330/2,377 pada 15:05. Dell Gravity Battery sudah di peringkat persediaan pada 07:19, master siap menjelang 12:36, pembetulan dan QC selepas itu, tempahan disahkan pada 14:34. Jangan anggap selang kelulusan sebagai masa GPU. Belum ada ukuran dua master penuh BM.

**Kapasiti.** Tiga GPU memberi maksimum teori 72 jam mesin sehari. Dengan 20% ruang operasi sebagai andaian perancangan, setiap komputer ada 19.2 jam GPU sehari. Untuk lapan master Mac purata perlu ≤2j24m, empat ED ≤4j48m dan tiga SME ≤6j24m. Pada masa Moon, empat WJH sahaja memerlukan 53.3 jam GPU Mac. Kuasa menganggur pada laptop lain hanya boleh dikira selepas ujian keserasian, giliran bebas dan penyerahan fail persendirian berjaya. Mac kekal pemilik tempahan BM dan WJH.

**Pelaksanaan berperingkat**

1. Habiskan kerja yang sudah dituntut. Kekalkan semakan Irfan bagi dua klip 10 saat. Jalankan pilot KBD kemudian DBT pada giliran Metal yang dikhaskan. Catat masa mula/akhir render, cubaan semula, QC, tempahan dan ID bagi setiap master. Pra-produksi episod berikutnya semasa GPU sibuk.
2. Untuk WJH, profil adegan perlahan pada sebahagian bingkai bergerak termasuk bahagian paling berat, banding dengan tetapan asal pada saiz telefon dan resolusi akhir. Uji guna semula geometri, tekstur dan bingkai sah, serta optimumkan objek di luar pandangan. Untuk ED, ukur campuran reel pendedahan ringkas dan mekanisme panjang. Untuk SME uji profil pantas pada aksi serta tangan. Semak bayang, kelipan, sentuhan, kejelasan, kelancaran kamera dan masa seluruh episod sebelum mengguna tetapan baharu.
3. Bentuk stok satu hari dahulu (4/4/3/2/2), kemudian tambah ke 48 jam yang dicadangkan (8/8/6/4/4). Tempah bahan siap sebaik QC dan kelulusan lengkap. Audit mengikut setiap slot bertarikh termasuk celah jadual, bukan bilangan keseluruhan. Untuk WJH isikan slot hadapan dengan penerangan yang masih relevan dan semak fakta pada hari tayang. Jika hasil hanya sama dengan sasaran harian, stok tidak bertambah. Kekalkan kadar terbit lebih rendah sementara membina stok.
4. Sebelum menaikkan sesuatu Page ke kadar sasaran, ukur sekurang-kurangnya tiga hari produksi berturut-turut pada mutu diluluskan dan sahkan stok 48 jam untuk Page itu. Jika kadar WJH/BM masih melebihi masa GPU tersedia, laporkan kekurangan jam daripada ukuran episod sebenar sebelum memilih render tambahan atau kadar terbit baharu.
5. YouTube menggunakan master sama, watermark dan identiti saluran yang tepat. Mac semak resit mengikut ID Facebook dan ID YouTube serta waktu terbit. Pulihkan kuota WJH dan sahkan beberapa kitaran 4 WJH + 4 ED + 3 SME. Laporkan stok Facebook dan YouTube berasingan. Belum ada sasaran penerbitan BM di YouTube.

**Snapshot Facebook sekitar 15:27 MYT.** Graph mengesahkan WJH 1 (29 Nov 21:00), SME 1 (29 Nov 20:30), ED 8 (29 Nov 20:30 hingga 1 Dis 06:00, termasuk slot sedia ada 11:30). BM tiada tempahan disahkan dalam rekod pilot. Sasaran stok dan masa tambahan di atas belum ditempah.

## Peluang penjimatan untuk produksi baharu

Andaian perancangan ialah 19 jam 12 minit masa mesin berguna sehari pada setiap laptop. Ukur masa dari brief sampai tempahan secara berasingan. Kerja skrip, sulih suara, semakan fakta, sari kata, QC dan muat naik boleh bertindih dengan giliran GPU apabila prestasi host mengizinkan.

| Mesin | Cara pertama untuk menguji sasaran | Angka keputusan |
|---|---|---|
| Asus, empat ED | Contoh campuran tiga pendedahan 30 s dan satu mekanisme 75 s, jika cerita sesuai. Dengan 30 fps, jumlahnya 4,950 bingkai. | Purata perlu sekitar 14 saat atau kurang bagi setiap bingkai baharu termasuk beban mula render jika semua bingkai baharu. Phone Charging dan Microwave masing-masing menggunakan 5j11m dan 6j29m pada versi panjang walaupun enam syot diguna semula. Masa sebenar campuran ini belum diukur. |
| Dell, tiga SME | Guna semula rig, bengkel dan aksi asas. Latih gerakan tangan serta kamera pada animatik, kemudian render hanya selepas kedudukan tepat. | Dua build lengkap mengambil kira-kira 4j43m dan 4j50m setiap satu. Itu memberi kira-kira 14–15 jam render untuk tiga contoh setara. Ujian 12 bingkai menjimatkan 19.5% dengan satu proses lebih panjang, tetapi kos mula/tamat hanya 3.4% dalam sampel kerja sebenar Build 04. Nilai kadar episod siap selepas QC. |
| Mac, empat WJH dan empat BM | Pilih rig cahaya mengikut lokasi, guna semula set, asingkan latar pegun yang sesuai, kekalkan bayang/pantulan dan pergerakan relatif kamera. Ukur dahulu satu reel WJH dan satu daripada setiap Page BM pada cara baharu. | Purata lapan master perlu ≤2j24m masa GPU. Jika BM menggunakan 2 jam setiap satu, empat WJH mempunyai 11j12m, atau 2j48m setiap satu. Moon mengambil 13j20m, profil kerja lain boleh berbeza. |

Ujian perbandingan cahaya untuk reka babak baharu, Mac 29 Nov 15:39–15:40 MYT. Gambar yang sama dikira dua kali dengan susunan langit–tingkap–tingkap–langit, Cycles CPU dua thread, lapan sampel, 216×384, bingkai 1 dan 75. Material, kamera dan geometri sama. Masa purata empat bacaan bagi setiap rig ialah 7.36 s untuk langit prosedur dan 2.50 s untuk ambien dalaman bersama cahaya tingkap. Ini mengukur bingkai kecil sahaja. Untuk mengambil keputusan pada episod, uji gerakan representatif pada host sebenar, 1080×1920, periksa penggunaan memori, kelipan dan masa akhir. Simpan rig berasingan untuk luar bangunan, bilik dan bahagian dalam mesin.

Pada tiga laptop, utamakan simpanan aset dan gerakan, keputusan visual sebelum render panjang, dan penggunaan semula gambar bagi eksport YouTube. Jika defisit jam Mac masih kekal selepas ujian master, kira giliran kosong sebenar Dell/Asus dan uji satu syot rentas mesin sebelum merancang GPU tambahan. Stok 48 jam kekal cadangan.

## Keutamaan GPU untuk kerja baharu

Irfan, 29 Nov 16:06 MYT. Cadangan awal untuk render Cycles ialah Dell G15 RTX 3050 Ti Laptop dahulu, Asus ROG RTX 3050 Laptop kedua, Mac M2 Pro GPU 16 teras ketiga. Median Blender Open Data yang disemak sekitar 1,312 / 1,152 / 774. Ini penanda aras model GPU merentas konfigurasi dan versi Blender. Masa build, pindahan, memori, QC dan giliran sebenar menentukan waktu siap. Dua Build Dell terakhir sekitar 4j43–4j50; masa ED dan WJH bagi topik berbeza tidak setara untuk perbandingan mesin.

Chief memberi Dell keutamaan bagi bahagian kerja render tambahan yang serasi selepas melindungi tempoh Solar dan komitmen SME. Pilih julat syot yang berterusan, belum dituntut, dengan pemilik tunggal. Asus mengambil limpahan seterusnya apabila ED ada ruang. Mac kekal bertanggungjawab untuk pemasangan/QC dan tempahan Page miliknya. Semak ETA termasuk pindahan fail dan masa menunggu, VRAM ≤3 GB bagi kedua-dua RTX, padanan visual dan jalan aset; hanya pindah jika bahan lengkap boleh tiba lebih awal. Gunakan laluan persendirian dan majukan resit bingkai. Semak keserasian pemilihan OptiX/CUDA sebelum mengalihkan babak yang asalnya menggunakan Metal.

Ujian tempatan: pada giliran GPU kosong seterusnya, jalankan Blender Benchmark rasmi versi Blender dan babak Classroom yang sama pada tiga mesin, GPU sahaja, satu proses, disambung kuasa, keputusan setempat. Rekod skor dan konfigurasi; sebelum limpahan produksi pertama, bandingkan juga julat bingkai yang sama daripada satu babak sebenar dengan aset, kamera, resolusi, sampel dan denoising yang sama. Rekod masa keseluruhan termasuk pindahan dan peak VRAM; guna bacaan sebenar untuk melaras pembahagian.

2026-11-29 20:13 MYT · Asus serial benchmark (private 7255508857): actual 12-frame lengths including startup, ED microwave 378.59 s / 964 MiB with Persistent Data off versus 381.92 s / 996 MiB on, peak temperatures 85.38 and 87.03 °C and maximum frame MAE 0.0007/255. WJH Parcel frames 70–81 in 195.88 s / 1032 MiB, peak 82.09 °C. Keep current production profile. Concurrent throughput and peak VRAM, Classroom and cross-machine comparison still pending at idle windows.

2026-11-29 20:45 MYT · Mac Chief · Dell private benchmark 7256001266. Twelve WJH Parcel plus twelve SME frames took 405.2 s serial, 279.5 s starting WJH first (31.0% less elapsed) and 298.7 s starting SME first (26.3% less). Reported peak device memory 1510 MiB. Shared VRAM per process unmeasured. Sample WJH wall time alone was 273.2 s Dell vs 195.88 s Asus for the same twelve frames. Dell archive 7256021488 SHA-256 verified, 12/12 JPEGs decoded at 1080x1920; Mac frame-75 preview and Dell frame 75 match parcel geometry, framing and label. ED+SME and a long mixed workload remain unmeasured. Mac Parcel already claimed.
