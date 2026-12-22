"""그림 있는 쪽 고르기: Docling 레이아웃의 그림 면적 합이 쪽 면적의 5% 이상인 쪽 -> {D}/picture_pages_auto.json (figure_extract.py 입력).
1권 1부의 기존 파일과 같은 규칙 (48쪽 그대로 재현됨). 책은 BOOK 환경변수 (scripts/book_cfg.py)."""
import json
from book_cfg import D, pages

TH = 0.05
area, tables = {}, []
for n in range(1, pages() + 1):
    j = json.load(open(f"{D}/docling_layout/p{n:03d}.json"))
    W, H = j["page"]["width"], j["page"]["height"]
    a = sum(abs(p["bbox"]["r"] - p["bbox"]["l"]) * abs(p["bbox"]["t"] - p["bbox"]["b"]) for p in j["pictures"] if p["bbox"]) / (W * H)
    if a >= TH: area[str(n)] = round(a, 2)
    if j["tables"]: tables.append(n)
pic = [int(k) for k in area]
json.dump({"picture_pages": pic, "picture_area": area, "docling_table_pages": tables}, open(f"{D}/picture_pages_auto.json", "w"))
print("picture pages", len(pic), "| docling table pages", len(tables))
