"""페이지 분석 그림: 스캔 위에 OCR 줄 상자(파랑)와 Docling 표·그림 틀(주황/초록)을 그린다. 시스템 python(fitz). Usage: draw_page_analysis.py <outdir>"""
import json, sys, urllib.request, fitz
OUT = sys.argv[1]; BOOKS = ["b11", "b12", "b21", "b22", "b31", "b32"]
OCR = json.load(open(r"C:\lyn\dify-lab\data\library\ocr_lines.json", encoding="utf-8"))
for page in (45, 2010, 1092):
    raw = urllib.request.urlopen(f"http://127.0.0.1:8100/page_img/p{page}.jpg").read()
    pm = fitz.Pixmap(raw); W, H = pm.width, pm.height
    doc = fitz.open(); pg = doc.new_page(width=W, height=H); pg.insert_image(pg.rect, stream=raw)
    o = OCR[str(page)]; sx, sy = W / o["w"], H / o["h"]
    for ln in o["lines"]:
        b = ln["b"]; pg.draw_rect(fitz.Rect(b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy), color=(0.15, 0.4, 0.9), width=0.8)
    try:
        d = json.load(open(rf"C:\lyn\dify-lab\data\books\{BOOKS[page // 1000]}\docling_layout\p{page % 1000:03d}.json", encoding="utf-8"))
        ph = d["page"]["height"]; pw = d["page"]["width"]
        for key, col in (("tables", (0.95, 0.5, 0.05)), ("pictures", (0.1, 0.65, 0.3))):
            for t in d.get(key, []):
                b = t["bbox"]; pg.draw_rect(fitz.Rect(b["l"] / pw * W, (ph - b["t"]) / ph * H, b["r"] / pw * W, (ph - b["b"]) / ph * H), color=col, width=3)
    except Exception as e: print("no layout", page, e)
    pg.get_pixmap(dpi=72).save(f"{OUT}/C_page_{page}.png"); print(page, len(o["lines"]), "lines")
