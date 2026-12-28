"""Document-characteristics diagnosis page (plan section 2, A~K): every characteristic shown on the real scan with marked boxes,
next to our parse result, with the numbers behind it. New standalone HTML (images embedded), offline, no external resources.
Boxes come from the cached RapidOCR line boxes (pipeline.sqlite, page points); pages rendered with PyMuPDF.
Output C:\\lyn\\dify-lab\\report\\문서특성진단.html (+ copy into the Obsidian vault)."""
import os, base64, io, json, re, shutil, sqlite3, sys, html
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

# ---------------- shared: method steps + result cards ----------------
def msteps(items, plan=False):
    return "<div class='steps'>" + "".join(f"<div class='step{' plan' if plan else ''}'><div class='sn'>{i + 1}</div><div><div class='stt'>{E(b)} <span class='tool'>{E(c)}</span></div><div class='sd'>{d}</div></div></div>" for i, (b, c, d) in enumerate(items)) + "</div>"


def mcards(items):
    out = ""
    for a, b, c, d in items:
        v = f"<span class='before'>{b}</span> → <span class='after'>{c}</span>" if b else f"<span class='after'>{c}</span>"
        out += f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{v}</div><div class='ks'>{d}</div></div>"
    return f"<div class='kgrid'>{out}</div>"


G_ALL = json.load(open(f"{D}/qa_graded_gemma3n_e4b_H5v6fix_hyb.json", encoding="utf-8")); G_K = json.load(open(f"{D}/qa_graded_gemma3n_e4b_K1v2.json", encoding="utf-8"))


def acc(g, f):
    x = [r for r in g if f(r)]
    return f"{sum(r['ok'] for r in x)}/{len(x)}"


fde = json.load(open(f"{D}/fix_dict_eval.json", encoding="utf-8"))
hit = lambda k: sum(1 for x in fde[k] if x.get("rank"))
NL = chr(10)

# ---------------- B. misreads ----------------
DICT_SHOT = file_img(r"C:\lyn\dify-lab\report\img\ocr_fix_dict_shot.png", 900)
pb = 47; rxb = "|".join(map(re.escape, fixdict))
mb = boxes(pb, rxb) or boxes(pb, "펌프|헤드")
img_b = render(pb, [(l, GREEN, "교정 적용") for l in mb], crop=span(mb, 30), width=620)
_fixed_words = sorted(set(fixdict.values()))
after_b = [l for l in ours(pb).split(NL) if re.search("|".join(map(re.escape, _fixed_words)), l)][:6]
rows_b = "".join(f"<tr><td><code>{E(k)}</code></td><td>→</td><td><code>{E(v)}</code></td><td class='num'>{fixes.get(k, 0)}곳</td></tr>" for k, v in sorted(fixdict.items(), key=lambda kv: -fixes.get(kv[0], 0)))
_h4k = fde["교정 전(H4)|기존질문"]; _h5k = fde["교정 후(H5)|기존질문"]
steps_b = msteps([
    ("후보 자동 탐지", "Kiwi 형태소 분석기", "Kiwi가 모르는 낱말 중, 한 글자를 모양이 비슷한 글자로 바꾸면 <b>같은 문서에 나오는 낱말</b>이 되는 것을 찾음 (자모 거리 2 이하)"),
    ("원본 대조 확인", "사람 + 스캔 원본", "후보마다 원본 스캔을 보고 <b>OCR이 잘못 읽은 것만</b> 남김. 원본 자체 표기(패쇄, 잠귀진다 등)는 제외"),
    ("사전 파일로 저장", "ocr_fix_dict.json", "확인된 10종을 사전 파일에 저장 (아래 참고 이미지)"),
    ("파싱 결과에 자동 적용", "build_hybrid_kordoc.py", "파싱 결과를 만들 때 사전을 읽어 문서 전체를 한 번에 교정하고, 교정 위치를 기록"),
    ("효과 검증", "검색 시험 (교정 전 H4 vs 후 H5)", "펌프·헤드·밸브 질문 10개로 키워드 검색 순위를 비교하고, 기존 질문 41개가 나빠지지 않았는지 확인")])
cards_b = mcards([
    ("교정된 곳", "", f"{sum(fixes.values())}곳", f"10종, 1권 전체 (범프→펌프 {fixes.get('범프', 0)}곳)"),
    ("키워드 검색 상위 4위 안", f"{hit('교정 전(H4)|키워드')}/10", f"{hit('교정 후(H5)|키워드')}/10", "펌프·헤드·밸브 질문 10개"),
    ("기존 질문 검색 (회귀)", f"{_h4k['hit4']}/{_h4k['n']}", f"{_h5k['hit4']}/{_h5k['n']}", "다른 질문은 나빠지지 않음"),
    ("남은 오독", f"{sum(fixes.values())}곳", "0곳", "사전에 있는 10종 기준")])
sections.append(("B", "반복되는 오독 — 교정 사전으로 해결", "파싱", f"""
<p class="lead">스캔 OCR은 비슷하게 생긴 글자를 <b>같은 방식으로 반복해서</b> 바꿔 읽습니다(예: 펌프 ↔ 범프). 그래서 낱말 하나씩 고치지 않고, <b>문서 전체에 한 번에 적용하는 교정 사전</b>을 직접 만들었습니다.</p>
<h4>적용한 방법론</h4>{steps_b}
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(img_b, f"{pb}쪽 원본 — <span class='g'>초록 박스</span>는 교정 사전이 적용된 줄 (원본 인쇄: '펌프')")}
<div><h4>교정 적용 후 파싱 결과</h4>{code(NL.join(after_b), _fixed_words)}</div></div>
<h4>교정 사전</h4><div class="grid2"><table class="t"><tr><th>OCR이 읽은 글자</th><th></th><th>원본</th><th>적용 수</th></tr>{rows_b}</table>
<div>{fig(DICT_SHOT, "참고 이미지 — 실제 교정 사전 파일 <code>data/hansu/ocr_fix_dict.json</code> (2026-11-27 직접 제작)")}</div></div>
<h4>결과</h4>{cards_b}""",
    "검색어('펌프')와 문서 표기가 다르면 키워드 검색이 그 문장을 찾지 못합니다. 약어·전문용어가 많은 문서일수록 키워드 검색 의존도가 높습니다.",
    "1권 완료(#59). 2·3권은 같은 방법(Kiwi 후보 탐지 → 원본 대조)으로 새 오독을 찾아 사전에 추가합니다.", "해결(1권)"))

