"""Dazzi 사내 공유 PPT. Usage: python -X utf8 scripts/build_dazzi_ppt.py"""
import json
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image
A = "C:/lyn/dify-lab/report/ar_img/"; B = "C:/lyn/dazzi-app/ppt_img/"
OUT = r"C:\lyn\RAGFlow\ragflow\docs\aiconference_autorag\Dazzi_사내공유_v2.pptx"
NAVY = RGBColor(0x1B, 0x2A, 0x49); BLUE = RGBColor(0x1F, 0x5F, 0xBF); GRAY = RGBColor(0x59, 0x59, 0x59); LIGHT = RGBColor(0xEE, 0xF3, 0xFB); RED = RGBColor(0xC0, 0x39, 0x2B); GREEN = RGBColor(0x2E, 0x7D, 0x32); WHITE = RGBColor(255, 255, 255)
F = "맑은 고딕"
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]; N = [0]
def tb(s, x, y, w, h, text, size=16, bold=False, color=NAVY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, l in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = l; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = F
    return t
def bullets(s, x, y, w, h, items, size=16, gap=6):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = t.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(gap)
        sub = it.startswith("-"); txt = it[1:].strip() if sub else it
        r = p.add_run(); r.text = ("– " if sub else "• ") + txt; r.font.size = Pt(size - 2 if sub else size); r.font.name = F; r.font.color.rgb = GRAY if sub else NAVY
        if sub: p.level = 1
    return t
def slide(title, sub=None, notes=None):
    s = prs.slides.add_slide(blank); N[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height); bar.fill.solid(); bar.fill.fore_color.rgb = BLUE; bar.line.fill.background()
    tb(s, 0.6, 0.35, 12, 0.7, title, 28, True)
    if sub: tb(s, 0.6, 1.0, 12, 0.5, sub, 15, False, GRAY)
    tb(s, 12.2, 7.05, 1, 0.3, str(N[0]), 10, False, GRAY, PP_ALIGN.RIGHT)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s
def pic(s, path, x, y, w=None, h=None, src=None):
    im = Image.open(path); ar = im.size[0] / im.size[1]
    if w and h:
        if w / h > ar: w = h * ar
        else: h = w / ar
    elif w: h = w / ar
    else: w = h * ar
    p = s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h)); p.line.color.rgb = RGBColor(0xCC, 0xCC, 0xCC); p.line.width = Pt(0.75)
    if src: tb(s, x, y + h + 0.03, max(w, 3), 0.3, src, 10, False, GRAY)
    return w, h
def table(s, x, y, w, rows, colw, size=13, rowh=0.42, head=True):
    sh = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(rowh * len(rows))); t = sh.table
    for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = ""; p = c.text_frame.paragraphs[0]; run = p.add_run(); run.text = str(v); run.font.size = Pt(size); run.font.name = F
            c.margin_left = c.margin_right = Inches(0.08); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            if head and i == 0: c.fill.solid(); c.fill.fore_color.rgb = NAVY; run.font.color.rgb = WHITE; run.font.bold = True
            else: c.fill.solid(); c.fill.fore_color.rgb = LIGHT if i % 2 == 0 else WHITE; run.font.color.rgb = NAVY
    return t
def box(s, x, y, w, h, text, fill=LIGHT, color=NAVY, size=14, bold=False):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)); b.fill.solid(); b.fill.fore_color.rgb = fill; b.line.color.rgb = BLUE; b.line.width = Pt(1)
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, l in enumerate(text if isinstance(text, list) else [text]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = l; r.font.size = Pt(size if i == 0 else size - 2); r.font.bold = bold if i == 0 else False; r.font.name = F; r.font.color.rgb = color if i == 0 else GRAY
    return b
def arrow(s, x, y, w=0.4):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(0.35)); a.fill.solid(); a.fill.fore_color.rgb = BLUE; a.line.fill.background()

H5 = json.load(open("C:/lyn/dify-lab/data/autorag/dazzi_hansu5.json", encoding="utf-8"))

