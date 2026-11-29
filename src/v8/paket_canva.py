"""Paket Canva berlapis untuk poster v8.
python v8/paket_canva.py <dir_render_final> <dir_dok> <folder_keluaran>
Hasil (semua sejajar halaman A3 3508x4961, tinggal ditaruh penuh halaman di Canva):
  00-latar-render-tanpa-teks.jpg, 01-meja-saja.jpg, 1x-aset-*.png (transparan + bayangan),
  2x-teks-*.png (tiap teks transparan, huruf asli), SPEK-TEKS.md (huruf, ukuran, warna hex, posisi, rotasi)
"""
import sys, pathlib, json
import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

H = pathlib.Path(__file__).resolve().parent.parent
R, DOK, OUT = (pathlib.Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
W, HH = 3508, 4961

Image.open(R / 'render_utuh.png').convert('RGB').save(OUT / '00-latar-render-tanpa-teks.jpg', quality=93, subsampling=0, dpi=(300, 300))
if (DOK / 'aset-meja.png').exists():
    Image.open(DOK / 'aset-meja.png').convert('RGB').resize((W, HH), Image.LANCZOS).save(OUT / '01-meja-saja.jpg', quality=92, dpi=(300, 300))
for i, nama in enumerate(['semua-benda-tanpa-meja', 'buku', 'secarik-hasil-skrining', 'pensil', 'penghapus-dan-remah', 'lampu']):
    f = DOK / f'aset-{nama}.png'
    if f.exists():
        Image.open(f).convert('RGBA').resize((W, HH), Image.LANCZOS).save(OUT / f'1{i}-aset-{nama}.png', dpi=(300, 300))

LAPIS = [  # nama, selektor yang ditampilkan, catatan
    ('judul-baris-1', '.l1', 'Atau kurang'),
    ('judul-baris-2', '.l2 > span', 'jelas melihat?'),
    ('pita-stabilo', '.pita', 'bidang lime di belakang baris 2'),
    ('tagline-tema', '.tema', 'Skrining mata: langkah kecil untuk manfaat besar.'),
    ('angka-3-dari-4', '.angka', '3 dari 4'),
    ('penjelas-angka', '.ket', 'anak bermata minus, plus, atau silinder ...'),
    ('langkah-1-2-3', '.langkah', 'tiga langkah'),
    ('kaki', '.kaki', 'Hari Penglihatan Sedunia 2026 #LoveYourEyes + sumber'),
]
src = (H / 'poster-v8.html').resolve()
spek = []
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp('http://127.0.0.1:9333')
    ctx = b.new_context(viewport={'width': 1123, 'height': 1587})
    pg = ctx.new_page()
    for k, (nama, sel, cat) in enumerate(LAPIS):
        pg.goto(src.as_uri())
        css = f'body *{{visibility:hidden !important}} {sel}, {sel} *{{visibility:visible !important}}'
        if sel == '.l2 > span':
            css += ' .pita{visibility:hidden !important}'
        pg.add_style_tag(content=css)
        pg.wait_for_load_state('networkidle'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(200)
        info = pg.evaluate("""(sel) => { const e = document.querySelector(sel); const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
            const mm = v => +(v / 3.7795).toFixed(1);
            return {x_mm: mm(r.left), y_mm: mm(r.top), w_mm: mm(r.width), h_mm: mm(r.height), font: cs.fontFamily, weight: cs.fontWeight,
                    size_mm: mm(parseFloat(cs.fontSize)), color: cs.color, bg: cs.backgroundColor, teks: e.innerText.slice(0, 160)}; }""", sel)
        pdf = pg.pdf(width='297mm', height='420mm', page_ranges='1', print_background=True, margin=dict(top='0', right='0', bottom='0', left='0'))
        d = pymupdf.open(stream=pdf, filetype='pdf'); pg0 = d[0]
        clip = pymupdf.Rect(0, 0, pg0.rect.width, pg0.rect.height - 1.2)
        pix = pg0.get_pixmap(matrix=pymupdf.Matrix(W / clip.width, HH / clip.height), clip=clip, alpha=True)
        Image.frombytes('RGBA', (pix.width, pix.height), pix.samples).resize((W, HH)).save(OUT / f'2{k}-teks-{nama}.png', dpi=(300, 300))
        info['nama'] = nama; info['catatan'] = cat
        spek.append(info)
    ctx.close(); b.close()


def hexwarna(c):
    import re
    m = re.findall(r'[\d.]+', c or '')
    if len(m) < 3:
        return c
    a = float(m[3]) if len(m) > 3 else 1.0
    h = '#%02x%02x%02x' % tuple(int(float(v)) for v in m[:3])
    return h if a >= 0.999 else f'{h} (alpha {a:.2f})'


baris = ['# Spesifikasi teks poster v8 (untuk Canva)', '',
         'Halaman: **A3 297 x 420 mm** (3508 x 4961 px pada 300 dpi). Semua PNG di folder ini sejajar penuh halaman: taruh di (0, 0) dan tarik selebar halaman.', '',
         'Huruf: **Plus Jakarta Sans** (ada di pustaka huruf Canva). ExtraBold = 800, Bold = 700, Medium = 500. Judul diberi garis tepi tipis 0,55 mm warna sama supaya lebih tebal.', '',
         '**Miring:** hanya judul + pita stabilo, diputar **-2,6 derajat** (pita -2,85 derajat) dengan titik putar di kiri atas judul (16 mm, 238 mm). Teks lain lurus.', '',
         '| Lapisan | Teks | Huruf | Tebal | Ukuran | Warna | Latar | Posisi kiri-atas (mm) | Lebar x tinggi (mm) |',
         '|---|---|---|---|---|---|---|---|---|']
for s in spek:
    baris.append(f"| {s['nama']} | {s['teks'].replace(chr(10), ' / ')[:70]} | {s['font'].split(',')[0]} | {s['weight']} | {s['size_mm']} mm ({s['size_mm'] * 72 / 25.4:.0f} pt) | {hexwarna(s['color'])} | {hexwarna(s['bg'])} | {s['x_mm']}, {s['y_mm']} | {s['w_mm']} x {s['h_mm']} |")
baris += ['', 'Warna utama: navy teks di pita `#0b1a3f`, lime pita/chip/lingkaran `#d3f53b`, krem judul `#f4eee2`, putih `#ffffff`, teks kecil `#d2dcef`.', '',
          'Catatan: di poster final, teks juga diberi efek cahaya lampu, bayangan buku, dan tekstur meja oleh `komposit_v8.py`. Lapisan PNG di sini versi datar (tanpa efek) supaya mudah diubah di Canva.']
(OUT / 'SPEK-TEKS.md').write_text('\n'.join(baris), encoding='utf-8')
(OUT / 'spek-teks.json').write_text(json.dumps(spek, ensure_ascii=False, indent=1), encoding='utf-8')
print('paket canva ok', len(spek), 'lapisan teks')
