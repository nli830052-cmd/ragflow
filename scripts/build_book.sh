#!/bin/bash
# 책 한 권 처리 틀: 1권(1부)에서 확정한 단계를 그대로, 책 이름(BOOK)만 바꿔 실행한다. 단계마다 결과가 있으면 건너뛰므로 중간에 끊겨도 다시 실행하면 이어서 한다.
# 모두 이 PC 안에서 실행 (OCR 모델·Docling 컨테이너 모두 로컬, 인터넷 차단 상태).
# Usage: BOOK=b12 bash scripts/build_book.sh            (책 목록: scripts/book_cfg.py)
#        DOCLING_PORT=5001 → CPU 컨테이너(기본), 5002 → GPU 컨테이너 (임베딩 서버와 같이 켜면 GPU 메모리 부족)
set -eo pipefail
cd /c/lyn/dify-lab
export BOOK=${BOOK:?BOOK=b12 처럼 책을 지정}
PORT=${DOCLING_PORT:-5001}
P="python -X utf8"
export PYTHONPATH=/c/lyn/dify-lab/scripts
eval "$($P -c "import book_cfg as c; f=lambda p: p.replace(chr(92), '/'); print(f'PDF=\"{f(c.PDF)}\"; D=\"{f(c.D)}\"; KJ=\"{f(c.KJ)}\"; NP={c.pages()}')")"
echo "== $BOOK: $PDF ($NP쪽) -> $D"
step() { echo "== [$(date +%H:%M)] $*"; }

step "1 줄 위치 OCR (RapidOCR, 캐시)"
$P scripts/offline_guard.py scripts/ocr_cached.py "$PDF" --range 1-$NP | tail -1

step "2 본문 OCR (kordoc)"
[ "$(ls "$KJ"/p*.json 2>/dev/null | wc -l)" -ge "$NP" ] || bash /c/lyn/kordoc-test/run_json_book.sh "$PDF" "$KJ"

step "3 그림·표 위치 (Docling 레이아웃, 포트 $PORT)"
[ "$(ls "$D"/docling_layout/p*.json 2>/dev/null | wc -l)" -ge "$NP" ] || $P scripts/layout_scan.py --out "$D/docling_layout" --port $PORT | tail -2

step "4 표 쪽 찾기 (괘선 검사)"
[ -s "$D/table_pages.json" ] || $P scripts/detect_tables.py

step "5 표 내용 (괘선 격자 + 칸별 OCR)"
TP=$($P -c "
import json,sys; D=sys.argv[1]; n=int(sys.argv[2]); L=json.load(open(D+'/table_pages.json'))
print(' '.join(str(p) for p in range(1,n+1) if L.get(str(p),{}).get('table') and json.load(open(D+'/docling_layout/p%03d.json'%p))['tables']))" "$D" $NP)
echo "표 쪽: $TP"
mkdir -p "$D/hybrid3b"
for p in $TP; do
  f=$(printf "%s/hybrid3b/p%03d_table_lines3.md" "$D" $p)
  [ -s "$f" ] || $P scripts/table_lines3.py --page $p --docling-json "$(printf "%s/docling_layout/p%03d.json" "$D" $p)" --out "$D/hybrid3b" > /dev/null
done

step "6 그림 추출 (캡션·그림 안 글자, 그림 PNG)"
$P scripts/picture_pages.py
[ -s "$D/figures/_all_full.json" ] || $P scripts/figure_extract.py --out "$D/figures" | tail -1
$P scripts/build_figure_outputs.py | tail -1
$P scripts/export_figure_images.py

step "7 본문 합치기 (오탈자 사전·그림 이름·표) → 구조 분리"
$P scripts/build_hybrid_kordoc.py | tail -2
$P scripts/build_hybrid_struct.py

step "8 쪽 단위 조각 (C2p 방식)"
$P scripts/engine_chunk2.py --mode page "$D/hybrid_kordoc_struct.txt" "$D/chunks_C2p.jsonl"

step "완료: $D/chunks_C2p.jsonl"

step "9 화면 자료 (쪽 이미지·형광펜 줄 위치)"
[ "$BOOK" = b11 ] || $P scripts/book_assets.py

step "10 형광펜 줄 위치 다시 읽기 (150·200·300dpi 합침)"
if [ "$BOOK" != b11 ] && [ ! -s "$D/engine/ocr_lines.new.json" ]; then
  $P scripts/offline_guard.py scripts/ocr_lines_rebuild.py | grep -v "^page " | tail -1
fi
if [ -s "$D/engine/ocr_lines.new.json" ]; then
  [ -s "$D/engine/ocr_lines.single.json" ] || cp "$D/engine/ocr_lines.json" "$D/engine/ocr_lines.single.json"
  cp "$D/engine/ocr_lines.new.json" "$D/engine/ocr_lines.json"
fi
step "모두 완료: $BOOK"
