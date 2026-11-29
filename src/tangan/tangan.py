"""Mesin tulisan tangan pensil sintetis (tanpa AI): kerangka huruf dari font lokal,
lalu digores ulang dengan variasi per huruf (miring, skala, garis dasar, distorsi elastis),
tekanan pensil, dan butiran grafit.

Fungsi utama: tulis(teks, tinggi_px, font, seed) -> (alpha float32 HxW, lebar_px)
"""
import functools
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize

FONTS = {
    'comic': r'C:\Windows\Fonts\comic.ttf',
    'print': r'C:\Windows\Fonts\segoepr.ttf',
    'kristen': r'C:\Windows\Fonts\ITCKRIST.TTF',
    'inkfree': r'C:\Windows\Fonts\Inkfree.ttf',
}
BASE = 260  # ukuran raster kerangka
# v8 (30 Nov): koreksi jarak per huruf/pasangan supaya tidak terbaca salah ("Kur ang", "Jwi")
ADV_KOREKSI = {('inkfree', 'r'): 0.70, ('print', 'r'): 0.86}
PASANGAN = {('print', 'u', 'l'): 1.30, ('print', 'J', 'u'): 1.08, ('inkfree', '6', '8'): 1.28, ('inkfree', 'r', 'i'): 1.10}


@functools.lru_cache(maxsize=None)
def _kerangka(ch, font):
    f = ImageFont.truetype(FONTS[font], BASE)
    asc, desc = f.getmetrics()
    w = int(f.getlength(ch)) + 40
    h = asc + desc + 40
    im = Image.new('L', (max(w, 10), h), 0)
    ImageDraw.Draw(im).text((20, 20), ch, font=f, fill=255)
    a = np.array(im) > 127
    sk = skeletonize(a) if a.any() else a
    return sk.astype(np.uint8), asc + 20, f.getlength(ch)


def _elastis(img, rng, kuat, halus):
    h, w = img.shape
    dx = cv2.GaussianBlur((rng.random((h, w)).astype(np.float32) * 2 - 1), (0, 0), halus) * kuat
    dy = cv2.GaussianBlur((rng.random((h, w)).astype(np.float32) * 2 - 1), (0, 0), halus) * kuat
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img, x + dx, y + dy, cv2.INTER_LINEAR, borderValue=0)


