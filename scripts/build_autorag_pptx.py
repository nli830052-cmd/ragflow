# 발표 사진 13장 -> 편집 가능한 PPT (사진을 눈으로 읽어 텍스트 상자로 재구성; 원문 문구 유지)
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image
import glob, os
SRC = r"C:\lyn\RAGFlow\ragflow\docs\aiconference_autorag"
S = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad\crops"
photos = sorted(glob.glob(SRC + r"\Kakao*.jpg"))
BG = RGBColor(0x23, 0x22, 0x24); CARD = RGBColor(0x2E, 0x2D, 0x30); LINE = RGBColor(0x4A, 0x49, 0x4D)
W = RGBColor(0xF2, 0xF2, 0xF2); G = RGBColor(0xA8, 0xA6, 0xA8); Y = RGBColor(0xE8, 0xF2, 0x2A); RED = RGBColor(0xE5, 0x5B, 0x5B); GRN = RGBColor(0x7C, 0xC9, 0x5B)
FONT = "맑은 고딕"; MONO = "Consolas"
pr = Presentation(); pr.slide_width = Inches(13.333); pr.slide_height = Inches(7.5)

def new(i):
    s = pr.slides.add_slide(pr.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    s.notes_slide.notes_text_frame.text = f"원본 사진: {os.path.basename(photos[i])}"
    return s

def tb(s, x, y, w, h, paras, size=16, color=W, bold=False, align=PP_ALIGN.LEFT, font=FONT, anchor=MSO_ANCHOR.TOP):
    """paras: str | list of paragraphs; paragraph = str | list of runs; run = str | (text, {color,bold,size,font,strike})"""
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); f = t.text_frame; f.word_wrap = True; f.vertical_anchor = anchor
    f.margin_left = f.margin_right = Inches(0.04); f.margin_top = f.margin_bottom = Inches(0.02)
    if isinstance(paras, str): paras = [paras]
    for k, p in enumerate(paras):
        para = f.paragraphs[0] if k == 0 else f.add_paragraph(); para.alignment = align
        for r in ([p] if isinstance(p, (str, tuple)) else p):
            txt, o = (r, {}) if isinstance(r, str) else r
            run = para.add_run(); run.text = txt; fo = run.font; fo.name = o.get("font", font); fo.size = Pt(o.get("size", size)); fo.bold = o.get("bold", bold); fo.color.rgb = o.get("color", color)
            if o.get("strike"): run._r.get_or_add_rPr().set("strike", "sngStrike")
    return t

def box(s, x, y, w, h, fill=CARD, line=LINE, lw=1.0, rounded=True):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded: b.adjustments[0] = 0.08
    if fill is None: b.fill.background()
    else: b.fill.solid(); b.fill.fore_color.rgb = fill
    if line is None: b.line.fill.background()
    else: b.line.color.rgb = line; b.line.width = Pt(lw)
    b.shadow.inherit = False
    return b

def head(s, tag, kicker, title, hl=None, tagcolor=Y):
    tb(s, 0.8, 0.4, 3, 0.4, [[("● ", {"color": tagcolor, "size": 13}), (tag, {"size": 13, "bold": True})]])
    if kicker: tb(s, 0.8, 1.0, 9, 0.4, kicker, size=16, color=G)
    runs = [(title, {})] if not hl else [(title[:title.index(hl)], {}), (hl, {"color": Y}), (title[title.index(hl) + len(hl):], {})]
    tb(s, 0.8, 1.4, 11.8, 1.0, [runs], size=40, bold=True)

# ── 1. 오늘의 흐름
s = new(0); tb(s, 0.8, 0.9, 9, 1.0, "오늘의 흐름", size=40, bold=True)
for x, t in [(0.8, "파트"), (2.6, "주제"), (7.0, "원리"), (10.0, "체험")]: tb(s, x, 2.1, 2.5, 0.3, t, size=11, color=G)
rows = [("INTRO", "RAG는 왜 망가질까", "실패 4가지", "라이브 데모"), ("M1", "데이터 & 한국어 파싱", "제자리 연합 · 파싱", "설치 · 소스 · 설정"),
        ("M2", "동일본 & 버전 정리", "동일본 제외 · 스택", "버전 스택 · Diff"), ("M3", "검색 & 에이전트", "4중 검색 · Jev · 검증", "내 문서 질문 · 레드팀"),
        ("M4", "일하는 에이전트", "권한 · 4블록", "파일 정리 · 자동화"), ("M5", "MCP & 외부 에이전트", "Lite MCP · 마스킹", "클라우드 에이전트 연결")]
