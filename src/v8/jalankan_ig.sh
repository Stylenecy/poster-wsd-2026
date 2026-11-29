#!/bin/bash
# v8 IG-1: adegan sama, bingkai lebar 3970x4961 (4:5), FOV vertikal sama -> poster utuh + meja/buku diperluas ke samping
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
D="C:/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/v8/rig6"
mkdir -p "$D"; cd "/c/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/3d"
C="--device GPU --lebar 3970 --lampu 1 --rot_buku 4 --lipat_x 611 --bawah_y 2650 --atas_y 300 --cahaya_meja 4.5 --limpah_meja 4.0 --m8_c0 #06112a --m8_c1 #1d4290 --m8_luas 2.5 --dalam 1.2 --bibir 2.5 --bohlam 24 --kerucut 72 --limpah 0.45 --daya 2.9 --isian 0.6 --kap_tebal 0.0024 --lampu_aim 0.07,0.13,0 --lampu_skala 0.42 --lampu_pos 0.012,0.142,0.15 --sorot_pos 0.012,0.142,0.16 --lampu_hadap 0.5 --meja v8b --m8_aus 0.7 --m8_aus_sk 40 --m8_aus_amb 0.69 --m8_spek 0.75 --m8_gores 0.55"
"$B" -b --factory-startup -P adegan_v8.py -- --mode utuh --skala 40 --sampel 160 --ambang 0.01 $C --out "$D/render_utuh.png" > "$D/log_utuh.txt" 2>&1
"$B" -b --factory-startup -P adegan_v8.py -- --mode masker --skala 40 --sampel 16 $C --out "$D/render_masker_rgba.png" > "$D/log_masker.txt" 2>&1
python -c "
from PIL import Image
Image.open(r'$D/render_masker_rgba.png').getchannel('A').save(r'$D/render_masker.png')"
"$B" -b --factory-startup -P adegan_v8.py -- --mode meja --skala 25 --sampel 96 $C --out "$D/render_meja.png" > "$D/log_meja.txt" 2>&1
grep -h "KAMERA lokasi\|RENDER" "$D"/log_*.txt
echo SELESAI
