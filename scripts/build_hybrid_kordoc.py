"""Hybrid merged text: body lines from kordoc OCR (positions from --ocr-lines JSON), tables and figure chunks from our pipeline.
Same placement/removal rules as build_merged.py, only the OCR line source differs. Output data/hansu/hybrid_kordoc/pNNN.txt, hybrid_kordoc_all.txt, kbfiles/hansu_hybrid_kordoc*.txt"""
import json, os, re
from book_cfg import D, KJ, pages as _pages   # 책은 BOOK 환경변수 (scripts/book_cfg.py)
NP = _pages(); SHARED = r"C:\lyn\dify-lab\data\hansu"   # OCR 오탈자 사전은 1권에서 확정한 것을 모든 책에 쓴다


def table_pages():
    """사람이 확인한 표 쪽이 있으면 그것, 없으면 자동: 괘선 검사(detect_tables)와 Docling 레이아웃 둘 다 표라고 한 쪽"""
    if os.path.exists(f"{D}/table_pages_confirmed.json"): return set(json.load(open(f"{D}/table_pages_confirmed.json"))["confirmed_table_pages"])
    lines = json.load(open(f"{D}/table_pages.json"))
    return {n for n in range(1, NP + 1) if lines.get(str(n), {}).get("table") and json.load(open(f"{D}/docling_layout/p{n:03d}.json"))["tables"]}


def table_bbox(n):
    p = f"{D}/docling_de4/p{n:03d}.json"
    if os.path.exists(p): return json.load(open(p, encoding="utf-8"))["tables"][0]["prov"][0]["bbox"]
    return json.load(open(f"{D}/docling_layout/p{n:03d}.json"))["tables"][0]["bbox"]
CAP = re.compile(r"(그림|표)\s*\d+\s*[-−–]\s*\d+|\d+\s*[-−–]\s*\d+\s*[\]〕)]")
os.makedirs(f"{D}/hybrid_kordoc", exist_ok=True)
figs = json.load(open(f"{D}/figures/_all_full.json", encoding="utf-8"))
chunks = {(c["pdf_page"], c["figure_idx"]): c for c in map(json.loads, open(f"{D}/figure_chunks.jsonl", encoding="utf-8"))}
tables = table_pages()
FIGFIX = {k: v for k, v in json.load(open(f"{D}/figure_overrides.json", encoding="utf-8")).items() if not k.startswith("_")} if os.path.exists(f"{D}/figure_overrides.json") else {}
CAPLINE = re.compile(r"^[\[〔(（]?\s*그림\s*\d+\s*[-−–]\s*\d+")
H = 842.0; nl = 0; stats = []; capfix = []; fixcnt = {}
FIX = {k: v for k, v in json.load(open(f"{SHARED}/ocr_fix_dict.json", encoding="utf-8")).items() if not k.startswith("_")}
import glob as _glob
for _p in sorted(_glob.glob(r"C:\lyn\dify-lab\data\books\*\ocr_fix_dict.json")):   # 한 교재: 어느 파일에서 확인한 오독이든 모든 파일에 적용
    FIX.update({k: v for k, v in json.load(open(_p, encoding="utf-8")).items() if not k.startswith("_")})


def kordoc_captions(lines, l, top, r, bot):
    """caption lines kordoc read inside the figure box or just below it (pt)"""
    REF = re.compile(r"^[\[〔(（]?\s*그림\s*\d+\s*[-−–]\s*\d+\s*[\]〕)）]?\s*(과|와|에|에서|은|는|을|를|의|참조)")
    return [t for y, x, t in sorted(lines) if CAPLINE.search(t) and not REF.search(t) and l - 3 <= x <= r + 3 and top - 3 <= y <= bot + 80]


def norm_cap(t):
    t = re.sub(r"^[\[〔(（]?\s*그림\s*(\d+)\s*[-−–]\s*(\d+)\s*[\]〕)）]?\s*", lambda m: f"[그림 {m.group(1)}-{m.group(2)}] ", t.strip())
    return t.strip()
for n in range(1, NP + 1):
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
        if ch:
            txt = ch["text"]; kc = kordoc_captions(lines, l, top, r, bot)
            if kc:   # caption: kordoc reading is more accurate than ours, and fills captions we missed
                cap = " / ".join(norm_cap(t) for t in kc)
                labels = [x for x in (ch.get("labels") or []) if not CAPLINE.search(x) and not any(x and x in t for t in kc)]
                txt = f"[문서 {n}쪽 그림] {cap}" + (f" | 그림 안 글자: {', '.join(labels)}" if labels else "")
                if norm_cap(ch.get("caption") or "") != cap:
                    capfix.append({"page": n, "idx": f["idx"], "old": ch.get("caption") or "(캡션 없음)", "new": cap})
            key = f"{n}_{f['idx']}"
            if key in FIGFIX:                   # checked against the scan (figure_overrides.json): new caption, or null = not a figure
                if FIGFIX[key] is None: continue
                labels = txt.partition(" | 그림 안 글자: ")[2]
                txt = f"[문서 {n}쪽 그림] {FIGFIX[key]}" + (f" | 그림 안 글자: {labels}" if labels else "")
            boxes.append(("fig", l, top, r, bot, txt + "\n" + ch["image_md"]))
    if n in tables:
        tj = table_bbox(n)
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
    for a, b in FIX.items():            # confirmed OCR misreads (data/hansu/ocr_fix_dict.json)
        c = text.count(a)
        if c: fixcnt[a] = fixcnt.get(a, 0) + c; text = text.replace(a, b)
    # human-checked table (scripts/table_review.py import -> data/hansu/table_overrides/pNNN.md) replaces the parsed table
    ovr = f"{D}/table_overrides/p{n:03d}.md"
    if os.path.exists(ovr):
        human = open(ovr, encoding="utf-8").read().strip()
        text, k = re.subn(r"(\[표 구조화\]\n)(?:\|[^\n]*\n?)+", lambda m: m.group(1) + human + "\n", text, count=1)
        if k: print("  table override applied", n, flush=True)
    open(f"{D}/hybrid_kordoc/p{n:03d}.txt", "w", encoding="utf-8").write(text)
    stats.append((n, len(lines), dropped, len(boxes)))
allp = [open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read() for n in range(1, NP + 1)]
open(f"{D}/hybrid_kordoc_all.txt", "w", encoding="utf-8").write("\n\n".join(allp))
print("pages", len(allp), "chars", sum(len(x) for x in allp), "pages without ocrLines:", [s[0] for s in stats if s[1] == 0][:20])
json.dump(capfix, open(f"{D}/caption_fix.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("caption changes", len(capfix), "| word fixes", fixcnt, sum(fixcnt.values()))
json.dump(fixcnt, open(f"{D}/ocr_fix_applied.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c in capfix: print("  p%d: %s  ->  %s" % (c["page"], c["old"], c["new"]))
