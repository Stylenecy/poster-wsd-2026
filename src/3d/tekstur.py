"""Tekstur untuk adegan 3D poster (salinan pipeline hero_v6.py, TANPA cahaya/bayangan dipanggang).

python tekstur.py  -> v2/3d/tex/
  kanan_albedo.png  (4240 x 3520, sRGB)   halaman kanan: garis, margin, pensil, tinta merah, bekas hapusan
  kanan_tinggi.png  (16-bit)              tinggi mikro: serat kertas, gelombang, goresan pensil/pulpen menekan kertas
  kanan_masker.png  (RGB)                 R = grafit, G = tinta merah, B = area hapusan (kertas berbulu)
  kiri_albedo.png / kiri_tinggi.png       halaman kiri (garis + margin)
  secarik_albedo.png / secarik_tinggi.png / secarik_masker.png  (3120 x 1860)  B = tinta pulpen biru
  tata.json                               posisi penting (px halaman hero) untuk adegan.py

Satuan posisi = px buku hero (garis 80 px). Skala fisik: MM_PX mm per px. Tekstur digambar K kali lebih rapat.
"""
import math, json, pathlib, sys, gc
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / 'tangan'))
from tangan import tulis  # noqa: E402

FONTS = HERE.parent / 'fonts'
OUT = HERE / 'tex'
OUT.mkdir(exist_ok=True)
K = 1.6          # px tekstur per px hero (halaman)
K2 = 2.0         # px tekstur per px hero (secarik)
MM_PX = 0.0875   # mm per px hero (garis 80 px = 7 mm)
UM_RANGE = 200.0  # rentang tinggi 16-bit (mikrometer), 0.5 = 0 um


# ---------- utilitas (sama dengan hero_v6) ----------
def halus(h, w, skala, seed):
    r = np.random.default_rng(seed)
    sh, sw = max(2, int(h / skala) + 2), max(2, int(w / skala) + 2)
    a = r.random((sh, sw)).astype(np.float32)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC)
    a = (a - a.min()) / (np.ptp(a) + 1e-6)
    return a


def fbm(h, w, skala, seed, okt=4):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for i in range(okt):
        out += amp * halus(h, w, skala / (2 ** i), seed + i)
        tot += amp
        amp *= 0.5
    return out / tot


def taruh(dst, a, x, y):
    h, w = a.shape
    H_, W_ = dst.shape
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W_, x + w), min(H_, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    dst[y0:y1, x0:x1] = np.maximum(dst[y0:y1, x0:x1], a[y0 - y:y1 - y, x0 - x:x1 - x])


TEBAL_PENSIL = 0.12   # revisi: goresan pensil lebih tebal & pekat


def tulis_di(lap, teks, x, garis_y, tinggi, font='print', seed=0, sudut=0.0, sk=K, **kw):
    """x, garis_y, tinggi dalam px hero; digambar pada skala sk. Kembalikan lebar (px hero)."""
    if font == 'print':
        kw.setdefault('tebal', TEBAL_PENSIL)
    tk = tinggi * sk
    a, by = tulis(teks, tk, font=font, seed=seed, **kw)
    pt = int(tk * 1.2)
    lebar = (a.shape[1] - 2 * pt) / sk
    X, GY = x * sk, garis_y * sk
    if sudut:
        h, w = a.shape
        pad = int(max(h, w) * 0.2)
        a = np.pad(a, pad)
        by += pad
        M = cv2.getRotationMatrix2D((pad + pt + 0.0, by), sudut, 1.0)
        a = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]))
        taruh(lap, a, int(X - pad - pt), int(GY - 8 * sk - by))
        return lebar
    taruh(lap, a, int(X - pt), int(GY - 8 * sk - by))
    return lebar