# ---------------- human review records (tables + terms): before -> after ----------------
def md_rows(s):
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in s.strip().split(NL) if l.startswith("|") and not re.match(r"^\|\s*-", l)]


def table_html(rows, other=None):
    """rows -> html table; cells that differ from `other` at the same position are highlighted"""
    if not rows: return ""
    out = ""
    for i, r in enumerate(rows):
        tag = "th" if i == 0 else "td"; cells = ""
        for j, c in enumerate(r):
            ch = other is not None and (i >= len(other) or j >= len(other[i]) or other[i][j] != c)
            cells += f"<{tag} class='{'chg' if ch else ''}'>{E(c)}</{tag}>"
        out += f"<tr>{cells}</tr>"
    return f"<table class='pt'>{out}</table>"


def table_crop(n):
    d = json.load(open(f"{D}/docling_layout/p{n:03d}.json", encoding="utf-8")); H = d["page"]["height"]
    if not d["tables"]: return render(n, width=520)
    b = d["tables"][0]["bbox"]
    return render(n, crop=(max(0, b["l"] - 12), max(0, H - b["t"] - 40), min(595, b["r"] + 12), min(842, H - b["b"] + 12)), width=520)


OVR = f"{D}/table_overrides"
_tlog = json.load(open(f"{OVR}/review_log.json", encoding="utf-8")) if os.path.exists(f"{OVR}/review_log.json") else []
human_f = ""
for rec in sorted(_tlog, key=lambda x: x["page"]):
    n = rec["page"]; auto_p = f"{OVR}/auto/p{n:03d}.md"; hum_p = f"{OVR}/p{n:03d}.md"
    if not os.path.exists(hum_p): continue
    A = md_rows(open(auto_p, encoding="utf-8").read()) if os.path.exists(auto_p) else []
    Hh = md_rows(open(hum_p, encoding="utf-8").read())
    nchg = sum(1 for i, r in enumerate(Hh) for j, c in enumerate(r) if i >= len(A) or j >= len(A[i]) or A[i][j] != c)
    badge = f"<span class='st mid'>{nchg}칸 수정</span>" if nchg else "<span class='st ok'>변경 없음 (확인 완료)</span>"
    human_f += f"""<div class='rev'><div class='revh'><b>{E(rec.get('title', f'{n}쪽 표'))}</b> {badge}<span class='revd'>검수자: {E(rec.get('reviewer', '사용자'))} · {E(rec['at'][:16].replace('T', ' '))}</span></div>
<div class='rev3'>{fig(table_crop(n), "원본 스캔")}<div><h5>자동 파싱</h5>{table_html(A)}</div><div><h5>사람 검수본 <span class='chgk'>바뀐 칸</span></h5>{table_html(Hh, A)}</div></div>
{('<div class="note"><b>검수 메모:</b> ' + E(rec['memo']) + '</div>') if rec.get('memo') else ''}</div>"""
_n_rev = len([1 for rec in _tlog if os.path.exists(f"{OVR}/p{rec['page']:03d}.md")])
human_f = "<h4>사람 검수 기록 — 자동 파싱 → 사람 검수본</h4>" + (human_f or "<div class='note'>아직 검수 완료된 표가 없습니다. Obsidian '2026-11-30 표 검수' 폴더에서 표를 고치고 '검수: 완료'로 바꾸면, 여기에 원본 · 자동 파싱 · 사람 검수본(바뀐 칸 표시)이 나란히 정리됩니다.</div>")

_tdj = json.load(open(f"{D}/term_dict.json", encoding="utf-8"))["terms"]
_rv = sorted([v for v in _tdj.values() if v.get("reviewed_at")], key=lambda v: v["reviewed_at"])
_rows_h = "".join(f"<tr><td><code>{E(v['en'])}</code></td><td>{E(v.get('ko_auto', ''))}</td><td><b>{E(v['ko']) if v['status'] != '제외' else '—'}</b></td><td><span class='tag {'bad' if v['status'] == '제외' else ('fix' if v.get('ko_auto') != v['ko'] else '')}'>{'제외' if v['status'] == '제외' else ('수정' if v.get('ko_auto') != v['ko'] else '확인')}</span></td><td class='why'>{E('; '.join(v.get('flags_auto') or []))}</td><td class='why'>{E(v.get('reviewer', '사용자'))}<br>{E(v['reviewed_at'][:16].replace('T', ' '))}</td></tr>" for v in _rv)
human_c = f"<h4>사람 검수 기록 — 용어 사전 ({len(_rv)}개)</h4>" + (f"<details><summary>검수한 용어 {len(_rv)}개 보기 (자동 추출 → 검수 후)</summary><table class='t abbr'><tr><th>영문</th><th>자동 추출</th><th>검수 후</th><th>처리</th><th>자동 추출 때 경고</th><th>검수자 · 시각</th></tr>{_rows_h}</table></details>" if _rv else "<div class='note'>아직 검수한 용어가 없습니다. Obsidian '2026-11-30 용어 사전 검수' 노트에서 확인 칸에 OK/제외를 적으면, 여기에 자동 추출 → 검수 후가 정리됩니다.</div>")

# ---------------- C. abbreviations ----------------
best = None
for ab, full in AF.ABBR_AUTO.items():
    for n in range(9, 107):
        bx = boxes(n, rf"\({re.escape(ab)}\)")
        if bx and (best is None or len(bx) > len(best[2])): best = (ab, n, bx)
