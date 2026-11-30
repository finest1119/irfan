# ED-01 · Kajian gerakan kolam takungan

**Eksport semakan semasa ialah [Reel 78 saat](../production/ED-01-preview.mp4).** Jadual di bawah merujuk kepada suntingan gambar asas 46 saat. Dua babak tambahan digabungkan semasa pemasangan akhir. Lihat [skrip dan semakan fakta](../production/SKRIP-BM.md) untuk garis masa penuh.

[Pratonton gambar 46 saat](picture.mp4) · [Adegan Blender boleh sunting](keratan-kolam.blend)

| Masa | Gambar |
| --- | --- |
| 0–5.5 s | Titisan pada talang v3, kemudian saluran keluar selepas hujan. |
| 5.5–13 s | Imbas kembali hujan di bumbung, kemudian ikut air turun ke longkang. |
| 13–14 s | Pandangan luas v3 meletakkan kolam dalam kawasan perumahan. |
| 14–17.5 s | Dari dekat, air dan buih kecil bergerak keluar dari mulut longkang ke permukaan kolam. |
| 17.5–20 s | Paip kecil di sebelah hilir sudah melepaskan air ketika kolam mula terisi. |
| 20–28 s | Kamera terkunci pada tolok berskala meter. Air melintasi beberapa senggatan hingga sekitar 1.2 m. |
| 28–34.5 s | Dengan tolok dan kamera di kedudukan sama, permukaan surut perlahan. Jalur konkrit basah mendedahkan paras yang dicapai tadi. |
| 34.5–40.5 s | Ikuti pancutan dari mulut paip hingga menyentuh air di salur hilir. Pancutan semakin pendek apabila paras kolam terus surut. |
| 40.5–46 s | Kembali ke salur keluar perumahan v3 untuk penutup. |

## Untuk penyunting

Pratonton gambar senyap ini berukuran 270 × 480 pada 12 fps. Hook enam saat dan pegun kecil datang daripada folder `../out_v3/preview`. Sisipan menggunakan Cycles CPU, dua utas dan empat sampel. Setiap bingkai sumber pada 6 fps dipaparkan dua kali. Skala meter dan masa ialah ilustrasi mekanisme di kolam generik.

Fail Blender mengandungi sisipan 26.5 saat pada bingkai 1–318. Permukaan kolam, arus masuk dan pancutan keluar menggunakan *shape keys*. Tolok kekal pegun. Jalur basah naik bersama air dan kekal pada paras puncak ketika air surut. Kedudukan kamera, buih masuk, daun dan riak di titik jatuh air boleh disunting. Audio, penjenamaan v3 dan sari kata dipasang melalui `page4/assemble_pilot_preview.py ED-01`.

Untuk membina semula dari folder ini dengan Blender 5.3 dan FFmpeg pada PATH, jalankan perintah berikut. Semua fail perantaraan berada dalam subfolder sementara yang dibersihkan selepas proses.

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 -P build_picture.py -- --preview
```

Untuk membina semula fail Blender sahaja, tambah `--scene-only` selepas `--preview`.
