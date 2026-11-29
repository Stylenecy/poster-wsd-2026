"""IG carousel v8 (1080x1350).
python ig_v8.py latar   -> v8/ig_bg2.png, v8/ig_bg3.png dari render v8 (v8/r)
python ig_v8.py satu <poster_A3.png> -> v8/out/ig-1.png (poster utuh, terbaca di feed)
Slide 2/3: render ig-v8-2.html / ig-v8-3.html dengan render.py --ig (latar dari ig_bg*.png).
"""
import sys, pathlib
import numpy as np, cv2
from PIL import Image, ImageFilter

HERE = pathlib.Path(__file__).parent
R = HERE / 'v8' / (sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == 'latar' else 'r2')
OUT = HERE / 'v8' / 'out'
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1080, 1350

if sys.argv[1] == 'latar':
    u = Image.open(R / 'render_utuh.png').convert('RGB')
    # slide 2: soal 1-5 + koreksi merah di atas, meja di bawah
    top = u.crop((150, 60, 3350, 2230)).resize((W, int(W * 2170 / 3200)), Image.LANCZOS)
    meja = u.crop((900, 3000, 2700, 4961)).resize((W, H), Image.LANCZOS)
    bg = np.array(meja).astype(np.float32) * 0.92
    t = np.array(top).astype(np.float32)
    th = t.shape[0]
    fade = np.clip((th - 60 - np.arange(th, dtype=np.float32)) / 120, 0, 1)[:, None, None]
    fade = fade * fade * (3 - 2 * fade)
    bg[:th] = t * fade + bg[:th] * (1 - fade)
    Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).save(HERE / 'v8' / 'ig_bg2.png')
    # slide 3: meja saja dengan genangan cahaya lampu di atas (tepi bawah buku masuk sedikit)
    m3 = u.crop((700, 2500, 2700, 5000 if u.size[1] >= 5000 else u.size[1]))
    m3 = u.crop((900, 3040, 2440, 4961)).resize((W, H), Image.LANCZOS)
    Image.fromarray(np.clip(np.array(m3).astype(np.float32) * 0.95, 0, 255).astype(np.uint8)).save(HERE / 'v8' / 'ig_bg3.png')
    print('latar ok')
elif sys.argv[1] == 'satu':
    a3 = Image.open(sys.argv[2]).convert('RGB')
    ph = H - 0
    pw = int(round(a3.size[0] * ph / a3.size[1]))
    sharp = a3.resize((pw, ph), Image.LANCZOS)
    cover = a3.resize((W, int(round(a3.size[1] * W / a3.size[0]))), Image.LANCZOS)
    oy = (cover.size[1] - H) // 2
    # sisi kiri-kanan: warna meja gelap polos (diambil dari tepi bawah poster), gradasi tipis ke atas
    arr = np.array(a3).astype(np.float32)
    base = np.median(arr[-400:, :, :].reshape(-1, 3), axis=0) * 0.85
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    amb = np.ones((H, W, 3), np.float32) * base[None, None, :] * (0.92 + 0.08 * yy)
    amb = Image.fromarray(np.clip(amb, 0, 255).astype(np.uint8))
    canvas = amb.copy()
    x0 = (W - pw) // 2
    # bayangan lembut di sisi poster
    sh = np.zeros((H, W), np.float32)
    sh[:, max(0, x0 - 2):x0 + pw + 2] = 1
    sh = cv2.GaussianBlur(sh, (0, 0), 14)
    c = np.array(canvas).astype(np.float32) * (1 - 0.55 * sh[..., None])
    canvas = Image.fromarray(c.astype(np.uint8))
    canvas.paste(sharp, (x0, 0))
    canvas.save(OUT / 'ig-1.png')
    print('ig-1 ok', canvas.size, 'poster', pw, ph)
