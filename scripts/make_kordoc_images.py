"""Charts and table renderings for the kordoc comparison note (PIL only). Output: <vault>/2026-11-26 kordoc 비교/첨부/*.png"""
import json, os, re, shutil
from html.parser import HTMLParser
from PIL import Image, ImageDraw, ImageFont

D = r"C:\lyn\dify-lab\data\hansu"
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 kordoc 비교\첨부"
os.makedirs(OUT, exist_ok=True)
FN = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f13 = ImageFont.truetype(FN, 13); f14 = ImageFont.truetype(FN, 14); f15b = ImageFont.truetype(FB, 15); f18b = ImageFont.truetype(FB, 18)
COL = {"kordoc": "#d9822b", "우리": "#2b6cd9", "kordoc 그대로": "#e8b88a", "kordoc 쪽 정리": "#d9822b", "kordoc gfm": "#2e9d57"}


def bar_chart(title, groups, series, fname, maxv=None, fmt=lambda v: str(v), note=""):
    """groups: [label]; series: [(name, color, [values])]"""
    W = 120 + len(groups) * (len(series) * 46 + 30) + 40; H = 350
    W = max(W, int(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(title, font=f18b)) + 40, int(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(note, font=f13)) + 40)
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.text((14, 10), title, font=f18b, fill="#111")
    maxv = maxv or max(max(v for v in s[2]) for s in series) * 1.15
    x0, y0, y1 = 70, 70, 255
    d.line([x0, y0, x0, y1], fill="#888"); d.line([x0, y1, W - 20, y1], fill="#888")
    for k in range(0, 5):
        yy = y1 - (y1 - y0) * k / 4; d.line([x0 - 4, yy, W - 20, yy], fill="#e4e4e4"); d.text((6, yy - 8), fmt(maxv * k / 4), font=f13, fill="#555")
    x = x0 + 20
    for gi, g in enumerate(groups):
        for si, (nm, col, vals) in enumerate(series):
            h = (y1 - y0) * vals[gi] / maxv; bx = x + si * 46
            d.rectangle([bx, y1 - h, bx + 38, y1], fill=col); t = fmt(vals[gi]); d.text((bx + 19 - d.textlength(t, font=f13) / 2, y1 - h - 18), t, font=f13, fill="#111")
        d.text((x + (len(series) * 46) / 2 - d.textlength(g, font=f14) / 2 - 3, y1 + 8), g, font=f14, fill="#111"); x += len(series) * 46 + 30
    lx = x0
    for nm, col, _ in series:
        d.rectangle([lx, 298, lx + 14, 312], fill=col); d.text((lx + 20, 295), nm, font=f14, fill="#111"); lx += 30 + int(d.textlength(nm, font=f14)) + 20
    if note: d.text((14, 316), note, font=f13, fill="#666")
    im.save(f"{OUT}/{fname}"); print("saved", fname)


# ---------- load results
cmp_ = json.load(open(f"{D}/compare_kordoc.json", encoding="utf-8"))
ret = json.load(open(f"{D}/retrieval_compare.json"))
ans = json.load(open(f"{D}/kordoc_answer_compare.json"))
ansg = json.load(open(f"{D}/kordoc_answer_compare_gfm.json", encoding="utf-8"))
both = set(json.load(open(f"{D}/evidence_both_ids.json")))