for i, (a, b, c, d) in enumerate(rows):
    y = 2.55 + i * 0.72
    if a == "M3": box(s, 0.65, y - 0.1, 12.0, 0.66, fill=None, line=Y, lw=1.5)
    tb(s, 0.8, y, 1.7, 0.45, a, size=15, bold=True); tb(s, 2.6, y, 4.3, 0.45, b, size=17, bold=True)
    tb(s, 7.0, y, 3.0, 0.45, [[("원리  ", {"size": 10, "color": G}), (c, {"size": 15})]]); tb(s, 10.0, y, 3.0, 0.45, [[("체험  ", {"size": 10, "color": G}), (d, {"size": 15})]])

# ── 2. RAG는 왜 내 문서에서 망가질까
s = new(1); head(s, "원리", "INTRO", "RAG는 왜 내 문서에서 망가질까", "내 문서에서")
cards = [("01", "옮기면 낡는다", "업로드한 사본 ≠ 원본", "→ M1"), ("02", "한국어 문서는 파서에서 깨진다", "HWP · 표 · 조사 · 한영 혼용", "→ M1"),
         ("03", "복사본과 '최종_v3'가 쌓인다", "중복 인덱싱 · 버전 혼선", "→ M2"), ("04", "느리거나, 근거가 없다", "30초 대기 · 출처 없는 답", "→ M3")]