abx, pc, bxc = best
allab = [(ab, n, l) for ab in AF.ABBR_AUTO for n in [pc] for l in boxes(n, rf"\({re.escape(ab)}\)")]
_c = span([l for _, _, l in allab], 40); img_c = render(pc, [(l, BLUE, ab) for ab, n, l in allab], crop=(40, max(0, _c[1] - 60), 555, min(842, _c[3] + 60)), width=600)
_rdt = next(((n, boxes(n, r"\(RDT\)")) for n in range(9, 107) if boxes(n, r"\(RDT\)")), None)
img_c2 = render(_rdt[0], [(l, GREEN, "RDT = 원자로냉각재배수탱크") for l in _rdt[1]], crop=(40, max(0, span(_rdt[1])[1] - 50), 555, min(842, span(_rdt[1])[3] + 50)), width=600) if _rdt else ""
ACT = {"ok": ("그대로", ""), "fix": ("교정", "fix"), "drop": ("제외", "bad")}
rows_c = ""
for k, auto in AF.ABBR_AUTO.items():
    r = AF.ABBR_REVIEW.get(k, {"action": "ok"}); lab, cls = ACT[r["action"]]
    after = r["to"] if r["action"] == "fix" else ("—" if r["action"] == "drop" else auto)
    rows_c += f"<tr class='{cls}'><td><code>{E(k)}</code></td><td>{E(auto)}</td><td><b>{E(after)}</b></td><td><span class='tag {cls}'>{lab}</span></td><td class='why'>{E(r.get('why', ''))}</td></tr>"
n_fix = sum(1 for v in AF.ABBR_REVIEW.values() if v["action"] == "fix"); n_drop = sum(1 for v in AF.ABBR_REVIEW.values() if v["action"] == "drop")
_abrx = re.compile(r"(?<![A-Za-z])(" + "|".join(AF.ABBR) + r")(?![A-Za-z])")
abq = lambda r: _abrx.search(r["question"])
qa = [q["question"] for q in Q if abq(q)]
qx = NL.join(f"{q}  →  {AF.expand_query(q)[len(q):].strip()}" for q in qa[:6])
steps_c = msteps([
    ("약어 쌍 자동 추출", "정규식 + 빈도 점수", "'한글(약어)' 패턴을 찾고, 문서에 자주 나오는 가장 긴 이름을 한글 이름으로 고름"),
    ("원본 대조 검수", "abbr_review.json", f"{len(AF.ABBR_AUTO)}쌍을 원본 문맥과 대조해 {n_fix}쌍 교정, {n_drop}쌍 제외 (띄어쓰기로 잘린 이름, 재료 규격 번호, OCR 오독)"),
    ("질문 확장", "answer_fixes.expand_query", "질문 속 약어 뒤에 한글 이름을 붙여 검색 (예: 'RCP 몇 단?' → '+ 원자로냉각재펌프'). 조사가 붙은 약어('RCS가')도 처리"),
    ("용어 사전으로 확장", "build_term_dict.py · term_dict.json", "약어뿐 아니라 문서의 모든 '한글(영문)' 쌍(가압기(Pressurizer), 저온관(Cold Leg) …)을 모은 용어 사전. 조사가 붙은 낱말은 Kiwi로 다듬고, 불확실한 쌍은 사람이 Obsidian에서 검수"),
    ("영어 질문 확장", "answer_fixes.expand_query", "영어 질문 속 용어에 한글 용어를 붙여 한글 문서에서 찾게 함 (예: 'pressurizer' → '+ 가압기')"),
    ("하이브리드 검색", "벡터 + 키워드", "확장된 질문을 벡터 검색과 키워드 검색에 함께 넣음")])
_td = json.load(open(f"{D}/term_dict.json", encoding="utf-8"))
_td_flag = sum(1 for v in _td["terms"].values() if v["flags"] and v["status"] == "자동")
cards_c = mcards([("약어 사전", f"{len(AF.ABBR_AUTO)}쌍", f"{len(AF.ABBR)}쌍", f"검수: 교정 {n_fix} · 제외 {n_drop}"),
                  ("용어 사전 (한글·영문)", f"{len(AF.ABBR_AUTO)}쌍", f"{_td['n_total']}쌍", f"지금 사용 {_td['n_used']} · 검수 대기 {_td_flag}"),
                  ("약어 질문 정답", acc(G_K, abq), acc(G_ALL, abq), "kordoc만(v2) → 현재 최선 (#63)")])
fig_c2 = fig(img_c2, f"{_rdt[0]}쪽 원본 — 검수로 'RDT = 원자로냉각재배수탱크'로 확정 (띄어쓰기 때문에 자동 추출은 '수탱크')") if _rdt else ""
sections.append(("C", "약어·전문용어 — 용어 사전 + 질문 확장", "검색", f"""
<p class="lead">문서는 '한글 이름(약어)' 형태로 약어를 정의합니다. 사용자는 약어로 묻는 경우가 많아서, <b>문서에서 약어 사전을 뽑아 질문을 한글 이름까지 넓혀 검색</b>하도록 했습니다.</p>
<h4>적용한 방법론</h4>{steps_c}
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(img_c, f"{pc}쪽 원본 — <span class='b'>파란 박스</span>는 자동으로 추출한 '한글(약어)' 쌍")}{fig_c2}</div>
<div class="grid2"><div><h4>질문 확장 결과 (약어 질문 {len(qa)}개 중 일부)</h4>{code(qx)}</div>
<div><h4>결과</h4>{cards_c}</div></div>
<details><summary>약어 검수표 {len(AF.ABBR_AUTO)}쌍 보기 (자동 추출 → 검수 후, 근거)</summary><table class="t abbr"><tr><th>약어</th><th>자동 추출</th><th>검수 후</th><th>처리</th><th>근거 (원본 문맥)</th></tr>{rows_c}</table></details>
{human_c}""",
    "벡터 검색은 약어와 한글 이름을 같은 것으로 보지 못할 때가 있고, 키워드 검색은 표기가 다르면 놓칩니다. 잘못된 이름으로 넓히면 엉뚱한 청크를 찾습니다.",
    "검수된 사전을 적용 중입니다. 조사 처리 버그 수정과 사전 교정의 효과는 Day 1 재현 시험에서 다시 잽니다. 2·3권의 새 약어도 같은 방식으로 검수합니다.", "해결(검수 완료)"))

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
LBL = lambda h: {1: "제" + h["num"] + "장 ", 2: "제" + h["num"] + "절 ", 3: h["num"] + ". ", 4: h["num"] + ". ", 5: "(" + h["num"] + ") ", 6: "(" + h["num"] + ") "}[h["level"]]
tree = "".join(f"<div class='tree l{h['level']}'><span class='lv'>H{h['level']}</span>{E(LBL(h) + h['title'])}</div>" for h in hp)
_ch = [x for x in heads if x["level"] == 1 and x["page"] <= pd]
path_ex = " > ".join(LBL(h) + h["title"] for h in ([_ch[-1]] if _ch else []) + hp[:2])
lv_txt = ", ".join(f"H{k} {v}" for k, v in sorted(lvc.items()))
steps_d = msteps([
    ("번호 패턴 인식", "정규식 6단계", "제N장→H1, 제N절→H2, 1.→H3, 가.→H4, (1)→H5, (가)→H6"),
    ("본문과 제목 구분", "문장 끝·길이 규칙", "'…다.'로 끝나는 문장, 32자를 넘는 줄, 목차 줄, 앞 문장에서 이어지는 줄은 제목에서 제외"),
    ("순서 검사", "가→나→다 연속성", "'라.', '마.'처럼 다음 순서의 글자면 제목으로 인정 (이어진 문장과 구분)"),
    ("위치 경로 부착", "build_heading_md.py", f"청크마다 '[위치: 장 &gt; 절 &gt; 항]'을 붙임. 예: {E(path_ex)}"),
    ("Markdown 저장", "제목 구조 .md", "그림·표 포함 전체 파싱 결과를 제목(#~######)이 살아 있는 Markdown 한 파일로 저장")])
