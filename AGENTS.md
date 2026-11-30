# AGENTS.md: Poster WSD 2026 "Kurang teliti, atau kurang jelas melihat?"

Berkas ini untuk AI apa pun (Claude, Codex, OpenCode, Gemini, ChatGPT) dan orang yang melanjutkan karya ini. `CLAUDE.md` dan `GEMINI.md` hanya menunjuk ke sini.

## 1. Projek ini

Poster A3 kampanye Hari Penglihatan Sedunia 2026 (adegan 3D Blender plus tipografi) untuk Lomba Poster Kemenkes RI, karya Dex Bennett.
Status: Final terkirim 30 Nov 2026 pukul 16.11 WIB; pengumuman 10 Des 2026. Repo ini hanya dokumentasi dan kode; berkas kirim ada di luar repo.

## 2. Urutan baca

1. `README.md` (60 detik)
2. `docs/LANJUT.md`: posisi dan langkah berikutnya
3. `docs/BRIEF.md`: syarat dan rubrik yang tidak boleh dilanggar
4. `docs/KARYA.md`: letak berkas final dan sumber
5. `docs/PROSES.md` dan `docs/REPRODUKSI.md`: cara dibuat, sebelum membuat versi baru
6. `docs/RIWAYAT.md`: bila perlu konteks

**Langkah berikutnya:** LJ-01 Dex mengecek pengumuman 10 Des 2026 dan membalas panitia bila menang (`docs/LANJUT.md`). Tidak ada pekerjaan pembuatan yang tersisa: tenggat kirim sudah lewat.

## 3. Alat dan cara membuka

| Untuk | Alat atau perintah | Status uji |
|---|---|---|
| Melihat poster | `docs/gambar/poster-v8.jpg`; PDF final di `final/` di luar repo | dibuka 1 Des 2026 |
| Pasang dependensi Python | `pip install -r requirements.txt` (Python 3.13) | dari berkas, belum dijalankan 1 Des 2026 |
| Tekstur kertas | `cd src/3d && python tekstur.py` (±25 detik) | dari REPRODUKSI, belum dijalankan 1 Des 2026 |
| Render adegan | `bash src/v8/jalankan_v8.sh` (Blender 5.3, GPU, ±12 menit) | belum dijalankan 1 Des 2026; skrip memuat jalur absolut milik laptop pemilik, ganti awalan jalur dengan lokasi `src/` (REPRODUKSI bagian Catatan jalur) |
| Komposit teks ke render | `python src/komposit_v8.py --dir v8/r6 --out v8-final --cahaya 0.40` | belum dijalankan 1 Des 2026 |
| Ekspor PDF A3 dan carousel | `python src/ekspor_final_v8.py <poster.png> <ig-1.png> <ig-2.png> <ig-3.png>` | belum dijalankan 1 Des 2026 (butuh Blender, Chrome port 9333, dan render sebelumnya); skrip menulis ke folder tempatnya berada dan memindahkan berkas final lama ke `cadangan-v7/`, jadi salin dulu ke folder kerja sementara dan jangan jalankan di dalam `final/` yang sudah terkirim |

Blender, Chrome dengan port debug 9333, dan font Windows dibutuhkan; rinci di `docs/REPRODUKSI.md`.

## 4. Aturan kerja

- Tulisan memakai gaya Dex: langsung ke pokok, kalimat pendek, tanpa tanda pisah panjang, tanpa kata pembesar, tanpa pujian kosong.
- Apa pun yang keluar atas nama Dex (kirim ke panitia, posting, pesan) adalah draf sampai Dex bilang ya. Dex yang mengirim.
- Versi baru disimpan berdampingan dengan versi lama (nama berversi), lalu dicatat di `docs/KARYA.md`. Tidak menimpa final yang sudah terkirim.
- Peran alat bantu AI di materi publik cukup satu baris ("Alat bantu: ..."), hasil karya yang ditonjolkan (keputusan Dex 30 Nov 2026). Jangan menambah rincian kontribusi AI di README atau PROSES.
- Commit: identitas `Stylenexy <335611836+Stylenexy@users.noreply.github.com>`, tanpa trailer atau branding alat AI, judul berbentuk `LJ-xx: apa yang berubah` atau `docs: ...`. Push dan merge dilakukan lewat antrean rilis Dex, bukan oleh sesi biasa.

## 5. Definisi selesai

- Perubahan dokumentasi selesai bila semua tautan di README dicek `curl -sI` (kode 200), cek privasi bersih, dan `docs/KARYA.md` menunjuk berkas yang ada.
- Poster versi baru (bila ada lomba lain) selesai bila PDF A3 3508 x 4961 piksel 300 dpi ada di `final/`, memenuhi syarat BRIEF lomba itu, dan dicatat di KARYA.

## 6. Larangan

- Jangan menulis data pribadi (NIK, TTL, alamat, nomor HP, email, foto anak atau siswa). Repo ini publik.
- Jangan menghapus berkas; pindahkan ke arsip dan catat.
- Jangan mengirim, mengunggah, atau mengumpulkan atas nama Dex.
- Jangan membuat akun Instagram pengirim privat sebelum 10 Des 2026.
- Jangan mengubah berkas final yang sudah dikirim (`final/` luar repo).
- Jangan menulis rahasia, `.env`, atau isi folder `.dex`.

## 7. Kalau ragu

Jangan menebak. Tulis pertanyaannya di `docs/LANJUT.md` bagian Pertanyaan terbuka dengan penanda `? — tanya Dex`, kerjakan langkah lain yang tidak bergantung pada jawaban itu.

## 8. Di laptop Dex

**Di laptop Dex:** folder `.dex/` di akar folder projek (satu tingkat di atas repo ini, tidak ikut git) berisi `00-MULAI.md`, `20-TUGAS.md`, `STATE.md`; kartu projek `20-PROJEK/lomba-poster-wsd-2026.md` di otak kedua Dex.
