"""Draw side-by-side comparison images with PIL: original scan | kordoc default output (colleague, HTML tables) | kordoc gfm (offline re-run) | our result.
Output: <vault>/2026-11-26 kordoc 비교/이미지 비교/pNNN_비교.png"""
import html, os, re, sys
from html.parser import HTMLParser
import fitz
from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\lyn\dify-lab"; OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 kordoc 비교\이미지 비교"; os.makedirs(OUT, exist_ok=True)
PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
KM = open(r"C:\lyn\RAGFlow\ragflow\docs\kordoc\_markdown\한수원_원자력계통기초Ⅰ(표준형)1.md", encoding="utf-8").read()
kd = {}; prev = 0
for m in re.finditer(r"<!-- 원본 PDF (\d+)쪽 끝 -->", KM): kd[int(m.group(1))] = KM[prev:m.start()]; prev = m.end()
doc = fitz.open(PDF)
FN = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f_t = ImageFont.truetype(FB, 20); f_h = ImageFont.truetype(FB, 14); f_b = ImageFont.truetype(FN, 12); f_s = ImageFont.truetype(FN, 11); f_bb = ImageFont.truetype(FB, 12)
PROBE = ImageDraw.Draw(Image.new("RGB", (1, 1)))
tw = lambda s, f: PROBE.textlength(s, font=f)
COLW = 400; SCANW = 330; GAP = 8; MAXH = 1180
C_HEAD = {"scan": "#555555", "k1": "#d9822b", "k2": "#2e9d57", "ours": "#2b6cd9"}

PAGES = {
    26: ("26쪽 · 본문", "본문 글자 — kordoc은 맨 아래 문장(안전주입탱크 가압 압력)까지 읽었고, 우리는 마지막 줄들이 빠져 있다."),
    10: ("10쪽 · 제목 인식", "kordoc은 그림 속 글자(즐기, 바닷 등)를 제목으로 잘못 표시했다(빨간 띠). 이 쪽에는 진짜 제목이 없다."),
    9: ("9쪽 · 제목 인식", "`제1절 계통 개요`는 kordoc이 제목으로 맞게 표시했다. 그러나 `1. 계통 개요` 번호 제목은 일반 글로 둔다."),
    16: ("16쪽 · 그림", "kordoc은 그림 속 글자를 본문처럼 흩어 출력하고 이미지가 없다. 우리는 그림 1개를 조각(캡션+그림 안 글자+이미지)으로 묶었다(파란 상자)."),
    66: ("66쪽 · 표", "두 방식 모두 표를 읽었다. 단위 표기 글자 차이가 조금 있다."),
    70: ("70쪽 · 본문 + 그림", "kordoc 기본 출력은 70쪽 본문이 69쪽 구간으로 밀려 이 쪽에는 그림 글자뿐이고, 그림 라벨이 제목으로 잘못 표시됐다. gfm(쪽별 변환)은 본문이 이 쪽에 있다."),
    83: ("83쪽 · 표", "kordoc 기본(HTML)은 병합 칸(rowspan)을 유지한다. 우리는 값을 반복해 평평하게 풀었다."),
    93: ("93쪽 · 표 + 그림", "표: 우리는 `-`까지 복원(70/70), kordoc은 `-`를 못 읽은 칸이 비어 있다. 그림: kordoc gfm은 그림 속 글자가 표처럼 나열된다."),
    97: ("97쪽 · 복잡한 표", "병합 칸이 많은 표. 두 방식 모두 일부 오류가 있다."),
}


def wrap(text, font, width):
    lines = []; cur = ""
    for ch in text:
        if tw(cur + ch, font) > width and cur: lines.append(cur); cur = ch
        else: cur += ch
    return lines + [cur] if cur else lines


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


