"""Bahan gerbang v8: python v8/bahan_gerbang.py <poster_A3_v8.png> <ig1.png>
-> v8/gerbang/feed-1080.png, feed-360.png, ab-v7-v8-chatgpt.jpg (tiga poster berdampingan, tinggi sama)"""
import sys, pathlib
from PIL import Image
H = pathlib.Path(__file__).parent
G = H / 'gerbang'; G.mkdir(exist_ok=True)
a3 = Image.open(sys.argv[1]).convert('RGB'); ig = Image.open(sys.argv[2]).convert('RGB')
ig.save(G / 'feed-1080.png'); ig.resize((360, 450), Image.LANCZOS).save(G / 'feed-360.png')
v7 = Image.open(H.parent.parent / 'final' / 'pratinjau-A3.jpg').convert('RGB')
gpt = Image.open(H.parent / 'chatgpt-uji' / 'chatgpt-variasi-1.png').convert('RGB')
hh = 1000
ims = [im.resize((int(im.size[0] * hh / im.size[1]), hh), Image.LANCZOS) for im in (v7, a3, gpt)]
W = sum(i.size[0] for i in ims) + 40
c = Image.new('RGB', (W, hh), 'white'); x = 0
for i in ims:
    c.paste(i, (x, 0)); x += i.size[0] + 20
c.save(G / 'ab-v7-v8-chatgpt.jpg', quality=90)
a3.resize((1240, 1754), Image.LANCZOS).save(G / 'v8-1240.jpg', quality=90)
print('ok', [i.size for i in ims])
