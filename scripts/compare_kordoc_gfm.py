"""Parse-level comparison of kordoc gfm (offline rerun) vs ours: text CER/bigram on GT pages, p93 table cells, dash counts, page assignment."""
import json, re
D = r"C:\lyn\dify-lab\data\hansu"; P = r"C:\lyn\kordoc-test\out\pages"
strip = lambda s: re.sub(r"\s+", "", s)
def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1): cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
bigrams = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
kg = {n: open(f"{P}\p{n:03d}.md", encoding="utf-8").read() for n in range(1, 107)}
kc = {}; prev = 0
K = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", K): kc[int(m.group(1))] = K[prev:m.start()]; prev = m.end()
res = {"text": {}}
for n in (26, 30, 63, 70, 93):
    gt = strip(open(f"{D}/gt/p{n:03d}.txt", encoding="utf-8").read()); row = {}
    for nm, t in (("kordoc_gfm_offline", kg[n]), ("kordoc_colleague", kc[n]), ("ours", open(f"{D}/ocr30_raw/p{n:03d}.txt", encoding="utf-8").read())):
        s = strip(re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)|\*\*", "", t)); r = {"bigram": round(len(bigrams(gt) & bigrams(s)) / len(bigrams(gt)), 3)}
        if n in (26, 30): r["CER"] = round(lev(gt, s) / len(gt), 3)
        row[nm] = r
    res["text"][n] = row
# p93 table from markdown pipes
HEAD = ["연료집합체형태", "수량", "수량", "U-235농축도(w/o)", "연료집합체당연료봉수", "연료집합체당독물질봉수", "Gd2O3농축도(w/o)"]
ROWS = [["A", "45", "45", "1.29", "236", "-", "-"], ["B", "20", "44", "2.35", "236", "-", "-"], ["B1", "8", "44", "2.36/1.28", "176/52", "8", "4"], ["B2", "16", "44", "2.36", "232", "4", "4"], ["C", "12", "44", "2.90/2.36", "184/52", "-", "-"],
        ["C1", "32", "44", "2.90/2.35", "176/52", "8", "4"], ["D", "12", "44", "3.34/2.87", "184/52", "-", "-"], ["D1", "8", "44", "3.33/2.85", "176/52", "8", "4"], ["D2", "24", "44", "3.33/2.90", "128/100", "8", "4"], ["-", "177", "177", "-", "-", "-", "-"]]
rows = [[strip(re.sub(r"<br>", " ", c)).replace("–", "-") for c in l.strip().strip("|").split("|")] for l in kg[93].split("\n") if l.startswith("|") and not re.match(r"^\|[\s\-|]+\|$", l)]
ok = tot = dash = 0
for i, row in enumerate(ROWS):
    got = rows[i + 1] if i + 1 < len(rows) else []
    for k, w in enumerate(row):
        gv = got[k] if k < len(got) else ""; tot += 1; ok += strip(w) == gv
        if w == "-": dash += gv == "-"
hh = rows[0]; res["table93_gfm"] = {"data": f"{ok}/{tot}", "dash": f"{dash}/13", "header": f"{sum(strip(w) == (hh[k] if k < len(hh) else '') for k, w in enumerate(HEAD))}/7", "rows": len(rows)}
# dash counts per table page
def dashes(t): return sum(1 for l in t.split("\n") if l.startswith("|") for c in l.strip().strip("|").split("|") if c.strip() in ("-", "–", "−"))
res["dash_by_page"] = {n: dashes(kg[n]) for n in (93, 97, 99)}
# text on page 70 (page-boundary check): body words present on page 70 itself?
res["p70_body_on_page70"] = "균등한간격으로" in strip(kg[70])
res["chars"] = {"gfm_pages_total": sum(len(v) for v in kg.values())}
json.dump(res, open(f"{D}/compare_kordoc_gfm.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
