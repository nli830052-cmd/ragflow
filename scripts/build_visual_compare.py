"""Visual side-by-side comparison pages: original scan | kordoc default output (HTML tables, colleague's file) | kordoc gfm (our offline re-run) | our result.
Writes viewer/compare_visual/pNNN.html (+ scan_pNNN.png). Serve C:\\lyn\\dify-lab over http and screenshot each page."""
import html, os, re, sys
import fitz

ROOT = r"C:\lyn\dify-lab"; OUT = f"{ROOT}/viewer/compare_visual"; os.makedirs(OUT, exist_ok=True)
PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
KM = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
kd = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", KM): kd[int(m.group(1))] = KM[prev:m.start()]; prev = m.end()
esc = html.escape
doc = fitz.open(PDF)

PAGES = {  # page: (title, what to look at)
    26: ("26쪽 · 본문", "본문 글자. kordoc은 맨 아래 문장(안전주입탱크 가압 압력)까지 읽었고, 우리는 마지막 줄들이 빠져 있음."),
    10: ("10쪽 · 제목 인식", "kordoc은 그림 속 글자(즐기, 바닷 등)를 제목(#)으로 잘못 표시함. 진짜 제목은 이 쪽에 없음."),
    9: ("9쪽 · 제목 인식", "`제1절 계통 개요`는 kordoc이 제목으로 맞게 표시. 그러나 `1. 계통 개요` 번호 제목은 일반 글로 둠."),
    16: ("16쪽 · 그림", "kordoc은 그림 속 글자를 본문처럼 흩어서 출력하고 그림 이미지는 없음. 우리는 그림 1개를 조각(캡션+그림 안 글자+이미지)으로 묶음."),
    66: ("66쪽 · 표", "두 방식 모두 표를 읽음. 단위 표기 글자 차이가 조금 있음."),
    70: ("70쪽 · 본문 + 그림", "kordoc 기본 출력은 70쪽 본문이 69쪽으로 밀려 이 쪽에는 그림 글자뿐. 그림 라벨이 제목(##)으로 잘못 표시됨."),
    83: ("83쪽 · 표", "kordoc 기본(HTML)은 병합 칸(rowspan)을 유지. 우리는 값을 반복해 평평하게 풂."),
    93: ("93쪽 · 표 + 그림", "표: 우리는 `-`까지 복원(70/70), kordoc은 `-`를 못 읽은 칸이 비어 있음. 그림: kordoc gfm은 그림 속 글자가 표처럼 나열됨."),
    97: ("97쪽 · 복잡한 표", "병합 칸이 많은 표. 두 방식 모두 일부 오류가 있음."),
}


def inline(s):
    s = esc(s)
    s = re.sub(r"!\[([^\]]*)\]\((http://127\.0\.0\.1:8099/)?([^)]+)\)", lambda m: f'<img class="fig" src="/data/hansu/figure_img/{os.path.basename(m.group(3))}">', s)
    s = s.replace("&lt;br&gt;", "<br>")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def render(md, kind):
    out = []; lines = md.split("\n"); i = 0
    while i < len(lines):
        L = lines[i]
        if not L.strip(): i += 1; continue
        if L.lstrip().startswith("<table"):
            j = i; buf = []
            while j < len(lines):
                buf.append(lines[j])
                if "</table>" in lines[j]: break
                j += 1
            out.append('<div class="tbl">' + "".join(buf) + "</div>"); i = j + 1; continue
        if L.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s\-|:]+\|$", lines[i]): rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = '<div class="tbl"><table>' + "".join("<tr>" + "".join(f"<{'th' if r == 0 else 'td'}>{inline(c)}</{'th' if r == 0 else 'td'}>" for c in row) + "</tr>" for r, row in enumerate(rows)) + "</table></div>"
            out.append(t); continue
        m = re.match(r"^(#{1,6}) (.*)", L)
        if m: out.append(f'<div class="h{len(m.group(1))} kh"><span class="tag">제목 표시 {m.group(1)}</span> {inline(m.group(2))}</div>'); i += 1; continue
        if L.startswith("[문서") and "그림]" in L: out.append(f'<div class="figblk">{inline(L)}</div>'); i += 1; continue
        if L.startswith("[표 구조화]"): out.append('<div class="lbl">[표 구조화] — 우리 표 파싱 결과</div>'); i += 1; continue
        out.append(f'<div class="ln">{inline(L)}</div>'); i += 1
    return "\n".join(out)