cards_d = mcards([("Markdown 제목(#)", "5개", f"{len(heads)}개", f"kordoc만 → 제목 구조 인식 ({lv_txt})"),
                  ("위치 경로가 붙은 청크", "0개", "273개", "제목 단위 지식베이스 H9"),
                  ("검색 정답률 @4", "98/108", "98/108", "쪽 단위(H5) vs 제목 단위(H9), 하이브리드 같은 조건 (#63)")])
sections.append(("D", "6단계 번호 체계 — 제목 구조 자동 인식", "청킹", f"""
<p class="lead">문서는 <b>제N장 &gt; 제N절 &gt; 1. &gt; 가. &gt; (1) &gt; (가)</b> 6단계 번호로 짜여 있습니다. 이 번호 체계를 그대로 읽어 <b>제목 구조(H1~H6)</b>를 만들고, 모든 청크에 '문서 속 위치'를 붙였습니다.</p>
<h4>적용한 방법론</h4>{steps_d}
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(img_d, f"{pd}쪽 원본 — 박스 색은 인식된 제목 단계 (<span class='o'>H2</span> · <span class='b'>H3</span> · <span class='g'>H4</span> · <span class='p'>H5</span>)")}
<div><h4>인식된 제목 구조</h4>{tree}</div></div>
<h4>결과</h4>{cards_d}""",
    "청크만 보고 어느 계통의 어느 항목인지 알 수 있어야, 계통마다 반복되는 '구성·목적·운전' 내용을 구분할 수 있습니다.",
    "제목 구조와 위치 경로는 완성했습니다. 검색 점수는 쪽 단위와 같아서, 청킹 기준(쪽 단위/제목 단위)은 Day 2에 1~20위 진단으로 확정합니다.", "진행 중"))

# ---------------- E. repeated similar content ----------------
e1 = boxes(85, "65개|전강도"); e2 = boxes(97, "73|전강도")
img_e1 = render(85, [(l, GREEN, "85쪽: 전강도 제어봉 집합체") for l in e1], crop=span(e1, 40), width=560)
img_e2 = render(97, [(l, ORANGE, "97쪽: 제어봉 집합체 전체") for l in e2], crop=span(e2, 40), width=560)
steps_e = msteps([
    ("하이브리드 검색", "벡터 + 키워드 + 리랭커", "벡터 검색과 키워드 검색을 함께 쓰고, bge-reranker-v2-m3로 다시 순위를 매김"),
    ("위치 경로 글자 붙이기 (시험)", "제목 단위 지식베이스 H9", "청크 맨 앞에 '[위치: 제2장 > 제3절 > 라. 원자로심]'을 <b>본문 글자로</b> 붙여 색인 (메타데이터가 아니라 청크 내용의 일부). 검색 98/108로 쪽 단위(H5)와 같아서, 현재 최선 설정(H5)에는 아직 넣지 않음"),
    ("위치 규칙 (프롬프트 v6)", "gemma3n 프롬프트", "청크에 '[위치: …]'가 있으면 질문 대상과 위치가 맞는 청크의 값을 쓰도록 지시 (H9에서만 효과)")])
plan_e = msteps([
    ("1~20위 진단", "검색 순위 화면", "같은 대상·다른 대상 청크가 몇 위에 오는지 직접 확인"),
    ("맥락 한 줄 붙이기", "Contextual Retrieval (로컬 LLM)", "청크마다 '어느 계통의 무엇에 대한 내용인지' 한 줄을 붙여 색인"),
    ("메타데이터 필터", "Qdrant payload (청크 단위)", "청크마다 권·장·절·쪽·종류를 <b>글자와 별도의 속성</b>으로 저장해 검색 범위를 좁힘 (자체 엔진에서 적용 예정)"),
    ("근거 판정 J1", "Jev식 판정 (gemma3n)", "'같은 대상인가'를 판정해 다른 대상의 청크를 제외")], plan=True)
cards_e = mcards([("하이브리드 검색 적용", "115/128", "116/128", "벡터만 → 하이브리드 (#63)"),
                  ("OCR 누락 문장 질문", "16/20", "19/20", "벡터만 → 하이브리드 (#63)"),
                  ("남은 같은-낱말 혼동 오답", "", "1건", "#63 — 다음 방법론으로 해결 예정")])
