"""Charts + side-by-side page images for the hybrid test -> <vault>/2026-11-26 조합 시험/첨부"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 조합 시험\첨부"; os.makedirs(OUT, exist_ok=True)
D = r"C:\lyn\dify-lab\data\hansu"
FN = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f13 = ImageFont.truetype(FN, 13); f14 = ImageFont.truetype(FN, 14); f18b = ImageFont.truetype(FB, 18)
COL = {"우리 방식": "#2b6cd9", "kordoc gfm": "#2e9d57", "조합(본문 kordoc+표·그림 우리)": "#8a5cc8"}
def tl(d, t, f): return d.textlength(t, font=f)
def bar_chart(title, groups, series, fname, maxv, note=""):
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    W = int(max(120 + len(groups) * (len(series) * 46 + 30) + 40, tl(probe, title, f18b) + 40, tl(probe, note, f13) + 40, 60 + sum(tl(probe, s[0], f14) + 50 for s in series))); H = 350
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); d.text((14, 10), title, font=f18b, fill="#111")
    x0, y0, y1 = 70, 70, 255
    d.line([x0, y0, x0, y1], fill="#888"); d.line([x0, y1, W - 20, y1], fill="#888")
    for k in range(5):
        yy = y1 - (y1 - y0) * k / 4; d.line([x0 - 4, yy, W - 20, yy], fill="#e4e4e4"); d.text((6, yy - 8), f"{maxv * k / 4:.0f}", font=f13, fill="#555")
    x = x0 + 20
    for gi, g in enumerate(groups):
        for si, (nm, col, vals) in enumerate(series):
            h = (y1 - y0) * vals[gi] / maxv; bx = x + si * 46
            d.rectangle([bx, y1 - h, bx + 38, y1], fill=col); t = f"{vals[gi]}"; d.text((bx + 19 - tl(d, t, f13) / 2, y1 - h - 18), t, font=f13, fill="#111")
        d.text((x + (len(series) * 46) / 2 - tl(d, g, f14) / 2 - 3, y1 + 8), g, font=f14, fill="#111"); x += len(series) * 46 + 30
    lx = x0
    for nm, col, _ in series:
        d.rectangle([lx, 298, lx + 14, 312], fill=col); d.text((lx + 20, 295), nm, font=f14, fill="#111"); lx += 30 + tl(d, nm, f14) + 20
    if note: d.text((14, 322), note, font=f13, fill="#666")
    im.save(f"{OUT}/{fname}"); print("saved", fname)
R = json.load(open(f"{D}/hybrid_answer_compare.json", encoding="utf-8"))
groups = ["본문(44)", "표(25)", "그림(19)", "답 없음(10)", "대상 불명확(10)", "전체(108)"]; keys = ["body", "table", "figure", "unanswerable", "ambiguous", "all"]
for p in ("v2", "v4"):
    bar_chart(f"답변 비교 (프롬프트 {p}): 우리 방식 vs kordoc gfm vs 조합", groups,
              [(nm, COL[nm], [R[f"{k}+{p}"][x][0] for x in keys]) for nm, k in (("우리 방식", "우리"), ("kordoc gfm", "kordoc gfm"), ("조합(본문 kordoc+표·그림 우리)", "조합"))],
              f"01_답변비교_{p}.png", 112, note="gemma3n:e4b, 리랭커, 상위 4개, 같은 108문항. kordoc gfm 단독은 그림 조각이 없어 그림 0")
