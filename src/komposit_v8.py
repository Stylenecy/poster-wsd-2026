"""Komposit v8: latar render 3D + teks yang menempel di meja (ikut cahaya lampu, bayangan buku, tertutup tepi buku).

python komposit_v8.py --html poster-v8.html --dir v8/r --out v8-a [--set "--top:236mm;--rot:-2.6deg"] [--skala 0.5]
  --dir: render_utuh.png, render_masker.png (putih = benda depan), render_meja.png (meja tanpa benda depan)
Lapisan (dari bawah): latar -> cat (pita stabilo, pil tema, lingkaran angka) -> teks besar -> teks kecil -> grain.
Semua lapisan: dikali cahaya meja setempat (lampu), dikali bayangan buku, ditutup masker buku, diberi tekstur mikro meja.
"""
import argparse, pathlib, io
import numpy as np, cv2
import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--html', default='poster-v8.html')
ap.add_argument('--dir', default='v8/r')
ap.add_argument('--out', required=True)
ap.add_argument('--set', default='', help='CSS variabel tambahan untuk :root')
ap.add_argument('--skala', type=float, default=1.0, help='skala keluaran (0.5 = uji cepat)')
ap.add_argument('--grain', type=float, default=2.6)
ap.add_argument('--grad', type=float, default=0.12)
ap.add_argument('--vinyet', type=float, default=0.20)
ap.add_argument('--grad-len', type=float, default=900)
ap.add_argument('--cahaya', type=float, default=0.30, help='kekuatan pengaruh cahaya lampu ke teks')
ap.add_argument('--lebar', type=int, default=3508, help='lebar kanvas px skala A3 (3970 = IG 4:5)')
a = ap.parse_args()

HERE = pathlib.Path(__file__).parent
src = (HERE / a.html).resolve()
D = HERE / a.dir
OUT = HERE / 'v8' / 'out'
OUT.mkdir(parents=True, exist_ok=True)
OW, OH = int(round(a.lebar * a.skala)), int(round(4961 * a.skala))
PW = 297.0 * a.lebar / 3508
if a.lebar != 3508:
    a.set = (a.set + ';' if a.set else '') + f'--pw:{PW:.3f}mm;--geser:{(PW - 297) / 2:.3f}mm;--pita-kiri:-60mm'
K = a.skala

MODES = {
    'cat': 'body *{visibility:hidden !important}.pita,.pl,.n{visibility:visible !important;color:transparent !important}',
    'besar': 'body *{visibility:hidden !important}h1,h1 *,.tema,.tema *,.angka,.n{visibility:visible !important}'
             '.pita{visibility:hidden !important}.pl,.n{background:transparent !important}',
    'kecil': 'h1,h1 *,.tema,.tema *,.angka,.n,.pita{visibility:hidden !important}',
}


def render_semua():
    hasil = {}
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp('http://127.0.0.1:9333')
        ctx = b.new_context(viewport={'width': 1123, 'height': 1587})
        pg = ctx.new_page()
        for mode, css in MODES.items():
            pg.goto(src.as_uri())
            pg.add_style_tag(content=css + ((':root{%s}' % a.set) if a.set else ''))
            pg.wait_for_load_state('networkidle')
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(300)
            pdf = pg.pdf(width=f'{PW:.3f}mm', height='420mm', page_ranges='1', print_background=True,
                         margin=dict(top='0', right='0', bottom='0', left='0'))
            doc = pymupdf.open(stream=pdf, filetype='pdf')
            pg0 = doc[0]
            clip = pymupdf.Rect(0, 0, pg0.rect.width, pg0.rect.height - 1.2)
            pix = pg0.get_pixmap(matrix=pymupdf.Matrix(OW / clip.width, OH / clip.height), clip=clip, alpha=True)
            im = Image.frombytes('RGBA', (pix.width, pix.height), pix.samples).resize((OW, OH))
            hasil[mode] = np.array(im).astype(np.float32)
        ctx.close(); b.close()
    return hasil


def muat(nama, mode):
    return Image.open(D / nama).convert(mode).resize((OW, OH), Image.LANCZOS)


def geser(arr, dx, dy):
    return cv2.warpAffine(arr, np.float32([[1, 0, dx], [0, 1, dy]]), (arr.shape[1], arr.shape[0]), flags=cv2.INTER_LINEAR)


lum = lambda im: im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
bg = np.array(muat('render_utuh.png', 'RGB')).astype(np.float32)
meja = np.array(muat('render_meja.png', 'RGB')).astype(np.float32)
masker = np.array(muat('render_masker.png', 'L')).astype(np.float32) / 255
masker = cv2.GaussianBlur(masker, (0, 0), 0.6 * K + 0.3)
Lm = lum(meja)
# bayangan buku di meja (1 = tidak terhalang)
S = np.clip(lum(bg) / (Lm + 1.0), 0, 1)
S = cv2.GaussianBlur(S, (0, 0), 2.0 * K + 0.5)
S = np.where(masker > 0.5, 1.0, S)
# cahaya lampu setempat (relatif terhadap median zona teks)
Lb = cv2.GaussianBlur(Lm, (0, 0), 70 * K)
zona = Lb[int(OH * 0.60):int(OH * 0.95), :]
Lrel = np.clip(Lb / (np.median(zona) + 1e-3), 0.45, 2.6)
# tekstur mikro meja (relatif), dipindah ke teks supaya terasa tercetak di permukaan
hp = Lm / (cv2.GaussianBlur(Lm, (0, 0), 6 * K + 1) + 1.0) - 1.0
hp = np.clip(hp, -0.25, 0.25)
del meja

