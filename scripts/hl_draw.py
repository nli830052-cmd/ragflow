"""hl_render.py가 만든 hl_dump.json의 노란 표시를 스캔 위에 그린다 (시스템 python, fitz). Usage: hl_draw.py <outdir>"""
import json, sys, urllib.request, fitz
OUT = sys.argv[1]
for qid, d in json.load(open(f"{OUT}/hl_dump.json", encoding="utf-8")).items():
    for e in d["ev"]:
        raw = urllib.request.urlopen(f"http://127.0.0.1:8100/page_img/p{e['page']}.jpg").read()
        pm = fitz.Pixmap(raw); W, H = pm.width, pm.height
        doc = fitz.open(); pg = doc.new_page(width=W, height=H); pg.insert_image(pg.rect, stream=raw)
        for b in e["boxes"]:
            pg.draw_rect(fitz.Rect((b[0] - 3) / e["w"] * W, (b[1] - 2) / e["h"] * H, (b[2] + 3) / e["w"] * W, (b[3] + 2) / e["h"] * H), color=(0.92, 0.7, 0.03), fill=(1, 0.8, 0.08), fill_opacity=0.4, width=1.5)
        ys = [b[1] for b in e["boxes"]]; y0 = max(min(ys) / e["h"] * H - 100, 0)
        pg.get_pixmap(clip=fitz.Rect(0, y0, W, min(y0 + 560, H))).save(f"{OUT}/{qid}_p{e['page']}.png")
    print(qid, d["q"][:30], "|", d["ans"][:60].replace(chr(10), " "), "| 쪽", [e["page"] for e in d["ev"]])
