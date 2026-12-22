"""책 화면 자료: 원본 쪽 이미지(page_img/pNNN.jpg, 1권과 같은 크기 910px 폭)와 형광펜용 줄 위치(engine/ocr_lines.json, 1단계 RapidOCR 캐시에서).
1권 1부의 ocr_lines.json은 세 해상도로 다시 읽어 합친 것(ocr_lines_rebuild.py)이고, 새 책은 200dpi 한 번 읽은 결과를 쓴다.
Usage: BOOK=b12 python -X utf8 scripts/book_assets.py"""
import json, os
import fitz
import pipeline_cache as pc
from book_cfg import PDF, D, BOOK

assert BOOK != "b11", "1권 1부 자료는 이미 있음 (data/hansu/page_img, engine/ocr_lines.json)"
STEP, VERSION = "ocr", "rapidocr-ppocrv5-ko-mobile|gray|dpi200|v1"
os.makedirs(f"{D}/page_img", exist_ok=True); os.makedirs(f"{D}/engine", exist_ok=True)
doc = fitz.open(PDF); _, _, _, hashes = pc.register_pdf(PDF)
out = {}
for n in range(1, doc.page_count + 1):
    f = f"{D}/page_img/p{n:03d}.jpg"
    if not os.path.exists(f): doc[n - 1].get_pixmap(dpi=110).save(f, jpg_quality=80)
    r = pc.get(hashes[n], STEP, VERSION)
    if not r: continue
    lines = []
    for L in r["lines"]:
        xs = [x for x, _ in L["box"]]; ys = [y for _, y in L["box"]]
        lines.append({"t": L["text"], "b": [min(xs), min(ys), max(xs), max(ys)], "s": L["score"]})
    lines.sort(key=lambda L: (round(L["b"][1] / 4), L["b"][0]))
    out[str(n)] = {"w": r["page_w_pt"], "h": r["page_h_pt"], "lines": lines}
json.dump(out, open(f"{D}/engine/ocr_lines.json", "w", encoding="utf-8"), ensure_ascii=False)
print("page images", doc.page_count, "| pages with lines", len(out))