for i, (n, t, d, m) in enumerate(cards):
    x = 0.8 + (i % 2) * 6.1; y = 3.0 + (i // 2) * 1.9
    tb(s, x, y, 1, 0.3, n, size=12, color=G); tb(s, x, y + 0.3, 5.4, 0.6, t, size=22, bold=True); tb(s, x, y + 0.95, 5.4, 0.4, d, size=14, color=G); tb(s, x + 4.7, y + 0.3, 0.9, 0.3, m, size=11, color=G, align=PP_ALIGN.RIGHT)

# ── 3. 질문 하나가 지나가는 8단계
s = new(2); head(s, "원리", "INTRO", "질문 하나가 지나가는 8단계", "8단계")
r1 = [("01", "제자리 연합", "폴더 · 카톡 · 슬랙 · 메일", "M1"), ("02", "파싱 미러", "마크다운으로 한 번만", "M1"), ("03", "동일본 · 버전", "동일본 제외 · 스택 묶기", "M2"), ("04", "4중 검색", "BM25 · SPLADE · Dense · grep", "M3")]
r2 = [("08", "자동화 & MCP", "일하는 폴더 · 외부 에이전트", "M4·M5"), ("07", "검증된 메모리", "확인된 근거만", "M3"), ("06", "2단계 검증", "틀린 곳만 수정", "M3"), ("05", "결정 모델", "라우팅 · 분해 · 소스", "M3")]
for row, y, arrow in ((r1, 3.0, "→"), (r2, 5.2, "←")):
    for i, (n, t, d, m) in enumerate(row):
        x = 0.8 + i * 3.05
        box(s, x, y, 2.75, 1.55, fill=CARD, line=LINE); tb(s, x + 0.15, y + 0.12, 1, 0.3, n, size=11, color=G); tb(s, x + 1.7, y + 0.12, 0.9, 0.3, m, size=10, color=G, align=PP_ALIGN.RIGHT)
        tb(s, x + 0.15, y + 0.5, 2.5, 0.5, t, size=19, bold=True); tb(s, x + 0.15, y + 1.05, 2.5, 0.4, d, size=11, color=G)
        if i < 3: tb(s, x + 2.72, y + 0.55, 0.35, 0.4, arrow, size=16, color=G, align=PP_ALIGN.CENTER)
tb(s, 10.7, 4.6, 0.5, 0.5, "↓", size=18, color=G, align=PP_ALIGN.CENTER)

# ── 4. 옮기지 않고 제자리에서
s = new(3); head(s, "원리", "M1 · In-Place Federation", "옮기지 않고 제자리에서")
tb(s, 0.8, 2.55, 6, 0.4, "각자 저장소 그대로 · 한 번에 검색", size=14, color=G)
for i, t in enumerate(["폴더", "메일", "카카오톡", "Slack", "Discord", "Telegram", "Obsidian", "GitHub", "코딩 세션"]):
    tb(s, 0.9 + (i % 3) * 1.9, 3.2 + (i // 3) * 0.85, 1.8, 0.5, t, size=16, bold=True)
tb(s, 0.8, 5.9, 6, 0.4, "중앙 DB 복사 0 · 원본과 시크릿은 각 앱에 그대로", size=12, color=G)
tb(s, 7.2, 2.85, 5.5, 0.4, "로컬 파일은 한 번만 파싱 → 미러 공유", size=14, bold=True)
box(s, 7.1, 3.3, 5.5, 2.55, fill=None, line=Y, lw=1.5)
tb(s, 7.35, 3.5, 5, 0.4, ".autorag/parsed/", size=14, color=Y, font=MONO, bold=True)
for i, (a, b) in enumerate([("files/<sha256>.md", "본문 미러"), ("pages/<hash>.json", "페이지 위치"), ("exact-duplicates.json", "동일본 기록")]):
    tb(s, 7.35, 4.1 + i * 0.55, 3.6, 0.4, a, size=14, font=MONO, bold=True); tb(s, 11.0, 4.15 + i * 0.55, 1.5, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
tb(s, 7.2, 6.0, 5.6, 0.4, "바뀐 파일만 다시 파싱 · 인용은 원래 경로와 페이지로", size=12, color=G)

# ── 5. 무엇이 내 컴퓨터를 떠나나
s = new(4); head(s, "원리", "M1 · 프라이버시", "무엇이 내 컴퓨터를 떠나나")
box(s, 0.8, 2.75, 5.7, 2.9); tb(s, 1.1, 2.95, 4, 0.35, "내 컴퓨터에 남는 것", size=12, color=G)
for i, (a, b) in enumerate([("원본 · 파싱 미러 · 인덱스", ""), ("로컬 임베딩", "기본값"), ("API 키 · 로그인 토큰", "OS 암호화 저장소")]):
    tb(s, 1.1, 3.45 + i * 0.7, 3.6, 0.5, a, size=18, bold=True); tb(s, 4.6, 3.55 + i * 0.7, 1.8, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
box(s, 6.9, 2.75, 5.7, 2.9, fill=None, line=Y, lw=1.5); tb(s, 7.2, 2.95, 4, 0.35, "밖으로 나가는 것", size=12, color=G)
for i, (a, b) in enumerate([("질문", ""), ("답에 쓸 발췌", "내가 고른 모델로"), ("판단용 질문 · 발췌", "결정 모델 Jev")]):
    tb(s, 7.2, 3.45 + i * 0.7, 3.6, 0.5, a, size=18, bold=True); tb(s, 10.5, 3.55 + i * 0.7, 1.9, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
tb(s, 0.8, 6.1, 11.8, 0.4, [[("모델은 내가 고른다     ", {"color": G, "size": 13}), ("• Dazzi 플랜     • Claude · ChatGPT 구독     • 내 API 키     • 로컬 모델", {"size": 13, "bold": True})]])

# ── 6. 승부는 임베딩보다 파싱에서
s = new(5); head(s, "원리", "M1 · 한국어 RAG 팁", "승부는 임베딩보다 파싱에서", "파싱에서")
tb(s, 0.8, 2.6, 6, 0.4, "포맷별 파서 · 한컴-Java 없이", size=14, color=G)
fm = [("HWP-X", "한글", "kordoc · rhwp"), ("PDF", "표 많은 PDF", "kordoc"), ("DOCX", "워드 · PPT", "kordoc"), ("XLSX", "엑셀 · CSV", "SheetJS"), ("EML", "메일", "mailcrawl"), ("IMG", "이미지", "OCR 선택")]
for i, (c, n, t) in enumerate(fm):
    x = 0.8 + (i % 2) * 3.0; y = 3.15 + (i // 2) * 1.05
    box(s, x, y + 0.05, 0.85, 0.35, fill=CARD, line=None); tb(s, x, y + 0.08, 0.85, 0.3, c, size=9, bold=True, color=G, align=PP_ALIGN.CENTER)
    tb(s, x + 0.95, y - 0.05, 2, 0.4, n, size=16, bold=True); tb(s, x + 0.95, y + 0.35, 2, 0.35, t, size=11, color=G, font=MONO)
tb(s, 7.2, 2.6, 5, 0.4, "사양 따라 단계적으로", size=14, color=G)
for i, (st, n, d) in enumerate([("STAGE 1", "BM25", "모델 없이 즉시"), ("STAGE 2", "SPLADE · KURE", "한국어 sparse · 기본 포함"), ("STAGE 3", "Dense", "사양 될 때만 · 오늘은 OFF")]):
    y = 3.1 + i * 1.15
    if i < 2: box(s, 7.1, y, 5.5, 0.95)
    tb(s, 7.3, y + 0.28, 1.3, 0.4, st, size=11, bold=True, color=G); tb(s, 8.7, y + 0.1, 3.8, 0.45, n, size=19, bold=True, color=W if i < 2 else G); tb(s, 8.7, y + 0.55, 3.8, 0.35, d, size=11, color=G)

# ── 7. 동일본과 버전은 다르게 다룬다
s = new(6); head(s, "원리", "M2 · 중복과 버전", "동일본과 버전은 다르게 다룬다", "다르게")
tb(s, 0.8, 2.6, 5.5, 0.4, "① 완전 동일본 · 인덱스에서 제거", size=14, bold=True)
for i, (m, a, b) in enumerate([("✓", "제안서_최종.docx", "인덱싱"), ("×", "제안서_최종 - 복사본.docx", "바이트 동일"), ("×", "제안서_최종(1).docx", "텍스트 동일")]):
    tb(s, 0.8, 3.1 + i * 0.5, 0.4, 0.4, m, size=13, color=G); tb(s, 1.2, 3.1 + i * 0.5, 3.6, 0.4, a, size=14, bold=True); tb(s, 4.8, 3.15 + i * 0.5, 1.4, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
tb(s, 0.8, 4.7, 5.6, 0.4, "SHA-256으로 하나만 파싱 · exact-duplicates.json 기록", size=11, color=G)
box(s, 6.7, 2.5, 6.0, 2.75, fill=CARD, line=LINE); tb(s, 6.9, 2.6, 5.5, 0.4, "② 비슷한 버전 · 탐색기 스택 · Diff", size=14, bold=True)
for i, (n, a, b) in enumerate([("1", "제안서_진짜최종.docx", "Latest"), ("", "제안서_최종_v2.docx", "Similar"), ("", "제안서_v1_초안.docx", "Similar")]):
    tb(s, 6.9, 3.1 + i * 0.5, 0.4, 0.4, n, size=12, color=G); tb(s, 7.3, 3.1 + i * 0.5, 3.8, 0.4, a, size=14, bold=True)
    tb(s, 11.4, 3.15 + i * 0.5, 1.2, 0.4, b, size=10, color=Y if b == "Latest" else G, bold=True, align=PP_ALIGN.RIGHT)
tb(s, 6.9, 4.7, 5.7, 0.4, "각자 인덱싱 · dupey가 미러 위에서 한 줄로 묶고 Diff 표시", size=11, color=G)
for i, (a, b) in enumerate([("동일본은 파싱 때 제외", "바이트 · 텍스트 SHA-256"), ("비슷한 버전은 미러 재활용", "dupey · 재파싱 없이 클러스터링"), ("변경점은 Diff로 바로 확인", "Version History 타임라인")]):
    x = 0.8 + i * 4.1; tb(s, x, 5.85, 0.4, 0.5, str(i + 1), size=18, bold=True, color=G); tb(s, x + 0.4, 5.85, 3.5, 0.4, a, size=15, bold=True); tb(s, x + 0.4, 6.3, 3.5, 0.4, b, size=11, color=G)

# ── 8. 한국어는 SPLADE가 이긴다
s = new(7); head(s, "원리", "M3 · 검색", "한국어는 SPLADE가 이긴다")
L = [("LEXICAL", [("BM25", {})], "단어 · 고유명사 · 번호", "\"성수동\" \"2026-114\""),
     ("LEARNED SPARSE", [("SPLADE ", {}), ("KURE", {"size": 11, "color": G})], "조사가 달라도, 관련어까지", "\"임대료를\" = \"임대료는\" → \"월세\""),
     ("SEMANTIC", [("Dense", {})], "다르게 말해도 같은 뜻", "\"사무실 얼마야\" → \"월 임대료\""),
     ("EXACT · MIRROR", [("파싱본 grep", {})], "HWP · PDF · 표 속 숫자 정규식", "\"6,500,000\" \"제\\d+조\"")]
for i, (k, n, a, b) in enumerate(L):
    y = 2.75 + i * 0.95; tb(s, 0.8, y, 2.5, 0.3, k, size=9, color=G, font=MONO); tb(s, 0.8, y + 0.25, 2.8, 0.5, [n], size=20, bold=True)
    tb(s, 3.9, y + 0.05, 4.3, 0.4, a, size=14, bold=True); tb(s, 3.9, y + 0.45, 4.3, 0.35, b, size=11, color=G)
tb(s, 8.9, 2.65, 4.2, 0.4, "실측 · 한국어 내 폴더 · R@5", size=12, color=G)
for i, (n, v, hi) in enumerate([("BM25", 0.732, False), ("SPLADE", 0.825, True), ("SPLADE + Dense", 0.779, False)]):
    y = 3.15 + i * 0.95; tb(s, 8.9, y, 3, 0.35, n, size=14, bold=True, color=Y if hi else W)
    box(s, 8.9, y + 0.45, 2.6, 0.12, fill=LINE, line=None); box(s, 8.9, y + 0.45, 2.6 * v, 0.12, fill=Y if hi else G, line=None)
    tb(s, 11.6, y + 0.3, 1.2, 0.4, f"{v:.3f}", size=16, bold=True, font=MONO, color=Y if hi else W)
tb(s, 8.9, 6.0, 4.4, 0.35, "메인테이너 본인 Downloads · Documents · 594 질문", size=10, color=G)
tb(s, 8.9, 6.4, 4.4, 0.45, "측정하고 고르기", size=16, bold=True)

# ── 9. grep은 원본이 아니라 파싱본 위에
s = new(8); head(s, "꿀팁", "M3 · 검색 트릭", "grep은 원본이 아니라 파싱본 위에", "파싱본 위에")
tb(s, 0.8, 2.6, 5, 0.4, "✕ 원본에 바로 grep", size=14, bold=True)
for i, (a, b) in enumerate([("임대차계약서.pdf", "바이너리"), ("3차_회의록.hwp", "바이너리"), ("견적_비교.xlsx", "압축 XML")]):
    tb(s, 0.8, 3.1 + i * 0.5, 0.4, 0.4, "×", size=13, color=G); tb(s, 1.2, 3.1 + i * 0.5, 3.4, 0.4, a, size=14, bold=True); tb(s, 4.6, 3.15 + i * 0.5, 1.4, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
tb(s, 0.8, 4.7, 5.5, 0.4, "코드엔 강하지만 오피스 문서에선 매치 0", size=11, color=G)
box(s, 6.7, 2.5, 6.0, 2.75); tb(s, 6.9, 2.6, 5.6, 0.4, "✓ 파싱 미러에 ripgrep → 원본 역매핑", size=14, bold=True)
tb(s, 6.9, 3.1, 0.4, 0.4, "✓", size=13, color=G); tb(s, 7.3, 3.1, 3.5, 0.4, ".autorag/parsed/*.md", size=14, bold=True); tb(s, 10.7, 3.15, 1.9, 0.4, "HWP · PDF · XLSX", size=11, bold=True, color=G, align=PP_ALIGN.RIGHT)
for i, (a, b) in enumerate([("임대차계약서.pdf · p.4 · L82", "원본 경로"), ("3차_회의록.hwp · p.2 · L31", "페이지 · 줄 번호")]):
    tb(s, 6.9, 3.6 + i * 0.5, 0.4, 0.4, "→", size=13, color=G); tb(s, 7.3, 3.6 + i * 0.5, 3.6, 0.4, a, size=14, bold=True); tb(s, 10.9, 3.65 + i * 0.5, 1.7, 0.4, b, size=11, color=G, align=PP_ALIGN.RIGHT)
tb(s, 6.9, 4.7, 5.7, 0.4, "바이너리 문서도 정규식 · 표 속 숫자까지 즉시 검색", size=11, color=G)
for i, (a, b) in enumerate([("핵심은 원본 ↔ 파싱본 싱크", "어긋나는 순간 유령 · 구버전 매치"), ("바뀐 파일만 증분 파싱", "크기 · 수정 시각 감지 · 재파싱 최소화"), ("원자적 교체 · 삭제 즉시 반영", "미러가 항상 원본의 거울이 되게")]):
    x = 0.8 + i * 4.1; tb(s, x, 5.85, 0.4, 0.5, str(i + 1), size=18, bold=True, color=G); tb(s, x + 0.4, 5.85, 3.6, 0.4, a, size=15, bold=True); tb(s, x + 0.4, 6.3, 3.6, 0.4, b, size=11, color=G)

# ── 10. 빨리 답하고 꼼꼼히 고친다
s = new(9); head(s, "원리", "M3 · 신뢰", "빨리 답하고 꼼꼼히 고친다")
box(s, 0.8, 2.7, 6.2, 3.2, fill=RGBColor(0xDF, 0xF3, 0xF7), line=None)
DK = RGBColor(0x22, 0x22, 0x22)
tb(s, 1.05, 2.85, 2, 0.3, "1차 답변", size=10, color=RGBColor(0x66, 0x66, 0x66)); tb(s, 5.5, 2.85, 1.3, 0.3, "검증 중...", size=10, color=RGBColor(0x2A, 0x7F, 0xE0), align=PP_ALIGN.RIGHT)
tb(s, 1.05, 3.3, 5.8, 0.5, "월 임대료 620만 원 ¹ · 무료 주차 3대 ²", size=18, bold=True, color=DK)
tb(s, 1.05, 4.2, 5.8, 0.4, [[("✎ c1 수정  ", {"size": 11, "bold": True}), ("계약서 v3 원문 대조", {"size": 10, "color": RGBColor(0x66, 0x66, 0x66)})]], color=DK)
tb(s, 1.05, 4.7, 5.8, 0.4, [[("− 620만 원", {"strike": True, "color": RED})]], size=15); tb(s, 1.05, 5.15, 5.8, 0.4, [[("+ 650만 원 ³", {"color": GRN})]], size=15)
for i, (k, a, b) in enumerate([("EVIDENCE LEDGER", "발급된 ID만 인용", "지어낸 출처 차단"), ("TWO-PHASE", "틀린 문장만 수정", "답을 새로 쓰지 않음"), ("MEMORY", "확인된 근거만 기억", "지지도 ≥ 0.7"), ("LTR", "쓸수록 순위 학습", "인용된 후보로 학습 · 설정에서 켜기")]):
    y = 2.6 + i * 1.0; tb(s, 7.7, y, 4, 0.3, k, size=9, color=G, font=MONO); tb(s, 7.7, y + 0.25, 5, 0.4, a, size=17, bold=True); tb(s, 7.7, y + 0.62, 5, 0.3, b, size=11, color=G)

# ── 11. 내 문서에 3번 묻기
s = new(10); head(s, "체험", "M3 · 실습", "내 문서에 3번 묻기", tagcolor=GRN)
box(s, 0.8, 2.6, 6.6, 1.55, fill=None, line=Y, lw=1.5); tb(s, 1.05, 2.7, 5, 0.35, "Q1 · 근거 찾기", size=12, bold=True)
tb(s, 1.05, 3.1, 6, 0.4, "Q. 문서 속 숫자 · 조건 하나", size=16, bold=True); tb(s, 1.05, 3.6, 6, 0.4, [[("→ 관찰: ", {"bold": True}), "인용 클릭 → 원문 점프"]], size=13)
tb(s, 1.05, 4.4, 5, 0.35, "Q2 · 포맷 넘나들기", size=12, bold=True); tb(s, 1.05, 4.8, 6, 0.4, "Q. HWP · PDF · 엑셀 두 파일 비교", size=16, bold=True); tb(s, 1.05, 5.3, 6, 0.4, [[("→ 관찰: ", {"bold": True}), "질문이 몇 개로 쪼개지나"]], size=13)
tb(s, 1.05, 5.9, 5, 0.35, "Q3 · 범위 지정", size=12, bold=True); tb(s, 1.05, 6.3, 6.3, 0.4, "Q. (드래그 또는 우클릭 Ask Dazzi) 차이를 표로", size=16, bold=True); tb(s, 1.05, 6.8, 6, 0.4, [[("→ 관찰: ", {"bold": True}), "드래그한 파일만 쓰나"]], size=13)
im = Image.open(f"{S}\\15.jpg"); w, h = im.size; cp = im.crop((int(w * .565), int(h * .36), int(w * .96), int(h * .68))); cp.save(f"{S}\\15_shot.jpg", quality=95)
s.shapes.add_picture(f"{S}\\15_shot.jpg", Inches(7.8), Inches(2.6), Inches(4.9)); tb(s, 7.8, 5.5, 5, 0.3, "(슬라이드 속 앱 화면 캡처)", size=10, color=G)
tb(s, 7.8, 5.95, 5, 0.4, "• ⌘K 질문   • 인용 점프   • Evidence   • 드래그 질문", size=12, color=G)

# ── 12. 이런 폴더가 알아서 일합니다
s = new(11); head(s, "자동화 예시", "M4 · 바로 만들어보기", "이런 폴더가 알아서 일합니다", "알아서", tagcolor=GRN)
tb(s, 0.8, 2.6, 5.5, 0.4, "사무직 · 기획 · 운영", size=14, bold=True); tb(s, 6.9, 2.6, 5.5, 0.4, "개발자 · AI 엔지니어", size=14, bold=True)
A = [("폴더 정리 · 전체 허용", "다운로드 폴더 → 연도별 · 계약서 · 영수증으로 자동 분류"), ("영수증/ 감시", "영수증 들어오면 날짜 · 상호 · 금액 뽑아 지출.csv에 추가"), ("공문/ 감시", "HWP 공문 들어오면 PDF 변환 + 핵심 3줄 요약 md 저장")]
B = [("Desktop/ 감시", "스크린샷 생기면 내용 읽고 2026-12-13_에러화면.png로 정리"), ("papers/ 감시", "논문 PDF 들어오면 핵심 아이디어 · 한계 5줄 리딩노트 생성"), ("meetings/ 감시", "회의록 추가되면 담당자별 액션아이템 뽑아 todo.md에 추가")]
for col, x in ((A, 0.8), (B, 6.9)):
    for i, (k, d) in enumerate(col):
        y = 3.15 + i * 1.15; tb(s, x, y, 5.5, 0.3, k, size=10, color=G, font=MONO); tb(s, x, y + 0.3, 5.9, 0.7, d, size=13, bold=True)

# ── 13. 클라우드 에이전트에 내 컴퓨터를
s = new(12); head(s, "원리", "M5 · 외부 연동", "클라우드 에이전트에 내 컴퓨터를")
tb(s, 0.8, 2.75, 3, 0.3, "MY COMPUTER", size=10, color=G, font=MONO); tb(s, 0.8, 3.05, 3, 0.5, "Dazzi", size=24, bold=True); tb(s, 0.8, 3.65, 3.4, 0.4, "읽기 전용 MCP · 로컬 마스킹", size=12, color=G)
tb(s, 3.9, 3.1, 0.5, 0.5, "→", size=18, color=G)
tb(s, 4.6, 2.75, 3, 0.3, "DAZZI RELAY", size=10, color=G, font=MONO); tb(s, 4.6, 3.05, 4.2, 0.5, "relay.dazziapp.com/mcp", size=20, bold=True, font=MONO); tb(s, 4.6, 3.65, 4.2, 0.4, "고정 주소 하나 · Dazzi 로그인 OAuth", size=12, color=G)
tb(s, 8.7, 3.1, 0.5, 0.5, "→", size=18, color=G)
for i, n in enumerate(["Claude Duet", "Meta Muse", "Grok Bot", "ChatGPT dots"]):
    box(s, 9.3 + (i % 2) * 1.85, 2.8 + (i // 2) * 0.75, 1.75, 0.62, fill=CARD, line=None); tb(s, 9.4 + (i % 2) * 1.85, 2.92 + (i // 2) * 0.75, 1.6, 0.4, n, size=12, bold=True)
for i, (a, b) in enumerate([("읽기 전용 기본", "검색 · 읽기만 허용"), ("개인정보 가리기 ON", "이메일 · 전화 · 주민번호 · 카드 · API 키"), ("터널 · 토큰 불필요", "Dazzi 로그인 → 내 컴퓨터 선택"), ("언제든 즉시 차단", "릴레이 끄기 · 토큰 폐기")]):
    x = 0.8 + i * 3.1; hi = i == 1
    if hi: box(s, x - 0.15, 5.05, 3.0, 1.3, fill=None, line=Y, lw=1.5)
    tb(s, x, 5.3, 2.8, 0.45, a, size=16, bold=True, color=Y if hi else W); tb(s, x, 5.85, 2.8, 0.45, b, size=11, color=G)

out = SRC + r"\aiconference_autorag_편집가능_PPT.pptx"; pr.save(out); print(out, len(pr.slides))