sections.append(("E", "계통마다 비슷한 내용 반복 — 검색 방식 + 위치 정보", "검색", f"""
<p class="lead">계통마다 '목적 · 구성 · 운전'이 같은 형식으로 나와서, <b>낱말은 비슷하지만 다른 대상</b>을 설명하는 문장이 여러 쪽에 있습니다. 이를 구분하도록 검색 방식과 위치 정보를 단계적으로 적용합니다.</p>
<div class="why-box"><h4>왜 이 단계가 필요한가</h4>
<p><b>E는 처리 단계가 아니라 우리 문서의 특성(약점)입니다.</b> 이 교재는 계통마다 <b>같은 틀</b>로 설명합니다.</p>
<div class="pattern"><span>원자로냉각재계통: 목적 → 구성 → 운전</span><span>화학 및 체적제어계통: 목적 → 구성 → 운전</span><span>정지냉각계통: 목적 → 구성 → 운전 …</span></div>
<p>그래서 <b>비슷한 단어와 숫자가 문서 곳곳에 반복</b>됩니다. RAG는 질문과 <b>단어가 비슷한 문장</b>을 찾아 답하기 때문에, 비슷한 문장이 여러 곳에 있으면 <b>엉뚱한 곳의 문장을 가져와 틀린 답</b>을 하게 됩니다.</p>
<table class="t"><tr><th>질문</th><td>"<b>전강도</b> 제어봉 집합체는 몇 개야?"</td></tr>
<tr><th>85쪽 (정답)</th><td>전강도 제어봉 집합체 <b>65개</b></td></tr>
<tr><th>97쪽 (비슷하지만 다른 내용)</th><td>제어봉 집합체 총 <b>73개</b> — 전강도 + 부분강을 합친 전체 개수</td></tr>
<tr><th>답변</th><td><span class="r">73개 (오답)</span> — '제어봉 집합체'라는 같은 단어에 끌려 97쪽을 가져옴</td></tr></table>
<p>사람은 '전강도' 한 단어 차이를 바로 알아채지만 검색은 놓치기 쉽습니다. 2·3권이 들어오면 비슷한 문장이 더 늘어나 이런 오답도 늘어납니다.</p>
<p><b>그래서 아래 방법들의 목적은 모두 같습니다: 비슷한 문장 중에서 질문이 묻는 '바로 그 대상'의 문장을 고르게 하는 것.</b></p>
<table class="t"><tr><th>방법</th><th>쉽게 말하면</th><th>상태</th></tr>
<tr><td>하이브리드 검색</td><td>뜻이 비슷한 문장 + 단어가 정확히 맞는 문장을 같이 찾기 ('전강도'까지 맞추기)</td><td>적용</td></tr>
<tr><td>위치 붙이기</td><td>문장마다 "제2장 &gt; 원자로 &gt; 제어봉 이야기"라는 꼬리표 달기</td><td>시험만 (H9)</td></tr>
<tr><td>메타데이터</td><td>그 꼬리표로 검색 범위를 좁히기</td><td>예정</td></tr>
<tr><td>J1 판정</td><td>가져온 문장이 질문과 <b>같은 대상</b>인지 마지막에 한 번 더 확인</td><td>예정</td></tr></table></div>
<h4>적용한 방법론</h4>{steps_e}
<h4>다음에 적용할 방법론 (Day 1~3)</h4>{plan_e}
<h4>구분해야 하는 예 (질문: "전강도 제어봉 집합체는 몇 개야?")</h4>
<div class="grid2">{fig(img_e1, "85쪽 — 전강도 제어봉 집합체 <b>65개</b> (질문의 대상)")}{fig(img_e2, "97쪽 — 제어봉 집합체 <b>전체 73개</b> (비슷하지만 다른 대상)")}</div>
<h4>결과</h4>{cards_e}""",
    "검색이 '제어봉 집합체' 같은 같은 낱말에 반응하면, 한 단어(전강도) 차이로 다른 대상의 값을 답하게 됩니다. 문서가 늘어날수록(J) 심해집니다.",
    "현재 최선 설정에 적용된 것은 하이브리드 검색뿐입니다. 위치 경로는 시험(H9)만 했고, 메타데이터는 아직 없습니다. 자체 엔진에서 위치 경로·메타데이터·맥락 붙이기·J1 판정을 적용하고 1~20위 진단으로 효과를 확인합니다.", "진행 중"))

# ---------------- F. tables ----------------
tab = NL.join(l for l in ours(93).split(NL) if l.startswith("|"))
_tl = ocr(93)["lines"]; _y0 = min(l["y_pt"] for l in _tl if re.search(r"표\s*2-9|장전", l["text"])); _y1 = max(l["y_pt"] for l in _tl if "177" in l["text"] and l["y_pt"] < 420)
_tab = [l for l in _tl if _y0 - 2 <= l["y_pt"] <= _y1 + 2]
img_f1 = render(93, [(span(_tab, 4), BLUE, "표: 격자선 + 칸별 OCR")], crop=(40, max(0, _y0 - 40), 555, _y1 + 60), width=560)
f66 = boxes(66, r"645|358\.3")
_c = span(f66, 60); img_f2 = render(66, [(l, ORANGE, "괄호 단위 규칙") for l in f66], crop=(max(0, _c[0] - 120), _c[1], min(595, _c[2] + 120), _c[3]), width=560)
tq = lambda r: r["type"] == "table"
steps_f = msteps([
    ("표 영역 찾기", "Docling 레이아웃", "쪽에서 표 영역만 잘라냄"),
    ("격자선 검출", "OpenCV", "가로·세로 선을 찾아 행과 열의 칸 경계를 만듦"),
    ("칸별 OCR", "RapidOCR", "칸마다 따로 글자를 읽어 칸 순서가 섞이지 않게 함"),
    ("빈 칸 '-' 복원 · 병합 제목 표시", "자체 규칙", "원본의 '-'를 되살리고, 같은 제목이 반복된 칸은 병합 칸으로 표시"),
    ("표 제목 붙이기 · 1표 1청크", "구조화 저장", "[표 2-9] 같은 제목을 표 바로 위에 붙이고, 표 하나를 청크 하나로 둠"),
    ("괄호 단위 규칙", "프롬프트 v6", "괄호 밖 = 앞 단위(BTU/lb), 괄호 안 = 괄호 안 단위(kcal/kg)"),
    ("자동 점검 경고", "table_review.py", "같은 제목 칸 반복(병합 칸 의심), 같은 값 반복(합계 칸 의심), 행마다 칸 수 다름, 빈 칸, 특수 문자를 표마다 표시"),
    ("사람 최종 검수", "Obsidian 표 노트", "표마다 원본 스캔과 파싱 결과를 나란히 보고 틀린 칸을 직접 고친 뒤 '검수: 완료'로 표시"),
    ("검수본 자동 반영", "table_overrides/ + build_hybrid_kordoc.py", "완료된 표를 검수본으로 저장. 파싱을 다시 돌려도 <b>사람이 고친 표가 우선</b> 적용되고, 누가 언제 무엇을 고쳤는지 기록")])
