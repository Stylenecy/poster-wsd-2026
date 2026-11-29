#!/bin/bash
# dokumentasi: aset terpisah + proses, bingkai sama dengan poster final
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
cd "/c/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/3d"
C=$(sed -n 's/^C="\(.*\)"$/\1/p' ../v8/jalankan_v8.sh)
rm -rf ../v8/dok; mkdir -p ../v8/dok
"$B" -b --factory-startup -P dokumentasi_v8.py -- $C --skala 40 --sampel 96 --dok_out "C:/AT Kuliah/Lomba/Poster-WSD-Kemenkes-2026/v2/v8/dok" --dok_skala 40 > ../v8/dok/log.txt 2>&1
grep -E "DOK|Traceback|Error:" ../v8/dok/log.txt | tail -12
