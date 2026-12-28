"""Hybrid merged text: body lines from kordoc OCR (positions from --ocr-lines JSON), tables and figure chunks from our pipeline.
Same placement/removal rules as build_merged.py, only the OCR line source differs. Output data/hansu/hybrid_kordoc/pNNN.txt, hybrid_kordoc_all.txt, kbfiles/hansu_hybrid_kordoc*.txt"""
import json, os, re
D = r"C:\lyn\dify-lab\data\hansu"; KJ = r"C:\lyn\kordoc-test\out\json"
CAP = re.compile(r"(그림|표)\s*\d+\s*[-−–]\s*\d+|\d+\s*[-−–]\s*\d+\s*[\]〕)]")
os.makedirs(f"{D}/hybrid_kordoc", exist_ok=True)
figs = json.load(open(f"{D}/figures/_all_full.json", encoding="utf-8"))
chunks = {(c["pdf_page"], c["figure_idx"]): c for c in map(json.loads, open(f"{D}/figure_chunks.jsonl", encoding="utf-8"))}
tables = set(json.load(open(f"{D}/table_pages_confirmed.json"))["confirmed_table_pages"])
H = 842.0; nl = 0; stats = []
for n in range(1, 107):
    j = json.load(open(f"{KJ}/p{n:03d}.json", encoding="utf-8"))
    ol = (j.get("ocrLines") or [None])[0]
    lines = []
    if ol:
        sc = ol.get("scale", 3) or 3
        for L in ol["lines"]:
            b = L["box"]; lines.append(((b["y"] + b["h"] / 2) / sc, (b["x"] + b["w"] / 2) / sc, L["text"].strip()))
    boxes = []
    for f in figs.get(str(n), []):
        l, top, r, bot = f["bbox_pt"]; ch = chunks.get((n, f["idx"]))
        if ch: boxes.append(("fig", l, top, r, bot, ch["text"] + "\n" + ch["image_md"]))
    if n in tables:
        tj = json.load(open(f"{D}/docling_de4/p{n:03d}.json", encoding="utf-8"))["tables"][0]["prov"][0]["bbox"]
        md = open(f"{D}/hybrid3b/p{n:03d}_table_lines3.md", encoding="utf-8").read()
        boxes.append(("table", tj["l"], H - tj["t"], tj["r"], H - tj["b"], "[표 구조화]\n" + md))
    kept, dropped = [], 0
    for y, x, t in lines:
        inside = False
        for kind, l, top, r, bot, _ in boxes:
            if l - 3 <= x <= r + 3 and top - 3 <= y <= bot + 3: inside = True
            if kind == "fig" and l - 3 <= x <= r + 3 and bot < y <= bot + 55 and CAP.search(t): inside = True
        if inside: dropped += 1
        else: kept.append((y, x, t))
    items = [(y, 0, t) for y, x, t in kept] + [(top, -1, blk) for _, l, top, r, bot, blk in boxes]
    items.sort(key=lambda z: (z[0], z[1]))
    text = f"[문서 {n}쪽]\n" + "\n".join(t for _, _, t in items if t)
    open(f"{D}/hybrid_kordoc/p{n:03d}.txt", "w", encoding="utf-8").write(text)
    stats.append((n, len(lines), dropped, len(boxes)))
allp = [open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read() for n in range(1, 107)]
open(f"{D}/hybrid_kordoc_all.txt", "w", encoding="utf-8").write("\n\n".join(allp))
print("pages", len(allp), "chars", sum(len(x) for x in allp), "pages without ocrLines:", [s[0] for s in stats if s[1] == 0][:20])
print("p26 tail:", allp[25][-120:].replace("\n", " / "))