def gores(lap, titik, lebar, seed=0, goyang=2.0, sk=K):
    """Goresan pena; titik/lebar/goyang dalam px hero."""
    r = np.random.default_rng(seed)
    pts = np.array(titik, np.float32) * sk
    t = np.linspace(0, 1, len(pts))
    tt = np.linspace(0, 1, max(40, len(pts) * 30))
    xs = np.interp(tt, t, pts[:, 0])
    ys = np.interp(tt, t, pts[:, 1])
    kk = np.ones(9) / 9
    if len(xs) > 12:
        xs = np.convolve(np.pad(xs, 4, mode='edge'), kk, 'valid')
        ys = np.convolve(np.pad(ys, 4, mode='edge'), kk, 'valid')
    xs += cv2.GaussianBlur(r.normal(0, goyang * sk, (len(xs), 1)).astype(np.float32), (0, 0), 6).ravel()
    ys += cv2.GaussianBlur(r.normal(0, goyang * sk, (len(ys), 1)).astype(np.float32), (0, 0), 6).ravel()
    lebar = lebar * sk
    SS = 4
    pad = int(lebar * 1.5) + 6
    Hh, Ww = lap.shape
    x0 = max(0, int(xs.min()) - pad); x1 = min(Ww, int(xs.max()) + pad)
    y0 = max(0, int(ys.min()) - pad); y1 = min(Hh, int(ys.max()) + pad)
    loc = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.float32)
    poly = np.stack([(xs - x0) * SS, (ys - y0) * SS], 1).round().astype(np.int32)
    n = len(poly)
    for i in range(n - 1):
        w_i = lebar * (0.55 + 0.45 * math.sin(math.pi * i / max(1, n - 1))) * (0.93 + 0.14 * math.sin(i * 0.004 + seed))
        cv2.line(loc, tuple(int(v) for v in poly[i]), tuple(int(v) for v in poly[i + 1]), 1.0, max(1, int(round(w_i * SS))), cv2.LINE_AA)
        cv2.circle(loc, tuple(int(v) for v in poly[i]), max(1, int(round(w_i * SS / 2))), 1.0, -1, cv2.LINE_AA)
    m = cv2.resize(loc, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    m = cv2.GaussianBlur(m, (0, 0), 0.8 * sk)
    reg = lap[y0:y1, x0:x1]
    np.maximum(reg, m, out=reg)


def lingkaran_tangan(lap, cx, cy, rx, ry, lebar, seed=0):
    r = np.random.default_rng(seed)
    a0 = -2.2 + r.normal(0, 0.3)
    ts = np.linspace(a0, a0 + 2 * math.pi * r.uniform(1.08, 1.16), 160)
    rad = 1 + cv2.GaussianBlur(r.normal(0, 0.08, (len(ts), 1)).astype(np.float32), (0, 0), 7).ravel()
    pts = [(cx + rx * rad[i] * math.cos(t), cy + ry * rad[i] * math.sin(t) + (i / len(ts)) * ry * 0.10) for i, t in enumerate(ts)]
    gores(lap, pts, lebar, seed=seed, goyang=1.2)


def font_var(path, size, axes):
    f = ImageFont.truetype(str(path), int(round(size)))
    f.set_variation_by_axes(axes)
    return f


def teks_ls(draw, xy, teks, font, fill, ls_em=0.0):
    x, y = xy
    for ch in teks:
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + ls_em * font.size


def garis_mendatar(h, w, ys, tebal, x0=0, x1=None):
    """Garis horizontal anti-alias (posisi & tebal dalam px tekstur)."""
    x1 = w if x1 is None else x1
    yy = np.arange(h, dtype=np.float32)
    prof = np.zeros(h, np.float32)
    for y in ys:
        prof = np.maximum(prof, np.clip(tebal / 2 + 0.5 - np.abs(yy - y), 0, 1))
    g = np.zeros((h, w), np.float32)
    g[:, x0:x1] = prof[:, None]
    return g


def garis_tegak(h, w, xs, tebal):
    xx = np.arange(w, dtype=np.float32)
    prof = np.zeros(w, np.float32)
    for x in xs:
        prof = np.maximum(prof, np.clip(tebal / 2 + 0.5 - np.abs(xx - x), 0, 1))
    return np.broadcast_to(prof[None, :], (h, w)).astype(np.float32)


def simpan_rgb(path, rgb):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path)


def simpan_tinggi(path, um):
    v = np.clip(um / UM_RANGE + 0.5, 0, 1)
    cv2.imwrite(str(path), (v * 65535).astype(np.uint16))


def kertas_dasar(h, w, seed0, base):
    rgb = np.empty((h, w, 3), np.float32)
    var = fbm(h, w, 900 * K, seed0 + 1, 3)[..., None]
    serat = fbm(h, w, 6 * K, seed0 + 7, 2)[..., None]
    rgb[:] = np.array(base, np.float32) + (var - 0.5) * 7 + (serat - 0.5) * 6
    return rgb


