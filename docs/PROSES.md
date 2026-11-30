# Proses: Poster WSD 2026 "Kurang teliti, atau kurang jelas melihat?"

Diperbarui 1 Des 2026. Langkah mengulang dari nol ada di [REPRODUKSI.md](REPRODUKSI.md).

## 1. Langkah dari awal sampai final

1. Baca panduan lomba dan formulir; catat syarat (`docs/BRIEF.md`).
2. Tiga draf awal dan riset (angka Kemenkes, pengalaman KKN skrining mata); satu arah dikunci: buku tulis anak, nilai 40, "Kurang teliti!".
3. v5 poster datar, lalu v7 adegan 3D Blender dengan tipografi berlapis; v7 menggantikan v5 sesudah uji banding.
4. Masukan pembaca: v7 terlalu padat. v8 memangkas isi, mengganti huruf, memperbesar judul, meluruskan teks selain judul dan pita, membuat meja dari noise prosedural.
5. Render tiga lapis di Blender (utuh, masker, meja), komposit teks yang ikut cahaya lampu, ekspor PDF A3 300 dpi dan carousel Instagram.
6. Unggah carousel, isi formulir, kirim 30 Nov 2026.

## 2. Alat

| Alat | Versi atau paket | Dipakai untuk |
|---|---|---|
| Blender (Cycles) | 5.3.0 | adegan 3D dan render |
| Python | 3.13 | tekstur, tulisan tangan, komposit, ekspor |
| numpy, opencv-python, pillow, pymupdf, scikit-image, fonttools | `requirements.txt` | tekstur, gambar, PDF |
| Playwright + Chrome | Chrome 158, sambungan port 9333 | render teks HTML jadi lapisan transparan |
| Plus Jakarta Sans, Atkinson Hyperlegible Next | OFL 1.1 | huruf poster dan secarik skrining |

## 3. Prompt penting

Prompt tidak dipublikasikan di repo (keputusan pemilik, 30 Nov 2026: hasil karya yang ditonjolkan). Alat bantu: Claude dan ChatGPT.

## 4. Alasan keputusan kreatif

