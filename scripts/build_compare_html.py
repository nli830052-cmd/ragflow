"""One self-contained comparison HTML (large text) for the Obsidian folder: original | kordoc default | kordoc gfm | ours | hybrid (toggle).
Output: <vault>/2026-11-26 kordoc 비교/이미지 비교/파싱비교.html (+ img/ folder with scans and figure crops)"""
import html, os, re, shutil
import fitz

OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 kordoc 비교\이미지 비교"; IMG = os.path.join(OUT, "img"); os.makedirs(IMG, exist_ok=True)
D = r"C:\lyn\dify-lab\data\hansu"
PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
KM = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
kd = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", KM): kd[int(m.group(1))] = KM[prev:m.start()]; prev = m.end()
esc = html.escape; doc = fitz.open(PDF)
PAGES = [
    (26, "본문", "kordoc은 맨 아래 문장(안전주입탱크 약 42kg/cm² 가압)까지 읽었고 띄어쓰기도 살아 있다. 우리 방식은 마지막 줄들이 빠지고 띄어쓰기가 사라진 곳이 많다."),
    (9, "제목 인식", "`제1절 계통 개요`는 kordoc이 제목(빨간 띠)으로 맞게 표시. `1. 계통 개요` 같은 번호 제목은 제목으로 표시하지 않는다."),
    (10, "제목 인식", "이 쪽에는 진짜 제목이 없는데, kordoc이 그림 속 글자(즐기, 바닷 등)를 제목으로 잘못 표시했다."),
    (16, "그림", "kordoc은 그림 속 글자를 본문처럼 흩어 출력하고 그림 이미지가 없다. 우리 방식은 그림 1개를 조각(캡션+그림 안 글자+이미지)으로 묶는다(파란 상자)."),
    (66, "표", "두 방식 모두 표를 읽었다. 단위 표기 글자 차이가 조금 있다."),
    (70, "본문 + 그림", "kordoc 기본 출력은 70쪽 본문이 69쪽으로 밀려 이 쪽에는 그림 글자뿐이고 그림 라벨이 제목으로 잘못 표시됐다. kordoc gfm(쪽별 변환)은 본문이 이 쪽에 있다."),
    (83, "표", "kordoc 기본(HTML)은 '연료펠렛' 같은 병합 칸을 유지한다. 우리는 값을 반복해 평평하게 풀었다."),
    (93, "표 + 그림", "표: 우리는 `-`까지 복원(70/70), kordoc은 `-`를 못 읽은 칸이 비어 있다. 그림: kordoc은 그림 속 글자가 표처럼 나열되고, 우리는 그림을 이미지로 오려낸다."),
    (97, "복잡한 표", "병합 칸이 많은 표. 두 방식 모두 일부 오류가 있다."),
]


def inline(s):
    s = esc(s).replace("&lt;br&gt;", "<br>")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def figimg(name):
    src = os.path.join(D, "figure_img", name)
    if not os.path.exists(src): return f'<div class="figblk">(이미지 참조: {esc(name)} — 원본 결과에 링크만 있고 파일은 없음)</div>'
    shutil.copy(src, os.path.join(IMG, name))
    return f'<a href="img/{esc(name)}" target="_blank"><img class="fig" src="img/{esc(name)}"></a>'


def render(md):
    out = []; lines = md.split("\n"); i = 0
    while i < len(lines):
        L = lines[i]
        if not L.strip() or L.startswith("<!--"): i += 1; continue
        if L.lstrip().startswith("<table"):
            buf = []
            while i < len(lines):
                buf.append(lines[i])
                if "</table>" in lines[i]: break
                i += 1
            out.append('<div class="tbl">' + "".join(buf) + "</div>"); i += 1; continue
        if L.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s\-|:]+\|$", lines[i]): rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append('<div class="tbl"><table>' + "".join("<tr>" + "".join(f"<{'th' if r == 0 else 'td'}>{inline(c)}</{'th' if r == 0 else 'td'}>" for c in row) + "</tr>" for r, row in enumerate(rows)) + "</table></div>"); continue
        m = re.match(r"^(#{1,6}) (.*)", L)
        if m: out.append(f'<div class="kh"><span class="tag">제목 {m.group(1)}</span>{inline(m.group(2))}</div>'); i += 1; continue
        m = re.match(r"^!\[[^\]]*\]\((?:http://127\.0\.0\.1:8099/)?([^)]+)\)", L)
        if m: out.append(figimg(os.path.basename(m.group(1)))); i += 1; continue
        if L.startswith("[문서") and "그림]" in L: out.append(f'<div class="figblk">{inline(L)}</div>'); i += 1; continue
        if L.startswith("[표 구조화]"): out.append('<div class="lbl">[표 구조화] 우리 표 파싱 결과</div>'); i += 1; continue
        out.append(f'<div class="ln">{inline(L)}</div>'); i += 1
    return "\n".join(out)


