<div align="center">

# Kurang teliti, atau kurang jelas melihat?

**Poster kampanye Hari Penglihatan Sedunia 2026 · Lomba Poster Kemenkes RI**
Tema: *Skrining Mata, Langkah Kecil untuk Manfaat Besar*

<img src="docs/gambar/poster-v8.jpg" width="440" alt="Poster v8: buku tulis matematika bernilai 40 dengan koreksi merah 'Kurang teliti!', secarik Hasil Skrining Mata, lampu meja, judul 'Atau kurang jelas melihat?'">

*Dibangun di Blender lewat kode. Bukan foto, bukan gambar dari generator gambar AI.*

</div>

---

## Ceritanya

Seorang anak mendapat nilai **40** dan catatan merah **"Kurang teliti!"**. Padahal hitungannya benar: yang keliru adalah angka yang ia **salin dari papan tulis** (88 tertulis untuk 68, 1 untuk 16, 33 untuk 38). Bisa jadi ia **kurang jelas melihat**.

Diperkirakan **3 dari 4** anak dengan mata minus, plus, atau silinder belum berkacamata (Kemenkes RI, 13 Okt 2024). Langkahnya kecil: daftar Cek Kesehatan Gratis (CKG), periksa mata gratis di sekolah atau Puskesmas, lalu jelas lagi.

Ide ini berangkat dari pengalaman KKN STEM Eyecare UKDW bersama optometri PolyU Hong Kong, skrining mata siswa di 7 sekolah di Yogyakarta, Juli 2026.

## Carousel Instagram

<p align="center">
<img src="docs/gambar/ig-1.jpg" width="260"> <img src="docs/gambar/ig-2.jpg" width="260"> <img src="docs/gambar/ig-3.jpg" width="260">
</p>

## Di balik layar

<table>
<tr>
<td width="50%"><img src="docs/gambar/proses-tanah-liat.jpg"><br><b>Tanah liat.</b> Semua bahan diganti abu-abu: yang tersisa hanya bentuk 3D, cahaya, dan bayangan.</td>
<td width="50%"><img src="docs/gambar/proses-wireframe.jpg"><br><b>Wireframe.</b> Jaring geometri buku, kertas, penghapus, pensil, lampu.</td>
</tr>
<tr>
<td><img src="docs/gambar/proses-di-balik-layar.jpg"><br><b>Adegan dari samping.</b> Buku di meja, lampu meja lengkap, dan penanda posisi kamera poster.</td>
<td><img src="docs/gambar/tulisan-tangan.jpg"><br><b>Tulisan tangan sintetis.</b> Huruf font Windows, diubah jadi kerangka, lalu digores ulang dengan variasi acak per huruf.</td>
</tr>
</table>

### Tekstur yang dibuat kode

<p align="center"><img src="docs/gambar/tekstur-halaman.jpg" width="49%"> <img src="docs/gambar/tekstur-tinggi.jpg" width="49%"></p>

Kiri: warna halaman (garis, margin, pensil, tinta merah). Kanan: peta tinggi mikro (serat kertas dan lekuk tekanan pensil/pulpen) yang membuat cahaya lampu menangkap permukaan kertas.

### Galeri aset

Tiap benda dirender terpisah dengan latar transparan (bayangannya ikut):

<p align="center">
<img src="docs/gambar/aset-buku.jpg" width="200"> <img src="docs/gambar/aset-secarik.jpg" width="200"> <img src="docs/gambar/aset-pensil.jpg" width="200"> <img src="docs/gambar/aset-penghapus.jpg" width="200"> <img src="docs/gambar/aset-lampu.jpg" width="200">
</p>

## Alur kerja