def tinggi_kertas(h, w, seed0):
    um = (fbm(h, w, 3 * K, seed0 + 501, 2) - 0.5) * 16
    um += (fbm(h, w, 10 * K, seed0 + 503, 2) - 0.5) * 10
    um += (fbm(h, w, 420 * K, seed0 + 502, 3) - 0.5) * 40
    return um


SP = 80
G0 = 160
RW, RH = 2650, 2200            # halaman (px hero)
TW, THt = int(RW * K), int(RH * K)
BASE_KERTAS = (238, 233, 220)
BIRU_GARIS = np.array([150, 184, 220], np.float32)
MERAH_GARIS = np.array([226, 142, 150], np.float32)


def garis_buku(rgb, margin_x):
    h, w = rgb.shape[:2]
    ys = [(G0 + i * SP) * K for i in range(40) if G0 + i * SP < RH - 40]
    g = garis_mendatar(h, w, ys, 4 * K)
    g = cv2.GaussianBlur(g, (0, 0), 0.8 * K) * (0.78 + 0.22 * halus(h, w, 300 * K, 3))
    rgb[:] = rgb * (1 - g[..., None] * 0.85) + BIRU_GARIS * g[..., None] * 0.85
    del g
    mg = garis_tegak(h, w, [margin_x * K, (margin_x + 12) * K], 4 * K)
    mg = cv2.GaussianBlur(mg, (0, 0), 0.8 * K) * 0.75
    rgb[:] = rgb * (1 - mg[..., None]) + MERAH_GARIS * mg[..., None]
    return ys


def tepi_menguning(rgb):
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / (40 * K)
    f = np.exp(-d)[..., None]
    rgb[:] = rgb * (1 - 0.05 * f) + np.array([214, 196, 160], np.float32) * 0.05 * f


# =====================================================================
# HALAMAN KANAN (koordinat = px hero buku dikurangi 900)
# =====================================================================
print('halaman kanan', TW, THt)
rgb = kertas_dasar(THt, TW, 0, BASE_KERTAS)
MARGIN_X = 120
ys_garis = garis_buku(rgb, MARGIN_X)

# kepala halaman tercetak (No. ... Tgl. ...)
cetak = Image.new('L', (TW, THt), 0)
dr = ImageDraw.Draw(cetak)
f_cetak = font_var(FONTS / 'Archivo-VF.ttf', 34 * K, [500, 80])
hx = 1530
# v8 (Dex 30 Nov 03.39): kepala No./Tgl. dibuang supaya tidak ada dua tanggal; cukup 'Senin, 20 Juli'
cetak = cv2.GaussianBlur(np.array(cetak, np.float32) / 255, (0, 0), 0.7 * K)
rgb = rgb * (1 - cetak[..., None] * 0.7) + BIRU_GARIS * 0.8 * cetak[..., None] * 0.7
del cetak

pensil = np.zeros((THt, TW), np.float32)
hapus = np.zeros((THt, TW), np.float32)
hapus_lekuk = np.zeros((THt, TW), np.float32)
merah = np.zeros((THt, TW), np.float32)


def gy(k):
    return G0 + k * SP


TH = 62
xL = MARGIN_X + 110
G = dict(goyang=1.9, condong=-0.006)
# v8: '20 - 7' dibuang (dua tanggal membingungkan)
tulis_di(pensil, 'Senin, 20 Juli', xL, gy(0), TH, font='print', seed=12, **G)
w_mat = tulis_di(pensil, 'Matematika', xL + 420, gy(1), TH + 6, font='print', seed=30, goyang=1.8)
gores(pensil, [(xL + 440, gy(1) + 14), (xL + 420 + w_mat * 0.55, gy(1) + 19), (xL + 400 + w_mat, gy(1) + 11)], 5, seed=14, goyang=1.4)

