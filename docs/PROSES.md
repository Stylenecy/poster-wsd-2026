# Bagaimana poster ini dibuat

Poster "Kurang teliti, atau kurang jelas melihat?" (Lomba Poster Hari Penglihatan Sedunia 2026, Kemenkes RI) oleh Dex Bennett.

Ringkasnya: **gambar poster adalah adegan 3D yang dibangun di Blender lewat kode**, bukan foto dan bukan gambar dari generator gambar AI. Buku, halaman, penghapus, pensil, secarik "Hasil Skrining Mata", lampu, dan meja semuanya berupa bentuk 3D yang dibuat dari angka dan rumus. Tulisan tangan anak dan koreksi merah guru dibuat oleh program kecil yang menggores ulang huruf dari font di laptop. Cahaya dan bayangan dihitung oleh mesin render Blender (Cycles), seperti cahaya sungguhan.

## Peran AI, jujur

- **Claude (Anthropic)** membantu menulis kode Python untuk Blender dan komposit, mencari dan memeriksa fakta, serta menjadi kritikus desain (juri bayangan, pemeriksa ciri AI, uji keterbacaan).
- **ChatGPT** membuat tiga sketsa variasi yang dipakai sebagai **acuan arah komposisi** v8 (buku miring di atas meja biru gelap, lampu meja, judul besar dengan sorotan). Gambar ChatGPT **tidak dipakai di poster**; semua aset dibangun ulang dari nol.
- **Tidak ada satu pun piksel poster yang berasal dari generator gambar AI.** Satu-satunya gambar dari luar yang ikut dalam proses adalah sketsa acuan ChatGPT di `v2\chatgpt-uji\` (hanya untuk dibandingkan).
- Keputusan ide (buku tulis anak, nilai 40, "Kurang teliti!", secarik hasil skrining) berasal dari pengalaman KKN STEM Eyecare UKDW Dex, Juli 2026.

## Alurnya dalam satu gambar

```
Font lokal (Segoe Print, Ink Free)         Rumus noise numpy
        |                                         |
  tangan.py: tulisan tangan sintetis       tekstur.py: kertas bergaris, serat,
  (kerangka huruf digores ulang)           pensil, tinta merah, bekas hapusan
        \___________________  _____________________/
                            \/
                peta tekstur (tex\*.png)
                            |
        adegan_v8.py (Blender 5.3, Cycles)
        geometri dari kode + bahan + 6 lampu + kamera
                            |
           render 3508 x 4961 (utuh, masker, meja)
                            |
   poster-v8.html (teks) -> komposit_v8.py: teks "ditempel" ke meja
   (ikut cahaya lampu, bayangan buku, tertutup tepi buku, tekstur meja)
                            |
             PDF A3 300 dpi + carousel Instagram
```

## Tiap benda dibuat bagaimana

Semua angka di bawah diambil dari kode (`v2\3d\adegan_v8.py`). Satuan dunia = meter.

### Buku tulis
- **Halaman** adalah jaring titik (mesh) yang tingginya dihitung rumus `z_halaman`: halaman naik dari lipatan tengah, ada punuk halus dekat jilid, dan kerutan kecil (gelombang sinus berlapis) supaya kertas tidak rata seperti pelat. Sudut kanan bawah sedikit terangkat (`angkat_kanan`).
- **Tumpukan halaman** di bawahnya adalah balok yang atasnya mengikuti lengkung halaman, dengan dinding berlapis dan tepi kertas yang sengaja tidak rata (`mesh_tumpukan`).
- Buku diputar 4 derajat di meja (`--rot_buku 4`) supaya tampak miring dan hidup.
- **Bahan kertas**: warna dari peta tekstur `kanan_albedo.png`, tonjolan mikro dari `kanan_tinggi.png` (serat kertas dan bekas tekanan pensil/pulpen), permukaan kasar (roughness 0,86) dengan kilau serat halus (sheen) seperti kertas asli.

### Tulisan di halaman
- Dibuat oleh `v2\tangan\tangan.py`. Caranya: setiap huruf diambil dari font Windows (Segoe Print untuk tulisan anak, Ink Free untuk tinta guru), diubah jadi **kerangka satu garis** (skeletonize), lalu digores ulang dengan variasi acak per huruf: miring, ukuran, naik-turun garis dasar, distorsi elastis, tekanan pensil yang tidak rata, dan butiran grafit. Hasilnya tidak ada dua huruf yang persis sama.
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

## Cahaya dan bayangan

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

## Teks yang "menempel" di meja

Teks ditulis di `v2\poster-v8.html` (huruf **Plus Jakarta Sans**, karya studio Indonesia Tokotype, lisensi SIL Open Font License) lalu digabung oleh `v2\komposit_v8.py`:
1. Teks diterangi cahaya lampu setempat (diukur dari render meja): sisi dekat lampu lebih terang dan hangat.
2. Bayangan buku ikut jatuh ke teks (rasio render dengan dan tanpa benda).
3. Tepi buku menutupi sedikit puncak judul (masker dari render).
4. Tekstur mikro meja dipindah ke huruf supaya terasa tercetak di permukaan.
5. Hanya judul dan pita stabilo yang miring mengikuti buku; teks lain lurus.

## Isi folder ini

| Berkas | Isi |
|---|---|
| `aset-buku.png`, `aset-secarik-hasil-skrining.png`, `aset-pensil.png`, `aset-penghapus-dan-remah.png`, `aset-lampu.png` | tiap benda dirender sendiri dengan cahaya yang sama, latar transparan, bayangannya ikut (sejajar bingkai poster) |
| `aset-semua-benda-tanpa-meja.png` | semua benda sekaligus, tanpa meja |
| `aset-meja.jpg` | meja saja dengan cahaya yang sama |
| `proses-tanah-liat.jpg` | semua bahan diganti abu-abu: terlihat bentuk 3D, cahaya, dan bayangan murni |
| `proses-wireframe.jpg` | jaring geometri (garis-garis mesh) buku, kertas, pensil, penghapus, lampu |
| `proses-di-balik-layar.jpg` | adegan dilihat dari jauh: meja, buku, lampu dengan lengannya, genangan cahaya |
| `proses-tampilan-studio.jpg` | tampilan seperti viewport Blender (mesin Workbench) |
| `tekstur-*.png` | peta tekstur dari `tekstur.py`: warna halaman, tinggi mikro (serat + tekanan), masker grafit/tinta/hapusan, secarik |
| `tulisan-tangan-dari-font-ke-goresan.png` | contoh mesin tulisan tangan: font asli, kerangka, tiga goresan acak |
| `perbandingan-versi.jpg` | perjalanan dari konsep awal sampai v8 |

Catatan jujur: di bidikan "di balik layar", lampu meja tampak seperti lampu gantung karena lengan lampu dibuat sederhana (satu silinder lurus yang keluar bingkai poster); di poster hanya kapnya yang terlihat.

Cara mengulang semuanya dari nol ada di [REPRODUKSI.md](REPRODUKSI.md).