# 1 표지
s = prs.slides.add_slide(blank); N[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(s, 0.9, 2.2, 11.5, 1.2, "Dazzi (AutoRAG)", 48, True, WHITE)
tb(s, 0.9, 3.4, 11.5, 0.8, "기능 소개와 문서 처리 방식", 28, False, WHITE)
tb(s, 0.9, 4.6, 11.5, 1.0, ["사내 공유 · 개발팀 대상", "직접 설치해 이 PC에서 돌려본 결과 포함 (모두 로컬 환경)"], 16, False, RGBColor(0xC8, 0xD3, 0xEA))
s.notes_slide.notes_text_frame.text = "오늘 내용: Dazzi가 무엇인지, 어떤 기능이 있는지, 문서를 어떻게 읽고 색인하는지를 중심으로 설명합니다. 마지막에 직접 시험한 결과와 우리 RAG에 참고할 점을 정리합니다."

# 2 한눈에
s = slide("Dazzi 한눈에 보기", "개인 PC의 문서·메일·메신저를 제자리에서 검색하고, 근거와 함께 답하는 에이전트", "Dazzi는 데스크톱 앱 이름이고, 뒤에서 동작하는 엔진이 오픈소스 AutoRAG(@autorag/librarian)입니다.")
pic(s, A + "hero.jpg", 0.6, 1.7, w=6.6, src="출처: AutoRAG 저장소 (앱 화면)")
bullets(s, 7.6, 1.8, 5.3, 5, ["데스크톱 앱 Dazzi (Mac·Windows) + 엔진 AutoRAG (Apache-2.0), 앱은 별도 라이선스", "문서를 옮기지 않고 있는 자리에서 읽어 색인", "하이브리드 검색(키워드+의미) + 재정렬", "모든 답변에 번호 인용과 원문 위치 링크", "임베딩·색인은 이 PC 안에서 처리", "모델은 클라우드 / 내 컴퓨터(Ollama 등) / 자체 키 중 선택", "엔진만 따로 CLI·MCP·TypeScript로도 사용 가능"], 16)

# 3 구성
s = slide("한 엔진, 여러 사용 방식", "같은 검색·색인 엔진을 어떤 창구로 쓰느냐의 차이", "앱이 가장 다듬어진 입구이고, 나머지는 같은 엔진에 붙는 다른 입구입니다.")
table(s, 0.6, 1.8, 12.1, [["사용 방식", "용도", "시작 위치"], ["데스크톱 앱 (Dazzi)", "파일 탐색과 질문을 한 창에서", "dazziapp.com"], ["터미널 UI (autorag tui)", "대화형 검색 세션", "CLI"], ["CLI (autorag ...)", "색인·상태·점검·스크립트", "npm 패키지"], ["MCP 서버 (Lite)", "코딩 에이전트에 모델 없는 검색 제공", "autorag-mcp"], ["TypeScript API", "다른 앱에 사서 에이전트 내장", "@autorag/librarian"], ["메신저 연동", "텔레그램·디스코드에서 질문", "docs/agents"], ["에이전트 스킬", "에이전트가 설치·설정·복구를 대행", "skills/"]], [3.3, 5.8, 3.0], 14, 0.55)

# 4 처리 흐름
s = slide("문서 처리 전체 흐름", "폴더에 있는 파일이 검색 가능한 상태가 되기까지", "원본 파일은 건드리지 않고, 작업 폴더(.autorag)에 읽은 결과(미러)와 색인을 만듭니다.")
steps = [("① 폴더 지정", "검색 경로 + 감시"), ("② 파서", "형식별 읽기"), ("③ 미러", ".autorag/parsed"), ("④ 색인", "키워드 + 임베딩"), ("⑤ 검색", "병합·재정렬"), ("⑥ 답변", "근거 번호 인용")]
x = 0.6
for i, (a, b) in enumerate(steps):
    box(s, x, 2.0, 1.75, 1.2, [a, b], LIGHT, NAVY, 15, True); x += 2.0
    if i < 5: arrow(s, x - 0.22, 2.45, 0.3)
bullets(s, 0.6, 3.7, 12.1, 3.2, ["원본 파일은 읽기만 함 (이동·수정·삭제 없음). 검색 결과도 원본 경로를 그대로 가리킴", "파일 변경 감시: 폴더를 감시하다 바뀐 파일만 다시 읽음 (전원·시간대·요일 조건으로 일정 제어 가능)", "파싱 결과는 형식과 옵션이 바뀌면 자동 무효화, 실패한 파일은 건너뛰고 나머지는 계속 색인", "메신저·메일 등 외부 소스는 이전하지 않고 각 도구가 가진 저장소를 통해 읽음 (소스 고유 식별자 유지)"], 16)

# 5 파서
s = slide("형식별 문서 읽기", "별도 설치 없이 이미 들어 있는 파서가 형식을 처리", "한글 문서와 PDF, 워드는 kordoc 파서가 자바 없이 프로그램 안에서 처리합니다. 스캔본은 OCR을 켜야 읽습니다.")
table(s, 0.6, 1.7, 12.1, [["형식", "처리 방식", "참고"], ["HWP / HWPX / HWPML", "kordoc (프로그램 내장)", "한컴 오피스·자바 불필요"], ["PDF / DOCX", "kordoc", "텍스트 PDF는 바로 읽음"], ["XLSX / XLS / ODS", "SheetJS 내장 리더", "시트를 행 단위로 분리"], ["PPTX, TXT, MD, CSV", "내장 파서 / 텍스트", "이번 시험에서 색인 확인"], ["이미지, 스캔 PDF", "OCR (내장 PP-OCRv5, 한/영)", "기본 꺼짐: 켜야 읽음. 다른 언어는 Tesseract"], ["BMP, TIFF", "미지원", "—"], ["50MiB 초과, 너무 작은 이미지", "건너뜀 (사유 기록)", "나머지 파일은 계속 처리"]], [3.4, 4.2, 4.5], 14, 0.55)
tb(s, 0.6, 6.4, 12, 0.6, "OCR 설정: 설정 파일의 parserOptions.ocr.enabled = true. 첫 사용 시 모델(약 18MB)을 내려받음", 13, False, GRAY)

# 6 색인
s = slide("색인과 검색 방식", "키워드와 의미 검색을 함께 쓰고, 의미 검색은 선택 사항", "임베딩 프로필은 설정에서 고릅니다. 이번 시험은 임베딩 모델 내려받기(약 1.5GB)를 하지 않아 키워드 모드로 진행했습니다.")
table(s, 0.6, 1.7, 6.3, [["임베딩 프로필", "설명"], ["키워드 검색만", "단어 일치만 사용"], ["이 컴퓨터", "embeddinggemma-2 (768차원), 외부 전송 없음"], ["이 컴퓨터 + 이미지", "문서와 이미지 함께"], ["Dazzi 클라우드", "Qwen3-Embedding-0.6B"], ["내 서버", "자체 서버 주소 지정"]], [2.3, 4.0], 13, 0.55)
bullets(s, 7.2, 1.7, 5.6, 5, ["색인 엔진 MinSync가 첫 실행 때 자동 설치", "키워드(BM25, 한국어 처리 포함) + 의미 검색 + 이름 검색(lightfind)", "검색 결과 병합 → 재정렬(선택) → 근거 정리", "증분 갱신: 앱이 꺼져 있어도 예약 색인 가능", "작업 폴더 크기: 문서 72개 기준 약 387MB"], 15)

# 7 검색 내부
s = slide("검색 내부 구조 (소스 분석)", "여러 검색 결과를 합치고 근거를 추려서 답으로 연결", "아래 수치는 소스 코드에서 확인한 값입니다.")
table(s, 0.6, 1.7, 12.1, [["단계", "동작", "소스에서 확인한 값"], ["채널 병합", "키워드·의미·grep 결과를 순위 교차로 합침", "점수는 최소-최대 정규화"], ["같은 출처 가산", "같은 문서에서 여러 조각이 나오면 가점", "log(1+n)×0.15, 최대 0.3"], ["문서당 상한", "한 문서가 결과를 독점하지 않게 제한", "max(4, 한도/6), 새 문서 50% 확보"], ["재정렬", "후보 100개 중 25개를 모델로 다시 정렬", "실패 시 원래 순서로 대체"], ["판단 모델 (Jev)", "질문 분해·검색 여부·근거 지지 여부 판단", "근거 지지 0.7 / 분해 0.5 / 인용 하한 0.3"], ["근거 정리", "답변 문장마다 근거 번호를 연결", "인용은 원문 위치로 이동"]], [2.4, 5.4, 4.3], 13, 0.6)

# 8 중복·버전
s = slide("중복·버전 정리 (dupey)", "final, final-v3, (1) 같은 사본을 한 줄로 묶어 최신본을 표시", "계약서 초안과 수정본 같은 파일을 구분할 때 유용합니다. CLI로는 autorag duplicates 명령입니다.")
pic(s, A + "versions.jpg", 0.6, 1.6, w=7.4, src="출처: AutoRAG 저장소 (앱 화면)")
bullets(s, 8.3, 1.8, 4.6, 5, ["동일 / 유사 / 포함 / 다름으로 분류", "최신(Latest), 유사(Similar), 동일(Exact) 표시", "버전 이력과 이전 버전과의 변경 요약", "정확히 같은 파일은 색인에서 제외 가능"], 16)

# 9 질문과 근거
s = slide("질문하고 근거 확인", "답변의 문장마다 번호 인용, 근거 검사 화면에서 원문 확인", "근거 번호를 누르면 원문 위치로 이동합니다. 파일을 끌어다 놓아 그 파일만 대상으로 질문할 수도 있습니다.")
pic(s, A + "ask.jpg", 0.6, 1.6, w=7.4, src="출처: AutoRAG 저장소 (앱 화면)")
bullets(s, 8.3, 1.8, 4.6, 5, ["파일·폴더·링크를 끌어다 놓고 질문", "답변과 근거(Evidence) 번호가 연결됨", "Sources 폴더에 근거 파일을 모아 보기", "후속 질문 판단: 이어서 묻는지 새 질문인지 구분"], 16)

# 10 파일 관리
s = slide("파일 관리 기능", "탭·분할 창·빠른 보기를 갖춘 파일 탐색기", "스페이스 키로 어떤 문서든 바로 미리보기. HWP도 한컴 없이 그려집니다.")
pic(s, A + "panes.jpg", 0.6, 1.6, w=6.0, src="분할 창과 탭")
pic(s, A + "quick.jpg", 6.9, 1.6, h=4.5, src="빠른 보기 (PDF 쪽 목록)")
bullets(s, 0.6, 5.85, 6.0, 1.4, ["탭 드래그로 창 분할, 폴더와 대화를 나란히", "탐색기 우클릭에 '물어보기' 메뉴 추가 가능"], 14)

# 11 모델 설정
s = slide("모델 설정", "답변 모델은 클라우드, 내 컴퓨터, 자체 키 중에서 선택", "첫 실행 때 'AI를 어디서 사용할까요?'에서 고릅니다. 내 컴퓨터를 고르면 Ollama·LM Studio에 연결합니다.")
pic(s, B + "app_ai.png", 0.6, 1.6, w=4.0, src="① 사용 위치 선택")
pic(s, B + "app_server.png", 4.75, 1.6, w=4.0, src="② 서버 주소 (기본 localhost:11434)")
pic(s, B + "app_model.png", 8.9, 1.6, w=4.0, src="③ 설치된 모델 목록에서 선택")
bullets(s, 0.6, 4.7, 12.2, 2.4, ["모델 구성: provider, id, api 방식, baseUrl, apiKeyEnv(키는 환경 변수 이름만 저장)", "판단 모델(Jev), 질문 분해 모델, 재정렬 모델을 각각 따로 지정 가능", "autorag models list / health 로 사용 가능 모델과 연결 상태 점검"], 15)

# 12 데이터 소스
s = slide("연결할 수 있는 데이터 소스", "파일뿐 아니라 메신저·메일·노트·코드 기록까지 한 번에 검색", "각 소스는 이전하지 않고 해당 도구의 저장소를 통해 읽습니다. 카카오톡·아이메시지는 맥 전용입니다.")
pic(s, A + "datasources.jpg", 0.6, 1.7, w=12.1)
bullets(s, 0.6, 4.4, 12.1, 2.6, ["메신저: Slack, Teams, Discord, Telegram, WhatsApp, Lark, KakaoTalk(Mac)", "메일: mailcrawl (Himalaya 또는 파일)", "노트·코드: Notion, Obsidian, GitHub / Gist, 코딩 에이전트 세션 기록(wombat)", "그 외: RSS, 브라우저 기록(Nogon), 클라우드 드라이브는 동기화 폴더로 검색"], 15)

# 13 자동화·원격
s = slide("자동화와 원격 접속", "새 파일이 들어오면 자동 처리, 다른 기기에서 내 Dazzi 사용", "자동화 예: 새 HWP 파일이 오면 서명 필요 여부를 확인하고 PDF로 내보내 정리하는 흐름이 공식 소개에 나옵니다.")
box(s, 0.6, 1.8, 5.9, 0.7, "파일 기반 자동화", LIGHT, NAVY, 17, True)
bullets(s, 0.6, 2.6, 5.9, 3.5, ["폴더 감시 → 트리거 지정 → 에이전트가 분류·정리", "autorag automate daemon / install / run", "OS 로그인 서비스로 등록 (Windows는 작업 스케줄러)", "설정 파일: automations.json"], 15)
box(s, 6.9, 1.8, 5.9, 0.7, "원격 접속·외부 에이전트", LIGHT, NAVY, 17, True)
bullets(s, 6.9, 2.6, 5.9, 3.5, ["휴대폰·다른 PC에서 실행 중인 Dazzi 접속 (6자리 코드 또는 QR)", "MCP 서버(Lite): 코딩 에이전트가 내 문서를 검색", "클라우드 에이전트는 HTTPS 터널로 접속, 소유자 토큰으로 보호"], 15)

# 14 권한·보안
s = slide("권한과 개인정보", "읽기 전용이 기본, 외부로 나가는 범위가 명확", "질문과 모델 호출은 설정한 네트워크로 나가지만, 색인과 문서 읽기는 로컬입니다.")
table(s, 0.6, 1.7, 12.1, [["항목", "내용"], ["권한 모드", "readonly(기본): 읽기·검색만 / full: 쓰기·삭제 허용"], ["읽기 전용 강제", "OS 수준 샌드박스(윈도우: 낮은 무결성 수준 토큰)로 쉘 명령의 쓰기 차단"], ["메시지 전송", "되돌릴 수 없어 모든 전송에 사용자 승인 필요"], ["키 보관", "암호화 저장소에 보관, 설정 파일에는 환경 변수 이름만"], ["외부로 나가는 것", "채팅 모델, 판단 모델, 재정렬 모델, 웹 검색 호출 / 색인·문서 읽기는 로컬"], ["앱 옵션", "오류 보고·사용 통계 전송은 끌 수 있음 (경로·이름·내용은 보내지 않는다고 안내)"]], [2.6, 9.5], 13, 0.62)

# 15 설정 화면
s = slide("앱 설정 화면 구성", "일반 · 커스텀 · 단축키 · 원격 접속 · 개인정보 / AI · 검색 · 연결로 나뉨", "설정 메뉴만 봐도 지원하는 기능 범위를 알 수 있습니다.")
pic(s, B + "app_settings.png", 0.6, 1.6, w=7.6, src="직접 설치한 Dazzi 0.8.3 (설정)")
bullets(s, 8.5, 1.7, 4.4, 5.2, ["기본: 일반, 커스텀, 사이드바, 우클릭 메뉴, 단축키, 원격 접속, 개인정보 보호", "AI: AI 모델, 웹 검색, 검색 순위 학습, MCP 서버, 외부 에이전트 접근", "검색: 인덱싱, 중복 파일 정리", "연결된 앱: 모든 연결", "문서 언어(OCR용) 기본 한국어·영어", "폴더를 Dazzi로 항상 열기 (기본 파일 관리자 대체)"], 15)


# ===== AI 메뉴 매뉴얼 =====
def menu_slide(title, img, purpose, items, note, src, notes=None):
    s = slide(title, None, notes)
    pic(s, B + img, 0.5, 1.15, w=6.7, h=5.7)
    box(s, 7.5, 1.15, 5.4, 0.75, purpose, LIGHT, NAVY, 14, True)
    bullets(s, 7.5, 2.05, 5.4, 3.6, items, 13, 4)
    if note: box(s, 7.5, 5.75, 5.4, 0.8, note, RGBColor(0xFD, 0xEE, 0xEC), RED, 12, False)
    tb(s, 7.5, 6.65, 5.4, 0.5, src, 10, False, GRAY)
    return s

s = slide("Dazzi AI 메뉴 매뉴얼 (설정 화면)", "왼쪽 메뉴를 하나씩 열어 무엇을 하는 기능인지 정리 (빨간 박스 = 해당 메뉴)", "설정 화면은 계정 / 기본 / AI / 검색 / 연결된 앱 다섯 묶음입니다. 이번 매뉴얼은 AI 묶음 5개를 먼저, 이어서 검색·연결·기본 메뉴를 다룹니다. 모든 캡처는 직접 설치한 Dazzi 0.8.3입니다.")
table(s, 0.6, 1.7, 12.1, [["묶음", "메뉴", "한 줄 설명"], ["AI", "AI 모델 · 역할별 모델", "답변·판별·재정렬에 쓸 모델을 서비스별, 역할별로 고름"], ["AI", "웹 검색", "최신 정보가 필요한 질문에 인터넷 검색을 곁들임"], ["AI", "검색 순위 학습", "내 검색 기록으로 잘 쓰인 문서를 위로 올림"], ["AI", "MCP 서버", "Claude Code·Codex 등 다른 에이전트가 Dazzi로 문서를 검색"], ["AI", "외부 에이전트 접근", "Claude·ChatGPT·Grok 같은 AI 앱이 주소로 이 PC를 검색"], ["검색", "인덱싱 · 중복 파일 정리", "읽을 폴더와 갱신 방식, 같은/비슷한 파일 정리"], ["연결된 앱", "모든 연결", "메신저·메일·노트·클라우드 등 데이터 소스 연결"], ["기본", "일반 · 원격 접속 · 개인정보 보호", "기본 파일 관리자 대체, 다른 기기 접속, 비밀 정보 가리기"]], [1.6, 3.8, 6.7], 14, 0.55)

menu_slide("AI 메뉴 ① AI 모델: 서비스 연결", "menu_m00.png", "어디에 쓰나: 답변을 만들 모델의 공급처를 연결",
 ["Dazzi Models: 로그인하면 호스팅 모델 사용 (유료 플랜)", "내 컴퓨터 서버: Ollama·LM Studio 등 이 PC의 모델 (주소 끝에 /v1 필요)", "서비스 연결: OpenAI·Anthropic 등에 로그인하거나 API 키 입력", "연결 후 아래 '역할별 모델'에서 역할마다 모델 지정"],
 "개발 팁: 설정 파일에는 키가 아니라 환경 변수 이름(apiKeyEnv)만 저장됨", "출처: 앱 설정 화면, docs/reference/configuration.md")

menu_slide("AI 메뉴 ① AI 모델: 역할별 모델", "menu_m_roles.png", "어디에 쓰나: 작업마다 다른 모델을 배정 (비용·속도·보안 조절)",
 ["답변 생성: 질문에 답하고 문서를 요약 (도구 호출 지원 필수)", "질문 나누기: 긴 질문을 여러 검색어로 분해", "검색·시각 판별(Jev): 검색 여부와 차트·표 파싱 대상 쪽 판단", "검색 결과 정렬: 재정렬 모델 (qwen3-reranker-8b 등)", "차트·표 읽기 / 스캔 글자 읽기 / 음성 전사: 기본 '사용 안 함'", "이미지 생성 모델, 문서 이해(임베딩 프로필)"],
 "이번 시험: 로컬 시험은 전부 내 컴퓨터 모델, 클라우드 시험은 Dazzi Models 기본값", "출처: 앱 설정 화면 (직접 캡처)")

menu_slide("AI 메뉴 ② 웹 검색", "menu_m01.png", "어디에 쓰나: 내 문서에 없는 최신 정보는 인터넷에서 보충",
 ["웹 검색 사용: 켜면 질문 일부가 검색 서비스로 전송", "검색 서비스: 자동 선택 또는 지정 (gemini, parallel, searxng 등)", "웹페이지 내용 읽기: 결과 페이지 본문을 읽어 답에 반영 (시간 늘어남)", "엔진에서는 web_search · web_fetch 두 도구로 제공"],
 "보안: 사내 문서만 다룰 때는 끄는 것을 권장 (질문이 외부로 나감)", "출처: 앱 설정 화면, docs/reference/configuration.md (webSearch)")

menu_slide("AI 메뉴 ③ 검색 순위 학습", "menu_m02.png", "어디에 쓰나: 내가 자주 쓰는 문서를 검색 결과 위로 올리는 개인화",
 ["검색 기록 쌓기: 후보 순위와 인용 여부만 이 PC에 기록 (문서 본문은 저장 안 함)", "지금 학습: 학습에 필요한 기록 수 안내 (화면 기준 300건 필요)", "자동으로 다시 학습: 새 기록이 쌓이면 백그라운드 재학습", "학습된 모델 적용: 끄면 검색 순서는 그대로", "엔진: 기록은 SQLite(.ranking.db), 순위 모델은 XGBoost, 기본 꺼짐"],
 "한계: 처음에는 기록이 없어 효과가 없고, 약 300건 이후에 의미가 생김", "출처: 앱 설정 화면, docs/retrieval/learning-to-rank.md")

menu_slide("AI 메뉴 ④ MCP 서버", "menu_m03.png", "어디에 쓰나: Dazzi를 다른 AI 도구의 '문서 검색 도구'로 연결 (양방향)",
 ["다른 에이전트에서 Dazzi 사용: Claude Code·Codex·Gemini CLI 탭의 명령을 복사해 등록", "읽기 전용: 에이전트는 검색만 가능, 색인 갱신·리포트 저장 불가", "Dazzi에서 외부 서버 사용: 외부 MCP 서버를 추가해 Dazzi가 호출", "인덱스는 이 PC에 두고 검색 도구만 노출"],
 "주의: 외부 MCP 서버는 이 PC에서 명령 실행이나 외부 접속이 가능하므로 믿을 수 있는 서버만 추가", "출처: 앱 설정 화면, 웹 자료(skills-hub.ai의 AutoRAG MCP 항목: stdio, 릴레이 지원)")

menu_slide("AI 메뉴 ⑤ 외부 에이전트 접근 (MCP / API)", "menu_m04.png", "어디에 쓰나: 클라우드에서 도는 AI 앱이 주소로 이 PC의 문서를 검색",
 ["AI 앱 연결: Claude·ChatGPT·Grok에 MCP 서버 주소를 넣고 Dazzi 계정으로 로그인", "MCP 엔드포인트, 검색 API: 토큰으로 직접 호출하는 방식", "접근 모드: PII 제거 등, 토큰 만들기", "개인정보 가리기: 이메일·전화·주민번호·카드번호·API 키를 응답 전에 마스킹", "릴레이 경유(TLS), 데스크톱 간 접속은 종단간 암호화"],
 "주의: 마스킹은 최선 노력 방식이라 100% 보장하지 않으며, 검색된 조각은 그 에이전트가 도는 곳으로 나감", "출처: 앱 설정 화면(개인 주소는 가림), docs/agents/remote-agents.md")

menu_slide("검색 메뉴 ① 인덱싱", "menu_m05.png", "어디에 쓰나: Dazzi가 문서를 미리 읽어 두는 범위와 갱신 방식을 정함",
 ["검색 범위: 포함 폴더, 제외 폴더·파일 (개발용 폴더는 자동 제외)", "진행 상황: 전체 완료 / 일부 완료 / 미완료 / 제외됨", "최신화: 직접 또는 자동, 전원 연결 시에만, 지정 시간대에만", "파일 이름 즉시 반영: 이름 검색은 바로, 내용은 주기에 맞춰", "로컬 임베딩 서버(minsync serve): 의미 검색용, 꺼져 있으면 키워드만"],
 "이번 시험: 새 폴더는 색인을 직접 돌려야 답이 나왔음 (체크만으로는 시작되지 않음)", "출처: 앱 설정 화면, docs/indexing/")

menu_slide("검색 메뉴 ② 중복 파일 정리", "menu_m06.png", "어디에 쓰나: 같거나 비슷한 파일이 결과에 여러 번 나오지 않게 정리",
 ["똑같은 파일은 하나만 표시: 내용이 같으면 최근 수정본만", "비슷한 버전 묶기: 보고서_최종, 보고서_최종2를 한 줄로", "중복 검사 주기: 기본 1시간마다", "엔진은 dupey로 동일·유사·포함 관계를 판정"],
 None, "출처: 앱 설정 화면, README(dupey)")

menu_slide("연결된 앱: 모든 연결", "menu_m07.png", "어디에 쓰나: 파일 밖의 데이터까지 한 번에 검색",
 ["메신저: Slack, Teams, Discord, Telegram, WhatsApp, Lark", "문서·노트: Notion, Obsidian, ClawGallery", "메일, GitHub / Gist, 클라우드 드라이브, RSS, 브라우저 기록", "AI 코딩 에이전트 세션 기록(AI Sessions)", "macOS 전용 항목: Apple 캘린더·미리알림, Spotlight, WhatsApp, 카카오톡"],
 "참고: Windows 빌드에서는 Gmail 연결용 Google 로그인이 설정되어 있지 않다고 표시됨", "출처: 앱 설정 화면, docs/datasources/")

menu_slide("기본 메뉴 ① 일반", "menu_m08.png", "어디에 쓰나: 기본 파일 관리자 대체, 화면, 문서 언어",
 ["폴더를 Dazzi로 항상 열기: 탐색기 대신 Dazzi 사용", "다른 앱의 '파일 위치 열기'도 Dazzi로", "화면 모드(라이트 등), 화면 표시 언어", "문서 언어: 스캔·이미지 글자를 읽을 때 쓰는 언어 (기본 한국어·English)", "숨김 파일 보기 등 파일 표시 옵션"],
 None, "출처: 앱 설정 화면")

menu_slide("기본 메뉴 ② 원격 접속", "menu_m09.png", "어디에 쓰나: 같은 계정의 다른 컴퓨터나 폰에서 내 Dazzi 사용",
 ["릴레이에 연결: Dazzi 계정 로그인 필요, 종단간 암호화", "내 다른 컴퓨터: 연결된 기기 목록", "폰·브라우저 QR 바로 접속: QR 페어링 코드 생성", "이 컴퓨터를 절전 상태로 두지 않기: 원격 연결 중 절전 방지", "'외부 에이전트 접근'과 다름: 사람이 접속하는 기능"],
 None, "출처: 앱 설정 화면, docs/agents/remote-agents.md")

menu_slide("기본 메뉴 ③ 개인정보 보호", "menu_m10.png", "어디에 쓰나: 비밀 정보가 색인과 모델 입력에 들어가지 않게 가림",
 ["비밀 정보 가리기: API 키·비밀번호·인증번호를 [REDACTED]로 치환 (기본 꺼짐, 켜면 느려지고 문서 재읽기)", "원격 에이전트(MCP)에 보낼 때 가리기: 기본 켜짐", "글자만 가리며 이미지 속 글자는 못 가림", "시각 파싱으로 비전 모델에 보내는 페이지 이미지는 그대로 나감"],
 "주의: 사내 문서는 이미지 전송이 되는 시각 파싱 옵션을 끄거나 로컬 비전 모델 사용", "출처: 앱 설정 화면")

# 16 설치·첫 설정
s = slide("직접 설치해서 연결하기", "이 PC(Windows 11)에서 Dazzi 0.8.3을 설치하고 로컬 모델에 연결", "설치 파일은 공식 사이트 배포본(약 914MB)이고 사용자 폴더에 설치됩니다. 윈도우용은 코드 서명이 없었습니다.")
pic(s, B + "app_folder.png", 0.6, 1.6, w=5.4, src="폴더 선택 (기본값: 바탕화면·문서·다운로드)")
bullets(s, 6.4, 1.7, 6.5, 5.2, ["설치: 사용자 폴더 설치, 관리자 권한 불필요", "첫 실행: 사용 위치 → 서버 → 모델 → 읽을 폴더 순서", "기본 폴더 3개가 선택되어 있어 개인 폴더가 색인될 수 있음 → 시험용 폴더만 지정", "설치 폴더 권한 오류로 앱이 뜨지 않으면 앱 패키지 읽기 권한 1건을 부여해 해결", "설정 파일: 사용자 폴더의 .autorag/config.json"], 15)

# 17 색인 결과 화면
s = slide("색인 결과 화면", "파일마다 색인 여부가 체크로 표시되고, 읽지 못한 파일은 표시가 비어 있음", "스캔 PDF는 OCR이 꺼져 있어 색인에서 빠졌습니다. 이 표시로 어떤 문서가 검색 대상인지 바로 확인할 수 있습니다.")
pic(s, B + "app_index.png", 0.6, 1.6, w=7.8, src="직접 설치한 Dazzi (시험용 문서 폴더)")
bullets(s, 8.7, 1.8, 4.2, 5, ["docx·xlsx·pptx·pdf·csv·md·txt 색인 완료", "스캔 PDF: 색인 제외 (OCR 꺼짐)", "하위 폴더 포함, 변경 시 자동 반영", "체크 해제로 파일별 색인 제외 가능"], 15)

# 18 한수원 예상질문 (검색 단계)
OURS = json.load(open("C:/lyn/dify-lab/data/autorag/ours_hansu5.json", encoding="utf-8"))
s = slide("한수원 교재 예상질문 5개 (검색 단계)", "교재 99쪽을 색인하고 예상질문을 던져 정답 페이지가 얼마나 위에 나오는지 확인", "여기까지는 Dazzi의 검색만 측정한 결과입니다. 답변 생성은 다음 슬라이드입니다.")
rows = [["질문", "유형", "정답 페이지 순위", "정답 문구 포함"]]
typ = {"Q001": "본문", "Q009": "본문", "Q015": "본문", "Q020": "본문", "Q029": "표"}
for r in H5: rows.append([r["q"], typ[r["id"]], f"{r['rank_doc']}위" if r["rank_doc"] else "5위 밖", "예" if r["rank_kw"] else "아니오"])
table(s, 0.6, 1.7, 12.1, rows, [7.0, 1.2, 2.2, 1.7], 13, 0.62)
bullets(s, 0.6, 5.6, 12.1, 1.5, ["본문 질문 4개는 모두 1위, 표 질문(총 노심 우회 유량)은 5위이고 정답 값이 있는 조각이 나오지 않음", "키워드 모드(임베딩 미사용)에서의 결과. 질문당 검색 약 25초는 명령 실행 방식 때문"], 14)

# 18-2 Dazzi 답변
s = slide("Dazzi 앱의 답변: 로컬 8B 모델로는 부족", "같은 질문을 앱 채팅에 입력 (qwen3.5 8B급, 도구 호출 확인된 모델)", "앱은 모델이 검색 도구를 직접 골라 쓰는 방식입니다. 작은 모델은 이 단계에서 길을 잃었습니다.")
box(s, 0.6, 1.7, 12.1, 0.7, "질문: 가압경수로형 원전은 어느 정도 농축된 우라늄을 연료로 쓰나요?  (정답: 2~5%, 교재 9쪽)", LIGHT, NAVY, 15, True)
table(s, 0.6, 2.7, 12.1, [["관찰", "내용"], ["검색 방식", "교재를 읽지 않고 존재하지 않는 폴더(/mnt/data/search_cache)를 뒤지는 명령을 만들어 냄"], ["답변 언어", "한국어 질문에 영어로 답함"], ["답변 내용", "연료봉 계측 안내관, 냉각수 유량 등 질문과 무관한 내용을 교재 쪽수에 붙여 나열, 농축도는 언급 없음"], ["소요", "59초 동안 생성, 정답 없음"], ["원인", "앱의 답변은 모델이 도구를 계획하고 조합하는 에이전트 방식. 8B급 로컬 모델은 이를 안정적으로 수행하지 못함"]], [2.4, 9.7], 14, 0.65)
bullets(s, 0.6, 6.75, 12.1, 0.6, ["검색 단계는 4/5가 1위였으므로 약점은 검색이 아니라 답변 모델. 이 단계는 큰 모델(클라우드 등)을 전제로 설계됨"], 14)

# 18-3 우리 RAG 답변
s = slide("우리 RAG의 답변: 같은 질문, 같은 PC", "gemma3n e4b (로컬) + 검색 + 재정렬 후 답을 만들고 원본 쪽에 형광펜 표시", "우리 엔진은 검색을 코드가 고정된 순서로 수행하고, 모델은 찾은 근거로 답만 씁니다.")
pic(s, B + "ours_answer.jpg", 0.6, 1.6, w=6.0, src="① 답변 + 출처 쪽 (전체 2.7초)")
pic(s, B + "ours_evidence.jpg", 6.8, 1.6, w=6.0, src="② 출처 쪽 번호를 누르면 원본 스캔 쪽에 근거 줄 형광펜")
bullets(s, 0.6, 5.7, 12.1, 1.3, ["답은 정답(2~5%)이고 출처 쪽 번호가 붙음, 근거 문장이 원본 스캔에서 노란 표시로 확인됨", "모든 처리는 이 PC 안에서 수행 (외부 전송 없음)"], 15)

# 18-4 5문항 비교
s = slide("5문항 답변 비교", "같은 교재, 같은 질문, 로컬 모델만 사용", "우리 RAG는 5문항 모두 정답과 출처 쪽이 나왔습니다. Dazzi 앱은 1문항만 시험했고 정답을 내지 못했습니다.")
ans = {"Q001": "2~5% 농축 UO2", "Q009": "스프링 힘과 계통 압력이 같아지면 개방", "Q015": "회전자 수소, 고정자 수냉", "Q020": "해수로 증기의 잠열을 흡수, 열침원", "Q029": "3.00% (표2-1)"}
rows = [["질문", "우리 RAG 답", "출처", "시간"]]
for o in OURS: rows.append([o["_q"], ans[o["_id"]], "정답 쪽 표시", f"{o['_sec']:.0f}초"])
table(s, 0.6, 1.7, 12.1, rows, [5.2, 4.2, 1.6, 1.1], 13, 0.62)
bullets(s, 0.6, 5.7, 12.1, 1.4, ["Dazzi: 검색은 4/5 정답 1위, 앱 답변은 로컬 8B로 실패 (Q001 시험)", "우리: 5/5 정답, 매번 출처 쪽 번호 표기 (첫 질문 24초는 모델 적재 시간)"], 14)

# 18-5 차이
s = slide("Dazzi와 우리 RAG, 무엇이 다른가", "목표가 다르므로 장단이 갈린다", "Dazzi는 개인 PC의 여러 종류 파일을 찾아주는 범용 에이전트, 우리는 정해진 교재에 정확히 답하는 엔진입니다.")
table(s, 0.6, 1.7, 12.1, [["항목", "Dazzi", "우리 RAG"], ["목적", "개인 PC의 다양한 파일을 찾고 정리", "정해진 교재에 정확히 답"], ["검색 구성", "키워드(+선택 임베딩), 이번 시험은 키워드만", "의미 검색(bge-m3) + 키워드(BM25) + 재정렬"], ["답변 방식", "모델이 도구를 골라 쓰는 에이전트", "코드가 고정한 검색 순서, 모델은 답만 작성"], ["필요한 모델", "도구 호출을 잘하는 큰 모델", "작은 로컬 모델로 충분 (gemma3n e4b)"], ["근거 표시", "번호 인용, 원문 위치", "출처 쪽 + 원본 스캔에 형광펜"], ["문서 형식", "HWP·PDF·DOCX·XLSX 등을 바로 읽음", "교재 PDF에 최적화, 다른 형식은 변환 필요"], ["강점", "범용성, 자동화, 데이터 소스 연결", "정확도, 속도, 완전 로컬, 근거 확인"], ["약점", "작은 로컬 모델로는 답이 불안정", "새 문서 형식 입구는 직접 만들어야 함"]], [2.2, 4.9, 5.0], 13, 0.6)


# ===== 우리 PC 문서 시험 =====
OURS2 = json.load(open("C:/lyn/dify-lab/data/manual/ours_t1m.json", encoding="utf-8"))
CLD = json.load(open("C:/lyn/dify-lab/data/manual/dazzi_cloud_t1m.json", encoding="utf-8"))
s = slide("우리 PC 문서로 비교 시험", "로보스타 T1M 제어기 설명서(PDF 77쪽)로 Dazzi 클라우드와 우리 RAG를 비교", "같은 PDF, 같은 5문항. 우리 RAG는 이 설명서에 맞춘 조정을 하지 않았고 프롬프트의 문서 이름만 바꿨습니다.")
table(s, 0.6, 1.7, 12.1, [["", "Dazzi (AutoRAG) 클라우드", "우리 RAG (로컬)"], ["답변 모델", "DeepSeek V4.1 Flash (Dazzi Models)", "gemma3n e4b (이 PC)"], ["검색·재정렬", "Jev 판별 + qwen3-reranker-8b, 키워드 색인", "bge-m3 의미 검색 + 키워드 + bge 재정렬"], ["문서 처리", "앱이 PDF를 읽어 색인 (OCR 끔)", "쪽 단위로 잘라 색인 (그림은 미색인)"], ["외부 전송", "질문과 검색된 조각이 외부로 나감", "없음"], ["질문", "표 1, 그림 1, 내용 3 (정답을 PDF에서 미리 확인)", "같음"]], [2.2, 5.0, 4.9], 13, 0.62)
bullets(s, 0.6, 5.6, 12.1, 1.5, ["질문: ① Point 최대 개수(표) ② 설치 공간 그림 ③ 점검 전 대기 시간 ④ 전원 차단 시 Z축 ⑤ 설치 불가 환경", "Dazzi 앱 화면 캡처는 못 했고, 같은 엔진을 명령줄(autorag search)로 실행한 답변을 사용"], 14)

s = slide("PC 문서 시험 결과", "정답은 클라우드 5/5, 우리 RAG 4/5", "그림 질문만 갈렸습니다. 클라우드는 그림 대신 그림에 적힌 치수를 글로 풀어 주었고, 우리 RAG는 그림 조각이 색인에 없어 실패했습니다.")
okc = ["정답 (40,000개)", "그림 대신 치수 안내 (100/50/50/100mm, 전면 250mm)", "정답 (3분 이상)", "정답 (5~10mm 하강)", "정답 (6가지 환경 나열)"]
oko = ["정답 (40,000개, 18쪽)", "실패 (그림을 찾지 못함)", "정답 (3분 이상, 9쪽)", "정답 (5~10mm 하강, 9쪽)", "정답 (가연성 가스, 금속 칩 등, 19쪽)"]
rows = [["유형", "질문", "Dazzi 클라우드", "시간", "우리 RAG", "시간"]]
for i, (c, o) in enumerate(zip(CLD, OURS2)): rows.append([c["type"], c["q"], okc[i], f"{c['sec']:.0f}초", oko[i], f"{o['sec']:.0f}초"])
table(s, 0.5, 1.6, 12.3, rows, [0.7, 3.6, 3.2, 0.8, 3.2, 0.8], 11, 0.8)
bullets(s, 0.6, 6.3, 12.1, 0.9, ["시간: 클라우드는 모델이 도구를 여러 번 호출해 55~115초, 우리는 3~5초 (첫 질문은 모델 적재로 49초)"], 13)

s = slide("그림 질문 상세", "정답은 설명서 20쪽 '설치 공간 확보' 그림 (100mm / 50mm 이격)", "클라우드는 읽기 전용 모드라 그림을 이미지로 추출하지 못한다고 밝히고 그림에 적힌 숫자를 글로 정리했습니다.")
pic(s, B + "t1m_p20_crop.png", 0.6, 1.8, w=4.9, src="원본: T1M 설명서 20쪽 상단 (아래쪽 그림은 렌더러 문제로 생략)")
box(s, 5.7, 1.6, 7.1, 0.6, "Dazzi 클라우드", LIGHT, NAVY, 15, True)
bullets(s, 5.7, 2.3, 7.1, 2.2, ["그림 자체는 표시 못 함 (읽기 전용 세션이라 이미지 추출 불가)", "그림의 수치를 글로 정리: 100·50·50·100mm 이상, 전면 250mm", "팬 강제 송풍, 보호 Cover, T/P 보관부 조건까지 함께 설명"], 13)
box(s, 5.7, 4.5, 7.1, 0.6, "우리 RAG", LIGHT, NAVY, 15, True)
bullets(s, 5.7, 5.2, 7.1, 1.8, ["정답 쪽(20쪽)은 후보 1위였지만 답은 '그림을 찾지 못했다'", "원인: 이 PDF에는 교재에서 쓰던 그림 추출·색인을 적용하지 않음", "개선: 같은 그림 추출 단계를 넣으면 그림과 쪽을 함께 보여줄 수 있음"], 13)

s = slide("PC 문서 시험 해석", "작은 표본이지만 방향은 분명하다", "5문항은 표본이 작아 우열을 단정하지 않습니다. 설계 차이가 결과에 어떻게 나타났는지만 정리했습니다.")
table(s, 0.6, 1.7, 12.1, [["관찰", "의미"], ["내용·표 질문은 양쪽 모두 정답", "정해진 문서 한 권 안에서는 작은 로컬 모델 + 좋은 검색으로 충분"], ["우리 RAG가 15~20배 빠름", "검색 순서를 코드로 고정해 모델 호출이 1회, 클라우드는 도구 호출을 여러 번"], ["그림 질문에서 갈림", "클라우드는 그림의 글자까지 읽어 설명, 우리는 그림 색인이 없으면 실패"], ["클라우드는 설명이 풍부", "조건·이유·관련 사양까지 덧붙임, 우리는 정답과 출처 쪽 위주"], ["외부 전송 여부", "클라우드는 질문과 조각이 밖으로 나감, 우리는 이 PC 안에서 끝남"], ["우리 RAG는 문서별 조정을 안 했음", "처음 보는 PDF도 색인만으로 4/5, 그림 단계만 추가하면 개선 여지"]], [4.0, 8.1], 13, 0.68)

# 19 여러 형식
s = slide("여러 형식 문서 시험", "8개 형식 72개 문서(방해 문서 63개 포함), 24문항", "비교 조건: Dazzi는 검색만 측정, 의미 검색·재정렬 없음. 자세한 비교는 별도 대시보드(단계29)를 참고합니다.")
table(s, 0.6, 1.7, 7.3, [["지표", "결과 (24문항)"], ["정답 문서 1위", "14"], ["정답 문서 상위 5위 안", "21"], ["정답 문구 포함", "21"], ["스캔 3문항 (OCR 끔)", "0 → OCR 켜면 3"], ["검색 속도", "질문당 약 29초 (명령 호출 방식)"], ["72개 문서 색인", "약 4분 (최초 6분, 구성 요소 내려받기 포함)"]], [3.6, 3.7], 14, 0.6)
bullets(s, 8.3, 1.8, 4.6, 5, ["설치 직후 8개 형식을 모두 읽음", "방해 문서가 섞이면 식별자·표 질문에서 순위가 밀림", "버전 구분(초안/수정본)은 둘 다 후보로 올림"], 15)

# 20 확인한 점
s = slide("시험에서 확인한 점과 주의점", "도입 전에 알아둘 실무 사항", "로컬 모델로 앱의 답변 기능을 쓰려면 도구 호출을 지원하는 모델이 필요하고, 응답 속도도 따져봐야 합니다.")
table(s, 0.6, 1.7, 12.1, [["항목", "확인 내용", "조치"], ["도구 호출", "gemma3n:e4b는 도구 호출 미지원 → 에이전트 불가", "도구 호출 지원 모델(qwen3:8b 등) 사용"], ["서버 주소", "Ollama는 주소 끝에 /v1 필요, 없으면 404", "baseUrl을 .../v1 로 지정"], ["추론 옵션", "생각(reasoning)을 지원하지 않는 모델에 옵션이 켜져 오류", "모델별로 reasoning 끄기"], ["응답 속도", "로컬 8B는 답변이 엉뚱함(검색 도구를 잘못 호출)", "큰 모델 사용, 또는 검색만(Lite) 사용"], ["기본 폴더", "개인 폴더 3개가 기본 선택", "처음에 대상 폴더만 지정"], ["설치 파일", "윈도우용 코드 서명 없음, 설치 폴더 권한 오류 발생 가능", "출처 확인, 권한 1건 부여"], ["기본 클라우드", "판단·재정렬·질문분해 모델이 기본 클라우드", "로컬로 바꾸려면 설정 변경"]], [2.0, 6.0, 4.1], 12, 0.62)

# 21 시사점
s = slide("우리 RAG에 참고할 점", "Dazzi에서 가져올 만한 설계", "우리 RAG의 목표는 어떤 문서가 들어와도 처리하는 것이므로, 형식별 입구를 정리하는 부분이 가장 직접적인 시사점입니다.")
table(s, 0.6, 1.7, 12.1, [["Dazzi의 방식", "우리 RAG에 적용 검토"], ["형식별 파서를 프로그램에 내장 (HWP·PDF·DOCX·XLSX·PPTX)", "문서 입구 파서를 정식으로 도입 (현재는 변환기를 임시로 사용)"], ["읽은 결과를 미러로 보관, 변경분만 재처리", "증분 색인과 재처리 무효화 규칙"], ["중복·버전 묶음 (dupey)", "계약서 초안/수정본 같은 문서군 처리"], ["근거 번호와 원문 위치 연결", "현재 쪽 단위 인용을 문장 단위 근거로 확장"], ["판단 모델로 분해·검색 여부 결정", "복합 질문 분해 단계 시험"], ["MCP로 외부 에이전트에 검색 제공", "사내 에이전트 연동 창구"]], [6.0, 6.1], 14, 0.65)

# 22 부록 설치
s = slide("부록 1. 엔진만 설치해서 써보기", "앱 없이 CLI로 같은 엔진 사용", "Node 24 이상, 메모리 8GB 이상 필요. 첫 색인 때 검색 엔진(MinSync)을 자동 설치합니다.")
table(s, 0.6, 1.7, 12.1, [["명령", "설명"], ["npm install -g @autorag/librarian", "설치"], ["autorag setup", "환경·소스 점검"], ["autorag refresh", "색인 갱신"], ["autorag status --json", "색인 상태"], ["autorag lite retrieve \"질문\" --top-k 5", "모델 없이 검색 결과만 반환"], ["autorag health", "모델 연결 점검"], ["autorag duplicates", "중복·버전 스캔"], ["autorag watch", "폴더 변경 감시"]], [5.6, 6.5], 14, 0.55)

# 23 부록 문서
s = slide("부록 2. 참고 자료", "출처")
bullets(s, 0.6, 1.6, 12, 5, ["공식 사이트: dazziapp.com (다운로드·요금제 안내)", "소스 저장소: Marker-Inc-Korea/AutoRAG (엔진, 문서), 앱은 별도 저장소", "사내 문서: AutoRAG 소스 정밀 분석, 우리RAG vs Dazzi 비교 대시보드(단계29)", "시험 환경: Windows 11, Dazzi 0.8.3, 로컬 Ollama(qwen3:8b), 모두 오프라인 범위에서 수행", "모든 수치는 이 PC에서 직접 측정한 값이며 가상 문서와 교재 일부(99쪽)를 사용"], 16)
prs.save(OUT); print("saved", OUT, N[0], "slides")
