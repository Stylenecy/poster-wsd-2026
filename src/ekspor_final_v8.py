"""Ekspor berkas siap unggah v8.
python ekspor_final_v8.py <png_a3> <ig1.png> <ig2.png> <ig3.png>
v7 dipindah dulu ke final/cadangan-v7/ (tidak dihapus).
"""
import sys, pathlib, io, shutil
import pymupdf
from PIL import Image

HERE = pathlib.Path(__file__).parent
NAMA = 'Dex-Bennett_Kurang-teliti-atau-kurang-jelas-melihat_WSD2026'
a3 = pathlib.Path(sys.argv[1]).resolve()
igs = [pathlib.Path(p).resolve() for p in sys.argv[2:5]]

# 1. v7 -> cadangan-v7 (sekali saja)
cad = HERE / 'cadangan-v7'
if not cad.exists():
    cad.mkdir()
    for f in list(HERE.glob(NAMA + '*')) + [HERE / 'pratinjau-A3.jpg']:
        if f.exists():
            shutil.move(str(f), cad / f.name)
    print('v7 dipindah ke', cad)

im = Image.open(a3).convert('RGB')
assert im.size == (3508, 4961), im.size
im.save(HERE / f'{NAMA}_A3.png', dpi=(300, 300))
buf = io.BytesIO()
im.save(buf, 'JPEG', quality=95, subsampling=0, dpi=(300, 300))
doc = pymupdf.open()
w_pt, h_pt = 297 / 25.4 * 72, 420 / 25.4 * 72
page = doc.new_page(width=w_pt, height=h_pt)
page.insert_image(page.rect, stream=buf.getvalue())
doc.set_metadata({'title': 'Kurang teliti, atau kurang jelas melihat? (Hari Penglihatan Sedunia 2026)',
                  'author': 'Dex Bennett', 'subject': 'Lomba Poster WSD 2026 Kemenkes RI', 'creator': '', 'producer': ''})
pdf = HERE / f'{NAMA}.pdf'
doc.save(pdf, deflate=True)
im.resize((1240, 1754), Image.LANCZOS).save(HERE / 'pratinjau-A3.jpg', 'JPEG', quality=88)

for i, p in enumerate(igs, 1):
    g = Image.open(p).convert('RGB')
    assert g.size == (1080, 1350), (p, g.size)
    g.save(HERE / f'{NAMA}_IG-{i}.png')
    g.save(HERE / f'{NAMA}_IG-{i}.jpg', 'JPEG', quality=95, subsampling=0)

d = pymupdf.open(pdf)
p0 = d[0]
info = p0.get_images(full=True)[0]
print('PDF halaman', round(p0.rect.width / 72 * 25.4, 1), 'x', round(p0.rect.height / 72 * 25.4, 1), 'mm, gambar', info[2], 'x', info[3],
      'px, dpi efektif', round(info[2] / (p0.rect.width / 72), 1))
for f in sorted(HERE.glob(NAMA + '*')):
    print(f.name, round(f.stat().st_size / 1e6, 2), 'MB')