def tulis(teks, tinggi, font='comic', seed=0, tebal=0.075, miring=-0.08, rapat=0.92, goyang=1.0, condong=0.0):
    """tinggi = tinggi huruf kapital kira-kira (px). Kembalikan alpha (0..1) dan baseline y."""
    rng = np.random.default_rng(seed)
    skala = tinggi / (BASE * 0.72)
    pad = int(tinggi * 1.2)
    total = int(sum(_kerangka(c, font)[2] for c in teks) * skala * rapat + pad * 2 + tinggi)
    H = int(tinggi * 2.6)
    kanvas = np.zeros((H, total), np.float32)
    base_y = int(tinggi * 1.7)
    x = pad
    drift = 0.0
    kata = rng.uniform(0.95, 1.05)
    for ic, c in enumerate(teks):
        sk, asc, adv = _kerangka(c, font)
        nxt = teks[ic + 1] if ic + 1 < len(teks) else ''
        kor = (ADV_KOREKSI.get((font, c), 1.0) if nxt in 'aeouAEOU' else 1.0) * PASANGAN.get((font, c, nxt), 1.0)
        if c == ' ' or sk.sum() == 0:
            x += adv * skala * rapat * rng.uniform(0.9, 1.3)
            kata = rng.uniform(0.94, 1.06)
            continue
        s = skala * kata * rng.uniform(0.90, 1.10)
        r_t = tinggi * tebal / 2 * rng.uniform(0.85, 1.15)
        r_b = max(1, int(round(r_t / s)))
        g = cv2.dilate(sk.astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_b + 1, 2 * r_b + 1)))
        g = cv2.resize(g, None, fx=s, fy=s * rng.uniform(0.95, 1.06), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        g = cv2.GaussianBlur(g, (0, 0), 0.6 + r_t * 0.04)
        gh, gw = g.shape
        # miring + putar kecil
        sudut = rng.normal(0, 2.8) * goyang
        M = cv2.getRotationMatrix2D((gw / 2, gh / 2), sudut, 1.0)
        M[0, 1] += miring + rng.normal(0, 0.03)
        g = cv2.warpAffine(g, M, (gw + 20, gh + 20))
        g = _elastis(g, rng, kuat=tinggi * 0.035 * goyang, halus=tinggi * 0.18)
        # tekanan tidak rata di dalam satu huruf (awal tekan, ujung menipis)
        gh_, gw_ = g.shape
        th = rng.uniform(0, 2 * np.pi)
        yy_, xx_ = np.mgrid[0:gh_, 0:gw_].astype(np.float32)
        grad = (np.cos(th) * (xx_ / max(gw_, 1)) + np.sin(th) * (yy_ / max(gh_, 1)))
        grad = (grad - grad.min()) / (np.ptp(grad) + 1e-6)
        g = g * (rng.uniform(0.80, 1.0) * (0.72 + 0.28 * grad))
        drift += rng.normal(0, tinggi * 0.012)
        drift *= 0.85
        oy = int(base_y - asc * s + rng.normal(0, tinggi * 0.03) * goyang + drift + condong * (x - pad))
        ox = int(x)
        gh, gw = g.shape
        y0, x0 = max(oy, 0), max(ox, 0)
        y1, x1 = min(oy + gh, H), min(ox + gw, total)
        if y1 > y0 and x1 > x0:
            kanvas[y0:y1, x0:x1] = np.maximum(kanvas[y0:y1, x0:x1], g[y0 - oy:y1 - oy, x0 - ox:x1 - ox])
        x += adv * s * rapat * rng.uniform(0.86, 1.14) * kor
    kanvas = kanvas[:, :int(x + pad)]
    # tekanan pensil: modulasi frekuensi rendah + butiran
    h, w = kanvas.shape
    tekanan = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), tinggi * 0.6)
    tekanan = (tekanan - tekanan.min()) / (np.ptp(tekanan) + 1e-6)
    butir = rng.random((h, w)).astype(np.float32)
    butir = cv2.GaussianBlur(butir, (0, 0), 0.7)
    alpha = np.clip(kanvas, 0, 1) * (0.62 + 0.38 * tekanan) * (0.70 + 0.45 * butir)
    return np.clip(alpha, 0, 1), base_y


if __name__ == '__main__':
    import pathlib
    out = pathlib.Path(__file__).parent
    W, H = 2400, 1700
    kertas = np.full((H, W, 3), (236, 241, 245), np.float32)[..., ::-1]
    kertas = np.full((H, W, 3), [245, 241, 230], np.float32)
    for y in range(160, H, 110):
        kertas[y:y + 3] = [195, 213, 232]
    y = 150
    for i, f in enumerate(['comic', 'print', 'kristen', 'inkfree']):
        for j, t in enumerate(['1.  3 + 3 = 11      2.  Budi mcmbaca bulu']):
            a, by = tulis(t, 62, font=f, seed=i * 10 + j)
            hh, ww = a.shape
            yy = y + 110 * (2 * i + 1) - by
            ww = min(ww, W - 80)
            reg = kertas[yy:yy + hh, 80:80 + ww]
            col = np.array([58, 58, 66], np.float32)
            reg[:] = reg * (1 - a[:reg.shape[0], :ww, None]) + col * a[:reg.shape[0], :ww, None]
    cv2.imwrite(str(out / 'uji-tangan.png'), cv2.cvtColor(kertas.astype(np.uint8), cv2.COLOR_RGB2BGR))
    print('ok')