import os
_ovr = [f for f in os.listdir(f"{D}/table_overrides") if f.endswith(".md")] if os.path.isdir(f"{D}/table_overrides") else []
cards_f = mcards([("93쪽 표 TEDS (구조+글자)", f"{teds.get('kordoc gfm', 0.733):.3f}", f"{teds.get('우리 방식', 0.823):.3f}", "kordoc만 → 격자선 + 칸별 OCR"),
                  ("표 질문 정답", acc(G_K, tq), acc(G_ALL, tq), "kordoc만(v2) → 현재 최선"),
                  ("사람 검수 완료", "", f"{_n_rev}/11", "표 11개 중 검수본이 반영된 표 (병합 칸 문제 #41 포함)")])
sections.append(("F", "복잡한 표 — 격자선 + 칸별 OCR 복원 + 사람 최종 검수", "파싱·청킹", f"""
<p class="lead">표 제목 기준 <b>{len(captions_t)}개</b>의 표에 병합 칸, 두 줄 제목, '645(358.3)' 같은 괄호 단위가 있습니다. 표를 통째로 OCR하지 않고 <b>선을 찾아 칸을 나눈 뒤 칸마다 읽는 방식</b>으로 복원했습니다.</p>
<h4>적용한 방법론</h4>{steps_f}
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(img_f1, "93쪽 원본 — [표2-9] 초기노심 연료집합체 장전 현황")}
<div><h4>복원된 표 (Markdown)</h4>{code(tab)}</div></div>
<div class="grid2">{fig(img_f2, "66쪽 — 한 칸에 두 단위 값 '645(358.3)'")}
<div class="note" style="align-self:center"><b>괄호 단위 규칙</b>을 프롬프트에 넣어, 질문이 묻는 단위의 값을 고르게 했습니다. (예: 엔탈피를 kcal/kg로 물으면 358.3)</div></div>
<h4>결과</h4>{cards_f}
{human_f}""",
    "표가 잘리거나 칸의 뜻(병합·단위)이 사라지면, 숫자는 찾아도 다른 칸의 값을 답하게 됩니다.",
    ("자동 복원 후 사람이 최종 검수했습니다. 11개 표 모두 검수본이 파싱 결과에 반영되어, 다시 파싱해도 검수본이 우선 적용됩니다. 검수 화면: report/표검수.html" if _n_rev >= 11 else "자동 복원 후 사람이 최종 검수합니다. 검수 화면: report/표검수.html, 수정: Obsidian '2026-11-30 표 검수' 폴더."), ("해결(사람 검수 완료)" if _n_rev >= 11 else "사람 검수 중")))

# ---------------- G. figures ----------------
g46 = boxes(46, r"그림\s*1-4|원자로냉각재펌프")
fq = lambda r: r["type"] == "figure"
fig_chunk = next((l for l in ours(18).split(NL) if "그림]" in l), "")
steps_g = msteps([
    ("그림 영역 잘라내기", "Docling 레이아웃", f"쪽에서 그림 영역만 잘라 이미지 {n_fig}장으로 저장"),
    ("캡션 붙이기", "kordoc OCR + 번호 정규화", "그림 아래의 캡션을 찾아 '[그림 N-M] 이름' 형식으로 맞춤"),
    ("그림 안 글자", "RapidOCR", "그림 속 부품 이름(전동기, 커플링 …)을 함께 붙여 검색 단서로 씀"),
    ("캡션 자동 점검", "parse_qc.py", "캡션 번호 순서·형식이 이상한 곳을 찾아 고침"),
    ("그림 선택 · 링크 보정", "answer_fixes.fix_figure", "그림 질문이면 캡션이 질문과 가장 잘 맞는 그림 하나를 붙이고, 그림이 아닌 질문·거절 답변에는 붙이지 않음")])
cards_g = mcards([("그림 이미지", "0장", f"{n_fig}장", "답변에 그림을 붙일 수 있음"),
                  ("그림 이름 질문 정답 (캡션 교정)", "8/11", "10/11", "캡션 수정 전 → 후 (#58)"),
                  ("그림 질문 정답", acc(G_K, fq), "17/19", "kordoc만 → 현재 최선 (#62)"),
                  ("남은 과제", "", "3건", "같은 대상의 그림이 여러 장일 때 고르기 (#84·#89·#93)")])
sections.append(("G", f"그림 {n_fig}개 — 잘라내기 + 캡션 + 그림 선택", "청킹·검색", f"""
<p class="lead">그림은 이미지라 검색할 글자가 캡션과 그림 안 낱말 정도입니다. 그래서 <b>그림을 잘라 저장하고, 캡션과 그림 안 글자를 붙여 검색할 수 있게</b> 만들었습니다. 답변에는 실제 그림 이미지를 붙입니다.</p>
<h4>적용한 방법론</h4>{steps_g}
<h4>실제 쪽에 적용한 모습</h4>
<div class="grid2">{fig(render(18, [((205, 702, 372, 720), PURPLE, "캡션")], width=520), "18쪽 [그림 1-6] 원자로냉각재펌프 — 그림을 잘라 저장하고 <span class='p'>캡션</span>을 붙임")}{fig(render(46, [(l, PURPLE, "캡션") for l in g46[:2]], width=520), "46쪽 [그림 1-4] 원자로냉각재펌프 — 같은 대상의 다른 그림")}</div>
<h4>만들어진 그림 청크</h4>{code(fig_chunk)}
<h4>결과</h4>{cards_g}""",
    "캡션이 빠지거나 틀리면 그 그림은 검색되지 않습니다. 같은 대상의 그림이 여러 장이면 어떤 그림을 보여 줄지 정해야 합니다.",
    "그림 처리는 완료했습니다. 같은 대상의 그림이 여러 장일 때 고르는 규칙이 남았습니다.", "대부분 해결"))

