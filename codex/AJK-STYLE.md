> **Irfan, 4 Dec 2026: AJK = any DIY project in the laman rumah.** Not only animals or plants: a home water pump, a fish pond, a coop, a shade, a garden bed all fit. When the project has a living subject (animals, plants, fish) it is present from frame 1 and drives the problems; otherwise the problems come from the site, water, weather or materials.

> **Irfan, 4 Dec 2026: Bar is retired on every Page.** Wherever this file says "Bar", use a stock human presenter from the Mixamo/CC0 library (Malaysian look and dress). Keep the toon recipe, voice and story rules.

> **Irfan, 4 Dec 2026: self-assembly builds.** Wherever this file says Bar/the presenter builds, hammers, fixes or fits something, the project assembles itself, Agro Buff style: parts fly or slide into place, get fastened, and the result works (each part ≈0.5–1.5 s, eased, no pops). The presenter is optional and only stands idle or reacts to one side. No hand/IK contact rigs for build steps.

> **Irfan, 4 Dec 2026 20:29–20:34: cerita mesti develop dan related dari satu scene ke scene seterusnya.** Tiru cara Agro Buff. Jumpa masalah, bagitau solution, kemudian NAMAKAN solution tu. Setiap masalah keluar dari langkah sebelum, atau dari masa yang lalu, pada benda yang sama. Jangan masukkan benda yang tak related. Binaan mesti realistik: solution yang disebut kena nampak siap betul. Contoh fail, reban ayam v2: jaring dawai dikepit pada satu panel depan-kiri sahaja, sisi lain masih tiang kosong, ayam masih boleh keluar, kemudian cerita terus ke hujan. Jaring reban kena mengelilingi seluruh reban, bukan sekerat. “Jaring keliling tempat ayam mengais” ialah pagar laman, bukan dinding reban.

> **Irfan, 4 Dec 2026 20:32: suara.** Guna Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`), bahasa ms-MY. Jangan guna Flash-Lite. Pilih suara yang lebih sesuai cakap Melayu. Jangan kunci nama suara sebelum dengar sampel pendek. Jika rate limit harian, teruskan dalam Gemini project baharu; jangan tunggu, jangan beli, jangan paparkan project ID atau key.

# Anak Jati Kedah · buku produksi

Bar the Builder bekerja di laman rumah Kedah. Satu episod ikut satu benda yang keluarga guna, dari tapak kosong hingga keluarga boleh guna hasilnya. Agro Buff ialah rujukan gaya persendirian. Semua projek, ayat, watak sampingan, model, gambar dan bunyi dibina untuk AJK. [Kajian dua reel](../research/agro-buff/KAJIAN.md)

## Rupa yang perlu keluar dari Blender

- Mulakan dalam scene kosong. Panggil `ajk_kit.bar_v4()` dahulu (pembina Bar mengosongkan scene), kemudian `setup(scene)`. Kit guna EEVEE, Standard, 32 sampel, 1080 × 1920, 30 fps. Render ulang kelima-lima gambar dengan `blender -b --factory-startup --python-exit-code 1 -P branding/ajk/build.py`. [Kit](../pipeline/quality/ajk_kit.py) · [Contoh scene](../branding/ajk/build.py)
- Warna sRGB daripada frame pembukaan tong (0 s, lebar sampel 300 px, median-cut 24 warna). Langit `#A5DFFA` hingga `#BFEEFD`, rumput `#A0C96C`, daun gelap `#638849`, papan `#B78452`, bumbung `#8D5237`, garis `#293A2D`, cerah `#F2F9D4`. Air guna aksen biru kehijauan, berbeza daripada tanah. Sampel warna sahaja. Simpan frame kajian di luar repo.
- `toon(nama, hex)` sambungkan Diffuse → Shader to RGB → ColorRamp CONSTANT → Emission. Tiga tingkat cahaya cukup untuk bezakan sisi kayu dan lipatan lengan. Matahari serong 2.8, sudut 5°, langit gradien dan kad awan ringkas. Letak bayang sentuh pada kaki dan peralatan.
- `outline(scene)` sediakan koleksi kontur Freestyle hijau tua. Pautkan objek utama pada koleksi itu. Tebalkan garis pada hero, kurangkan pada bulu, daun kecil dan muka. Bumbung bertindih, papan bertingkat, bukit bulat dan pokok kelapa berlapis memberi jarak. Biarkan warna muka, tangan dan alat terpisah.
- Bar v4 mewarisi mesh, rig, susuk bahu, mata coklat, janggut pendek, bib “BAR” dan pembaris lipat v3. Tambah topi kebun, kemeja hijau pudar berlengan lipat, seluar kerja dan but getah tinggi. Kulit sawo matang cerah menggunakan tekstur asal dan ramp toon. Kekalkan skala badan apabila kamera masuk ke alat. Cengkam dan uji sentuhan semula untuk setiap aksi baharu.
- `camera(scene, location, target, lens=43)` untuk gerak perspektif 35–50 mm. Guna `width` untuk keratan ortografik. Jejak satu tanda tetap, contohnya kaki reban. Potong ketika tindakan bersambung. Tarik keluar seketika semasa menamakan komponen.
- Panggil `page_plates(scene, cam)` selepas memilih saiz dan lensa. Kekalkan “Anak Jati Kedah” dan “Ilustrasi 3D” dari frame pertama hingga terakhir. Semak semula posisi selepas tukar lensa. Kapsyen BM verbatim 2–5 perkataan di bawah tengah (sekitar 62–70% dari atas), bold putih, tepi gelap, satu kata utama kuning. Alih frasa jika ia menutup mulut paip atau tangan.
- Suara masuk frame 1. Bunyi setempat ikut sentuhan, contohnya hujan atas zink → titisan dalam talang → but pijak jerami. Rendahkan ambience ketika Bar bercakap. [Yard wide](../branding/ajk/yard-wide.png) · [Keratan reban](../branding/ajk/coop-cutaway.png) · [Bar v4](../branding/ajk/bar-close.png)

