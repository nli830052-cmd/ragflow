"""Which pages lose body lines in our OCR? Side-by-side HTML: original scan | our OCR body | kordoc body (lines our OCR missed are highlighted).
Output: <vault>/2026-11-26 kordoc 비교/이미지 비교/본문누락비교.html"""
import collections, difflib, html, json, os, re
import fitz

OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 kordoc 비교\이미지 비교"; IMG = os.path.join(OUT, "img"); os.makedirs(IMG, exist_ok=True)
D = r"C:\lyn\dify-lab\data\hansu"
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
esc = html.escape; sq = lambda t: re.sub(r"\s+", "", t)


def body_lines(path):
    out = []
    for L in open(path, encoding="utf-8").read().split("\n")[1:]:
        if L.startswith(("[", "|", "!")) or not L.strip(): continue
        out.append(L.strip())
    return out


def best_ratio(s, text):
    if s in text: return 1.0
    return max([difflib.SequenceMatcher(None, s, text[i:i + len(s)]).ratio() for i in range(0, max(1, len(text) - len(s)), 3)] or [0])


rows = []; pages = {}
for n in range(1, 107):
    ours = body_lines(f"{D}/merged/p{n:03d}.txt"); kor = body_lines(f"{D}/hybrid_kordoc/p{n:03d}.txt")
    o_all = sq("".join(ours)); k_all = sq("".join(kor))
    k_marks = []; missed = 0
    for L in kor:
        s = sq(L)
        if len(s) < 10: k_marks.append((L, "")); continue
        r = best_ratio(s, o_all)
        cls = "miss" if r < 0.6 else ("diff" if r < 0.9 else "")
        missed += cls == "miss"; k_marks.append((L, cls))
    o_marks = []; junk = 0
    for L in ours:
        s = sq(L)
        if len(s) < 3: o_marks.append((L, "")); continue
        r = best_ratio(s, k_all)
        cls = "junk" if r < 0.6 else ""
        junk += cls == "junk"; o_marks.append((L, cls))
    pages[n] = (o_marks, k_marks); rows.append((n, missed, junk, len(sq("".join(ours))), len(sq("".join(kor)))))

top = [r for r in sorted(rows, key=lambda r: -r[1]) if r[1] > 0][:12]
total_missed = sum(r[1] for r in rows); pages_with = sum(1 for r in rows if r[1] > 0)
summary = "".join(f'<tr><td><a href="#p{n}">{n}쪽</a></td><td class="num">{m}</td><td class="num">{o}</td><td class="num">{k}</td><td class="num">{j}</td></tr>'
                  for n, m, j, o, k in sorted(rows, key=lambda r: -r[1]) if m > 0)

secs = []
for n, m, j, o, k in top:
    p = doc[n - 1].get_pixmap(dpi=110); p.save(os.path.join(IMG, f"scan_p{n:03d}.png"))
    om, km = pages[n]
    oc = "".join(f'<div class="ln {c}">{esc(L)}</div>' for L, c in om)
    kc = "".join(f'<div class="ln {c}">{esc(L)}</div>' for L, c in km)
    secs.append(f'<section id="p{n}"><h2>{n}쪽 — 우리 OCR이 놓친 줄 {m}개</h2><div class="grid">'
                f'<div class="col scan"><div class="ch c0">원본 스캔 {n}쪽 (클릭하면 크게)</div><a href="img/scan_p{n:03d}.png" target="_blank"><img src="img/scan_p{n:03d}.png"></a></div>'
                f'<div class="col"><div class="ch c3">우리 OCR 본문 ({o}자)</div><div class="body">{oc}</div></div>'
                f'<div class="col"><div class="ch c2">kordoc OCR 본문 ({k}자)</div><div class="body">{kc}</div></div></div></section>')

CSS = """:root{--fs:16px}body{font-family:'Malgun Gothic',sans-serif;margin:0;background:#eef1f6;color:#111;font-size:var(--fs)}
header{position:sticky;top:0;z-index:9;background:#1f3864;color:#fff;padding:8px 14px}header h1{margin:0;font-size:20px}.ctl{font-size:14px;margin-top:4px}.ctl button{font-size:14px}
.wrap{padding:10px 14px}.note{background:#fff8e1;border:1px solid #f0d98c;padding:8px 12px;margin:8px 0;line-height:1.6}
table{border-collapse:collapse;background:#fff;font-size:14px}th{background:#1f3864;color:#fff;padding:4px 10px}td{border:1px solid #ccc;padding:3px 10px}td.num{text-align:right}
section{padding:6px 14px 24px}h2{color:#1f3864;margin:8px 0}.grid{display:flex;gap:10px;align-items:flex-start}.col{flex:1;min-width:0;background:#fff;border:1px solid #bbb}.col.scan{flex:0 0 470px}.col.scan img{width:100%;display:block}
.ch{color:#fff;font-weight:bold;padding:6px 10px;font-size:15px}.c0{background:#555}.c2{background:#2e9d57}.c3{background:#2b6cd9}.body{padding:8px 10px;line-height:1.65}
.ln{margin:2px 0;padding:0 4px;border-radius:3px}.miss{background:#ffe08a;border-left:4px solid #e0a000}.diff{background:#fff3c9}.junk{background:#ffd6d6;border-left:4px solid #d33;color:#900}
.leg span{display:inline-block;padding:1px 8px;margin-right:8px;border-radius:3px}"""
page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>본문 누락 비교 — 우리 OCR vs kordoc</title><style>{CSS}</style><body>
<header><h1>본문 누락 비교 — 우리 OCR vs kordoc (원자력계통기초 I, 스캔)</h1>
<div class="ctl">글자 크기 <button onclick="fs(-2)">작게</button><button onclick="fs(2)">크게</button></div></header><div class="wrap">
<div class="note"><b>무엇을 보여주나</b> 같은 쪽의 본문을 우리 OCR과 kordoc OCR로 나란히 보여 줍니다(표·그림 블록은 빼고 본문 글줄만).<br>
<span class="leg"><span class="miss">노란색</span>kordoc은 읽었는데 우리 OCR 결과에는 없는 줄(비슷한 정도 60% 미만)
<span class="diff">옅은 노란색</span>우리 결과에 비슷한 줄은 있지만 글자가 꽤 다름(60~90%)
<span class="junk">빨간색</span>우리 OCR만 있는 줄(대부분 잡음)</span><br>
전체 106쪽 중 <b>{pages_with}쪽</b>에서 우리 OCR이 놓친 줄이 있었고, 합계 <b>{total_missed}줄</b>입니다. 아래는 많이 놓친 순서로 12쪽입니다.
판정은 띄어쓰기를 무시한 글자 비교라, 줄 나눔이 다르면 일부 줄이 잘못 표시될 수 있습니다.</div>
<h2>쪽별 놓친 줄 수 (많은 순)</h2><table><tr><th>쪽</th><th>우리가 놓친 줄</th><th>우리 본문 글자 수</th><th>kordoc 본문 글자 수</th><th>우리만 있는 줄(잡음)</th></tr>{summary}</table>
</div>{''.join(secs)}
<script>function fs(d){{const r=document.documentElement;let v=parseInt(getComputedStyle(r).getPropertyValue('--fs'))+d;r.style.setProperty('--fs',Math.max(11,Math.min(28,v))+'px')}}</script></body></html>"""
open(os.path.join(OUT, "본문누락비교.html"), "w", encoding="utf-8").write(page)
print("pages with missed lines", pages_with, "total", total_missed, "top", [(r[0], r[1]) for r in top])
