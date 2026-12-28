"""Document-characteristics diagnosis page (plan section 2, A~K): every characteristic shown on the real scan with marked boxes,
next to our parse result, with the numbers behind it. New standalone HTML (images embedded), offline, no external resources.
Boxes come from the cached RapidOCR line boxes (pipeline.sqlite, page points); pages rendered with PyMuPDF.
Output C:\\lyn\\dify-lab\\report\\문서특성진단.html (+ copy into the Obsidian vault)."""
import base64, io, json, re, shutil, sqlite3, sys, html
from collections import Counter
import fitz
from PIL import Image, ImageDraw
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import answer_fixes as AF
D = r"C:\lyn\dify-lab\data\hansu"; PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
OUT = r"C:\lyn\dify-lab\report\문서특성진단.html"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-30 문서 특성 진단"
doc = fitz.open(PDF); db = sqlite3.connect(r"C:\lyn\dify-lab\data\cache\pipeline.sqlite")
VER = "rapidocr-ppocrv5-ko-mobile|gray|dpi200|v1"
E = html.escape
RED, BLUE, GREEN, ORANGE, PURPLE = (220, 38, 38), (37, 99, 235), (22, 163, 74), (234, 88, 12), (124, 58, 237)


def ocr(n):
    h = db.execute("SELECT page_hash FROM doc_pages WHERE doc_id=1 AND page=?", (n,)).fetchone()[0]
    return json.loads(db.execute("SELECT result FROM page_cache WHERE page_hash=? AND step='ocr' AND version=?", (h, VER)).fetchone()[0])


def ours(n): return open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read()


def boxes(n, rx):
    return [l for l in ocr(n)["lines"] if re.search(rx, l["text"])]