soal = [
    ('1.', '38 +  15 = 53', True),
    ('2.', '88 - 25 = 63', False),
    ('3.', '45 +  1  = 46', False),
    ('4.', '7 x 6 = 42', True),
    ('5.', '33 - 21 = 12', False),
]
ujung = []
POS_ANGKA = {}
for i, (no, isi, benar) in enumerate(soal):
    k = (3, 5, 7, 9, 11)[i]
    tulis_di(pensil, no, xL, gy(k), TH, font='print', seed=30 + i, goyang=1.5)
    x_isi = xL + 170
    if i == 4:
        w_c = tulis_di(pensil, '88', x_isi, gy(k), TH, font='print', seed=91, goyang=1.8)
        # v8: coretan rapi dua garis (bukan cakaran acak yang terbaca sebagai glif rusak)
        gores(pensil, [(x_isi - 16, gy(k) - 26), (x_isi + w_c * 0.5, gy(k) - 34), (x_isi + w_c + 16, gy(k) - 44)], 6, seed=92, goyang=1.0)
        gores(pensil, [(x_isi - 12, gy(k) - 40), (x_isi + w_c * 0.5, gy(k) - 47), (x_isi + w_c + 14, gy(k) - 57)], 6, seed=93, goyang=1.0)
        x_isi += w_c + 60
    w = tulis_di(pensil, isi, x_isi, gy(k), TH, font='print', seed=40 + i, **G)
    POS_ANGKA[i] = (x_isi, gy(k), w)
    ujung.append((x_isi + w, gy(k), benar))

# bekas hapusan di soal 2: angka lama terhapus (masih ada lekuk tekanan pensil)
x2, y2, _ = POS_ANGKA[1]
for teks_, sd_, blur_, kuat_, dx_, dy_ in (('86', 77, 1.8, 0.30, 8, -6), ('68', 78, 2.2, 0.21, -5, 4)):
    a_, by_ = tulis(teks_, TH * K, font='print', seed=sd_, goyang=1.6, tebal=TEBAL_PENSIL)
    px_ = int((x2 + dx_) * K - int(TH * K * 1.2))
    py_ = int((y2 - 8 + dy_) * K - by_)
    taruh(hapus_lekuk, cv2.GaussianBlur(a_, (0, 0), 0.7 * K) * 0.8, px_, py_)
    taruh(hapus, cv2.GaussianBlur(a_, (0, 0), blur_ * K) * kuat_, px_, py_)
noda = np.zeros((THt, TW), np.float32)
cv2.ellipse(noda, (int((x2 + 90) * K), int((y2 - 45) * K)), (int(150 * K), int(62 * K)), -4, 0, 360, 1.0, -1)
noda = cv2.GaussianBlur(noda, (0, 0), 22 * K) * (0.5 + 0.5 * fbm(THt, TW, 18 * K, 90, 2))


def adv(prefix, seed, **kw):
    kw.setdefault('tebal', TEBAL_PENSIL)
    a_, _ = tulis(prefix, TH * K, font='print', seed=seed, **kw)
    return (a_.shape[1] - 2 * int(TH * K * 1.2)) / K


LING = {}
for i, pre in ((1, ''), (2, '45 +  '), (4, '')):
    xa, ya, wa = POS_ANGKA[i]
    seed_i = 40 + i
    if i == 2:
        x1 = adv(pre, seed_i, **G)
        w1 = adv(pre + '1', seed_i, **G) - x1
        cxk, rx = xa + x1 + w1 * 0.5, w1 * 0.5 + 40
    else:
        w2 = adv('88' if i == 1 else '33', seed_i, **G)
        cxk, rx = xa + w2 * 0.5, w2 * 0.5 + 40
    cyk, ry = ya - 33, 49
    lingkaran_tangan(merah, cxk, cyk, rx, ry, 10.5, seed=500 + i)
    LING[i] = (cxk, cyk, rx, ry)

TANDA = []
for j, (x_end, y, benar) in enumerate(ujung):
    x0 = x_end + 120
    yb = y - 30
    if benar:
        gores(merah, [(x0, yb - 30), (x0 + 30, yb + 10), (x0 + 110, yb - 90)], 12.5, seed=200 + j, goyang=1.6)
    else:
        gores(merah, [(x0, yb - 80), (x0 + 90, yb + 5)], 12.5, seed=210 + j, goyang=1.5)
        gores(merah, [(x0 + 88, yb - 82), (x0 - 4, yb + 6)], 12.5, seed=220 + j, goyang=1.5)
    TANDA.append((x0 - 10, yb - 95, x0 + 120, yb + 15))

# nilai 40 dilingkari
nx, ny = 1770, 565
merah40 = np.zeros((THt, TW), np.float32)   # nilai 40 di area lebih redup: warna albedo sendiri
w40 = tulis_di(merah40, '40', nx, ny, 300, font='inkfree', seed=301, tebal=0.12, goyang=1.15, miring=-0.16)
C40 = (nx + w40 * 0.5 + 10, ny - 160, w40 * 0.5 + 95, 220)
lingkaran_tangan(merah40, *C40, 13, seed=302)