## Bentuk cerita dan papan cerita

**Acuan rumah untuk semua 20 binaan, ikut cara Agro Buff.** Satu benda sahaja yang dibina dan ditambah sepanjang video. Tiada benda baru muncul tanpa sebab.

1. **Hook, lebih kurang 5–8 s.** Setup murah atau mudah, nampak berjaya cepat. “Kalau korang… Hah, korang dah ada [hasil].” Subjek hidup, jika ada, hadir dari frame 1.
2. **Gagal awal.** “Tapi…” dengan tanda masa (“esok pagi”, “tengah hari”, “satu malam”, “seminggu lepas tu”) dan sebab yang nampak. Jangan buang 13 saat setup sebelum masalah pertama.
3. **Setiap beat lebih kurang 10–14 s, dan mesti related.** Masalah keluar dari solution atau dari masa yang lalu pada benda yang sama. Contoh Agro Buff: span basah terlucut dalam paip, baru net pot. Makan berlebih jadi ammonia, baru tukar air, air buangan jadi baja percuma. Setiap “Tapi…” ialah kejadian yang sudah berlaku, boleh dilukis. “Sebab…” jika perlu, tunjuk punca. “Jadi…” solution dibina atas benda yang sama, dan gambar mesti tunjuk solution tu siap secara realistik, menutup masalah tu. Jangan terus ke masalah seterusnya kalau solution belum selesai.
4. **Namakan solution.** Lepas solution berfungsi, suara cakap “Itulah [nama 2–3 patah]” dan kad tajuk kuning besar muncul, lebih kurang 1.5 s, pada pandangan luas binaan dengan bahagian baru tu terpasang. Setiap solution dalam episod ada nama. Caption Facebook senarai nama yang sama, ikut turutan.
5. **Satu keraguan penonton, sekali sahaja di tengah** (“Eh, tapi bukan ke…?”), dijawab, kemudian sambung ke masalah seterusnya. Ini pilihan, bukan wajib setiap episod. “Rupanya…” masih boleh dipakai jika ia menerangkan punca, bukan sebagai beat yang tak related.
6. **Hujung.** Tunjuk hasil. Recap apa yang tak perlu. Label apa benda tu sudah jadi (“Tu [A], tu [B], tu [C] korang”). Jangan tutup dengan “Tahniah, korang dah berjaya…” semata-mata. Kekalkan komponen yang sudah dipasang sampai akhir.

**Semak related.** Untuk setiap panel, tulis dalam satu ayat: masalah ni datang dari mana, dan solution ni tutup masalah mana. Jika tak boleh jawab, panel tu buang atau tulis semula. Jangan masuk bayang, atap, bekas, pagar atau selak yang tiada sebab dari langkah sebelum.

**Binaan realistik.** Apa yang VO sebut, gambar mesti tunjuk lengkap. Jaring, pagar, dinding, atap atau lantai yang sepatutnya keliling atau tutup satu ruang mesti mengelilingi atau menutup ruang tu, bukan sekerat panel. Close-up boleh tunjuk cara pasang, kemudian wide mesti tunjuk bahagian tu siap di semua sisi yang kena ditutup. Ayam, ikan atau tanaman tak boleh nampak masih terlepas melalui celah yang solution patut tutup.

**Papan cerita.** Sediakan 12–16 panel. Catat saat, VO, masalah, solution, nama solution, gerak kamera, perubahan yang kelihatan dan bunyi. Kekalkan satu tanda arah pada setiap pertukaran sudut. Bezakan hari binaan dengan hari tuaian atau kutipan. BM Malaysia santai, sekitar 2.4 perkataan/s, sasaran 100–140 s dalam had akhir 40–150 s. Simpan soalan interaksi di komen Page.

## Pilot 1 · Reban ayam laman rumah

Bar turunkan raga berisi lima ekor ayam penelur di laman kosong. Apabila rangka pertama berdiri, seekor menyelit keluar. Jaring dawai kimpal dikepit mengelilingi seluruh reban, bukan satu panel, baru masalah tu selesai. Masalah seterusnya datang daripada tempat ayam berpijak, berteduh, tidur, bersarang, makan dan mengais. Beberapa pagi kemudian, tunjuk hasil, recap apa yang tak perlu, dan label apa reban tu sudah jadi. Jangan tutup dengan “Tahniah” semata-mata. [Skrip BM, 14 panel dan kapsyen](briefs/2026-12-03-ajk-pilot-reban.md) · [Pelan 30 hari](calendar-30/AJK-KALENDAR.md)

## Mini-topik kemudian · Hujan lebat, jerami kering

Simpan sebagai demonstrasi saliran selepas siri binaan dari kosong. Tiada slot pilot diperuntukkan.


