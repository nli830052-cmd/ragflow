#!/bin/sh
# Docling (EasyOCR ko,en, scale 4) per table page, then hybrid B (Docling grid + RapidOCR text). Skips pages already converted.
cd /c/lyn/dify-lab
for p in 2 41 57 66 78 83 84 87 91 97 99; do
  n=$(printf "%03d" $p)
  [ -f data/hansu/docling_de4/p$n.json ] || python -X utf8 scripts/docling_scan.py --pages $p --out data/hansu/docling_de4 --engine easyocr --lang ko,en --scale 4.0 >> data/hansu/tables_all.log 2>&1
  [ -f data/hansu/docling_de4/p$n.json ] && python -X utf8 scripts/table_hybrid.py --page $p --docling-json data/hansu/docling_de4/p$n.json --out data/hansu/hybrid --mode full --dpi 200 > data/hansu/hybrid/log_p$n.txt 2>&1
  echo "done p$p $(date +%H:%M:%S)" >> data/hansu/tables_all.log
done
echo ALL_DONE >> data/hansu/tables_all.log