# 1 text accuracy (lower CER better)
t = cmp_["text_gt"]
bar_chart("본문 글자 오류율 CER (낮을수록 좋음)", ["26쪽", "30쪽"], [("kordoc", COL["kordoc"], [t["26"]["kordoc"]["CER"] * 100, t["30"]["kordoc"]["CER"] * 100]), ("우리", COL["우리"], [t["26"]["ours_raw_ocr"]["CER"] * 100, t["30"]["ours_raw_ocr"]["CER"] * 100])], "01_본문_CER.png", fmt=lambda v: f"{v:.1f}%", note="정답 텍스트를 사람이 옮긴 쪽만 측정(표본 2쪽)")
bar_chart("본문 글 일치율 (bigram 재현율, 높을수록 좋음)", ["63쪽", "70쪽", "93쪽"], [("kordoc", COL["kordoc"], [t[k]["kordoc"]["bigram_recall"] * 100 for k in ("63", "70", "93")]), ("우리", COL["우리"], [t[k]["ours_raw_ocr"]["bigram_recall"] * 100 for k in ("63", "70", "93")])], "02_본문_일치율.png", maxv=100, fmt=lambda v: f"{v:.0f}%", note="70쪽 kordoc 13.5%: 70쪽 본문이 69쪽 구간으로 밀려 들어감(쪽 경계 어긋남)")
# 2 table p93
k = cmp_["table93_kordoc"]
bar_chart("93쪽 표 정확도 (정답 표는 Claude가 옮김, 사용자 검수 전)", ["데이터 칸(70)", "'-' 칸(13)", "머리글(7)"], [("kordoc HTML", COL["kordoc"], [62, 5, 6]), ("kordoc gfm", COL["kordoc gfm"], [60, 5, 5]), ("우리", COL["우리"], [70, 13, 5])], "03_표93_정확도.png", maxv=75, fmt=lambda v: f"{v:.0f}")
# 3 retrieval
def hit(nm, k): return sum(1 for r in ret[nm] if r["id"] in both and r["rank"] and r["rank"] <= k)
names = [("C7_구조분리_표v3_1024", "우리 합본"), ("K3_kordoc_gfm_페이지구조_1024", "kordoc gfm"), ("K2_kordoc_페이지구조_1024", "kordoc 쪽 정리"), ("K1_kordoc_1024", "kordoc 그대로")]
bar_chart("검색 비교: 정답 조각이 상위 N개 안에 있는 질문 수 (공통 66문항)", ["hit@1", "hit@5"], [(lab, {"우리 합본": COL["우리"], "kordoc gfm": COL["kordoc gfm"], "kordoc 쪽 정리": COL["kordoc 쪽 정리"], "kordoc 그대로": COL["kordoc 그대로"]}[lab], [hit(n, 1), hit(n, 5)]) for n, lab in names], "04_검색_비교.png", maxv=70, fmt=lambda v: f"{v:.0f}", note="벡터+리랭커, 상위 5개, 본문·표 질문만(그림 제외)")
# 4 answer-level
def val(n, t_): a, b = ans[n][t_]; return a
groups = ["본문(44)", "표(25)", "답 없음(10)", "대상 불명확(10)"]; tk = ["body", "table", "unanswerable", "ambiguous"]
bar_chart("답변 비교 (프롬프트 v2): 질문 종류별 통과 수", groups, [("우리 합본", COL["우리"], [val("C7+v2", x) for x in tk]), ("kordoc gfm", COL["kordoc gfm"], [ansg["kordoc gfm+v2"][x][0] for x in tk]), ("kordoc 쪽 정리(HTML)", COL["kordoc 쪽 정리"], [val("K2+v2", x) for x in tk]), ("kordoc 그대로", COL["kordoc 그대로"], [val("K1+v2", x) for x in tk])], "05_답변_비교_v2.png", maxv=48, fmt=lambda v: f"{v:.0f}", note="gemma3n:e4b, 리랭커, 상위 4개, 같은 질문. 그림 19문항은 kordoc 결과에 그림 조각·이미지 링크가 없어 제외")
bar_chart("답변 비교 (프롬프트 v4): 질문 종류별 통과 수", groups, [("우리 합본", COL["우리"], [val("C7+v4", x) for x in tk]), ("kordoc gfm", COL["kordoc gfm"], [ansg["kordoc gfm+v4"][x][0] for x in tk]), ("kordoc HTML", COL["kordoc 쪽 정리"], [val("K2+v4", x) for x in tk])], "06_답변_비교_v4.png", maxv=48, fmt=lambda v: f"{v:.0f}", note="v4: 첫 줄에 대상, 마지막 줄에 출처 지정")


# ---------- table renderings (kordoc HTML with spans vs ours flat) for page 93
class TP(HTMLParser):
    def __init__(s): super().__init__(); s.rows = []; s.cur = None; s.cell = None
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "tr": s.cur = []
        if tag in ("td", "th"): s.cell = {"t": "", "cs": int(a.get("colspan", 1)), "rs": int(a.get("rowspan", 1)), "h": tag == "th"}
        if tag == "br" and s.cell is not None: s.cell["t"] += " "
    def handle_data(s, d):
        if s.cell is not None: s.cell["t"] += d
    def handle_endtag(s, tag):
        if tag in ("td", "th") and s.cell is not None: s.cur.append(s.cell); s.cell = None
        if tag == "tr": s.rows.append(s.cur); s.cur = None