# komentar guru "Kurang teliti!" di kiri bawah halaman
komen = np.zeros((THt, TW), np.float32)
tulis_di(komen, 'Kurang teliti!', xL - 70, 2090, 120, font='inkfree', seed=310, sudut=3.0, tebal=0.13, goyang=1.0)
_yk, _xk = np.where(komen > 0.3)
KT_KIRI, KT_BAWAH = 52, 2032      # px hero: tinta paling kiri & paling bawah
_dx = KT_KIRI * K - _xk.min()
_dy = KT_BAWAH * K - _yk.max()
komen = cv2.warpAffine(komen, np.float32([[1, 0, _dx], [0, 1, _dy]]), (TW, THt), flags=cv2.INTER_LINEAR)
_yk, _xk = np.where(komen > 0.3)
KT_BOX = [float(_xk.min() / K), float(_yk.min() / K), float(_xk.max() / K), float(_yk.max() / K)]
del _yk, _xk

# angka koreksi guru
KOR_H = 64
POSISI_KOR = {}


def pasang_koreksi(i, angka, bawah=False, tdx=0.0, tdy=0.0, tindih_lingkaran=False):
    cxk, cyk, rx, ry = [v * K for v in LING[i]]
    a_, by_ = tulis(angka, KOR_H * K, font='inkfree', seed=510 + i, tebal=0.18, goyang=0.9)
    ys_, xs_ = np.where(a_ > 0.25)
    ix0, ix1, iy0, iy1 = xs_.min(), xs_.max(), ys_.min(), ys_.max()
    ink = cv2.dilate(((pensil > 0.15) | ((merah > 0.15) & (not tindih_lingkaran))).astype(np.uint8), np.ones((17, 17), np.uint8)).astype(bool)
    tm = (a_[iy0:iy1 + 1, ix0:ix1 + 1] > 0.25)
    th_, tw_ = tm.shape
    st = int(6 * K)
    best = None
    for yt in range(int(cyk - ry - th_ - 70 * K), int(cyk + ry + th_ + 120 * K), st):
        if bawah and yt < cyk + ry + 14 * K:
            continue
        if not bawah and yt + th_ > cyk - ry + 28 * K:
            continue
        for xt in range(int(cxk - rx - tw_ - 60 * K), int(cxk + rx + 220 * K), st):
            reg = ink[yt:yt + th_, xt:xt + tw_]
            if reg.shape != tm.shape:
                continue
            ov = int((reg & tm).sum())
            tgt_y = ((cyk - ry - th_ / 2 - 10 * K) if not bawah else (cyk + ry + th_ / 2 + 12 * K)) + tdy * K
            dist = abs((xt + tw_ / 2) - (cxk + rx * 0.35 + tdx * K)) * 0.6 + abs((yt + th_ / 2) - tgt_y)
            sk = ov * 20 + dist / K
            if best is None or sk < best[0]:
                best = (sk, xt, yt, ov)
    _, xt, yt, ov = best
    taruh(merah, a_, int(xt - ix0), int(yt - iy0))
    POSISI_KOR[i] = [xt / K, yt / K, tw_ / K, th_ / K, ov]
    del ink


pasang_koreksi(1, '68', tdx=20, tdy=30, tindih_lingkaran=True)   # v8: lebih dekat ke lingkaran 88, jauh dari 38 soal 1
pasang_koreksi(2, '16')
pasang_koreksi(4, '38', bawah=True)
print('koreksi', POSISI_KOR)

# ---------- komposisi albedo ----------
pensil_warna = np.array([30, 31, 38], np.float32)     # grafit #1e1f26 (revisi 2)
merah_warna = np.array([128, 12, 12], np.float32)     # tinta merah guru (albedo; tampil ±#b3201c di bawah lampu)
rgb = rgb * (1 - noda[..., None] * 0.07) + np.array([200, 198, 192], np.float32) * noda[..., None] * 0.07
rgb = rgb * (1 - hapus[..., None]) + pensil_warna * hapus[..., None]
inti = np.zeros((THt, TW), np.float32)
for i_ in (1, 4):
    cx_, cy_, rx_, ry_ = LING[i_]
    cv2.ellipse(inti, (int(cx_ * K), int(cy_ * K)), (int((rx_ + 10) * K), int((ry_ + 10) * K)), 0, 0, 360, 1.0, -1)
