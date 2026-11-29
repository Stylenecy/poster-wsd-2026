"""Bahan dokumentasi non-Blender: contoh tulisan tangan, pratinjau tekstur, lembar perbandingan versi.
python v8/buat_dok.py <poster_v8_final.png> <folder_keluaran>"""
import sys, pathlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
H = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H / 'tangan'))
from tangan import tulis, _kerangka, FONTS
OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
F = ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf', 30)
FB = ImageFont.truetype(r'C:\Windows\Fonts\segoeuib.ttf', 34)

# 1. tulisan tangan: font asli -> kerangka -> digores ulang (3 kali, beda acak)
teks, font = 'Kurang teliti!', 'inkfree'
W, Hh = 1800, 1400
kan = Image.new('RGB', (W, Hh), (247, 243, 233)); d = ImageDraw.Draw(kan)
d.text((40, 24), 'Mesin tulisan tangan (v2/tangan/tangan.py)', font=FB, fill=(20, 26, 45))
f_asli = ImageFont.truetype(FONTS[font], 150)
d.text((40, 90), '1. Huruf dari font Windows (Ink Free), apa adanya', font=F, fill=(70, 70, 80))
d.text((60, 150), teks, font=f_asli, fill=(30, 30, 40))
d.text((40, 340), '2. Diubah jadi kerangka satu garis (skeletonize)', font=F, fill=(70, 70, 80))
x = 60
for c in teks:
    sk, asc, adv = _kerangka(c, font)
    if sk.sum():
        im = Image.fromarray((255 - sk * 255).astype(np.uint8)).convert('L')
        s = 150 / (260 * 0.72) * 0.75
        im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.NEAREST)
        kan.paste(Image.merge('RGB', (im, im, im)), (x, 380), mask=Image.fromarray((np.array(im) < 128).astype(np.uint8) * 255))
    x += int(adv * 150 / (260 * 0.72) * 0.75 * 0.92)
d.text((40, 600), '3. Digores ulang dengan variasi acak per huruf (miring, ukuran, garis dasar, tekanan, butiran)', font=F, fill=(70, 70, 80))
for i, seed in enumerate((310, 11, 77)):
    a, by = tulis(teks, 110, font=font, seed=seed, tebal=0.13, goyang=1.0)
    a = np.clip(a, 0, 1)
    h, w = a.shape
    reg = np.array(kan).astype(np.float32)
    y0 = 640 + i * 235
    w = min(w, W - 80)
    col = np.array([200, 30, 25], np.float32)
    sub = reg[y0:y0 + h, 60:60 + w]
    al = a[:sub.shape[0], :sub.shape[1], None]
    reg[y0:y0 + h, 60:60 + w] = sub * (1 - al) + col * al
    kan = Image.fromarray(reg.astype(np.uint8)); d = ImageDraw.Draw(kan)
    d.text((1500, y0 + 60), f'acak #{seed}', font=F, fill=(110, 110, 120))
kan.save(OUT / 'tulisan-tangan-dari-font-ke-goresan.png')

# 2. pratinjau peta tekstur
T = H / '3d' / 'tex'
def kecil(p, lebar=1600, norm=False):
    im = Image.open(p)
    if norm:
        a = np.array(im).astype(np.float32); a = (a - a.min()) / (np.ptp(a) + 1e-6) * 255
        im = Image.fromarray(a.astype(np.uint8))
    im = im.convert('RGB')
    return im.resize((lebar, int(im.size[1] * lebar / im.size[0])), Image.LANCZOS)
kecil(T / 'kanan_albedo.png').save(OUT / 'tekstur-halaman-warna.png')
kecil(T / 'kanan_tinggi.png', norm=True).save(OUT / 'tekstur-halaman-tinggi-serat-dan-tekanan.png')
kecil(T / 'kanan_masker.png').save(OUT / 'tekstur-halaman-masker-grafit-tinta-hapusan.png')
kecil(T / 'secarik_albedo.png').save(OUT / 'tekstur-secarik-hasil-skrining.png')

# 3. perbandingan versi
P = H.parent
daftar = [('Konsep A', P / 'konsep' / 'konsep-A-satu-langkah.png'), ('Konsep B', P / 'konsep' / 'konsep-B-papan-huruf.png'),
          ('Konsep C', P / 'konsep' / 'konsep-C-2029-titik.png'), ('v1', H / 'out' / 'k3-v1_kecil.png'),
          ('v2', H / 'out' / 'k3-v2_kecil.png'), ('v3', H / 'out' / 'k3-v3_kecil.png'), ('v4', H / 'out' / 'k3-v4_kecil.png'),
          ('v5', P / 'final' / 'cadangan-v5' / 'pratinjau-A3.jpg'), ('v6', H / 'out' / 'k3-v6b_kecil.png'),
          ('v7', P / 'final' / 'cadangan-v7' / 'pratinjau-A3.jpg'), ('v8', pathlib.Path(sys.argv[1]))]
th = 620
ims = []
for lab, f in daftar:
    if not f.exists():
        print('tidak ada', f); continue
    im = Image.open(f).convert('RGB'); im = im.resize((int(im.size[0] * th / im.size[1]), th), Image.LANCZOS)
    ims.append((lab, im))
kol = 6
baris = (len(ims) + kol - 1) // kol
lw = max(i.size[0] for _, i in ims)
lem = Image.new('RGB', (kol * (lw + 24) + 24, baris * (th + 70) + 90), (240, 238, 232)); d = ImageDraw.Draw(lem)
d.text((24, 22), 'Perjalanan versi: konsep awal sampai v8', font=FB, fill=(20, 26, 45))
for k, (lab, im) in enumerate(ims):
    r_, c_ = divmod(k, kol)
    x0, y0 = 24 + c_ * (lw + 24), 80 + r_ * (th + 70)
    lem.paste(im, (x0, y0)); d.text((x0, y0 + th + 8), lab, font=FB, fill=(20, 26, 45))
lem.save(OUT / 'perbandingan-versi.jpg', quality=88)
print('ok', len(ims), 'versi')