# ---------------- H. useless pages ----------------
thumbs = [(1, "표지"), (5, "목차"), (6, "빈 색지"), (7, "목차"), (8, "빈 색지"), (34, "빈 색지"), (35, "목차"), (36, "빈 색지")]
th = "".join(f'<figure class="thumb"><img src="{render(n, zoom=0.6)}"><figcaption>{n}쪽 · {c}</figcaption></figure>' for n, c in thumbs)
plan_h = msteps([
    ("쪽 종류 자동 분류", "자동 품질 점검 결과 + 규칙", "글자 수·목차 패턴(…·쪽 번호)·색지 여부로 표지/목차/빈 쪽을 표시"),
    ("지식베이스에서 제외", "적재 단계", "표지·판권·목차·빈 쪽은 청크로 만들지 않음"),
    ("요약 표시", "메타데이터 '종류=요약'", "[핵심요약]은 지우지 않고 종류를 표시해 검색 순위에서 구분"),
    ("효과 확인", "1~20위 진단", "목차·빈 쪽 청크가 상위 20위에서 사라지는지, 검색 정답률이 같거나 오르는지 확인")], plan=True)
sections.append(("H", "근거가 되지 않는 쪽 — 청크 정비", "청킹", f"""
<p class="lead">표지, 판권, 목차, 빈 색지, [핵심요약]처럼 <b>질문의 근거가 되지 않는 쪽</b>이 있습니다. 이 쪽들을 지식베이스에서 정리합니다.</p>
<h4>적용할 방법론 (Day 2 청크 정비)</h4>{plan_h}
<h4>대상 쪽</h4><div class="thumbs">{th}</div>""",
    "LLM에 넘기는 4개 중 하나를 목차나 빈 쪽이 차지하면 진짜 근거가 빠집니다. 목차는 계통 이름이 모여 있어 키워드 검색에 자주 걸립니다.",
    "Day 2 청크 정비에서 적용하고 검색 지표로 효과를 확인합니다.", "예정"))

# ---------------- I / J / K ----------------
steps_i = msteps([
    ("로컬 모델만 사용", "Ollama · TEI · kordoc 모델", "LLM(gemma3n), 임베딩(bge-m3), 리랭커, OCR 모델을 모두 PC에 저장해 실행"),
    ("네트워크 차단 실행", "offline_guard.py · block-net.cjs", "시험할 때 외부 연결을 코드에서 막고 돌려, 외부로 나가는 시도가 있으면 즉시 실패하게 함"),
    ("외부 서비스 대체", "로컬 판정기", "외부 API가 필요한 기능(Jev 판정, 외부 파서)은 로컬 LLM으로 대신 구현")])
cards_i = mcards([("외부 API", "", "0개", "파싱·검색·답변·판정 모두 로컬"),
                  ("네트워크 차단 시험", "", "통과", "kordoc 파싱, 판정 시험(#64·#65)"),
                  ("답변 시간", "", "2.8초", "중앙값, RTX 4060 8GB (기준 20초)")])
sections.append(("I", "보안 문서 — 완전 오프라인 구성", "운영", f"""
<p class="lead">문서가 PC 밖으로 나가면 안 되므로 <b>모든 처리를 이 PC 안에서, 인터넷 없이</b> 하도록 구성했습니다.</p>
<h4>적용한 방법론</h4>{steps_i}
<h4>결과</h4>{cards_i}""",
    "외부 서비스를 쓸 수 없어서, 작은 로컬 모델로도 정확히 답하도록 검색 품질이 더 중요해집니다.",
    "전체 오프라인 구성으로 확정했습니다. 설치 묶음과 다른 PC 검증은 나중에 진행합니다.", "설계 확정"))
plan_j = msteps([
    ("메타데이터 칸 미리 두기", "청크 payload", "권 · 장 · 절 · 쪽 · 종류 · 보안등급"),
    ("같은 파싱 방법 재사용", "A·B·C 방법론", "조합 파싱, 오독 후보 탐지, 약어 검수를 그대로 적용하고 자동 점검을 통과한 것만 적재"),
    ("회귀 확인", "1권 128문항", "2권을 넣어도 1권 점수가 유지되는지 확인")], plan=True)
sections.append(("J", "문서 확장 (2·3권) — 확장 대비 설계", "확장", f"""
<p class="lead">2·3권이 추가되면 비슷한 계통 설명이 늘어납니다. <b>1권 개발·검수가 끝난 뒤</b> 진행하고, 지금은 확장에 대비한 구조만 미리 넣습니다.</p>
<h4>적용할 방법론</h4>{plan_j}""",
    "1권에서 잘 되던 질문이 2권의 비슷한 설명 때문에 틀릴 수 있습니다.",
    "1권 완료 후 진행합니다.", "나중에"))
tn = {"body": "본문", "table": "표", "figure": "그림", "unanswerable": "답 없음", "ambiguous": "모호한 질문"}


def tacc(g, k):
    x = [r for r in g if r["type"] == k and r.get("set") != "gap"]
    return sum(r["ok"] for r in x), len(x)


rows_k = ""
for k in ["body", "table", "figure", "unanswerable", "ambiguous"]:
    a, n_ = tacc(G_K, k); b, m = tacc(G_ALL, k)
    rows_k += f"<div class='bar2'><span class='bl'>{tn[k]}</span><span class='bt'><span class='b0' style='width:{a / max(n_, 1) * 100:.0f}%'></span></span><span class='bt'><span style='width:{b / max(m, 1) * 100:.0f}%'></span></span><span class='bv'>{a}/{n_} → <b>{b}/{m}</b></span></div>"
gq = [r for r in G_ALL if r.get("set") == "gap"]; gok = sum(r["ok"] for r in gq)
steps_k = msteps([
    ("유형별 질문셋", f"{len(Q)}문항", "본문 · 표 · 그림 · 답 없음 · 모호한 질문 + OCR 누락 문장 질문 20개"),
    ("항목별 자동 채점", "grade_answers.py", "값 · 대상 · 단위 · 출처 쪽 · 근거 숫자 · 그림 · 거절 · 형식을 따로 채점"),
    ("같은 조건 비교", "temperature 0 · 같은 프롬프트", "방법을 하나만 바꾸고 같은 질문으로 비교 (1~3문항 차이는 잡음으로 봄)")])