# ---- 1. gradasi tenang di bawah tepi buku ----
rows = np.arange(OH, dtype=np.float32)[:, None]
bm = masker > 0.5
edge = np.zeros(OW, np.float32)
anyc = bm.any(axis=0)
last_row = np.where(bm.any(axis=1))[0].max()
edge[:] = last_row
for xcol in np.where(anyc)[0]:
    edge[xcol] = np.where(bm[:, xcol])[0].max()
edge = cv2.GaussianBlur(edge.reshape(1, -1), (0, 0), 20).ravel()
t = np.clip((rows - edge[None, :]) / (a.grad_len * K), 0, 1)
t = t * t * (3 - 2 * t)
f = 1 - a.grad * t
f = np.where(bm, 1.0, f)
bg *= f[..., None]
ZONA = t.copy()
del f, t
# vinyet lembut: sudut menggelap (cerita malam), pusat terang di sekitar buku
if a.vinyet > 0:
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    cxv, cyv = OW * 0.42, OH * 0.40
    rv = np.sqrt(((xx - cxv) / (OW * 0.75)) ** 2 + ((yy - cyv) / (OH * 0.72)) ** 2)
    vin = 1 - a.vinyet * np.clip((rv - 0.55) / 0.6, 0, 1) ** 1.6
    bg *= vin[..., None]
    del yy, xx, rv

L = render_semua()
hangat = np.array([1.0, 0.955, 0.86], np.float32)


def terang(col, kuat, lantai=0.82, atap=1.10, tekstur=0.55):
    """Teks dikali cahaya lampu setempat + rona hangat di dekat lampu + tekstur mikro meja."""
    fak = np.clip(1.0 + kuat * (Lrel - 1.0), lantai, atap)
    w = np.clip((Lrel - 1.0) * 0.8, 0, 1)[..., None]
    tint = 1 * (1 - w) + hangat[None, None, :] * w
    return col * fak[..., None] * tint * (1 + tekstur * hp)[..., None]


def tempel(bg, lay, kuat, bayang, bevel=0.0, lantai=0.82, tanpa_bayang=None, tekstur=0.55):
    A_ = lay[..., 3] / 255 * (1 - masker)
    if A_.max() < 0.01:
        return bg
    C_ = lay[..., :3]
    if bayang > 0:
        sh = np.clip(cv2.GaussianBlur(geser(A_, 4 * K, 10 * K), (0, 0), 7 * K + 0.5) * 0.55
                     + cv2.GaussianBlur(geser(A_, 12 * K, 30 * K), (0, 0), 22 * K + 0.5) * 0.30, 0, 0.8) * bayang
        if tanpa_bayang is not None:
            sh = sh * (1 - 0.9 * tanpa_bayang)
        bg = bg * (1 - sh * (1 - masker) * (0.4 + 0.6 * S))[..., None]
    fill = terang(C_, kuat, lantai, tekstur=tekstur)
    if bevel > 0:
        h = cv2.GaussianBlur(A_, (0, 0), 1.6 * K + 0.5)
        gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
        nz = 1.0 / np.sqrt(1 + (gx * 2.2) ** 2 + (gy * 2.2) ** 2)
        Ld = np.array([-0.32, -0.80, 0.50], np.float32)
        Ld /= np.linalg.norm(Ld)
        lam = (-gx * 2.2 * nz) * Ld[0] + (-gy * 2.2 * nz) * Ld[1] + nz * Ld[2]
        fill = fill + ((lam - Ld[2]) * 110 * bevel)[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    fill = np.clip(fill * (0.30 + 0.70 * S)[..., None], 0, 255)
    am = A_[..., None]
    return bg * (1 - am) + fill * am


bg = tempel(bg, L['cat'], kuat=a.cahaya * 1.2, bayang=0.35, bevel=0.0, lantai=0.80, tekstur=0.4)
cat_a = cv2.GaussianBlur(L['cat'][..., 3] / 255, (0, 0), 3 * K + 0.5)
bg = tempel(bg, L['besar'], kuat=a.cahaya, bayang=0.9, bevel=0.6, lantai=0.84, tanpa_bayang=cat_a, tekstur=0.25)
bg = tempel(bg, L['kecil'], kuat=a.cahaya * 0.5, bayang=0.25, bevel=0.0, lantai=0.92)
del L

# ---- grain halus seragam ----
rn = np.random.default_rng(2026)
g = cv2.GaussianBlur(rn.normal(0, 1, (OH, OW)).astype(np.float32), (0, 0), 0.7 * max(K, 0.5))
g = g / g.std() * a.grain * (1 + 0.4 * ZONA)
img = Image.fromarray(np.clip(bg + g[..., None], 0, 255).astype(np.uint8))
img.save(OUT / f'{a.out}.png', dpi=(300, 300))
img.resize((702, 993), Image.LANCZOS).save(OUT / f'{a.out}_kecil.png')
if a.skala == 1.0:
    doc = pymupdf.open()
    pgp = doc.new_page(width=842.0, height=1190.55)
    buf = io.BytesIO(); img.save(buf, 'PNG')
    pgp.insert_image(pgp.rect, stream=buf.getvalue())
    doc.save(OUT / f'{a.out}.pdf')
print('selesai', OUT / f'{a.out}.png', img.size)