CSS = """body{font-family:'Malgun Gothic',sans-serif;margin:0;background:#f2f4f8;color:#111}.top{padding:10px 16px;background:#1f3864;color:#fff}.top h1{margin:0;font-size:20px}.top p{margin:4px 0 0;font-size:13px;color:#dfe8ff}
.grid{display:flex;gap:8px;padding:8px}.col{flex:1;min-width:0;background:#fff;border:1px solid #bbb}.col.scan{flex:0 0 330px}.ch{padding:5px 8px;font-weight:bold;font-size:13px;color:#fff}.c0{background:#555}.c1{background:#d9822b}.c2{background:#2e9d57}.c3{background:#2b6cd9}
.body{padding:6px 8px;font-size:11.5px;line-height:1.45;max-height:1180px;overflow:hidden;position:relative}.ln{margin:1px 0;word-break:break-all}.scan img{width:100%;display:block}
table{border-collapse:collapse;margin:4px 0;font-size:10.5px}td,th{border:1px solid #888;padding:1px 4px;vertical-align:top}th{background:#e8eefc}.tbl{overflow:hidden}
.kh{background:#ffe3e3;border:1px dashed #d33;margin:3px 0;padding:1px 4px;font-weight:bold}.kh .tag{background:#d33;color:#fff;font-size:9.5px;padding:0 4px;border-radius:3px;margin-right:4px}.h1{font-size:15px}.h2{font-size:13.5px}.h3{font-size:12.5px}
.figblk{background:#e9f1ff;border:1px solid #7aa6ee;padding:3px 5px;margin:4px 0}img.fig{max-width:100%;max-height:300px;display:block;margin-top:4px;border:1px solid #999}.lbl{background:#eaf7ee;border:1px solid #6bbf86;padding:1px 5px;font-weight:bold;font-size:10.5px;margin:3px 0}
.note{margin:0 8px 8px;padding:6px 10px;background:#fff8e1;border:1px solid #f0d98c;font-size:12.5px}.cut:after{content:'… (아래 생략: 한 화면에 맞추려고 잘랐음)';position:absolute;bottom:0;left:0;right:0;background:linear-gradient(transparent,#fff 60%);padding:14px 6px 2px;font-size:11px;color:#c00}"""


def build(n):
    title, look = PAGES[n]
    pix = doc[n - 1].get_pixmap(dpi=72); pix.save(f"{OUT}/scan_p{n:03d}.png")
    kdef = kd[n]; gfm = open(rf"C:\lyn\kordoc-test\out\pages\p{n:03d}.md", encoding="utf-8").read()
    ours = open(rf"{ROOT}\data\hansu\merged\p{n:03d}.txt", encoding="utf-8").read().split("\n", 1)[1]
    def col(cls, head, md): return f'<div class="col"><div class="ch {cls}">{head}</div><div class="body cut">{render(md, cls)}</div></div>'
    page = f"""<!doctype html><meta charset="utf-8"><style>{CSS}</style><div class="top"><h1>{esc(title)} — 원본 vs kordoc vs 우리 방식</h1><p>같은 쪽을 각 방식으로 파싱한 결과를 나란히 보여 줍니다. (원본 PDF {n}쪽)</p></div>
<div class="note"><b>이 쪽에서 볼 점</b> {esc(look)}</div>
<div class="grid"><div class="col scan"><div class="ch c0">원본 스캔 {n}쪽</div><div class="scan"><img src="scan_p{n:03d}.png"></div></div>
{col("c1", "kordoc 기본 출력 (HTML 표, 동료 결과)", kdef)}{col("c2", "kordoc gfm (이 PC 오프라인 재변환, Markdown 표)", gfm)}{col("c3", "우리 방식 (OCR + 표 후처리 + 그림 조각)", ours)}</div>"""
    open(f"{OUT}/p{n:03d}.html", "w", encoding="utf-8").write(page)


for n in PAGES: build(n)
print("built", sorted(PAGES))
