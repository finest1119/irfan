# SME-01 · Gambar bergerak untuk semakan

**Eksport semakan semasa ialah [Reel 84 saat](../production/SME-01-preview.mp4).** Jadual di bawah merujuk kepada suntingan gambar asas 48 saat. Dua babak tambahan digabungkan semasa pemasangan akhir. Lihat [skrip dan semakan fakta](../production/SKRIP-BM.md) untuk garis masa penuh.

`picture.mp4` ialah rentetan gambar senyap untuk suntingan BM, 270 × 480, 12 fps. Identiti Bar, lokasi, basikal, jag, dan gelas hidangan datang daripada rintis v3. Segmen pemacu, tangan Bar yang menukar penggelek dan tuangan ialah animasi 3D. Tangan menggunakan mesh, tekstur kulit dan pelarasan bentuk daripada asas watak Bar v3.

| Saat | Visual |
| --- | --- |
| 0–6 | Gerak kamera rintis v3 memperkenalkan Bar mengayuh dan jag tembikai. |
| 6–10 | Pandangan gerai menghubungkan buah dalam bakul dengan Bar dan basikalnya. |
| 10–14 | Kamera mendekati penggelek dan jag berisi ketulan buah. |
| 14–15.5 | Bar mengayuh, dilihat dari sisi. Sudut dan petikan kayuhan ini digunakan lagi pada ujian kedua. |
| 15.5–21.1 | Keratan dekat menunjukkan garisan tayar melintasi penggelek logam yang tertinggal. Pemacu kemudian berhenti. |
| 21.35–24.3 | Lengan baju biru Bar masuk. Ibu jari dan jari lain menggenggam pemegang, menarik penggelek logam lurus keluar dari aci, kemudian mengangkatnya ke tepi. |
| 24.6–28.25 | Bar membawa masuk penggelek getah beralur dengan muka berwarna emas. Dia menjajarkannya dengan aci, memasangnya, membuka genggaman dan menarik tangan ke luar bingkai. |
| 28.6–30.5 | Selepas tangan keluar, roda mula bergerak. Petikan kayuhan yang sama muncul pada saat 29–30.5. |
| 30.5–34 | Ujian kedua menggunakan bingkai dan kadar kayuhan yang sepadan dengan ujian pertama. Penggelek kini berpusing mengikut tayar. |
| 34–38 | Kamera mengikut tali sawat ke gear, aci, bilah dan buah. Ketulan melurut ke bawah ketika jus terkumpul. |
| 38–41 | Kembali ke jag sebenar pada basikal Bar selepas ujian. |
| 41–45 | Tuangan dari luar bingkai mengisi gelas. Aliran menipis apabila paras jus menghampiri bibir gelas. |
| 45–48 | Gelas jus siap di atas kaunter gerai untuk penutup dan ajakan ikut. |

## Bina semula

Jalankan dari direktori ini, menggunakan Blender 5.3, FFmpeg dan Python 3. Nama `blender` di bawah merujuk kepada binari Blender tempatan.

```sh
blender -b --threads 2 --factory-startup --python-exit-code 1 -P build_cutaway.py -- --preview
blender -b --threads 2 --factory-startup --python-exit-code 1 -P build_pour.py -- --preview
blender -b friction_drive.blend --threads 2 --python-exit-code 1 -P check_handling.py
python3 assemble_picture.py
```

`friction_drive.blend` menyimpan pemacu, penggelek berasingan, tangan Bar dengan bentuk genggaman boleh sunting dan kamera keratan. Mesh tangan kiri diambil daripada fail sumber CC0 Quaternius yang digunakan oleh pembina Bar v3. Tekstur kulit yang digunakan telah disertakan di dalam fail Blender. Kedua-dua skrip menggunakan Cycles CPU, dua utas, 216 × 384 dan 8 fps untuk syot baharu. Pengadunan bingkai membawanya ke 12 fps dalam suntingan. PBR, cahaya tiga arah dan pinggir berjejari digunakan pada komponen utama. Perspektif pemacu dipermudahkan untuk menampakkan sentuhan tayar, gerakan tali sawat dan ujian berpadanan. Jus, serpihan buah dan tuangan menggunakan geometri beranimasi. Jari digerakkan daripada 15 sendi tangan asal. Semakan pada kedua-dua penggelek mengukur sentuhan kelima-lima jari pada pemegang. Perbezaan antara titik pad terdekat dan permukaan pemegang kurang daripada 0.6 mm. Pemampatan geometri kulit paling dalam pada titik ujian juga sekitar 0.6 mm. Tangan berada lebih 0.9 m dari pusat aci sebelum gerakan bermula semula. Dua tempoh ujian mempunyai pertambahan sudut tayar yang sepadan mengikut sampel. Skrip semakan boleh dijalankan semula menggunakan arahan di atas.

Modul tangan ialah syot dekat lengan kiri Bar. Kedudukan badan penuh ketika menukar penggelek dan pergerakan bendalir simulasi resolusi penuh tidak dimodelkan dalam pratonton ini.
