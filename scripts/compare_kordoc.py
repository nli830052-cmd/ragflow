"""Parsing-level comparison: kordoc markdown vs our merged text, same document (원자력계통기초 I (표준형) 1 = 106 pages).
Metrics: text CER/bigram on GT pages, p93 table cell accuracy (HTML spans expanded), counts of tables/figures/captions/headings, page coverage."""
import json, re, sys
from html.parser import HTMLParser
D = r"C:\lyn\dify-lab\data\hansu"
KP = r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md"
K = open(KP, encoding="utf-8").read()
OURS = open(f"{D}/merged_all_v3.txt", encoding="utf-8").read()
strip = lambda s: re.sub(r"\s+", "", s)
def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1): cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
bigrams = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
# kordoc pages (marker = END of page N)
kp = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", K): kp[int(m.group(1))] = K[prev:m.start()]; prev = m.end()
op = {int(m.group(1)): m.group(2) for m in re.finditer(r"\[문서 (\d+)쪽\]\n(.*?)(?=\n\n\[문서 \d+쪽\]\n|\Z)", OURS, re.S)}
res = {"pages_kordoc": len(kp), "chars_kordoc": len(K), "chars_ours": len(OURS)}
# ---- text accuracy on GT pages
txt = {}
for n in (26, 30, 63, 70, 93):
    gt = strip(open(f"{D}/gt/p{n:03d}.txt", encoding="utf-8").read()); lab = []
    try: lab = [l.strip() for l in open(f"{D}/gt/p{n:03d}_labels.txt", encoding="utf-8").read().split("\n") if l.strip()]
    except Exception: pass
    row = {}
    for name, t in (("kordoc", kp[n]), ("ours_raw_ocr", open(f"{D}/ocr30_raw/p{n:03d}.txt", encoding="utf-8").read())):
        s = strip(re.sub(r"<[^>]+>", "", t)); r = {"bigram_recall": round(len(bigrams(gt) & bigrams(s)) / len(bigrams(gt)), 3)}
        if n in (26, 30): r["CER"] = round(lev(gt, s) / len(gt), 3)
        if lab: r["label_recall"] = round(sum(1 for x in lab if strip(x).lower() in s.lower()) / len(lab), 3)
        row[name] = r
    txt[n] = row
res["text_gt"] = txt
# ---- p93 table grid
HEAD = ["연료집합체형태", "수량", "수량", "U-235농축도(w/o)", "연료집합체당연료봉수", "연료집합체당독물질봉수", "Gd2O3농축도(w/o)"]
ROWS = [["A", "45", "45", "1.29", "236", "-", "-"], ["B", "20", "44", "2.35", "236", "-", "-"], ["B1", "8", "44", "2.36/1.28", "176/52", "8", "4"], ["B2", "16", "44", "2.36", "232", "4", "4"], ["C", "12", "44", "2.90/2.36", "184/52", "-", "-"],
        ["C1", "32", "44", "2.90/2.35", "176/52", "8", "4"], ["D", "12", "44", "3.34/2.87", "184/52", "-", "-"], ["D1", "8", "44", "3.33/2.85", "176/52", "8", "4"], ["D2", "24", "44", "3.33/2.90", "128/100", "8", "4"], ["-", "177", "177", "-", "-", "-", "-"]]
class TP(HTMLParser):
    def __init__(s): super().__init__(); s.rows = []; s.cur = None; s.cell = None; s.span = {}
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "tr": s.cur = []
        if tag in ("td", "th"): s.cell = {"t": "", "cs": int(a.get("colspan", 1)), "rs": int(a.get("rowspan", 1))}
        if tag == "br" and s.cell is not None: s.cell["t"] += " "
    def handle_data(s, d):
        if s.cell is not None: s.cell["t"] += d
    def handle_endtag(s, tag):
        if tag in ("td", "th") and s.cell is not None: s.cur.append(s.cell); s.cell = None
        if tag == "tr": s.rows.append(s.cur); s.cur = None
def grid(html):
    p = TP(); p.feed(html); g = []; occ = {}
    for r, row in enumerate(p.rows):
        c = 0; out = []
        for cell in row:
            while (r, c) in occ: out.append(occ[(r, c)]); c += 1
            for dc in range(cell["cs"]):
                out.append(strip(cell["t"]))
                for dr in range(1, cell["rs"]): occ[(r + dr, c + dc)] = strip(cell["t"])
            c += cell["cs"]
        while (r, c) in occ: out.append(occ[(r, c)]); c += 1
        g.append(out)
    return g
th = re.search(r"<table>.*?</table>", kp[93], re.S).group(0); g = grid(th)
ok = tot = dash = 0
for i, row in enumerate(ROWS):
    got = g[i + 1] if i + 1 < len(g) else []
    for k, w in enumerate(row):
        gv = got[k] if k < len(got) else ""; gv = gv.replace("–", "-"); tot += 1; ok += strip(w) == gv
        if w == "-": dash += gv == "-"
hh = g[0]; hok = sum(strip(w) == (hh[k] if k < len(hh) else "") for k, w in enumerate(HEAD))
res["table93_kordoc"] = {"data_cells": f"{ok}/{tot}", "dash_cells": f"{dash}/13", "header": f"{hok}/7", "grid_rows": len(g), "header_got": hh}
# ---- structure counts
cnt = lambda pat, t: len(re.findall(pat, t, re.M))
res["structure"] = {"kordoc": {"html_tables": K.count("<table"), "md_table_rows": cnt(r"^\|", K), "headings": cnt(r"^#+ ", K), "image_links": cnt(r"!\[", K), "figure_captions": cnt(r"\[?그\s?림\s?\d+-\d+", K), "page_markers": len(kp)},
                    "ours": {"md_table_blocks": OURS.count("[표 구조화]"), "md_table_rows": cnt(r"^\|", OURS), "headings": cnt(r"^#+ ", OURS), "image_links": cnt(r"!\[", OURS), "figure_captions": cnt(r"\[그림\s?\d+-\d+\]", OURS), "page_markers": len(op)}}
json.dump(res, open(f"{D}/compare_kordoc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