sections.append(("K", "질문 유형 — 유형별 질문셋과 채점", "평가", f"""
<p class="lead">신입 교육용 질문은 정의 · 수치 · 구성 · 그림 보기가 많고 영어 질문도 섞여 있습니다. 그래서 <b>유형별로 질문셋을 만들고, 유형마다 따로 점수를 보는</b> 평가 방식을 썼습니다.</p>
<h4>적용한 방법론</h4>{steps_k}
<h4>결과: 유형별 정답 (kordoc만 → 현재 최선)</h4>
<div class="legend"><span class="sw b0"></span>kordoc만 (v2) <span class="sw"></span>현재 최선 (H5 하이브리드, v6)</div>{rows_k}
<div class="bar2"><span class="bl">OCR 누락 문장</span><span class="bt"></span><span class="bt"><span style="width:{gok / len(gq) * 100:.0f}%"></span></span><span class="bv"><b>{gok}/{len(gq)}</b></span></div>""",
    "유형마다 필요한 청크와 답 형식이 다릅니다(수치→표, 그림→캡션, 답 없음→거절). 전체 점수 하나로는 어디가 약한지 알 수 없습니다.",
    "유형별 점수를 계속 기록합니다. 다음에는 '여러 곳 종합형' 질문을 추가하고, 답 없음 질문은 J2 판정으로 개선합니다.", "진행 중"))

# ---------------- page ----------------
STAT = {"해결(사람 검수 완료)": "ok", "예정": "na", "해결(검수 완료)": "ok", "해결": "ok", "해결(1권)": "ok", "대부분 해결": "ok", "부분 해결": "mid", "진행 중": "mid", "설계 확정": "mid", "사람 검수 중": "mid", "미해결": "bad", "나중에": "na"}
kpis = [("스캔 쪽수", "106", f"글자 레이어 {textlayer}쪽"), ("오독 교정", f"{sum(fixes.values())}곳", "10종"), ("108문항 정답", "63 → 95", "kordoc만 → 조합 파싱"),
        ("약어 쌍", f"{len(AF.ABBR)}개", f"검수 후 (자동 {len(AF.ABBR_AUTO)})"), ("제목", f"{len(heads)}개", "6단계"), ("표 / 그림", f"{len(captions_t)} / {n_fig}", "표 제목·그림 기준"),
        ("시험 질문", f"{len(Q)}개", "현재 정답 116")]
kp = "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in kpis)
summary = "".join(f"<tr><td><a href='#s{k}'><b>{k}</b></a></td><td><a href='#s{k}'>{E(t)}</a></td><td>{a}</td><td><span class='st {STAT[s]}'>{s}</span></td></tr>" for k, t, a, _, _, _, s in sections)
nav = "".join(f"<a href='#s{k}'><b>{k}</b> {E(t.split(' — ')[0].split(' (')[0])}</a>" for k, t, *_ in sections)
body = "".join(f"""<section id="s{k}"><div class="sh"><span class="badge">{k}</span><h2>{E(t)}</h2><span class="area">{a}</span><span class="st {STAT[s]}">{s}</span></div>
{c}<div class="impact"><div><h5>왜 중요한가</h5><p>{imp}</p></div><div><h5>상태 · 다음 단계</h5><p>{resp}</p></div></div></section>""" for k, t, a, c, imp, resp, s in sections)
import stage_nav as SN
TOPCSS = SN.CSS; TOPBAR = SN.topbar("s1")
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>문서 특성 진단</title><style>
:root{{--bg:#f7f8fa;--card:#fff;--ink:#1f2937;--sub:#6b7280;--line:#e5e7eb;--acc:#2563eb;--soft:#eff4ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 "Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif}}
.wrap{{display:grid;grid-template-columns:230px 1fr;min-height:100vh}}
nav{{position:sticky;top:46px;height:calc(100vh - 46px);overflow:auto;background:#fff;border-right:1px solid var(--line);padding:22px 14px}}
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
.step.plan{{border-style:dashed;background:#fafafa}}.step.plan .sn{{background:#94a3b8}}.bar2{{display:grid;grid-template-columns:110px 1fr 1fr 110px;gap:10px;align-items:center;margin:6px 0;font-size:13.5px}}.b0{{background:#cbd5e1!important}}.legend{{font-size:12.5px;color:var(--sub);margin:4px 0 8px}}.sw{{display:inline-block;width:12px;height:12px;border-radius:3px;background:var(--acc);vertical-align:-1px;margin:0 4px 0 12px}}.sw.b0{{background:#cbd5e1}}
.rev{{border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:10px 0}}.revh{{display:flex;gap:10px;align-items:center;margin-bottom:8px}}.revd{{margin-left:auto;font-size:12px;color:var(--sub)}}.rev3{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;align-items:start}}.rev3 h5{{margin:0 0 6px;font-size:13px}}table.pt{{border-collapse:collapse;width:100%;font-size:12px}}table.pt td,table.pt th{{border:1px solid #d1d5db;padding:3px 5px;text-align:center}}table.pt th{{background:#eef2ff}}table.pt .chg{{background:#fde68a;font-weight:700}}.chgk{{background:#fde68a;border-radius:4px;padding:0 6px;font-size:11px;font-weight:400}}
.why-box{{background:#f8fafc;border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:10px;padding:12px 18px;margin:12px 0 16px}}.why-box h4{{margin-top:2px;color:var(--acc)}}.why-box p{{margin:8px 0;font-size:14px}}.why-box table.t{{margin:8px 0;background:#fff}}.why-box table.t th{{width:190px;background:#f1f5f9}}.pattern{{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}}.pattern span{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:3px 10px;font-size:13px}}
.chip{{display:inline-block;background:#f1f5f9;border-radius:99px;padding:2px 10px;margin:3px;font-size:12.5px}}
details summary{{cursor:pointer;color:var(--acc);font-size:13.5px;margin-top:8px}}
.g{{color:#16a34a;font-weight:600}}.r{{color:#dc2626;font-weight:600}}.b{{color:#2563eb;font-weight:600}}.o{{color:#ea580c;font-weight:600}}.p{{color:#7c3aed;font-weight:600}}
{TOPCSS}
@media(max-width:900px){{.wrap{{grid-template-columns:1fr}}nav{{position:static;height:auto}}main{{padding:18px 16px}}.grid2,.impact{{grid-template-columns:1fr}}.thumbs{{grid-template-columns:repeat(4,1fr)}}}}
</style></head><body>{TOPBAR}<div class="wrap"><nav><div class="logo">문서 특성 진단</div><a href="#top"><b>·</b> 요약</a>{nav}</nav>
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