def html_table_cells(h):
    p = TP(); p.feed(h); occ = set(); cells = []
    for r, row in enumerate(p.rows):
        c = 0
        for cell in row:
            while (r, c) in occ: c += 1
            for dr in range(cell["rs"]):
                for dc in range(cell["cs"]): occ.add((r + dr, c + dc))
            cells.append((r, c, cell["rs"], cell["cs"], re.sub(r"\s+", " ", cell["t"]).strip(), cell["h"])); c += cell["cs"]
    return cells


def pipe_cells(rows):
    return [(r, c, 1, 1, tx, r == 0) for r, row in enumerate(rows) for c, tx in enumerate(row)]


def draw_cells(d, x, y, width, cells):
    ncols = max(c + cs for r, c, rs, cs, tx, h in cells); nrows = max(r + rs for r, c, rs, cs, tx, h in cells)
    cw = width / ncols; rh = 17
    for r, c, rs, cs, tx, h in cells:
        x1, y1, x2, y2 = x + c * cw, y + r * rh, x + (c + cs) * cw, y + (r + rs) * rh
        d.rectangle([x1, y1, x2, y2], fill="#e8eefc" if h else "white", outline="#777")
        t = tx
        while tw(t, f_s) > (x2 - x1) - 5 and len(t) > 1: t = t[:-1]
        d.text((x1 + 2, y1 + 1 + (y2 - y1 - 15) / 2), t, font=f_s, fill="#111")
    return nrows * rh


def parse_blocks(md):
    """-> list of ('text', str) | ('head', level, str) | ('htable', html) | ('ptable', rows) | ('fig', str) | ('img', filename) | ('label', str)"""
    out = []; lines = md.split("\n"); i = 0
    while i < len(lines):
        L = lines[i]
        if not L.strip(): i += 1; continue
        if L.lstrip().startswith("<table"):
            buf = []; j = i
            while j < len(lines):
                buf.append(lines[j])
                if "</table>" in lines[j]: break
                j += 1
            out.append(("htable", "".join(buf))); i = j + 1; continue
        if L.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s\-|:]+\|$", lines[i]): rows.append([c.strip().replace("<br>", " ") for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(("ptable", rows)); continue
        m = re.match(r"^(#{1,6}) (.*)", L)
        if m: out.append(("head", len(m.group(1)), m.group(2))); i += 1; continue
        m = re.match(r"^!\[[^\]]*\]\((?:http://127\.0\.0\.1:8099/)?([^)]+)\)", L)
        if m: out.append(("img", os.path.basename(m.group(1)))); i += 1; continue
        if L.startswith("[문서") and "그림]" in L: out.append(("fig", L)); i += 1; continue
        if L.startswith("[표 구조화]"): out.append(("label", "[표 구조화] 우리 표 파싱 결과")); i += 1; continue
        if L.startswith("<!--"): i += 1; continue
        out.append(("text", L.replace("**", ""))); i += 1
    return out