Demonstrasi ini berfungsi kerana titisan di dua belah ambang boleh membuktikan janji sebelum penonton dengar penjelasan. Mekanisme asas disemak pada 3 Disember 2026. Tapak tinggi bersaliran baik membantu mengelakkan lantai lembap berpanjangan. Talang dan salur keluar mengalihkan air bumbung. Susun ujian kosong dengan dulang jerami kering baharu, isipadu, tempoh, titik curahan dan sudut kamera yang sama. Hasil di bawah ialah babak yang dirancang. Sahkan sebelum rakam VO. [Perumahan ayam, Penn State Extension](https://extension.psu.edu/small-scale-poultry-housing) · [Saluran air bumbung, UMN Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/rain-barrels)

| Shot / masa anggaran | Suara Bar (baca berterusan) | Bingkai, tindakan dan bunyi |
| --- | --- | --- |
| 1 · 0–3 | Kalau korang nak reban kering, alihkan air bumbung. | Dari laman terus tolak kamera ke bibir bumbung. Bunyi titis pertama. |
| 2 · 3–8 | Haa, air keluar kat tepi. Jerami depan pintu masih kering. Dengar bunyi dia. | Ikut air keluar di sisi. Rack focus ke tangan meramas jerami di ambang. Bunyi kerisik. |
| 3 · 8–20 | Mula-mula lain cerita. Pagi tadi Bar buka pintu, selipar terus benam dalam lumpur. Dia dah ganti jerami semalam, pagi ni yang dekat pintu dah melekat sesama sendiri. | Undur ke keadaan asal. Selipar terbenam, angkat gumpal; bunyi sedut pendek. |
| 4 · 20–32 | Bar ingat bumbung bocor. Dia selit dulang bawah rabung. Bila air kena atap, tengah dulang langsung tak bertitik. Yang basah dulu bahagian tepi, betul-betul bawah hujung zink. | Ikut satu curahan dari rabung ke tepi. Dulang tengah kekal pucat. Titis di luar berbunyi lebih kuat. |
| 5 · 32–45 | Sebelah tepi ni rendah sikit daripada laman. Air dari seluruh belah bumbung jatuh atas jalur tanah yang sama. Lecak tu bertakung depan pintu. Sekali ayam pijak, lumpur ikut kaki masuk. | Belah tanah dan lantai dari sisi. Ikut aras takungan ke kesan tapak kaki. |
| 6 · 45–57 | Bar alih reban ke bahagian laman yang lebih tinggi, lepas tu dia naikkan lantai atas kaki reban. Sekarang ada ruang antara tanah basah dengan alas tempat ayam tidur. | Padankan dua tapak dengan patok aras. Buka dinding depan, tolak kamera melalui ruang bawah lantai. |
| 7 · 57–69 | Tapi bunyi air jatuh depan tangga masih kuat. Bar pasang talang sepanjang tepi zink. Hujung sebelah sana rendah sikit. Baru titis dari satu bumbung boleh berkumpul kat satu hujung. | Ikut tangan menyangkut talang. Undur hingga kedua-dua hujung nampak, kemudian ikut aliran. |
| 8 · 69–82 | Bar sambung paip turun. Masa dia cuba, air memang turun elok. Cuma mulut paip menghadap anak tangga. Maknanya dia dah kumpul semua air tadi, lepas tu hantar balik depan pintu! | Jalan turun dalam keratan paip. Satu pancutan kena kaki tangga; henjutan air jelas. |
| 9 · 82–94 | Dia pusing siku paip dan sambung sampai ke rumput yang landai menjauhi reban. Kat sini air boleh terus bergerak. Bar angkat daun yang tersangkut dekat mulut talang. | Putar siku di tangan, jejaki sambungan ke rumput. Bunyi air berubah selepas daun diangkat. |
| 10 · 94–106 | Sekarang Bar letak jerami kering yang baru dalam dulang yang sama. Dia ambil penyiram tadi, isi sampai tanda yang sama, curah dari titik yang sama atas zink. | Match cut paras penyiram dan penanda bumbung. Curah pada kadar sama. Kekalkan saiz ambang. |
| 11 · 106–119 | Tengok hujung paip tu. Air keluar sebelah rumput. Kat anak tangga dah tak ada percikan tadi. Bar ramas jerami dekat ambang. Kali ni bila dia buka tangan, jerami tu terlerai. | Split ulangan dengan skala sama, kemudian full frame jerami terlerai. Dengar kerisik semula. |
| 12 · 119–131 | Petang ni hujan singgah lagi. Ayam naik ikut tangga, Bar masuk letak bekas makanan, dan orang rumah tak perlu angkut jerami baru setiap kali air bumbung turun. | Kembali ke laman; rak makanan kering, air keluar di sisi. Tutup pada bakul jerami yang masih tersimpan. |

Komen Page selepas terbit: “Kat reban korang, bahagian mana paling cepat becak lepas hujan?” Cadangan cover “Hujan lebat, jerami kering”. Sahkan keadaan dalam ujian sebelum guna tajuk itu.

## Pintu semakan

| Gate | Bukti yang perlu diserah |
| --- | --- |
| G0 | Pilih detik Agro Buff mengikut fungsi visual. Contoh rujukan peribadi: tong 0–3 s untuk gerak masuk, 6–8 s untuk cara membingkai gerak subjek; rak 25–34 s untuk nama bahagian. Catat sumber mekanisme, janji pembukaan dan bukti penutup. |
| G1 | Skrip, settings, panel lengkap, masa anggaran, rujukan aset dan tanda ujian sepadan. Semak subjek hidup pada frame pertama, hook 5–8 s kemudian gagal awal, setiap masalah related dengan langkah sebelum, setiap solution dinamakan “Itulah [nama]” dengan kad kuning, solution nampak siap secara realistik (bukan sekerat), dan hujung ada recap serta label, bukan “Tahniah” semata-mata. |
| G2 · chief | Render 540 × 960 bagi setiap beat, pasang bersebelahan penanda aras peribadi pada saiz sama. Proses utama perlu strip 4 fps. Jalankan `tools/vision_qc.py`. Tunggu keputusan chief pada sheet. |
| G3 | Animatik 540 × 960 dengan VO akhir. Laras gerak kepada suara. Lulus 3a/3b/3c untuk pop, kelancaran dan sentuhan. Pastikan air sampai ke tempat yang disebut. Fail jika gambar tak ikut VO, atau jika solution yang sepatutnya keliling atau tutup satu ruang nampak sekerat sahaja. Fail jika satu scene tak related dengan scene sebelum. |
| G4 | Render scene diluluskan pada 1080 × 1920 / 30 fps dengan satu queue. Sambung frame sah; pastikan watermark, arah paip dan aliran kekal. |
| QC · chief | Tonton sheet setiap 2 s dan dengar kedua-dua eksport. Ukur stream gambar, kapsyen, gap, cover telefon dan FB HEVC <10 MB. Jalankan QC penuh + vision. Hantar sheet akhir kepada chief. Mac hantar preview + cover dengan `tools/wa_send_reel.py --review` untuk kelulusan Irfan sebelum Dell menempah. [Aliran gate](ME-GATE.md) |

## 20 projek asli dalam giliran

Untuk semua 20 projek, gunakan acuan rumah di atas. Pilih halangan daripada cadangan di bawah yang boleh ditunjukkan melalui gerak, pertumbuhan atau keadaan subjek hidup. Butir dalam kurungan ialah istilah carian alat atau komponen di Shopee. Sumber di setiap projek menyokong mekanisme teras. Urutan kegagalan dan perkakasan khusus ialah cadangan reka bentuk untuk diuji pada set sebenar.

**Rujukan tambahan mengikut komponen.** Untuk projek 01, 04 dan 19, semak tapak kering, pengudaraan, cengkaman ramp dan akses pekerja pada panduan [Penn State Extension](https://extension.psu.edu/small-scale-poultry-housing). Untuk 02, gangguan aliran dan keseragaman penitis disemak pada [USU Extension](https://extension.usu.edu/irrigation/aic/research/maintaining-and-improving-irrigation-quickguide). Untuk 02, 03, 16, 17, 18 dan 20, pilih medium, lubang keluar, bekas serta jarak tanaman mengikut [UMD Extension](https://www.extension.umd.edu/resource/growing-vegetables-containers-and-salad-tables). Untuk 05, 08 dan 15, padankan jenis pokok dengan para dan sokongan buah pada [UMN Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/trellises-and-cages). Untuk 15, semak cara memotong tangkai semasa tuaian pada [UMN Extension](https://extension.umn.edu/agriculture/specialty-crops/commercial-fruit-production/harvesting-and-storing-melons-squash-and-pumpkins). Gunakan keadaan tapak dan umur tanaman di Kedah untuk ilustrasi musim. Jangan pindahkan tarikh fros atau kalendar tanaman negeri sumber ke kalendar Malaysia.

### 01 · Reban ayam laman rumah

Halaman sisi rumah kampung, Alor Setar. Dari petak tanah kosong, bina reban, ruang berpagar dan sarang yang boleh dicapai dari luar.

Sarang yang terlindung, beralas kering dan berbibir menyediakan tempat bertelur dan memudahkan kutipan. [USU · perumahan, tenggek dan sarang](https://extension.usu.edu/poultry/research/basics-for-raising-backyard-chickens)

Lima ekor ayam menunggu dalam raga ketika Bar mengukur tapak dan memasang rangka berpengaku.

1. Seekor menyelit keluar dari rangka → kepit jaring dawai kimpal mengelilingi seluruh reban, hingga ke bawah, bukan sekerat panel. Lepas wide tunjuk jaring sudah keliling, namakan solution tu.
2. Lima ekor berhimpit di papan kering atas tanah becak → naikkan lantai dan pasang ramp berbilah.
3. Ayam mengibas bulu terkena tempias → panjangkan cucur di atas jaring.
4. Seekor tersisih semasa berebut tempat tidur → pasang tenggek yang muat kelima-limanya.
5. Ayam tinggalkan lekuk terang apabila bayang melintas → pasang kotak sarang beralas di sudut redup pilihannya.
6. Ayam menolak jerami ke belakang kotak. Bar merangkak untuk mencapai alas selepas ayam keluar → pasang pintu kutip dari lorong.
7. Dedak terpelanting apabila ayam mengais → gantung penyuap setinggi dada ayam dan naikkan peminum.
8. Ayam masuk mematuk sawi → pasang pagar laman berselak, dengan sebab dari langkah sebelum. Hujung: hasil, recap apa yang tak perlu, label apa reban tu sudah jadi. Setiap fix sepanjang senarai ni mesti dinamakan.

### 02 · Cili fertigasi empat polibeg

Lantai konkrit belakang rumah teres di Jitra. Pasang tangki, agihan titis dan empat polibeg untuk cili sambal.

Penitis di dalam medium membawa larutan nutrien kepada anak cili. [UKM · penanaman cili secara fertigasi](https://www.ukm.my/kursimpobukm/wp-content/uploads/2025/04/Brosur-Penanaman-Fertigasi-Cili.pdf)

1. Beg rapat menutup lorong kutip → ukur empat tapak kosong (pita ukur).
2. Tanah kebun di atas simen hanyut → susun polibeg berlubang di tanda (polibeg fertigasi).
3. Sabut mampat tinggal poket kering → lembapkan dan gemburkan medium sebelum mengisi beg (blok cocopeat pertanian).
4. Hujung hos utama membuang air sebelum sampai ke cabang → tutup hujung selepas bilas (penutup paip PE boleh tanggal).
5. Tiub tercabut ketika Bar bergerak → cucuk penitis pada medium dan kemaskan laluan (penitis panah).
6. Pokok hujung dapat sedikit larutan kerana tiub terlipat → luruskan, banding isipadu serentak (cawan penyukat).
7. Bancuhan sukar diulang kerana Bar main agak → ukur ikut arahan formulasi dan tahap tanaman (silinder penyukat).
8. Dahan rebah apabila buah bertambah → sokong longgar sebelum kutip (pancang dan klip tanaman).

### 03 · Lorong halia dalam beg lebar

Tepi dapur berteduh di Pendang. Susun tapak beg dan tanam rizom halia makan.

Halia bertunas daripada rizom dan boleh tumbuh dalam bekas bermedium bersaliran baik. [UF/IFAS · ginger](https://gardeningsolutions.ifas.ufl.edu/plants/edibles/vegetables/ginger/)

1. Air berkumpul bawah cucur → undur baris dari curahan bumbung (tali penanda).
2. Bekas sempit menyekat ruang ke sisi → bentang beg lebar (beg tanaman fabrik).
3. Tanah liat memegang air → isi campuran poros untuk bekas (medium tanaman).
4. Ketulan benih tanpa mata tak memberi pucuk dalam contoh → pilih rizom benih bermata sihat (rizom halia makan).
5. Siraman kuat mengorek medium → tukar muncung kepada siraman halus (kepala penyiram).
6. Media cepat kering di permukaan → tutup nipis sekitar tanaman dan periksa kelembapan (sungkup bersih).
7. Bar hampir gali beg baharu kerana semua daun serupa → tandakan tarikh dan pilih rumpun matang (tag kebun).
8. Cangkul mencederakan rizom ketika dituai → rebahkan beg di atas alas dan leraikan dengan tangan (tikar pasu).

### 04 · Rumah itik dengan laman mandi

Kebun kampung dekat Yan. Bina pondok tidur dan ruang basah berasingan untuk itik dewasa.

Air percik dan najis membasahkan alas. Asingkan titik air luar daripada ruang tidur dan tukar alas basah. [Cornell Duck Research Laboratory · housing](https://www.vet.cornell.edu/animal-health-diagnostic-center/programs/duck-research-laboratory/duck-housing-and-management)

1. Tapak pondok rendah bertakung → pilih bahagian bersaliran dan tanda jejak pondok (pancang aras).
2. Tidur terdedah kepada hujan → pasang lindungan berbumbung dan berangin (panel atap).
3. Kaki itik tersekat di bibir bekas → bina laluan landai dengan cengkaman dan pintu keluar (ramp beralur).
4. Percikan mandi sampai ke alas → asingkan kawasan mandi dari pondok (kolam kanvas cetek).
5. Tanah pijakan dekat air menjadi becak → kemaskan tapak bersaliran yang selamat untuk kaki (paver bertekstur).
6. Air minum turut kotor apabila itik mandi → sediakan air minum bersih berasingan dan sentiasa boleh dicapai (bekas minum itik).
7. Baki kawasan tidur lembap selepas hujan → cari dan keluarkan alas basah, ganti yang kering (penyodok alas).
8. Air buangan berpatah ke laluan bersih → halakan ke tempat kutipan yang sesuai di tapak (hos saliran).

### 05 · Para kacang panjang lorong pagar

Lorong tanah di tepi pagar Sungai Petani. Dirikan para bebas dan jadikan sisi yang boleh dicapai sebagai lorong kutip.

Kacang panjang jenis menjalar memerlukan sokongan, lenggai muda sesuai dipetik untuk dimakan. [UF/IFAS · long bean](https://ask.ifas.ufl.edu/publication/HS1268)

1. Para halang pagar dibuka → tanda sapuan pintu dahulu (tali binaan).
2. Tiang tunggal condong → pasang pasangan kaki dan palang silang (pendakap para).
3. Permukaan palang licin tiada tempat berpaut → rentang jaring tanaman (jaring para).
4. Pucuk masih menjalar di bawah jaring → turunkan tali pemandu sampai ke pucuk (tali jut).
5. Batang tercekik pada ikatan keras → tukar gelung longgar (pengikat tanaman lembut).
6. Lenggai terlindung di sebalik pagar → arahkan sulur muda ke sisi kutip (klip para).
7. Sebahagian lenggai berserat kerana ditinggal lama → tanda bunga dan petik lenggai muda dengan kerap (gunting hasil).

### 06 · Rak bongkah cendawan tiram

Stor bersih yang berasingan dari ruang tinggal, Kubang Pasu. Bina rak pengeluaran untuk bongkah tiram matang yang dibeli.

Bongkah yang sudah dikolonisasi membentuk badan buah di bukaan dengan kelembapan, suhu dan udara yang sesuai dengan strain. [Illinois Extension · block farming](https://extension.illinois.edu/mushrooms/block-farming)

1. Bongkah menyentuh lantai basah → naikkan ke rak boleh dicuci (rak plastik).
2. Beg bergolek apabila disusun → pasang penahan individu (baji rak).
3. Cahaya matahari memanaskan satu hujung → teduhkan tingkap dan periksa suhu strain (termometer).
4. Bar tersalah buka beg belum matang → pilih dan tanda bongkah siap berbuah (tag kelompok).
5. Gugus bakal keluar menghadap dinding → pusing mulut bongkah ke lorong (pemegang bongkah).
6. Udara kering dekat rak → ukur kelembapan dan laras kabus sekitar rak (higrometer dan pengabus).
7. Bilik tertutup selepas dikabus → pulihkan pertukaran udara tanpa mengeringkan bongkah (ventilasi berjejaring).
8. Gugus terhimpit dalam baldi selepas dituai → angkut satu lapis ke dapur (dulang hasil).

### 07 · Petak kompos dua ruang

Hujung kebun rumah Baling. Pasang dua petak dan stesen daun untuk mengubah sisa sayur menjadi kompos matang.

Bahan hijau dan perang lembap dengan ruang udara menyokong pereputan. Asingkan campuran matang daripada input baharu. [NC State Extension · composting](https://content.ces.ncsu.edu/extension-gardener-handbook/2-composting)

1. Sisa bersepah di tanah → kelilingi ruang kerja (panel bin kompos).
2. Kulit dapur mendap basah → gaul bahan perang kering (bakul simpan daun).
3. Ranting besar lambat terurai → kecilkan sebelum dicampur (gunting ranting).
4. Hujan memenuhi timbunan → lindungi bahagian atas tanpa menutup udara (penutup bersudut).
5. Tengah memadat lalu berbau → balik dan gemburkan (garpu kompos).
6. Bahan baru bercampur dengan yang hampir matang → alihkan kelompok lama ke ruang kedua (sekat petak).
7. Serpihan kasar tinggal selepas matang → ayak dan pulangkan serpihan ke petak aktif (ayak kompos).

### 08 · Gerbang timun tepi ampaian

Laman teres di Kulim. Bina gerbang atas batas dan laluan terbuka untuk memetik timun.

Para menyokong sulur. Varieti yang perlu pendebungaan memerlukan akses serangga waktu berbunga. [UMN Extension · cucumbers](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/growing-cucumbers)

1. Pokok menjalar ke laluan → dirikan gerbang (rangka para).
2. Kaki rangka bergerak apabila ditolak → tambat di tanah (sauh bumi).
3. Sulur terkulai di ruang kosong → tambah jaring sisi (jaring para).
4. Benih timbul semasa disiram → lembutkan curahan (muncung siram halus).
5. Daun basah terkena semburan berulang → salur air ke tanah (hos resap).
6. Bunga varieti pendebungaan serangga terlindung sungkup jaring → gulung penutup ketika berbunga (klip penutup).
7. Buah besar tersembunyi di sebalik daun → periksa bawah gerbang dan kutip ikut saiz varieti (gunting tuaian).

### 09 · Stesen tadah hujan untuk bunga

Tepi anjung di Kuala Kedah. Bina tapak, tong bertutup dan laluan limpah ke tanah sesuai untuk menyiram pokok hiasan.

Air dari talang masuk melalui skrin, disimpan dan dikeluarkan melalui pili. Lebihan perlu dialih jauh dari asas rumah. [UMN Extension · rain barrels](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/rain-barrels)

1. Tong kosong bergoyang di tanah lembut → buat tapak yang stabil apabila penuh (paver asas).
2. Curahan tersasar → sambung paip turun ke mulut tertutup (penyambung paip hujan).
3. Daun tersangkut di mulut → tahan di skrin yang boleh dicuci (bakul tapis).
4. Nyamuk boleh masuk pada celah bukaan → kemaskan penutup dan jaring halus (mesh serangga).
5. Penyiram tak muat bawah pili → sediakan jarak dan pasang pili sesuai (pili tong).
6. Tong penuh menumpahkan air ke asas → sambung limpahan ke luar (hos limpah).
7. Hujung hos teralih ke tangga → tambat dan uji satu curahan penuh (klip hos).

### 10 · Petak keledek boleh buka

Petak tanah keras di Sik. Bina batas gembur bersisi buka untuk keratan keledek dan kutipan tanpa mencangkul isi.

Keratan berakar membentuk akar simpanan dalam tanah yang sesuai. Angkat dengan cermat untuk mengelak luka. [UMD Extension · sweet potatoes](https://extension.umd.edu/resource/growing-sweet-potatoes-home-garden)

1. Tanah asal keras dan rendah → dirikan batas bersaliran (papan batas).
2. Isi batas berketul → sediakan tanah gembur dicampur bahan organik (garpu kebun).
3. Anak pokok jarang hidup daripada keratan rosak → tanam keratan sihat (anak keledek berakar).
4. Baris seterusnya akan sesak jika jarak dianggarkan → sambung tali penanda dari keratan pertama sebelum menanam yang lain.
5. Tanah muda kering di sekitar akar → siram di zon tanaman dan periksa (hos resap).
6. Sulur menutup pintu sisi → sediakan laluan kerja dan balikkan arah sulur perlahan (penanda lorong).
7. Ubi terluka bila dicungkil dari atas → buka sisi, longgar tanah jauh dari isi (selak panel).
8. Ubi terhentak di lantai → pindah perlahan ke dulang (bakul hasil berlapik).

### 11 · Kotak kompos cacing dua sisi

Ruang teduh tepi rumah di Gurun. Bina tong berudara untuk sisa dapur dan ruang migrasi sebelum kutip kascing.

Alas lembap berudara dan suapan terkawal menyokong cacing kompos. Bahan baru di sisi lain membolehkan sebahagian besar cacing berhijrah sebelum tuaian. [Oregon State Extension · composting with worms](https://extension.oregonstate.edu/catalog/pub/em-9034-composting-worms)

1. Tong di tepi panas → pilih tapak teduh dengan suhu sesuai untuk spesies (termometer probe).
2. Penutup rapat menghadkan udara → buat ruang pengudaraan berjejaring (jeriji halus).
3. Dasar kosong tiada habitat → isi kertas tanpa salutan yang dicarik dan dilembapkan (pencarik kertas).
4. Alas menitis selepas disiram → gaul bahan kering hingga lembap seperti span diperah (kadbod polos).
5. Sisa terkumpul lebih cepat daripada dimakan → kecilkan suapan untuk cacing kompos yang sesuai (penimbang dapur).
6. Lalat hinggap pada sisa terdedah → kambus di bawah alas dan gilir tempat suapan (sudip).
7. Cacing bercampur semasa tuaian → sediakan alas dan makanan di sebelah, beri masa cacing berpindah (tong kompos lebar).

### 12 · Batas bendi untuk gulai

Jalur cerah sebelah pagar di Pokok Sena. Bina batas satu baris dan lorong kutip untuk bendi muda.

Bendi perlukan cahaya dan saliran. Lenggai yang dibiarkan membesar menjadi liat, jadi periksa dan kutip kerap. [Texas A&M AgriLife · okra](https://agrilifeextension.tamu.edu/library/gardening/okra/)

1. Jalur asal terlindung tembok → tanda tempat yang terima matahari (pancang tapak).
2. Air tinggal di alur → tinggikan batas bersaliran (cangkul).
3. Batu menghalang penyediaan baris → pecah ketulan dan keluarkan batu (pencakar tanah).
4. Benih kecil susah dijarakkan → semai di baris bertanda dan jarangkan selepas bercambah (gunting penjarang).
5. Rumpai bersaing dekat pangkal → cabut cetek dan lindung permukaan (sungkup organik).
6. Daun mula melindungi lenggai di sebelah pagar → periksa bawah daun dari lorong kutip (bakul hasil).
7. Lenggai tua keras → tandakan contoh saiz muda dan potong berkala (gunting tuaian dan sarung tangan).

### 13 · Taman tadahan tepi laman

Laman luas di Pendang, jauh dari rumah dan telaga. Bentuk petak cetek berpokok untuk menerima larian air yang sesuai.

Lekukan rata menyimpan air buat sementara. Ujian resapan membantu memilih tapak yang boleh mengosongkannya. [UMN Extension · rain gardens](https://extension.umn.edu/garden-and-home/yard-and-garden/lawns-and-landscapes-in-minnesota/rain-gardens)

1. Tapak pertama lambat surut → buat ujian resapan dan pilih tapak sesuai (pembaris aras).
2. Alur masuk menghala ke rumah → tanda laluan menjauhi asas (tali landskap).
3. Sebelah lekuk terlalu dalam → ratakan dasar (aras spirit).
4. Air masuk mengorek tanah → hampar batu di mulut masuk (batu sungai).
5. Tanah terdedah di tebing → tanam spesies setempat sesuai ikut zon lembap/kering (anak pokok tapak semaian).
6. Tanah di celah anak pokok terpercik → tutup dengan sungkup sesuai (sungkup kayu).
7. Limpahan melepasi tebing ke lorong → bentuk alur keluar stabil ke tapak selamat, uji curahan (batu pelapik alur).

### 14 · Baris serai dapur

Sempadan kebun di Padang Terap. Dari tanah kosong, dirikan baris rumpun serai makan yang mudah dicapai untuk memasak.

Serai boleh dibiak melalui bahagian rumpun berakar. Tuai batang tua dahulu sambil tinggalkan yang muda. [Utah State Extension · lemongrass](https://extension.usu.edu/yardandgarden/research/lemongrass-in-the-garden)

1. Tepi teduh kurang sesuai → tanda jalur kena matahari (pancang tapak).
2. Tanah padat memegang air → gembur dan perbaiki saliran (garpu kebun).
3. Pucuk potong tiada akar → pisahkan bahagian rumpun dengan akar (sudip belah rumpun).
4. Barisan terlalu rapat apabila mengembang → jarakkan pusat rumpun (tali penanda jarak).
5. Bahagian baru cepat kering → siram ke pangkal mengikut kelembapan (penyiram muncung panjang).
6. Daun luar melimpah ke lorong → kemaskan daun yang menghalang laluan servis (gunting kebun).
7. Semua batang terpotong serentak → pilih batang luar yang matang dan tinggalkan anakan (gunting kebun).

### 15 · Para labu mini beranduh

Kebun sempit di Sik. Bina para condong, uji beban dan gantung labu jenis berbuah kecil di bahagian bawah para.

Buah labu kecil boleh disokong anduh yang memindahkan berat ke para teguh dan memberi ruang buah membesar. [UMN Extension · trellises and cages](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/trellises-and-cages)

1. Varieti pilihan terlalu berat → pilih labu menjalar berbuah kecil (benih labu mini).
2. Laluan tertutup bila sulur merebak → dirikan para condong (tiang para).
3. Rangka goyang di bawah beban contoh → tambah pengaku dan tambat sebelum tanam (pendakap silang).
4. Sulur muda tergelincir pada palang → hampar jaring dan pandu lembut (jala tanaman).
5. Buah mula menarik tangkai → pasang anduh terus pada rangka (anduh buah).
6. Ikatan sempit mencengkam buah → pilih bahan boleh mengembang dan semak ruang (jaring anduh anjal).
7. Buah jatuh semasa tangkai dipotong → sokong dari bawah dan turunkan ke bakul (bakul tuaian).

### 16 · Meja semaian anak sawi

Beranda berbumbung di Jitra. Pasang meja dulang, lampu sesuai dan tempat mengeraskan anak benih untuk pindah ke batas.

Cahaya mencukupi mengurangkan pemanjangan anak benih. Sel berasingan dan penjarangan dengan gunting melindungi akar. [UMN Extension · starting seeds indoors](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/starting-seeds-indoors)

1. Bekas di lantai terlanggar → naikkan ke meja stabil (rak semaian).
2. Tanah kasar menghalang semaian seragam → isi medium semaian bersih (campuran semaian).
3. Benih bercampur di satu bekas → guna sel dan label (dulang plug).
4. Semburan kuat menghanyutkan benih → lembapkan perlahan (botol kabus).
5. Batang panjang menghala cahaya sisi → letak lampu sesuai di atas dan laras jarak (lampu semaian boleh laras).
6. Anak berjiran tercabut semasa ditarik → gunting lebihan di aras media (gunting halus).
7. Anak layu apabila terus kena terik → dedah beransur sebelum pindah (dulang angkut semaian).

### 17 · Pulau nanas dalam pasu

Petak cerah di depan rumah Changlun. Bina gugus pasu berjarak dan tanam jambul nanas untuk tuaian berperingkat.

Jambul dan sulur boleh menjadi pokok baharu. Nanas sesuai di tapak bersaliran dan pembesaran memerlukan banyak bulan. [UF/IFAS · pineapple growing](https://ask.ifas.ufl.edu/publication/MG055)

1. Tapak dekat cucur ditenggelami hujan → pilih ruang tinggi bercahaya (pancang tanda).
2. Bekas kecil mudah terbalik → pilih pasu besar yang stabil (pasu tanaman).
3. Air ujian bertakung → guna lubang keluar terbuka, periksa sebelum tanam (kaki pasu).
4. Medium terlalu padat → isi campuran pasu bersaliran (medium pasu).
5. Bahan tanaman rosak di pangkal → pilih jambul sihat dan sedia ikut panduan (pisau kebun bersih).
6. Daun yang membesar menghampiri lorong → jarakkan pasu sebelum daun bertemu (pita ukur).
7. Umur kelompok keliru kerana pertumbuhan lama → tandakan tarikh dan tunggu petunjuk kematangan sebelum petik (tag tahan hujan).

### 18 · Stesen pudina untuk air limau

Sisi dapur di Alor Setar. Bina stesen pasu berasingan dan dulang keratan untuk bekalan daun.

Pudina merebak melalui batang menjalar. Bekas membantu mengehadkan sebaran dan pemotongan pucuk menggalakkan percabangan. [Iowa State Extension · mint](https://yardandgarden.extension.iastate.edu/how-to/growing-mint-home-garden)

1. Pudina menjalar ke batas lain → asingkan dalam pasu (pasu herba).
2. Air bertakung di tapak → sediakan lubang keluar yang bebas (alas kaki pasu).
3. Tanah berat kekal tepu → guna medium pasu sesuai (campuran herba).
4. Batang menjulur ke tanah dan berakar → angkat pasu serta potong pelari (rak pasu).
5. Satu batang panjang sahaja dipetik → cubit atau potong hujung di atas nod (gunting herba).
6. Pasu matang padat → bahagikan rumpun dan tanam semula sebahagian (sudip).
7. Keratan pelapis terlupa disiram → kelompokkan dan periksa kelembapan (dulang anak pasu).

### 19 · Reban ragut beroda

Laman rumput rata di Baling. Bina kandang bergerak bagi ayam lepas fasa perindukan, lengkap ruang teduh, makanan dan air.

Kandang berpindah membolehkan ayam meragut petak rumput baharu sambil kekal dalam ruang terlindung. [Wisconsin Extension · poultry on pasture](https://livestock.extension.wisc.edu/articles/producing-poultry-on-pasture-a3908-01/)

1. Tandakan petak rumput, ukur dan pasang rangka tapak. Rangka terbuka tak membatasi ayam → pasang tiang dan sisi berjejaring (panel jaring kimpal).
2. Kawasan panas tiada teduhan → tambah bumbung separa dan pengudaraan (panel atap).
3. Celah bawah terbuka di tanah beralun → pilih petak rata, laras tepi dan periksa keliling (jalur sisi rangka).
4. Rumput satu petak habis dipijak → rancang petak dan pergerakan berkala (pancang giliran).
5. Rangka terlalu berat diseret → pasang roda angkat dan uji dahulu semasa kosong (kit roda reban).
6. Ayam berisiko tersepit semasa pindah → asingkan di ruang selamat sebelum gerakkan rangka (panel kepung sementara).
7. Bekas terbalik ketika pindah → pasang semula bekas stabil dan semak air serta dedak lengkap di petak baharu (peminum dan penyuap unggas).

### 20 · Kotak sayur bersumbu tepi tangga

Pendaratan luas sebelah tangga dapur di Kulim, jauh dari laluan kaki. Bina peti dua aras dengan takungan untuk sayur daun dalam medium.

Sumbu atau ruang medium bersentuhan membawa air dari takungan ke medium. Lubang limpah sisi mengehadkan aras air. [UMD Extension · self-watering containers](https://www.extension.umd.edu/resource/self-watering-containers)

1. Media jatuh ke takungan kosong → pasang pelantar berlubang dan sokongan (pelantar tanaman).
2. Sumbu licin gagal membawa lembapan dalam ujian → pilih sumbu penyerap yang sudah dibasahkan (sumbu tanaman).
3. Hujung terangkat apabila paras turun → panjangkan sampai ke aras rendah dan pegang pada medium (klip sumbu).
4. Isi dari atas mengganggu anak → buat tiub isian sisi (tiub pengisi).
5. Isian berlebihan menutup ruang udara → buka limpah pada aras reka bentuk (penyambung limpah).
6. Serangga masuk melalui bukaan → tutup isian dan jejaringkan limpah tanpa menyumbatnya (penutup dan mesh).
7. Bar tak sedar takungan kosong → periksa dengan batang celup bertanda dan ulang ujian pada masa sama (batang penyukat).