| Keputusan | Pilihan | Alasan |
|---|---|---|
| Konsep | buku tulis anak dengan koreksi merah "Kurang teliti!" dan secarik Hasil Skrining Mata | kesalahan salin dari papan tulis bisa karena penglihatan; menyentuh pengalaman orang tua dan guru |
| Warna | meja biru tua (#06112A sampai #1D4290, argumen skrip render), judul krem #F4EEE2, teks gelap biru #0B1A3F, pita dan penanda langkah hijau limau #D3F53B (`src/poster-v8.html`), koreksi merah | biru gelap membuat lampu dan kertas menonjol; merah adalah warna koreksi guru; limau menandai kata kunci dan langkah |
| Huruf | Plus Jakarta Sans (judul, teks), tulisan tangan sintetis dari Segoe Print dan Ink Free | terbaca cepat di layar kecil; tulisan tangan membuat adegan terasa nyata |
| Acuan | panduan lomba ("informatif, kreatif, mudah dipahami masyarakat umum") dan masukan pembaca | v8 dibuat lebih sedikit kata dan lebih jelas cara bacanya |

## 5. Yang gagal dan pelajarannya

- v7 terlalu padat dan terasa poster penelitian; v8 memangkas isi.
- Pita stabilo yang ujungnya terselip di bawah buku terbaca seperti bendera atau stiker; dipakai pita lurus.
- Tulisan tangan sintetis awalnya terbaca "Kur ang" karena jarak huruf; dikoreksi per pasangan huruf.
- Lampu di bidikan "di balik layar" tampak seperti lampu gantung karena lengannya satu silinder sederhana; di poster hanya kapnya yang tampak.

## 6. Rincian teknis: tiap benda

Semua angka di bawah diambil dari kode (`src/3d/adegan_v8.py`). Satuan dunia = meter.

### Buku tulis
- **Halaman** adalah jaring titik (mesh) yang tingginya dihitung rumus `z_halaman`: halaman naik dari lipatan tengah, ada punuk halus dekat jilid, dan kerutan kecil (gelombang sinus berlapis) supaya kertas tidak rata seperti pelat. Sudut kanan bawah sedikit terangkat (`angkat_kanan`).
- **Tumpukan halaman** di bawahnya adalah balok yang atasnya mengikuti lengkung halaman, dengan dinding berlapis dan tepi kertas yang sengaja tidak rata (`mesh_tumpukan`).
- Buku diputar 4 derajat di meja (`--rot_buku 4`) supaya tampak miring dan hidup.
- **Bahan kertas**: warna dari peta tekstur `kanan_albedo.png`, tonjolan mikro dari `kanan_tinggi.png` (serat kertas dan bekas tekanan pensil/pulpen), permukaan kasar (roughness 0,86) dengan kilau serat halus (sheen) seperti kertas asli.

### Tulisan di halaman
- Dibuat oleh `src/tangan/tangan.py`. Caranya: setiap huruf diambil dari font Windows (Segoe Print untuk tulisan anak, Ink Free untuk tinta guru), diubah jadi **kerangka satu garis** (skeletonize), lalu digores ulang dengan variasi acak per huruf: miring, ukuran, naik-turun garis dasar, distorsi elastis, tekanan pensil yang tidak rata, dan butiran grafit. Hasilnya tidak ada dua huruf yang persis sama.
- Jarak antarhuruf dikoreksi untuk pasangan tertentu (misalnya r sebelum a) supaya "Kurang teliti!" tidak terbaca "Kur ang".
- Lingkaran, centang, dan silang merah adalah goresan pena sintetis (`gores` di `tekstur.py`): titik-titik jalur dihaluskan, diberi getaran tangan, dan tebal goresan berubah dari awal ke ujung.
- Bekas hapusan di soal 2 dibuat sebagai angka lama yang dikaburkan dan tinggal lekuk tekanannya.

### Secarik "Hasil Skrining Mata"
- Kartu tipis yang ujung-ujungnya sedikit melengkung (`lengkung_slip`), diletakkan di atas halaman, disematkan dengan **staples** (kurva 3D berbahan logam).
- Teks cetaknya memakai Atkinson Hyperlegible Next (lisensi OFL), isiannya tulisan pulpen biru sintetis (Ink Free yang digores ulang).

### Pensil
- Batang segi enam yang dibangun cincin demi cincin (`mesh_pensil`): badan bercat kuning, bagian runcing memperlihatkan kayu, ujungnya grafit. Bayangannya jatuh ke halaman.

### Penghapus dan remahnya
- Balok karet 34 x 19,5 x 9,5 mm dengan sudut membulat (jari-jari 1,6 mm), dibuat dari kubus yang dibagi halus lalu setiap titiknya ditarik ke bentuk membulat (`mesh_penghapus`).
- Remah karet: butir kecil memanjang dan sedikit melengkung dengan ukuran acak, dikumpulkan di dekat ujung penghapus.

### Lampu meja
- Kap lampu dibuat dari profil (garis lengkung) yang diputar 72 kali mengelilingi sumbu, lalu diberi ketebalan. Bagian luar logam gelap, bagian dalam memancarkan cahaya hangat 2600 K, bohlam bola bercahaya 2900 K. Lengannya keluar bingkai.

### Meja
- Bidang datar berbahan **cat biru tua yang sudah dipakai**, semuanya dari noise prosedural 3D (bukan foto, tidak berulang, tanpa serat kayu): nada cat yang tidak rata, serpihan cat terkelupas, kulit jeruk halus pada cat, goresan pendek ke banyak arah, noda usap yang mengubah kilap, dan debu tipis yang jarang (`bahan_meja_v8b`).

## 7. Cahaya dan bayangan

Mesin render **Cycles** menelusuri jalan cahaya (path tracing): sinar dari kamera memantul di benda sampai menemukan lampu, sehingga bayangan, pantulan, dan cahaya lembut muncul sendiri, tidak digambar tangan.

| Lampu | Jenis | Gunanya |
|---|---|---|
| LampuSorot | sorot 3000 K, kerucut 72 derajat | cahaya utama lampu meja, diarahkan ke soal 1-3; genangan terang di buku |
| LampuLimpah | sorot lebar 150 derajat, redup | limpahan cahaya ke seluruh halaman |
| LimpahMeja | sorot hangat, khusus meja (light linking) | gradasi hangat di meja di bawah buku |
| CahayaMeja | area biru, khusus meja | menjaga meja di bawah tetap terbaca sebagai permukaan, tidak hitam |
| PenyorotTepi | area hangat kecil, khusus tumpukan halaman | menonjolkan tepi kertas |
| IsianBiru | area biru dingin, jauh | isian lembut dari kanan atas (suasana malam) |

- **Bayangan lembut** muncul karena sumber cahaya punya ukuran (jari-jari 1,6 cm), bukan titik. Bayangan penghapus, pensil, dan secarik jatuh ke kanan bawah, sesuai posisi lampu di kiri atas.
- **Kamera**: lensa 80 mm, miring 14 derajat, fokus di soal 2, bukaan f/16 (sedikit kabur di kejauhan). Posisinya dihitung otomatis supaya lipatan, tepi bawah, dan tepi atas buku jatuh di titik poster yang diinginkan.
- **Warna**: AgX High Contrast, eksposur -0,6, keseimbangan putih 4300 K, sedikit bloom pada lampu.

## 8. Teks yang "menempel" di meja

Teks ditulis di `src/poster-v8.html` (huruf **Plus Jakarta Sans**, karya studio Indonesia Tokotype, lisensi SIL Open Font License) lalu digabung oleh `src/komposit_v8.py`:
1. Teks diterangi cahaya lampu setempat (diukur dari render meja): sisi dekat lampu lebih terang dan hangat.
2. Bayangan buku ikut jatuh ke teks (rasio render dengan dan tanpa benda).
3. Tepi buku menutupi sedikit puncak judul (masker dari render).
4. Tekstur mikro meja dipindah ke huruf supaya terasa tercetak di permukaan.
5. Hanya judul dan pita stabilo yang miring mengikuti buku; teks lain lurus.

Alat bantu: Claude dan ChatGPT.