```mermaid
flowchart LR
  F["Font lokal<br/>Segoe Print, Ink Free"] --> T["tangan.py<br/>tulisan tangan sintetis"]
  N["Noise numpy"] --> X["tekstur.py<br/>kertas, pensil, tinta merah,<br/>bekas hapusan"]
  T --> X
  X --> B["adegan_v8.py<br/>Blender 5.3 · Cycles<br/>geometri + bahan + 6 lampu"]
  B --> R1["render utuh"]
  B --> R2["render masker"]
  B --> R3["render meja"]
  H["poster-v8.html<br/>Plus Jakarta Sans"] --> K["komposit_v8.py<br/>teks ikut cahaya lampu,<br/>bayangan buku, tekstur meja"]
  R1 --> K
  R2 --> K
  R3 --> K
  K --> P["PDF A3 300 dpi<br/>+ carousel IG"]
```

## Bagaimana tiap bagian dibuat

| Bagian | Caranya | Kode |
|---|---|---|
| Halaman buku | jaring titik yang tingginya dihitung rumus: naik dari lipatan, punuk dekat jilid, kerutan sinus kecil | `src/3d/adegan_v8.py` (`z_halaman`, `mesh_grid`, `mesh_tumpukan`) |
| Garis, tulisan, tinta merah | peta tekstur 4240 x 3520 dari numpy: garis biru, margin merah, grafit, tinta, bekas hapusan, serat kertas | `src/3d/tekstur.py` |
| Tulisan tangan | kerangka huruf font lokal digores ulang (miring, ukuran, garis dasar, distorsi elastis, tekanan, butiran) | `src/tangan/tangan.py` |
| Secarik Hasil Skrining | kartu tipis melengkung + staples logam (kurva 3D) | `adegan_v8.py` (`lengkung_slip`, staples) |
| Pensil | batang segi enam cincin demi cincin: cat kuning, kayu, grafit | `adegan_v8.py` (`mesh_pensil`) |
| Penghapus | kubus dibagi halus, sudutnya ditarik membulat (34 x 19,5 x 9,5 mm), remah karet acak | `adegan_v8.py` (`mesh_penghapus`) |
| Lampu meja | profil kap diputar 72 kali, dalam bercahaya 2600 K, bohlam 2900 K | `adegan_v8.py` (`bahan_lampu`) |
| Meja | cat biru tua bekas pakai dari noise prosedural: nada tidak rata, serpihan, kulit jeruk, goresan pendek ke banyak arah, noda usap, debu | `adegan_v8.py` (`bahan_meja_v8b`) |
| Teks menempel di meja | lapisan HTML dikali cahaya meja setempat, bayangan buku, masker tepi buku, tekstur mikro meja | `src/komposit_v8.py` |

Penjelasan berbahasa awam, termasuk tabel lampu dan cara bayangan jatuh: **[docs/PROSES.md](docs/PROSES.md)**.
Langkah mengulang dari nol sampai PDF: **[docs/REPRODUKSI.md](docs/REPRODUKSI.md)**.

## Peran AI, jujur

- **Claude (Anthropic)** membantu menulis kode Python (Blender, tekstur, komposit), memeriksa fakta, dan menjadi kritikus desain.
- **ChatGPT** membuat sketsa variasi yang dipakai sebagai **acuan arah komposisi**. Sketsa itu tidak dipakai di poster.
- **Tidak ada piksel poster yang berasal dari generator gambar AI.** Setiap benda dibangun dari kode di repo ini.

## Perjalanan versi

<img src="docs/gambar/perbandingan-versi.jpg" alt="Perjalanan dari konsep awal sampai v8">

## Huruf dan lisensi

- **Plus Jakarta Sans** (Tokotype, Indonesia) dan **Atkinson Hyperlegible Next**: SIL Open Font License 1.1 (`src/fonts/OFL-*.txt`).
- Segoe Print dan Ink Free adalah font bawaan Windows, hanya dipakai sebagai kerangka tulisan tangan dan tidak disertakan.
- Angka: Kemenkes RI, "Sayangi Mata Anak Sedari Dini untuk Investasi Masa Depan" (13 Okt 2024); "34 Juta Orang Sudah Periksa Mata" (15 Okt 2026).

---

<div align="center">
Dex Bennett · Sistem Informasi UKDW · 2026
</div>