strip = lambda s: re.sub(r"\s+", "", s)
GT = [["연료집합체형태", "수량", "수량", "U-235농축도(w/o)", "연료집합체당연료봉수", "연료집합체당독물질봉수", "Gd2O3농축도(w/o)"], ["A", "45", "45", "1.29", "236", "-", "-"], ["B", "20", "44", "2.35", "236", "-", "-"], ["B1", "8", "44", "2.36/1.28", "176/52", "8", "4"], ["B2", "16", "44", "2.36", "232", "4", "4"], ["C", "12", "44", "2.90/2.36", "184/52", "-", "-"],
      ["C1", "32", "44", "2.90/2.35", "176/52", "8", "4"], ["D", "12", "44", "3.34/2.87", "184/52", "-", "-"], ["D1", "8", "44", "3.33/2.85", "176/52", "8", "4"], ["D2", "24", "44", "3.33/2.90", "128/100", "8", "4"], ["-", "177", "177", "-", "-", "-", "-"]]


def render(cells, ncols, title, fname, widths=(76, 52, 52, 118, 118, 128, 118)):
    """cells: list of (r, c, rs, cs, text, bad)"""
    nrows = max(r + rs for r, c, rs, cs, tx, bd in cells); rh = 30
    W = sum(widths) + 20; H = 46 + nrows * rh + 16
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); d.text((10, 8), title, font=f15b, fill="#111")
    xs = [10]
    for w in widths: xs.append(xs[-1] + w)
    for r, c, rs, cs, tx, bd in cells:
        x1, y1_, x2, y2 = xs[c], 40 + r * rh, xs[c + cs], 40 + (r + rs) * rh
        d.rectangle([x1, y1_, x2, y2], fill="#ffd9d9" if bd else ("#eef2fa" if r == 0 else "white"), outline="#666")
        t = tx
        while d.textlength(t, font=f13) > (x2 - x1) - 8 and len(t) > 2: t = t[:-1]
        d.text((x1 + 5, y1_ + (y2 - y1_) / 2 - 8), t, font=f13, fill="#111")
    im.save(f"{OUT}/{fname}"); print("saved", fname)


K = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
kp = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", K): kp[int(m.group(1))] = K[prev:m.start()]; prev = m.end()
tp = TP(); tp.feed(re.search(r"<table>.*?</table>", kp[93], re.S).group(0))
occ = set(); cells = []
for r, row in enumerate(tp.rows):
    c = 0
    for cell in row:
        while (r, c) in occ: c += 1
        for dr in range(cell["rs"]):
            for dc in range(cell["cs"]): occ.add((r + dr, c + dc))
        # compare with GT of the top-left grid position
        want = GT[r][c] if r < len(GT) and c < len(GT[r]) else ""; got = strip(cell["t"]).replace("–", "-")
        cells.append((r, c, cell["rs"], cell["cs"], re.sub(r"\s+", " ", cell["t"]).strip(), want != got and r > 0)); c += cell["cs"]
render(cells, 7, "kordoc 결과 (병합 칸 유지, 빨강 = 정답과 다른 칸)", "07_표93_kordoc.png")
# ours: flat grid from the final table markdown
ours = [[x.strip() for x in l.strip().strip("|").split("|")] for l in open(f"{D}/hybrid3b/p093_table_lines3.md", encoding="utf-8").read().split("\n") if l.startswith("|") and not re.match(r"^\|[\s\-|]+\|$", l)]
oc = [(r, c, 1, 1, tx, r > 0 and strip(tx) != GT[r][c]) for r, row in enumerate(ours) for c, tx in enumerate(row)]
render(oc, 7, "우리 결과 (병합 칸을 값 반복으로 풀어 씀, 빨강 = 정답과 다른 칸)", "08_표93_우리.png")
# 5 original scan page for reference
shutil.copy(r"C:\lyn\dify-lab\viewer\hansu_overview\s0_scan_p93.png", f"{OUT}/09_원본_93쪽.png")
shutil.copy(r"C:\lyn\dify-lab\viewer\hansu_overview\s3_layout_p93.png", f"{OUT}/10_93쪽_표그림_영역.png")
print("done")