def draw_column(title_key, head, md, width, maxh):
    im = Image.new("RGB", (width, maxh), "white"); d = ImageDraw.Draw(im); y = 4; truncated = False
    for b in parse_blocks(md):
        if y > maxh - 30: truncated = True; break
        kind = b[0]
        if kind == "text":
            for ln in wrap(b[1], f_b, width - 12):
                d.text((6, y), ln, font=f_b, fill="#111"); y += 16
            y += 2
        elif kind == "head":
            lines = wrap(b[2], f_h, width - 90); h = 18 * len(lines) + 4
            d.rectangle([4, y, width - 4, y + h], fill="#ffe3e3", outline="#dd3333")
            d.rectangle([6, y + 3, 70, y + 17], fill="#dd3333"); d.text((9, y + 3), f"제목 {'#' * b[1]}", font=f_s, fill="white")
            for k, ln in enumerate(lines): d.text((78, y + 2 + 18 * k), ln, font=f_h, fill="#111")
            y += h + 4
        elif kind in ("htable", "ptable"):
            cells = html_table_cells(b[1]) if kind == "htable" else pipe_cells(b[1])
            if cells:
                hh = max(r + rs for r, c, rs, cs, tx, h in cells) * 17
                if y + hh > maxh - 10: truncated = True; break
                y += draw_cells(d, 6, y, width - 12, cells) + 6
        elif kind == "fig":
            lines = wrap(b[1], f_s, width - 20); h = 14 * len(lines) + 6
            d.rectangle([4, y, width - 4, y + h], fill="#e9f1ff", outline="#7aa6ee")
            for k, ln in enumerate(lines): d.text((9, y + 3 + 14 * k), ln, font=f_s, fill="#124")
            y += h + 4
        elif kind == "img":
            p = os.path.join(ROOT, "data", "hansu", "figure_img", b[1])
            if os.path.exists(p):
                g = Image.open(p).convert("RGB"); s = min((width - 20) / g.width, 280 / g.height); g = g.resize((int(g.width * s), int(g.height * s)))
                if y + g.height > maxh - 10: truncated = True; break
                im.paste(g, (8, y)); d.rectangle([8, y, 8 + g.width, y + g.height], outline="#888"); y += g.height + 6
        elif kind == "label":
            d.rectangle([4, y, width - 4, y + 16], fill="#eaf7ee", outline="#6bbf86"); d.text((8, y + 1), b[1], font=f_s, fill="#164"); y += 20
    if truncated: d.rectangle([0, y, width, y + 16], fill="#fff0f0"); d.text((6, y + 1), "… 아래 생략(한 장에 맞추려고 잘랐음)", font=f_s, fill="#c00"); y += 18
    return im.crop((0, 0, width, max(y + 4, 40)))


def build(n):
    title, look = PAGES[n]
    scan = doc[n - 1].get_pixmap(dpi=72); sim = Image.frombytes("RGB", (scan.width, scan.height), scan.samples); sim = sim.resize((SCANW, int(sim.height * SCANW / sim.width)))
    gfm = open(rf"C:\lyn\kordoc-test\out\pages\p{n:03d}.md", encoding="utf-8").read()
    ours = open(rf"{ROOT}\data\hansu\merged\p{n:03d}.txt", encoding="utf-8").read().split("\n", 1)[1]
    cols = [("scan", f"원본 스캔 {n}쪽", None), ("k1", "kordoc 기본 (HTML 표, 동료 결과)", kd[n]), ("k2", "kordoc gfm (오프라인 재변환, Markdown 표)", gfm), ("ours", "우리 방식 (OCR+표 후처리+그림 조각)", ours)]
    imgs = [sim]
    for key, head, md in cols[1:]: imgs.append(draw_column(key, head, md, COLW, MAXH))
    ch = max(i.height for i in imgs); W = SCANW + 3 * COLW + 5 * GAP; note_lines = wrap("이 쪽에서 볼 점: " + look, f_b, W - 24)
    top = 52 + 18 * len(note_lines) + 8; H = top + 28 + ch + 10
    canvas = Image.new("RGB", (W, H), "#f2f4f8"); d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, 40], fill="#1f3864"); d.text((14, 8), f"{title} — 원본 vs kordoc vs 우리 방식", font=f_t, fill="white")
    d.rectangle([8, 46, W - 8, 46 + 18 * len(note_lines) + 6], fill="#fff8e1", outline="#f0d98c")
    for k, ln in enumerate(note_lines): d.text((14, 49 + 18 * k), ln, font=f_b, fill="#222")
    x = GAP
    widths = [SCANW, COLW, COLW, COLW]
    for (key, head, md), im, w in zip(cols, imgs, widths):
        d.rectangle([x, top, x + w, top + 24], fill=C_HEAD[key]); d.text((x + 6, top + 4), head, font=f_h, fill="white")
        d.rectangle([x, top + 24, x + w, top + 24 + ch], fill="white", outline="#bbb"); canvas.paste(im, (x, top + 24)); x += w + GAP
    canvas.save(f"{OUT}/p{n:03d}_비교.png"); print("saved", n, canvas.size)


for n in (sorted(PAGES) if len(sys.argv) < 2 else [int(a) for a in sys.argv[1:]]): build(n)
