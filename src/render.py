"""Render poster HTML ke PDF A3 + PNG 300 dpi + pratinjau kecil.

Pakai: python render.py <file.html> [nama_keluaran] [--ig]
Menyambung ke Chrome otomasi bersama (port 9333), tidak meluncurkan Chrome baru.
--ig: halaman 1080x1350 px (Instagram 4:5), keluaran PNG 1080x1350.
"""
import sys, pathlib
import pymupdf
from playwright.sync_api import sync_playwright

src = pathlib.Path(sys.argv[1]).resolve()
ig = '--ig' in sys.argv
args = [a for a in sys.argv[2:] if not a.startswith('--')]
name = args[0] if args else src.stem
out = src.parent / 'out'
out.mkdir(exist_ok=True)
pdf_path = out / f'{name}.pdf'

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp('http://127.0.0.1:9333')
    ctx = b.new_context(viewport={'width': 1123, 'height': 1587} if not ig else {'width': 1080, 'height': 1350})
    page = ctx.new_page()
    page.goto(src.as_uri())
    page.wait_for_load_state('networkidle')
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(400)
    if ig:
        page.pdf(path=str(pdf_path), width='1080px', height='1350px', print_background=True,
                 margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'}, prefer_css_page_size=False)
    else:
        page.pdf(path=str(pdf_path), width='297mm', height='420mm', print_background=True,
                 margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'}, prefer_css_page_size=False, page_ranges='1')
    ctx.close()
    b.close()

doc = pymupdf.open(pdf_path)
print('halaman:', len(doc), 'ukuran pt:', doc[0].rect)
pg = doc[0]
if ig:
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(1080 / pg.rect.width, 1350 / pg.rect.height))
    pix.save(out / f'{name}.png')
    print('png', pix.width, pix.height)
else:
    # Chrome membulatkan tinggi halaman: sisa ±1 pt di bawah tidak terlukis (putih). Potong dan skala ke 3508x4961.
    clip = pymupdf.Rect(0, 0, pg.rect.width, pg.rect.height - 1.2)
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(3508 / clip.width, 4961 / clip.height), clip=clip)
    pix.set_dpi(300, 300)
    pix.save(out / f'{name}.png')
    print('png', pix.width, pix.height)
    sm = pg.get_pixmap(dpi=60)
    sm.save(out / f'{name}_kecil.png')
    print('kecil', sm.width, sm.height)