sections = []; nav = []
for n, kind, look in PAGES:
    p = doc[n - 1].get_pixmap(dpi=110); p.save(os.path.join(IMG, f"scan_p{n:03d}.png"))
    gfm = open(rf"C:\lyn\kordoc-test\out\pages\p{n:03d}.md", encoding="utf-8").read()
    ours = open(rf"{D}\merged\p{n:03d}.txt", encoding="utf-8").read().split("\n", 1)[1]
    hyb = open(rf"{D}\hybrid_kordoc\p{n:03d}.txt", encoding="utf-8").read().split("\n", 1)[1]
    cols = [("c1", "kordoc 기본 (HTML 표, 동료 결과)", kd[n]), ("c2", "kordoc gfm (오프라인 재변환, Markdown 표)", gfm), ("c3", "우리 방식", ours), ("c4 hyb", "조합 (본문 kordoc + 표·그림 우리)", hyb)]
    body = "".join(f'<div class="col {c}"><div class="ch">{h}</div><div class="body">{render(md)}</div></div>' for c, h, md in cols)
    nav.append(f'<a href="#p{n}">{n}쪽 · {kind}</a>')
    sections.append(f'<section id="p{n}"><h2>{n}쪽 · {kind}</h2><div class="note"><b>볼 점</b> {esc(look)}</div>'
                    f'<div class="grid"><div class="col scan"><div class="ch">원본 스캔 {n}쪽 <span class="small">(클릭하면 크게)</span></div><a href="img/scan_p{n:03d}.png" target="_blank"><img src="img/scan_p{n:03d}.png"></a></div>{body}</div></section>')

CSS = """:root{--fs:16px}body{font-family:'Malgun Gothic',sans-serif;margin:0;background:#eef1f6;color:#111;font-size:var(--fs)}
header{position:sticky;top:0;z-index:9;background:#1f3864;color:#fff;padding:8px 14px}header h1{margin:0 0 4px;font-size:20px}header a{color:#ffe;margin-right:12px;font-size:14px}
.ctl{font-size:14px;margin-top:4px}.ctl label{margin-right:14px}.ctl button{font-size:14px;margin-left:4px}
section{padding:10px 12px 24px}h2{margin:6px 0;color:#1f3864}.note{background:#fff8e1;border:1px solid #f0d98c;padding:8px 12px;margin-bottom:8px}
.grid{display:flex;gap:10px;align-items:flex-start;overflow-x:auto}.col{flex:1 1 0;min-width:380px;background:#fff;border:1px solid #bbb}.col.scan{flex:0 0 460px;min-width:460px}.col.scan img{width:100%;display:block}
.ch{padding:6px 10px;font-weight:bold;color:#fff;background:#555;font-size:15px}.c1 .ch{background:#d9822b}.c2 .ch{background:#2e9d57}.c3 .ch{background:#2b6cd9}.hyb .ch{background:#8a5cc8}
.body{padding:8px 10px;line-height:1.6;word-break:break-all}.ln{margin:2px 0}
table{border-collapse:collapse;margin:6px 0;font-size:calc(var(--fs) - 2px)}td,th{border:1px solid #888;padding:2px 6px;vertical-align:top}th{background:#e8eefc}.tbl{overflow-x:auto}
.kh{background:#ffe3e3;border:2px dashed #d33;margin:4px 0;padding:2px 6px;font-weight:bold}.kh .tag{background:#d33;color:#fff;font-size:12px;padding:1px 6px;border-radius:3px;margin-right:6px}
.figblk{background:#e9f1ff;border:1px solid #7aa6ee;padding:4px 6px;margin:6px 0;font-size:calc(var(--fs) - 2px)}img.fig{max-width:100%;display:block;margin:6px 0;border:1px solid #999}
.lbl{background:#eaf7ee;border:1px solid #6bbf86;padding:2px 6px;font-weight:bold;margin:4px 0}.small{font-weight:normal;font-size:12px}
body.nohyb .hyb{display:none}body.nok1 .c1{display:none}"""
JS = """<script>function fs(d){const r=document.documentElement;let v=parseInt(getComputedStyle(r).getPropertyValue('--fs'))+d;v=Math.max(11,Math.min(28,v));r.style.setProperty('--fs',v+'px')}
function tg(c,el){document.body.classList.toggle(c,!el.checked)}</script>"""
page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><title>파싱 비교 — 원본 vs kordoc vs 우리 방식</title><style>{CSS}</style><body class="nohyb">
<header><h1>파싱 비교 — 원본 vs kordoc vs 우리 방식 (원자력계통기초 I, 스캔)</h1><div>{''.join(nav)}</div>
<div class="ctl">글자 크기 <button onclick="fs(-2)">작게</button><button onclick="fs(2)">크게</button> &nbsp;
<label><input type="checkbox" checked onchange="tg('nok1',this)"> kordoc 기본</label><label><input type="checkbox" onchange="tg('nohyb',this)"> 조합 열 보기</label>
<span class="small">빨간 띠 = kordoc이 제목으로 표시 · 파란 상자 = 우리 그림 조각 · 초록 띠 = 우리 표 파싱 · 표가 넓으면 칸 안에서 가로 스크롤</span></div></header>
{''.join(sections)}{JS}</body></html>"""
open(os.path.join(OUT, "파싱비교.html"), "w", encoding="utf-8").write(page)
print("saved", os.path.join(OUT, "파싱비교.html"), "images", len(os.listdir(IMG)))
