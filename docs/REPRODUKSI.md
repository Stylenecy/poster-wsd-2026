# Reproduksi dari nol sampai PDF

Semua langkah di bawah dijalankan di Windows 11 (laptop AMD Ryzen AI 9 365, GPU Radeon 880M lewat HIP). Waktu render diukur di mesin itu.

## 1. Kebutuhan

| Alat | Versi yang dipakai | Untuk apa |
|---|---|---|
| Blender | 5.3.0 | adegan 3D dan render Cycles |
| Python | 3.13 | tekstur, tulisan tangan, komposit, ekspor |
| Google Chrome | 158 (dijalankan dengan `--remote-debugging-port=9333`) | merender HTML teks jadi PDF/PNG lewat Playwright |
| Paket Python | `requirements.txt` | numpy, opencv-python, pillow, pymupdf, playwright, scikit-image, fonttools |
| Font Windows | Segoe Print (`segoepr.ttf`), Ink Free (`Inkfree.ttf`) | kerangka tulisan tangan (bawaan Windows, tidak disertakan di repo) |
| Font OFL | Plus Jakarta Sans, Atkinson Hyperlegible Next | teks poster dan cetakan secarik (disertakan di `src/fonts/`) |

```
pip install -r requirements.txt
```

Chrome dipakai lewat sambungan CDP ke port 9333 (bukan Chrome baru): jalankan Chrome sekali dengan `--remote-debugging-port=9333`, lalu skrip menyambung ke sana.

## 2. Tekstur dan tulisan tangan

```
cd src/3d
python tekstur.py
```

Menghasilkan `src/3d/tex/`: `kanan_albedo.png` (4240 x 3520, warna halaman), `kanan_tinggi.png` (16-bit, tinggi mikro), `kanan_masker.png` (grafit, tinta merah, hapusan), `kiri_*`, `secarik_*`, dan `tata.json` (posisi penting untuk adegan). Sekitar 25 detik.

Tulisan tangan dipanggil dari `src/tangan/tangan.py` (fungsi `tulis`). Contohnya: `python src/tangan/tangan.py` membuat `uji-tangan.png`.

## 3. Adegan 3D dan render

Skrip `src/v8/jalankan_v8.sh` menjalankan Blender tiga kali dengan argumen yang sama:

| Mode | Hasil | Waktu (A3 penuh) |
|---|---|---|
| `--mode utuh` | `render_utuh.png`, adegan lengkap dengan cahaya, bayangan, bloom | ±10 menit (192 sampel, adaptif) |
| `--mode masker` | `render_masker.png`, putih = benda depan (buku dan isinya, lampu) | ±1,5 menit |
| `--mode meja` | `render_meja.png`, meja tanpa benda tapi cahaya sama (untuk menghitung bayangan buku di meja) | ±1 menit (50%) |

Argumen penting yang dipakai poster final (lihat isi skrip): `--rot_buku 4 --lipat_x 380 --bawah_y 2650 --atas_y 300 --lampu 1 --lampu_skala 0.42 --lampu_pos 0.012,0.142,0.15 --lampu_hadap 0.5 --kerucut 72 --limpah 0.45 --daya 2.9 --meja v8b`.

Untuk slide Instagram pertama, `src/v8/jalankan_ig.sh` merender adegan yang sama dengan bingkai lebih lebar (3970 x 4961 = 4:5); medan pandang vertikal sama, jadi poster muat utuh dan meja serta buku diperluas ke samping.

## 4. Teks dan komposit

```
python src/komposit_v8.py --dir v8/r6 --out v8-final --cahaya 0.40
```

1. `poster-v8.html` dirender tiga kali lewat Chrome (lapisan "cat" = pita/chip/lingkaran, "besar" = judul/angka, "kecil" = teks lain), masing-masing transparan.
2. Tiap lapisan dikali cahaya meja setempat, bayangan buku, dan tekstur mikro meja; ditutup masker buku; diberi bayangan lembut ke kanan bawah.
3. Ditambah vinyet, gradasi lembut di bawah buku, dan grain halus seragam.

Hasil: PNG 3508 x 4961 dan PDF.

## 5. Ekspor berkas kirim

```
python src/ekspor_final_v8.py <poster.png> <ig-1.png> <ig-2.png> <ig-3.png>
```

Membuat PDF A3 (297 x 420 mm, gambar 3508 x 4961, 300 dpi, JPEG kualitas 95), PNG A3, dan carousel IG 1080 x 1350.

## 6. Dokumentasi dan paket Canva

```
bash src/v8/jalankan_dok.sh             # aset terpisah, tanah liat, wireframe, di balik layar, tampilan studio
python src/v8/buat_dok.py <poster.png> <folder>   # contoh tulisan tangan, pratinjau tekstur, perbandingan versi
python src/v8/paket_canva.py <dir_render> <dir_dok> <folder>   # lapisan Canva + SPEK-TEKS.md
```

## Catatan jalur

Beberapa skrip `.sh` memakai jalur absolut proyek asli (awalan jalur laptop pemilik, mudah dikenali karena diawali huruf drive dan folder `v2/`). Di mesin lain, ganti awalan jalur itu dengan lokasi folder `src/` repo ini.