inti = cv2.GaussianBlur(inti, (0, 0), 14 * K)[..., None]
pw_loc = pensil_warna * (1 - inti * 0.42) + np.array([22, 22, 28], np.float32) * inti * 0.42
pa = np.clip(pensil * 2.3 * (1 + 0.2 * inti[..., 0]), 0, 1)[..., None]
rgb = rgb * (1 - pa) + pw_loc * pa
del pw_loc, inti
ma = np.clip(merah * 1.9, 0, 1)[..., None]
warna_m = merah_warna * (0.94 + 0.10 * fbm(THt, TW, 5 * K, 401, 2))[..., None]
rgb = rgb * (1 - ma) + warna_m * ma
del warna_m
m40 = np.clip(merah40 * 1.9, 0, 1)[..., None]
rgb = rgb * (1 - m40) + np.array([192, 32, 28], np.float32) * (0.95 + 0.08 * fbm(THt, TW, 5 * K, 402, 2))[..., None] * m40
ka = (np.clip(komen * 2.3, 0, 1) * (0.96 + 0.04 * fbm(THt, TW, 5 * K, 411, 2)))[..., None]
rgb = rgb * (1 - ka) + np.array([204, 38, 30], np.float32) * ka
tepi_menguning(rgb)
simpan_rgb(OUT / 'kanan_albedo.png', rgb)
Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((TW // 4, THt // 4), Image.LANCZOS).save(OUT / 'kanan_albedo_kecil.png')
del rgb, pa, ma, ka
gc.collect()

# ---------- tinggi mikro (mikrometer) ----------
um = tinggi_kertas(THt, TW, 0)
um += noda * (fbm(THt, TW, 2 * K, 95, 2) - 0.5) * 14       # serat berdiri di area hapusan
um -= np.clip(pensil, 0, 1) * 14
um -= np.clip(hapus_lekuk, 0, 1) * 9
um -= np.clip(np.maximum(merah, merah40), 0, 1) * 16
um -= np.clip(komen, 0, 1) * 16
simpan_tinggi(OUT / 'kanan_tinggi.png', um)
del um
masker = np.dstack([np.clip(np.maximum(pensil * 2.3, hapus * 0.6), 0, 1),
                    np.clip(np.maximum(np.maximum(merah, merah40) * 1.9, komen * 2.3), 0, 1),
                    np.clip(noda, 0, 1)]) * 255
simpan_rgb(OUT / 'kanan_masker.png', masker)
del masker, pensil, hapus, hapus_lekuk, merah, merah40, komen, noda
gc.collect()

# =====================================================================
# HALAMAN KIRI (x = 0 tepi luar, x = RW lipatan). Margin 600 px dari lipatan (seperti hero).
# =====================================================================
print('halaman kiri')
rgb = kertas_dasar(THt, TW, 50, BASE_KERTAS)
garis_buku(rgb, RW - 600)
tepi_menguning(rgb)
simpan_rgb(OUT / 'kiri_albedo.png', rgb)
del rgb
gc.collect()
simpan_tinggi(OUT / 'kiri_tinggi.png', tinggi_kertas(THt, TW, 50))
gc.collect()

# =====================================================================
# SECARIK HASIL SKRINING (px hero secarik 1560 x 930; skala fisik = 0.78 px buku)
# =====================================================================
print('secarik')
SW, SH = 1560, 930
SWk, SHk = int(SW * K2), int(SH * K2)
slip = np.empty((SHk, SWk, 3), np.float32)
slip[:] = np.array([246, 248, 251], np.float32) + (fbm(SHk, SWk, 5 * K2, 601, 2)[..., None] - 0.5) * 4
sc = Image.new('L', (SWk, SHk), 0)
sd = ImageDraw.Draw(sc)
fb = font_var(FONTS / 'AHN-var.ttf', 60 * K2, [760])
fr = font_var(FONTS / 'AHN-var-italic.ttf', 40 * K2, [450])
fl = font_var(FONTS / 'AHN-var.ttf', 40 * K2, [560])
teks_ls(sd, (70 * K2, 52 * K2), 'HASIL SKRINING MATA', fb, 255, 0.08)
sd.text((70 * K2, 134 * K2), 'Pemeriksaan awal di sekolah, bukan diagnosis', font=fr, fill=240)
sd.line((70 * K2, 202 * K2, (SW - 70) * K2, 202 * K2), fill=210, width=int(4 * K2))
COL = 470
for lab, y in [('Kelas', 280), ('Penglihatan jauh', 390), ('Saran', 500), ('Tanggal', 830)]:
    teks_ls(sd, (70 * K2, (y - 46) * K2), lab, fl, 245, 0.02)
    sd.line(((COL - 20) * K2, y * K2, (SW - 70) * K2, y * K2), fill=185, width=int(3 * K2))
for y in (610, 720):
    sd.line(((COL - 20) * K2, y * K2, (SW - 70) * K2, y * K2), fill=185, width=int(3 * K2))
sc = cv2.GaussianBlur(np.array(sc, np.float32) / 255, (0, 0), 0.6 * K2)
cetak_biru = np.array([20, 44, 112], np.float32)
slip = slip * (1 - sc[..., None] * 0.97) + cetak_biru * sc[..., None] * 0.97
pulpen = np.zeros((SHk, SWk), np.float32)
for t_, y_, h_, s_ in (('4', 280, 64, 701), ('kurang jelas, kedua mata', 390, 58, 702), ('periksa lanjut ke Puskesmas', 500, 58, 713),
                       ('atau dokter mata.', 610, 58, 704), ('Mungkin perlu kacamata.', 720, 58, 706), ('22 / 7', 830, 58, 705)):
    w_ = tulis_di(pulpen, t_, COL, y_, h_, font='inkfree', seed=s_, tebal=0.095, sk=K2)   # v8: tinta lebih tebal supaya terbaca di feed
    assert COL + w_ < SW - 60, t_
pulpen_warna = np.array([12, 28, 118], np.float32)   # v8: biru pulpen lebih pekat
pa2 = (np.clip(pulpen * 1.15, 0, 1) * (0.85 + 0.15 * fbm(SHk, SWk, 4 * K2, 706, 2)))[..., None]
slip = slip * (1 - pa2) + pulpen_warna * pa2
simpan_rgb(OUT / 'secarik_albedo.png', slip)
um = (fbm(SHk, SWk, 3 * K2, 611, 2) - 0.5) * 10 + (fbm(SHk, SWk, 300 * K2, 612, 3) - 0.5) * 30
um -= np.clip(pulpen, 0, 1) * 18
simpan_tinggi(OUT / 'secarik_tinggi.png', um)
simpan_rgb(OUT / 'secarik_masker.png', np.dstack([np.zeros_like(pulpen), np.zeros_like(pulpen), np.clip(pulpen * 1.15, 0, 1)]) * 255)
del slip, sc, pulpen, um, pa2
gc.collect()

# ---------- posisi secarik di halaman (sama dengan hero_v6) ----------
F, ANG, X0, Y0, YB = 1.30, -0.5, 710, 48, 2590
_M = cv2.getRotationMatrix2D((0, 0), ANG, F)
_M[0, 2] -= _M[0, 0] * X0 + _M[0, 1] * Y0
_M[1, 2] -= _M[1, 0] * X0 + _M[1, 1] * Y0
_Mi = cv2.invertAffineTransform(_M)
SANG, SF = 5.5, 0.78
w_s, h_s = SW * SF, SH * SF
c_, s_ = math.cos(math.radians(SANG)), math.sin(math.radians(SANG))
bw_, bh_ = h_s * s_ + w_s * c_, h_s * c_ + w_s * s_
bx_ = _Mi[0, 0] * 3250 + _Mi[0, 1] * (YB - 60) + _Mi[0, 2]
by_ = _Mi[1, 0] * 3250 + _Mi[1, 1] * (YB - 60) + _Mi[1, 2]
slip_c = (bx_ - bw_ / 2 - 900, by_ - bh_ / 2)

tata = dict(
    K=K, K2=K2, mm_px=MM_PX, um_range=UM_RANGE,
    halaman=[RW, RH], garis_sp=SP, garis_g0=G0, margin_x=MARGIN_X,
    soal={str(i): [POS_ANGKA[i][0], POS_ANGKA[i][1], POS_ANGKA[i][2]] for i in POS_ANGKA},
    lingkaran={str(i): list(LING[i]) for i in LING},
    koreksi={str(i): POSISI_KOR[i] for i in POSISI_KOR},
    tanda=TANDA, nilai40=list(C40), kurang_teliti=KT_BOX,
    secarik=dict(pusat=list(slip_c), ukuran=[w_s, h_s], sudut=SANG, px=[SW, SH], skala=SF),
    xL=xL,
)
(OUT / 'tata.json').write_text(json.dumps(tata, indent=1))
print(json.dumps(tata, indent=1))
print('ok')