def render(n, marks=(), crop=None, zoom=2.0, width=None):
    """marks: [(line_or_rect, color, label)] ; rect in page points (x0,y0,x1,y1). crop in points."""
    pg = doc[n - 1]; pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples); dr = ImageDraw.Draw(im, "RGBA")
    for m, col, lab in marks:
        if isinstance(m, dict): xs = [p[0] for p in m["box"]]; ys = [p[1] for p in m["box"]]; r = (min(xs), min(ys), max(xs), max(ys))
        else: r = m
        R = [v * zoom for v in r]; R = [R[0] - 3, R[1] - 3, R[2] + 3, R[3] + 3]
        dr.rectangle(R, outline=col + (255,), width=3, fill=col + (28,))
        if lab:
            tw = sum(15 if ord(ch) > 127 else 8 for ch in lab) + 10
            dr.rectangle([R[0], R[1] - 20, R[0] + tw, R[1]], fill=col + (235,))
            try:
                from PIL import ImageFont
                f = ImageFont.truetype("malgun.ttf", 14)
            except Exception: f = None
            dr.text((R[0] + 5, R[1] - 19), lab, fill=(255, 255, 255), font=f)
    if crop: im = im.crop([int(v * zoom) for v in crop])
    if width and im.width > width: im = im.resize((width, int(im.height * width / im.width)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=82); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def file_img(p, width=520):
    im = Image.open(p).convert("RGB")
    if im.width > width: im = im.resize((width, int(im.height * width / im.width)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=82); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def span(lines, pad=14):
    xs = [p[0] for l in lines for p in l["box"]]; ys = [p[1] for l in lines for p in l["box"]]
    return (max(0, min(xs) - pad), max(0, min(ys) - pad), min(595, max(xs) + pad), min(842, max(ys) + pad))


def fig(src, cap): return f'<figure><img src="{src}" loading="lazy"><figcaption>{cap}</figcaption></figure>'


def code(t, hl=()):
    t = E(t)
    for h in hl: t = t.replace(E(h), f"<mark>{E(h)}</mark>")
    return f'<pre class="code">{t}</pre>'


# ---------------- numbers ----------------
textlayer = sum(1 for p in doc if p.get_text().strip())
gaps = json.load(open(f"{D}/ocr_gap_candidates.json", encoding="utf-8"))
fixes = json.load(open(f"{D}/ocr_fix_applied.json", encoding="utf-8")); fixdict = {k: v for k, v in json.load(open(f"{D}/ocr_fix_dict.json", encoding="utf-8")).items() if not k.startswith("_")}
heads = json.load(open(f"{D}/heading_list.json", encoding="utf-8"))
Q = []
for f in ["questions.json", "questions_extra.json", "questions_amb.json", "questions_gap.json"]: Q += json.load(open(f"{D}/{f}", encoding="utf-8"))
captions_t = sorted(set(re.findall(r"[\[<]표\s*(\d+-\d+)[\]>]", " ".join(ours(n) for n in range(1, 107)))))
n_fig = len(__import__("os").listdir(f"{D}/figure_img"))
sections = []

# ---------------- A. scanned -> parsing methodology ----------------
def layout(n):
    """Docling layout boxes (bottom-left origin) -> top-left page points"""
    d = json.load(open(f"{D}/docling_layout/p{n:03d}.json", encoding="utf-8")); H = d["page"]["height"]
    cv = lambda b: (b["l"], H - b["t"], b["r"], H - b["b"])
    return [cv(t["bbox"]) for t in d["tables"]], [cv(p["bbox"]) for p in d["pictures"]]


def body_region(n, excl):
    """OCR lines outside table/figure boxes = body text handled by kordoc"""
    inside = lambda l, r: r[0] - 5 <= l["x_pt"] <= r[2] + 5 and r[1] - 5 <= l["y_pt"] <= r[3] + 5
    ls = [l for l in ocr(n)["lines"] if not any(inside(l, r) for r in excl) and not re.match(r"^-\s*\d+\s*-$", l["text"].strip()) and l["y_pt"] < 780]
    return ls


def method_page(n, cap_rx):
    tb, pc_ = layout(n); bl = body_region(n, tb + pc_)
    caps = [l for l in ocr(n)["lines"] if re.search(cap_rx, l["text"])]
    marks = [(l, GREEN, "") for l in bl if l not in caps] + [(r, BLUE, "표: 격자선 + 칸별 OCR") for r in tb] + [(r, PURPLE, "그림: 영역 잘라 저장") for r in pc_] + [(l, ORANGE, "캡션") for l in caps]
    return render(n, marks, width=560)


img_a1 = method_page(78, r"그림\s*2-|<표|표\s*2-"); img_a2 = method_page(66, r"<표|표\s*2-")
oss = json.load(open(f"{D}/oss_check.json", encoding="utf-8"))
cer = {(c["page"], c["method"]): c["jiwer_cer"] for c in oss["cer"]}
teds = {t["method"].split(" (")[0]: t["teds"] for t in oss["teds"]}
cer_k = (cer[(26, "kordoc gfm")] + cer[(30, "kordoc gfm")]) / 2 * 100; cer_h = (cer[(26, "조합(최종)")] + cer[(30, "조합(최종)")]) / 2 * 100
STEPS = [("1", "쪽 이미지 만들기", "PyMuPDF", "스캔 PDF를 쪽마다 이미지로 바꿈"),
         ("2", "영역 나누기", "Docling (레이아웃 모델)", "쪽 안에서 <b>본문 · 표 · 그림</b> 영역을 찾음"),
         ("3", "본문 글자 읽기", "kordoc (PP-OCR)", "<span class='g'>본문</span>은 kordoc OCR 결과를 씀. 줄·문단 순서가 안정적"),
         ("4", "표 복원", "OpenCV 격자선 + RapidOCR", "<span class='b'>표</span>는 선을 찾아 칸을 나누고, 칸마다 따로 글자를 읽음. 빈 칸의 '-' 복원, 병합 제목 표시"),
         ("5", "그림 처리", "영역 잘라내기 + kordoc 캡션", "<span class='p'>그림</span>은 이미지로 잘라 저장하고, <span class='o'>캡션</span>(그림 제목)과 그림 안 글자를 붙임"),
         ("6", "오독 교정", "교정 사전 (원본 확인)", "반복되는 오독 10종을 고침 (B 참고)"),
         ("7", "자동 품질 점검", "jiwer · TEDS · Kiwi + 자체 점검", "글자 오류율, 표 구조 점수, 이상한 낱말, 캡션 번호를 자동으로 확인"),
         ("8", "구조화 저장", "자체 스크립트", "쪽 번호 · 제목 위치 · 표 · 그림 링크를 붙여 Markdown과 지식베이스 파일로 저장")]
steps = "".join(f"<div class='step'><div class='sn'>{a}</div><div><div class='stt'>{E(b)} <span class='tool'>{E(c)}</span></div><div class='sd'>{d}</div></div></div>" for a, b, c, d in STEPS)
res_a = [("108문항 정답", "63", "95", "같은 LLM·같은 프롬프트 (#55)"), ("그림 질문 정답", "0/19", "17/19", "현재 최선 (#62)"),
         ("본문 글자 오류율 CER", f"{cer_k:.1f}%", f"{cer_h:.1f}%", "26·30쪽 정답본 기준, 낮을수록 좋음"), ("93쪽 표 TEDS", f"{teds.get('kordoc gfm', 0.733):.3f}", f"{teds.get('우리 방식', 0.823):.3f}", "표 구조+글자 점수, 높을수록 좋음"),
         ("오독", f"{sum(fixes.values())}곳", "0곳", "교정 사전 적용"), ("그림 이미지", "0장", f"{n_fig}장", "답변에 그림을 붙일 수 있음")]
cards_a = "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><span class='before'>{b}</span> → <span class='after'>{c}</span></div><div class='ks'>{d}</div></div>" for a, b, c, d in res_a)
sections.append(("A", "스캔본 — 조합 파싱으로 해결", "파싱", f"""
<p class="lead">PDF 106쪽이 전부 <b>스캔 이미지</b>입니다(글자 레이어 {textlayer}쪽). 그래서 한 가지 도구에 맡기지 않고, <b>영역마다 가장 잘하는 방법을 골라 조합</b>했습니다.
본문은 kordoc OCR, 표는 격자선 + 칸별 OCR, 그림은 잘라내기 + 캡션으로 처리합니다.</p>
<h4>파싱 방법론 (적용 순서)</h4><div class="steps">{steps}</div>
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(img_a1, "78쪽 — <span class='g'>초록</span>: 본문(kordoc OCR) · <span class='b'>파랑</span>: 표(격자선 + 칸별 OCR) · <span class='p'>보라</span>: 그림 · <span class='o'>주황</span>: 제목")}{fig(img_a2, "66쪽 — <span class='g'>초록</span>: 본문 · <span class='b'>파랑</span>: 표 · <span class='o'>주황</span>: 표 제목")}</div>
<h4>결과: kordoc만 썼을 때 → 조합 방법론</h4><div class="kgrid">{cards_a}</div>""",
    "파싱 결과가 곧 검색 재료입니다. 한 도구만 쓰면 본문 줄을 놓치거나, 표가 깨지거나, 그림이 아예 빠집니다.",
    "위 8단계 조합을 1권 전체에 적용했습니다. 2·3권에도 같은 방법을 쓰고, 7단계 자동 점검을 통과한 것만 적재합니다.", "해결"))

# ---------------- B. misreads ----------------
DICT_SHOT = file_img(r"C:\lyn\dify-lab\report\img\ocr_fix_dict_shot.png", 900)   # screenshot of the dictionary file (reference image)
pb = 47; rxb = "|".join(map(re.escape, fixdict))
mb = boxes(pb, rxb) or boxes(pb, "펌프|헤드")
before = open(f"{D}/hybrid_kordoc_v2_beforefix/p{pb:03d}.txt", encoding="utf-8").read()
bl = [l for l in before.split("\n") if re.search(rxb, l)][:6]
al = [re.sub(rxb, lambda m: fixdict[m.group(0)], l) for l in bl]
img_b = render(pb, [(l, RED, "오독") for l in mb], crop=span(mb, 30), width=620)
rows_b = "".join(f"<tr><td><code>{E(k)}</code></td><td>→</td><td><code>{E(v)}</code></td><td class='num'>{fixes.get(k, 0)}곳</td></tr>" for k, v in sorted(fixdict.items(), key=lambda kv: -fixes.get(kv[0], 0)))
sections.append(("B", "오독이 체계적으로 반복", "파싱", f"""
<p class="lead">OCR이 같은 글자를 <b>같은 방식으로 반복해서</b> 잘못 읽습니다. 예를 들어 '펌프'를 '범프'로 읽습니다. 확인된 오독은 <b>10종, 모두 {sum(fixes.values())}곳</b>입니다.</p>
<div class="grid2">{fig(img_b, f"{pb}쪽 원본. <span class='r'>빨간 박스</span>는 오독이 나온 줄입니다. 원본 인쇄에는 '펌프'로 정상 인쇄되어 있습니다")}
<div><h4>교정 전 (OCR 결과)</h4>{code(chr(10).join(bl), list(fixdict))}<h4>교정 후 (우리 결과)</h4>{code(chr(10).join(al), list(fixdict.values()))}</div></div>
<h4>교정 사전 (원본으로 확인한 것만)</h4>
<div class="grid2"><table class="t"><tr><th>OCR 결과</th><th></th><th>원본</th><th>적용 수</th></tr>{rows_b}</table>
<div>{fig(DICT_SHOT,"참고 이미지 — 실제 교정 사전 파일 <code>data/hansu/ocr_fix_dict.json</code> (2026-11-27 작성). 파싱 결과를 만들 때 이 파일을 읽어 자동으로 바꿉니다")}
<div class="note"><b>교정 사전을 만든 방법 (직접 제작)</b><br>
① <b>후보 찾기:</b> 한국어 형태소 분석기 <b>Kiwi</b>가 모르는 낱말 중, 글자 한 개를 비슷한 글자로 바꾸면 같은 문서에 나오는 낱말이 되는 것을 자동으로 찾음 (예: 범프 → 펌프)<br>
② <b>원본 대조:</b> 후보마다 스캔 원본을 보고, 원본은 바르게 인쇄됐는데 OCR이 잘못 읽은 것만 남김<br>
③ <b>원본 자체 표기는 제외:</b> 패쇄, 잠귀진다 같은 원본 인쇄 그대로의 표기는 넣지 않음<br>
④ <b>효과 확인:</b> 교정 전(H4)과 교정 후(H5) 지식베이스로 펌프·헤드·밸브 질문의 검색 결과를 비교</div></div></div>""",
    "사용자는 '펌프'로 검색하는데 문서에는 '범프'로 적혀 있으면 키워드 검색이 실패합니다.",
    "교정 사전을 적용해 75곳을 고쳤습니다(#59). 2·3권에서는 같은 사전을 쓰되, 자동 점검으로 새 오독을 찾아 사전에 추가해야 합니다.", "해결(1권)"))

# ---------------- C. abbreviations ----------------
best = None
for ab, full in AF.ABBR_AUTO.items():
    for n in range(9, 107):
        bx = boxes(n, rf"\({re.escape(ab)}\)")
        if bx and (best is None or len(bx) > len(best[2])): best = (ab, n, bx)
abx, pc, bxc = best
allab = [(ab, n, l) for ab in AF.ABBR_AUTO for n in [pc] for l in boxes(n, rf"\({re.escape(ab)}\)")]
_c = span([l for _, _, l in allab], 40); img_c = render(pc, [(l, BLUE, ab) for ab, n, l in allab], crop=(40, max(0, _c[1] - 60), 555, min(842, _c[3] + 60)), width=600)
# a misread pair on the scan: 'RDT' (spacing split '원자로냉각재 배수탱크')
_rdt = next(((n, boxes(n, r"\(RDT\)")) for n in range(9, 107) if boxes(n, r"\(RDT\)")), None)
img_c2 = render(_rdt[0], [(l, RED, "RDT") for l in _rdt[1]], crop=(40, max(0, span(_rdt[1])[1] - 50), 555, min(842, span(_rdt[1])[3] + 50)), width=600) if _rdt else ""
ACT = {"ok": ("정상", ""), "fix": ("교정", "fix"), "drop": ("제외", "bad")}
rows_c = ""
for k, auto in AF.ABBR_AUTO.items():
    r = AF.ABBR_REVIEW.get(k, {"action": "ok"}); lab, cls = ACT[r["action"]]
    after = r["to"] if r["action"] == "fix" else ("—" if r["action"] == "drop" else auto)
    rows_c += f"<tr class='{cls}'><td><code>{E(k)}</code></td><td>{E(auto)}</td><td><b>{E(after)}</b></td><td><span class='tag {cls}'>{lab}</span></td><td class='why'>{E(r.get('why', ''))}</td></tr>"
n_fix = sum(1 for v in AF.ABBR_REVIEW.values() if v["action"] == "fix"); n_drop = sum(1 for v in AF.ABBR_REVIEW.values() if v["action"] == "drop")
qa = [q["question"] for q in Q if re.search(r"(?<![A-Za-z])(" + "|".join(AF.ABBR) + r")(?![A-Za-z])", q["question"])]
qx = chr(10).join(f"{q}  →  {AF.expand_query(q)[len(q):].strip()}" for q in qa[:6])
sections.append(("C", "약어·전문용어가 많음 (한글·영문 혼용)", "검색", f"""
<p class="lead">문서에는 '한글 이름(약어)' 형태의 쌍이 많습니다. 자동 추출된 <b>{len(AF.ABBR_AUTO)}쌍</b>을 원본 문맥과 하나씩 대조해서 <b>{n_fix}쌍은 바른 이름으로 교정</b>하고, <b>{n_drop}쌍은 제외</b>했습니다. 지금 쓰는 약어는 <b>{len(AF.ABBR)}쌍</b>입니다.</p>
<div class="grid2">{fig(img_c, f"{pc}쪽 원본. <span class='b'>파란 박스</span>는 '한글(약어)' 쌍입니다")}{fig(img_c2, f"{_rdt[0]}쪽 원본 — '원자로냉각재 <b>배수탱크</b>(RDT)'. 띄어쓰기 때문에 자동 추출은 '수탱크'만 잡았고, '원자로냉각재배수탱크'로 교정했습니다") if _rdt else ""}</div>
<div class="grid2"><div><h4>약어로 묻는 실제 질문과 펼친 이름 ({len(qa)}개 중 일부)</h4>{code(qx)}</div>
<div class="note" style="align-self:start"><b>함께 고친 버그:</b> 약어 바로 뒤에 조사가 붙으면('RCS<b>가</b>', 'PWR<b>은</b>') 펼치지 못하던 문제를 고쳤습니다. 이 수정으로 시험 질문 중 #47(PWR은 …)과 #48(RCS가 …)이 새로 펼쳐집니다. #123(HJTC)은 바른 이름으로 펼쳐집니다.<br>효과는 Day 1 재현 시험(128문항)에서 함께 잽니다.</div></div>
<h4>약어 교정표 (자동 추출 → 검수 후)</h4><table class="t abbr"><tr><th>약어</th><th>자동 추출</th><th>검수 후</th><th>처리</th><th>근거 (원본 문맥)</th></tr>{rows_c}</table>""",
    "벡터 검색만 쓰면 약어와 한글 이름을 같은 것으로 보지 못할 수 있습니다. 키워드 검색만 쓰면 표기가 다를 때 놓칩니다. 잘못된 이름으로 펼치면 오히려 엉뚱한 청크를 찾습니다(예: RDT → '수탱크').",
    "질문 속 약어를 한글 이름으로 펼쳐서 검색합니다(#62). 약어 사전을 원본과 대조해 검수했습니다(교정표: data/hansu/abbr_review.json). 2·3권에서 새 약어가 나오면 같은 방식으로 검수합니다.", "해결(검수 완료)"))

# ---------------- D. heading levels ----------------
pd = 80; hp = [h for h in heads if h["page"] == pd]
LVC = {1: RED, 2: ORANGE, 3: BLUE, 4: GREEN, 5: PURPLE, 6: (100, 100, 100)}
md = []
for h in hp:
    key = re.sub(r"\s+", "", h["title"])[:6]
    for l in ocr(pd)["lines"]:
        if key and key in re.sub(r"\s+", "", l["text"]): md.append((l, LVC[h["level"]], f"H{h['level']}")); break
img_d = render(pd, md, width=560)
lvc = Counter(h["level"] for h in heads)
tree = "".join(f"<div class='tree l{h['level']}'><span class='lv'>H{h['level']}</span>{E({1: '제' + h['num'] + '장 ', 2: '제' + h['num'] + '절 ', 3: h['num'] + '. ', 4: h['num'] + '. ', 5: '(' + h['num'] + ') ', 6: '(' + h['num'] + ') '}[h['level']] + h['title'])}</div>" for h in hp)
sections.append(("D", "번호 체계가 깊음 (6단계)", "청킹", f"""
<p class="lead">문서는 <b>제N장 &gt; 제N절 &gt; 1. &gt; 가. &gt; (1) &gt; (가)</b> 6단계 번호로 짜여 있습니다. 자동으로 찾은 제목은 <b>{len(heads)}개</b>입니다
({", ".join(f"H{k} {v}개" for k, v in sorted(lvc.items()))}).</p>
<div class="grid2">{fig(img_d, f"{pd}쪽 원본. 박스 색은 제목 단계입니다 (<span class='o'>H2 절</span> · <span class='b'>H3</span> · <span class='g'>H4</span> · <span class='p'>H5</span>)")}
<div><h4>이 쪽의 제목 구조 (우리 결과)</h4>{tree}
<div class="note">한 쪽 안에서도 단계가 여러 번 바뀝니다. 청크를 쪽이나 글자 수로 자르면, 청크만 보고는 <b>어느 계통의 어느 항목인지</b> 알 수 없게 됩니다.</div></div></div>""",
    "잘린 청크에 '구성', '목적' 같은 말만 남으면 다른 계통 청크와 구분되지 않습니다.",
    "제목 구조를 찾아 청크 앞에 '[위치: 장 > 절 > 항]'을 붙인 지식베이스(H9)를 만들었습니다. 검색 점수는 쪽 단위와 같았습니다(98/108). 청킹 기준은 Day 2에 확정합니다.", "진행 중"))

# ---------------- E. repeated similar content ----------------
e1 = boxes(85, "65개|전강도"); e2 = boxes(97, "73|전강도")
img_e1 = render(85, [(l, GREEN, "정답 85쪽") for l in e1], crop=span(e1, 40), width=560)
img_e2 = render(97, [(l, RED, "답변이 가져온 97쪽") for l in e2], crop=span(e2, 40), width=560)
sections.append(("E", "비슷한 내용이 계통마다 반복", "검색", f"""
<p class="lead">계통마다 <b>'목적 · 구성 · 운전'</b>이 같은 형식으로 나오고, 비슷한 낱말과 수치가 여러 쪽에 흩어져 있습니다. <b>그럴듯하지만 다른 내용</b>이 검색 1위로 올라오는 가장 흔한 원인입니다.</p>
<div class="callout">실제 오답 #63 — 질문 "전강도 제어봉 집합체는 몇 개야?" → 정답 <b>65개</b>(85쪽). 답변은 <b>73개</b>였고, 97쪽의 '제어봉 집합체 전체' 문장을 가져왔습니다.</div>
<div class="grid2">{fig(img_e1, "85쪽 — 정답 근거 (전강도 제어봉 집합체 65개)")}{fig(img_e2, "97쪽 — 답변이 잘못 가져온 근거 (제어봉 집합체 총 73개)")}</div>""",
    "검색은 '제어봉 집합체'라는 같은 말에 반응합니다. '전강도'라는 한 단어 차이를 LLM과 검색이 놓치면 오답이 됩니다.",
    "청크에 위치(계통 이름) 붙이기, 메타데이터, 1~20위 진단(Day 1), Jev식 J1 판정(같은 대상인지 확인)으로 대응합니다.", "미해결"))

# ---------------- F. tables ----------------
t93 = boxes(93, "표2-9|표 2-9|C1|연료집합체"); tab = "\n".join(l for l in ours(93).split("\n") if l.startswith("|"))
_tl = ocr(93)["lines"]; _y0 = min(l["y_pt"] for l in _tl if re.search(r"표\s*2-9|장전", l["text"])); _y1 = max(l["y_pt"] for l in _tl if "177" in l["text"] and l["y_pt"] < 420)
_tab = [l for l in _tl if _y0 - 2 <= l["y_pt"] <= _y1 + 2]
img_f1 = render(93, [(span(_tab, 4), BLUE, "표 영역")], crop=(40, max(0, _y0 - 40), 555, _y1 + 60), width=560)
f66 = boxes(66, r"645|358\.3")
_c = span(f66, 60); img_f2 = render(66, [(l, ORANGE, "괄호 단위") for l in f66], crop=(max(0, _c[0] - 120), _c[1], min(595, _c[2] + 120), _c[3]), width=560)
sections.append(("F", "표가 많고 복잡함", "파싱·청킹", f"""
<p class="lead">표 제목 기준으로 <b>{len(captions_t)}개</b>의 표가 있고, 질문 128개 중 <b>{sum(1 for q in Q if q['type'] == 'table')}개</b>가 표 질문입니다. 병합 칸, 두 줄 제목, 괄호 단위가 섞여 있습니다.</p>
<div class="grid2">{fig(img_f1, "93쪽 원본 — [표2-9] 초기노심 연료집합체 장전 현황")}
<div><h4>우리 결과 (표 구조화)</h4>{code(tab, ["| C1 | 32 | 44 |"])}
<div class="note"><b>'수 량' 칸이 두 개</b>입니다. 원본에서 둘째 칸은 여러 행을 묶은 <b>병합 칸(합계 44)</b>인데, 행마다 44가 붙어 있어서 "C1형은 몇 개?"라는 질문에 <b>44</b>라고 답했습니다(오답 #41, 정답 32).</div></div></div>
<div class="grid2">{fig(img_f2, "66쪽 — '645(358.3)'처럼 한 칸에 두 단위 값이 함께 있음")}
<div class="note" style="align-self:center">괄호 밖의 값은 앞 단위(BTU/lb), 괄호 안의 값은 괄호 안 단위(kcal/kg)입니다. 단위를 잘못 고르면 숫자는 맞아 보여도 틀린 답이 됩니다. 이 규칙은 프롬프트 v6에 넣었습니다.</div></div>""",
    "표가 잘리거나 칸의 뜻(병합·단위)이 사라지면, 숫자는 찾아도 엉뚱한 값을 답합니다.",
    "격자선 검출 + 칸별 OCR로 표를 복원했습니다(TEDS 0.772 → 0.823). 표 1개는 청크 1개로 둡니다. 병합 칸 표시는 아직 완전하지 않습니다(#41).", "부분 해결"))

# ---------------- G. figures ----------------
g18 = boxes(18, r"1\s*-\s*6|그림") or boxes(18, r"원자로냉각재"); g46 = boxes(46, r"그림\s*1-4|원자로냉각재펌프")
sections.append(("G", f"그림 {n_fig}개 — 그림 안에 검색할 글자가 거의 없음", "청킹·검색", f"""
<p class="lead">그림은 사진이라 검색할 수 있는 글자가 <b>캡션(그림 제목)과 그림 안 낱말 몇 개</b>뿐입니다. 같은 대상의 그림이 여러 장인 경우도 있습니다.</p>
<div class="grid2">{fig(render(18, [((205, 702, 372, 720), PURPLE, "캡션")], width=520), "18쪽 [그림 1-6] 원자로냉각재펌프. <span class='p'>보라 박스</span>는 캡션(그림 제목) — 캡션은 kordoc OCR에서 가져와 그림에 붙임")}{fig(render(46, [(l, PURPLE, "캡션") for l in g46[:2]], width=520), "46쪽 [그림 1-4] 원자로냉각재펌프 — 같은 대상의 다른 그림")}</div>
<div class="grid2"><div><h4>우리 결과 (그림 청크)</h4>{code(next((l for l in ours(18).split(chr(10)) if '그림]' in l), ''))}</div>
<div class="note" style="align-self:center">원자로냉각재펌프 그림이 18쪽과 46쪽에 두 장 있습니다. "그림 보여줘"라는 질문에 어느 그림을 줄지 정해야 합니다. 남은 그림 오답 3건(#84·#89·#93)이 모두 이 유형입니다.</div></div>""",
    "캡션이 잘못 읽히거나 빠지면 그 그림은 검색되지 않습니다. 비슷한 그림이 여러 장이면 엉뚱한 그림이 붙습니다.",
    "그림 52개를 잘라 캡션과 그림 안 글자를 붙였습니다(그림 질문 정답 0/19 → 17/19). 캡션 번호 오류는 자동 점검으로 고쳤습니다(#57·#58).", "대부분 해결"))

# ---------------- H. useless pages ----------------
thumbs = [(1, "표지"), (5, "목차"), (6, "빈 색지"), (7, "목차"), (8, "빈 색지"), (34, "빈 색지"), (35, "목차"), (36, "빈 색지")]
th = "".join(f'<figure class="thumb"><img src="{render(n, zoom=0.6)}"><figcaption>{n}쪽 · {c}</figcaption></figure>' for n, c in thumbs)
toc_l = boxes(5, r"…|\.{3,}|\d+\s*$")[:4]
sections.append(("H", "쓸모없는 쪽이 섞여 있음", "청킹", f"""
<p class="lead">표지, 판권, 목차, 빈 색지, [핵심요약]처럼 <b>답의 근거가 되지 않는 쪽</b>이 있습니다. 특히 목차는 계통 이름이 잔뜩 모여 있어서 키워드 검색 상위에 끼어듭니다.</p>
<div class="thumbs">{th}</div>
<div class="grid2">{fig(render(5, [(l, ORANGE, "") for l in toc_l], crop=(60, 120, 535, 520), width=480), "5쪽 목차 — 계통 이름이 모여 있어 키워드가 많이 겹침")}
<div class="note" style="align-self:center">목차 청크는 '원자로냉각재계통', '가압기' 같은 낱말을 한꺼번에 담고 있습니다. 그래서 여러 질문에서 검색 순위가 올라가 <b>진짜 근거의 자리를 차지</b>할 수 있습니다.</div></div>""",
    "LLM에 넘기는 4개 중 하나를 목차나 빈 쪽이 차지하면 진짜 근거가 빠집니다.",
    "아직 지식베이스에 포함되어 있습니다. Day 2 청크 정비에서 제외하고, [핵심요약]은 '요약' 종류로 표시합니다.", "미해결"))

# ---------------- I / J / K ----------------
sections.append(("I", "보안 문서 · 오프라인 · 작은 GPU", "운영", """
<p class="lead">문서가 PC 밖으로 나가면 안 됩니다. 그래서 모든 모델이 <b>인터넷 없이</b> 이 PC에서 돌아야 합니다.</p>
<div class="kgrid small"><div class="k"><div class="kl">GPU</div><div class="kv">RTX 4060</div><div class="ks">8GB</div></div>
<div class="k"><div class="kl">답변·판정 LLM</div><div class="kv">gemma3n</div><div class="ks">e4b, 로컬 Ollama</div></div>
<div class="k"><div class="kl">외부 API</div><div class="kv">0</div><div class="ks">파서·판정 모두 로컬</div></div>
<div class="k"><div class="kl">답변 시간</div><div class="kv">2.8초</div><div class="ks">중앙값 (판정 없음)</div></div></div>""",
    "LLM이 작아서 엉뚱한 근거를 받으면 그대로 틀린 답을 씁니다. 그래서 검색 정확도가 더 중요합니다. 외부 서비스(예: Jev, Upstage)는 쓸 수 없습니다.",
    "전체 오프라인 구성으로 갑니다. 판정은 gemma3n이 Jev 역할을 대신합니다. 응답 시간 기준은 20초입니다.", "설계 확정"))
sections.append(("J", "문서가 늘어날 예정 (2·3권)", "확장", """
<p class="lead">지금은 1권(106쪽, 청크 178개)뿐이지만 2·3권이 추가되면 <b>비슷한 내용(E)이 몇 배로</b> 늘어납니다.</p>
<div class="note">영상에서도 "문서가 늘면 검색 품질이 급격히 떨어진다"고 합니다. 권·장·절 메타데이터 필터와 질문 분류가 이때 필요해집니다. <b>1권 개발·검수가 끝난 뒤</b> 진행합니다.</div>""",
    "1권에서 잘 되던 질문이, 2권의 비슷한 계통 설명 때문에 틀릴 수 있습니다.",
    "청크마다 권·장·절·쪽·종류·보안등급 칸을 미리 둡니다. 2권을 넣어도 1권 점수가 유지되는지로 검증합니다.", "나중에"))
tc = Counter(q["type"] for q in Q); tn = {"body": "본문", "table": "표", "figure": "그림", "unanswerable": "답 없음", "ambiguous": "모호한 질문"}
mx = max(tc.values())
bars = "".join(f"<div class='bar'><span class='bl'>{tn[k]}</span><span class='bt'><span style='width:{v / mx * 100:.0f}%'></span></span><span class='bv'>{v}</span></div>" for k, v in tc.most_common())
sc = Counter((q.get("style") or "기타").replace("-", "기타") for q in Q if q["type"] == "body")
sections.append(("K", "질문 유형이 정해져 있음 (신입 교육용)", "평가", f"""
<p class="lead">질문은 주로 정의, 수치, 구성, 그림 보기입니다. 영어 질문도 섞여 있습니다. 시험용 질문 {len(Q)}개의 구성은 다음과 같습니다.</p>
<div class="grid2"><div>{bars}</div><div><h4>본문 질문의 성격</h4>{"".join(f"<span class='chip'>{E(k)} {v}</span>" for k, v in sc.most_common(8))}
<div class="note">영어 질문: {sum(1 for q in Q if re.match(r"[A-Za-z]", q["question"]))}개 — 문서는 한글이라 영어 질문은 검색이 더 어렵습니다(#72·#82·#93).</div></div></div>""",
    "유형마다 필요한 청크가 다릅니다. 수치는 표, 그림 요청은 캡션, 답 없음은 거절이 필요합니다. 한 가지 설정으로 모든 유형을 맞추기 어렵습니다.",
    "유형별 점수를 따로 봅니다. Jev식 판정(J2 충분성)으로 '답 없음' 질문의 거절을 개선합니다.", "진행 중"))

# ---------------- page ----------------
STAT = {"해결(검수 완료)": "ok", "해결": "ok", "해결(1권)": "ok", "대부분 해결": "ok", "부분 해결": "mid", "진행 중": "mid", "설계 확정": "mid", "미해결": "bad", "나중에": "na"}
kpis = [("스캔 쪽수", "106", f"글자 레이어 {textlayer}쪽"), ("오독 교정", f"{sum(fixes.values())}곳", "10종"), ("108문항 정답", "63 → 95", "kordoc만 → 조합 파싱"),
        ("약어 쌍", f"{len(AF.ABBR)}개", f"검수 후 (자동 {len(AF.ABBR_AUTO)})"), ("제목", f"{len(heads)}개", "6단계"), ("표 / 그림", f"{len(captions_t)} / {n_fig}", "표 제목·그림 기준"),
        ("시험 질문", f"{len(Q)}개", "현재 정답 116")]
kp = "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in kpis)
summary = "".join(f"<tr><td><a href='#s{k}'><b>{k}</b></a></td><td><a href='#s{k}'>{E(t)}</a></td><td>{a}</td><td><span class='st {STAT[s]}'>{s}</span></td></tr>" for k, t, a, _, _, _, s in sections)
nav = "".join(f"<a href='#s{k}'><b>{k}</b> {E(t.split(' — ')[0].split(' (')[0])}</a>" for k, t, *_ in sections)
body = "".join(f"""<section id="s{k}"><div class="sh"><span class="badge">{k}</span><h2>{E(t)}</h2><span class="area">{a}</span><span class="st {STAT[s]}">{s}</span></div>
{c}<div class="impact"><div><h5>RAG에 주는 영향</h5><p>{imp}</p></div><div><h5>우리 대응 · 상태</h5><p>{resp}</p></div></div></section>""" for k, t, a, c, imp, resp, s in sections)
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>문서 특성 진단</title><style>
:root{{--bg:#f7f8fa;--card:#fff;--ink:#1f2937;--sub:#6b7280;--line:#e5e7eb;--acc:#2563eb;--soft:#eff4ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 "Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif}}
.wrap{{display:grid;grid-template-columns:230px 1fr;min-height:100vh}}
nav{{position:sticky;top:0;height:100vh;overflow:auto;background:#fff;border-right:1px solid var(--line);padding:22px 14px}}
nav .logo{{font-weight:700;font-size:16px;margin:0 6px 14px}}nav a{{display:block;padding:7px 10px;border-radius:8px;color:var(--ink);text-decoration:none;font-size:14px}}
nav a:hover{{background:var(--soft)}}nav a b{{display:inline-block;width:20px;color:var(--acc)}}
main{{padding:34px 44px 80px;max-width:1240px}}h1{{font-size:26px;margin:0 0 4px}}.subt{{color:var(--sub);margin:0 0 24px}}
.kgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;margin:0 0 26px}}.kgrid.small{{margin:14px 0}}
.k{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}.kl{{font-size:12.5px;color:var(--sub)}}.kv{{font-size:24px;font-weight:700;margin:2px 0}}.ks{{font-size:12px;color:var(--sub)}}
section{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:24px 28px;margin:0 0 22px;scroll-margin-top:16px}}
.sh{{display:flex;align-items:center;gap:12px;margin-bottom:6px;flex-wrap:wrap}}.sh h2{{font-size:19px;margin:0;flex:1}}
.badge{{width:34px;height:34px;border-radius:9px;background:var(--acc);color:#fff;display:grid;place-items:center;font-weight:700}}
.area{{font-size:12px;color:var(--sub);border:1px solid var(--line);border-radius:99px;padding:2px 10px}}
.st{{font-size:12px;border-radius:99px;padding:2px 10px;font-weight:600}}.st.ok{{background:#dcfce7;color:#166534}}.st.mid{{background:#fef3c7;color:#92400e}}.st.bad{{background:#fee2e2;color:#991b1b}}.st.na{{background:#f3f4f6;color:#4b5563}}
.lead{{font-size:15.5px;margin:6px 0 14px}}h4{{font-size:14px;margin:10px 0 6px;color:#374151}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:12px 0}}
figure{{margin:0}}figure img{{width:100%;border:1px solid var(--line);border-radius:10px;display:block}}figcaption{{font-size:12.5px;color:var(--sub);margin-top:6px}}
.code{{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:10px 12px;font:12.5px/1.6 Consolas,"D2Coding",monospace;white-space:pre-wrap;word-break:break-all;margin:0;max-height:330px;overflow:auto}}
mark{{background:#fde68a;border-radius:3px;padding:0 1px}}
.note{{background:var(--soft);border-radius:10px;padding:10px 14px;font-size:13.5px;margin-top:10px}}
.callout{{border-left:4px solid #dc2626;background:#fef2f2;border-radius:6px;padding:10px 14px;margin:8px 0 12px;font-size:14px}}
.impact{{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px;border-top:1px dashed var(--line);padding-top:14px}}
.impact h5{{margin:0 0 4px;font-size:13px;color:var(--acc)}}.impact p{{margin:0;font-size:14px}}
table.t,table.sum{{border-collapse:collapse;width:100%;font-size:13.5px}}table.t td,table.t th,table.sum td,table.sum th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}}
table.sum a{{color:var(--ink);text-decoration:none}}.num{{text-align:right}}tr.bad td{{color:#9ca3af}}
.tree{{font-size:13.5px;padding:3px 0}}.tree .lv{{display:inline-block;font-size:11px;background:#eef2ff;color:#3730a3;border-radius:5px;padding:0 6px;margin-right:8px}}
.tree.l2{{padding-left:0}}.tree.l3{{padding-left:16px}}.tree.l4{{padding-left:32px}}.tree.l5{{padding-left:48px}}.tree.l6{{padding-left:64px}}
.thumbs{{display:grid;grid-template-columns:repeat(8,1fr);gap:10px;margin:10px 0}}.thumb figcaption{{text-align:center}}
.bar{{display:grid;grid-template-columns:90px 1fr 40px;gap:10px;align-items:center;margin:6px 0;font-size:13.5px}}.bt{{background:#f1f5f9;border-radius:6px;height:14px;overflow:hidden}}.bt span{{display:block;height:100%;background:var(--acc);border-radius:6px}}.bv{{text-align:right;font-weight:600}}
.tag{{white-space:nowrap;font-size:11.5px;border-radius:6px;padding:1px 7px;background:#dcfce7;color:#166534}}.tag.fix{{background:#dbeafe;color:#1e40af}}.tag.bad{{background:#fee2e2;color:#991b1b}}tr.fix td{{background:#f8fbff}}table.abbr td.why{{font-size:12.5px;color:var(--sub)}}
.steps{{display:grid;grid-template-columns:1fr 1fr;gap:8px 18px;margin:6px 0 14px}}.step{{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--line);border-radius:10px;padding:9px 12px}}.sn{{min-width:26px;height:26px;border-radius:50%;background:var(--acc);color:#fff;display:grid;place-items:center;font-weight:700;font-size:13px}}.stt{{font-weight:600;font-size:14px}}.tool{{font-weight:400;font-size:12px;color:var(--sub);background:#f1f5f9;border-radius:6px;padding:1px 7px;margin-left:4px}}.sd{{font-size:13px;color:#374151}}.before{{color:#9ca3af;font-size:18px}}.after{{color:#16a34a}}
.chip{{display:inline-block;background:#f1f5f9;border-radius:99px;padding:2px 10px;margin:3px;font-size:12.5px}}
details summary{{cursor:pointer;color:var(--acc);font-size:13.5px;margin-top:8px}}
.g{{color:#16a34a;font-weight:600}}.r{{color:#dc2626;font-weight:600}}.b{{color:#2563eb;font-weight:600}}.o{{color:#ea580c;font-weight:600}}.p{{color:#7c3aed;font-weight:600}}
@media(max-width:900px){{.wrap{{grid-template-columns:1fr}}nav{{position:static;height:auto}}main{{padding:18px 16px}}.grid2,.impact{{grid-template-columns:1fr}}.thumbs{{grid-template-columns:repeat(4,1fr)}}}}
</style></head><body><div class="wrap"><nav><div class="logo">문서 특성 진단</div><a href="#top"><b>·</b> 요약</a>{nav}</nav>
<main id="top"><h1>문서 특성 진단 — 원자력계통기초 I</h1>
<p class="subt">스캔 PDF 106쪽 · 실제 스캔본에 문제 위치를 표시하고 우리 파싱 결과와 함께 보여 줍니다 · 기획서 2장(A~K) 기준 · 2026-11-30</p>
<div class="kgrid">{kp}</div>
<section><div class="sh"><h2>한눈에 보기</h2></div>
<p class="lead">가장 큰 위험은 <b>E(비슷한 내용 반복)와 D(깊은 번호 체계)가 겹치는 경우</b>입니다. 이때 "그럴듯하지만 다른 계통"의 청크가 1위로 올라옵니다. 파싱 쪽(A·B·F·G)은 대부분 해결했습니다.</p>
<table class="sum"><tr><th></th><th>특성</th><th>영향 단계</th><th>상태</th></tr>{summary}</table></section>
{body}
<p class="subt">박스 위치는 우리 OCR(RapidOCR)의 줄 좌표에서 가져왔습니다. 모든 처리는 이 PC 안에서만 했습니다.</p></main></div></body></html>"""
open(OUT, "w", encoding="utf-8").write(page)
__import__("os").makedirs(VAULT, exist_ok=True); shutil.copy(OUT, VAULT)
print("saved", OUT, round(len(page) / 1e6, 1), "MB")
