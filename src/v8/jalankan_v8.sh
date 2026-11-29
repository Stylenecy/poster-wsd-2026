#!/bin/bash
# v8: render A3 penuh (utuh 100%, masker 100%, meja 50%) dengan kamera miring + lampu tampak + meja tanpa serat
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
D="C:/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/v8/r6"
mkdir -p "$D"; cd "/c/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/3d"
C="--device GPU --lampu 1 --rot_buku 4 --lipat_x 380 --bawah_y 2650 --atas_y 300 --cahaya_meja 4.5 --limpah_meja 4.0 --m8_c0 #06112a --m8_c1 #1d4290 --m8_luas 2.5 --dalam 1.2 --bibir 2.5 --bohlam 24 --kerucut 72 --limpah 0.45 --daya 2.9 --isian 0.6 --kap_tebal 0.0024 --lampu_aim 0.07,0.13,0 --lampu_skala 0.42 --lampu_pos 0.012,0.142,0.15 --sorot_pos 0.012,0.142,0.16 --lampu_hadap 0.5 --meja v8b --m8_aus 0.7 --m8_aus_sk 40 --m8_aus_amb 0.69 --m8_spek 0.75 --m8_gores 0.55"
S=$(date +%s)
"$B" -b --factory-startup -P adegan_v8.py -- --mode utuh --skala ${SK:-100} --sampel ${SP:-192} --ambang 0.01 $C --blend 1 --out "$D/render_utuh.png" > "$D/log_utuh.txt" 2>&1
echo "utuh $(( $(date +%s) - S )) s" | tee "$D/waktu.txt"; S=$(date +%s)
"$B" -b --factory-startup -P adegan_v8.py -- --mode masker --skala ${SK:-100} --sampel 32 $C --out "$D/render_masker_rgba.png" > "$D/log_masker.txt" 2>&1
python -c "
from PIL import Image
a = Image.open(r'$D/render_masker_rgba.png').getchannel('A')
a.save(r'$D/render_masker.png'); print('masker', a.size, a.getextrema())
"
echo "masker $(( $(date +%s) - S )) s" | tee -a "$D/waktu.txt"; S=$(date +%s)
"$B" -b --factory-startup -P adegan_v8.py -- --mode meja --skala 50 --sampel 128 --ambang 0.015 $C --out "$D/render_meja.png" > "$D/log_meja.txt" 2>&1
echo "meja $(( $(date +%s) - S )) s" | tee -a "$D/waktu.txt"
echo SELESAI | tee -a "$D/waktu.txt"
