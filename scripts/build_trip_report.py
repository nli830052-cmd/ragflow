"""출장보고서 docx (디자인 없이 단순 서식). Usage: python -X utf8 scripts/build_trip_report.py"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
OUT = r"C:\lyn\RAGFlow\ragflow\docs\aiconference_autorag\출장보고서_AutoRAG_Agent_컨퍼런스_사진포함.docx"
d = Document()
for s in d.sections: s.top_margin = s.bottom_margin = Cm(1.3); s.left_margin = s.right_margin = Cm(1.8)
st = d.styles["Normal"]; st.font.name = "맑은 고딕"; st.font.size = Pt(9); st.element.rPr.rFonts.set(qn("w:eastAsia"), "맑은 고딕")
st.paragraph_format.space_after = Pt(1.5); st.paragraph_format.line_spacing = 1.08
def P(t="", b=False, sz=None, al=None, after=None):
    p = d.add_paragraph(); r = p.add_run(t); r.bold = b
    if sz: r.font.size = Pt(sz)
    if al: p.alignment = al
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p
def H(t): p = P(t, True, 11, after=3); p.paragraph_format.space_before = Pt(8); return p
def S(t): p = P(t, True, 10, after=1); p.paragraph_format.space_before = Pt(4); return p
def B(t, lead=None):
    p = d.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(1)
    if lead: p.add_run(lead).bold = True
    p.add_run(t); return p
def T(rows, widths, head=True):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            cell = t.cell(i, j); cell.width = Cm(widths[j]); cell.text = ""
            run = cell.paragraphs[0].add_run(c); run.font.size = Pt(9); run.bold = head and i == 0
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    d.add_paragraph().paragraph_format.space_after = Pt(0)

P("출 장 보 고 서", True, 16, WD_ALIGN_PARAGRAPH.CENTER, 6)
T([["행사명", "AutoRAG Agent Open-source Conference 2026 (강연 및 AutoRAG Dazzi 핸즈온)", "출장 일시", "2026. 12. 14."],
   ["출장자", "[입력]", "장소", "[입력]"],
   ["출장 목적", "에이전트 시대의 RAG 동향 파악 및 AutoRAG(Dazzi)의 당사 적용 가능성 검토", "", ""]], [2.3, 8.2, 2.3, 4.2], head=False)
d.tables[0].cell(2, 1).merge(d.tables[0].cell(2, 3))

def IMGS(files, caps):
    t = d.add_table(rows=2, cols=len(files))
    for j, (fn, cp) in enumerate(zip(files, caps)):
        c = t.cell(0, j); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraphs[0].add_run().add_picture("C:/lyn/dify-lab/data/trip/img/" + fn, width=Cm(5.4))
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
        k = t.cell(1, j); k.text = ""; r = k.paragraphs[0].add_run(cp); r.font.size = Pt(8); k.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        k.paragraphs[0].paragraph_format.space_after = Pt(0)
    d.add_paragraph().paragraph_format.space_after = Pt(0)

H("1. 컨퍼런스 강의 요약")
P("참석한 강연 3건의 핵심을 정리하였다. (강연 슬라이드 사진과 녹음 기준이며, 수치는 발표자가 제시한 값이다.)", after=2)
S("1) 업스테이지 — 「Grep이면 충분한가? 에이전트 시대의 RAG란」 (남대현 Lead Solutions Architect)")
B("RAG는 2023년 Naive RAG(질문→임베딩→벡터 DB top-k→LLM) → 2024년 Advanced RAG(질의 변환·하이브리드 검색·리랭킹) → 2024~25년 Modular RAG를 거쳐, 2025~26년에는 에이전트가 검색 부품을 도구로 골라 쓰는 단계로 이동하였다.", "배경: ")
B("코딩 에이전트는 초기의 벡터 인덱스 방식을 버리고 glob·grep·read를 필요한 만큼 반복하는 Agentic Search로 바뀌었다. 이유는 ① 정확성(grep은 일치하는 곳 전부, 벡터는 비슷한 K개만), ② 최신성(인덱스는 과거 복사본, 에이전트는 지금 파일을 읽음), ③ 운영(청킹·동기화·재임베딩·권한·랭킹 인프라가 불필요).", "코드에서는 grep이 이긴다: ")
B("Cursor는 grep에 시맨틱 검색을 더해 코드베이스 질의 정확도가 평균 12.5% 올랐고, Claude Projects는 지식이 컨텍스트 한도에 가까워지면 RAG로 자동 전환한다. 즉 이름을 모르거나 양이 넘치면 미리 만든 색인이 다시 필요하다.", "그러나 grep만으로는 부족: ")
B("기업 고객은 '어느 파일'이 아니라 '어느 문서의 어느 위치'를 근거로 요구한다(청크 ID·문서 내 좌표·답변 속 인용 위치 제공). 검색 방식(dense·BM25·hybrid)은 모드로 고르게 하고, 청크는 1,000토큰·오버랩 200을 기준으로 한다.", "기업 문서 현장: ")
B("문서가 들어올 때 읽어 두고(Document Parse), 색인해 두고(의미+키워드 하이브리드), 뽑아 두고(Studio Workflow: 분류·추출값을 표로 저장), 이어 둔다(Studio 온톨로지: 지식 그래프 자동 생성). 파싱 효과는 스캔·차트·표가 많은 문서에서 크고(OHR-Bench 답변 F1 50.7 vs 단순 파싱 44.9), 깨끗한 디지털 문서에서는 검색 설계가 차이를 만든다. '영수증 총액'처럼 문서 전체를 봐야 하는 질문은 청크 검색이 아니라 사전 추출값 조회로 푼다.", "미리 해 둘 것: ")
B("온톨로지는 정교함보다 검색 성능이 목표이며(자동 생성 후 사람은 검토만), 여러 문서를 잇는 질문과 작은 모델에서 효과가 컸다. 그래프는 '찾는 길'로 쓸 때만 효과가 있었다.", "초기 실험 결과: ")

IMGS(["u1.jpg","u2.jpg","u3.jpg"], ["[그림 1] RAG 3년: 파이프라인에서 에이전트로","[그림 2] Agentic Search의 검색 과정(glob→grep→read)","[그림 3] Studio 온톨로지: 일반 RAG·Agentic Search 비교"])
S("2) 브레인크루 — 「에이전트 RAG의 스케일」 (이경록 대표)")
B("사내 문서 약 11만 건(문서당 3천 쪽 이상), 고객사 요구 정확도 98% 이상, 금융권 보안 환경이라 오픈 모델로 구축.", "사업 조건: ")
B("문서가 많아지면 유사 정보가 늘어 유사도 차이가 벌어지지 않고, 약관처럼 공통 문구가 많은 문서는 상품별 차이를 가리기 어렵다. top-K를 늘리면 노이즈가 늘어 정밀도가 떨어지고, 오픈 모델에서는 곧 환각으로 이어졌다.", "벡터 검색의 한계: ")
B("처음부터 한 번에 가져오는 방식을 배제하고 도구 호출을 단계적으로 수행하게 설계했다(예: 첫 호출에서 6개, 부족분을 새 질의로 보충, 마지막 한 조각을 추가 호출로 채움).", "에이전틱 RAG: ")
B("검색 범위(연도·상품명 등 정형화 가능한 값)를 먼저 좁힌 뒤 문자열 일치로 찾는다. 청크 번호가 순차적이라 '앞뒤로 슬라이딩'하며 예외 조항을 이어 읽을 수 있다. 11만 건 전체 탐색은 불가능하므로 원본 청크를 DB에 올리고 grep을 SQL 질의로 변환하는 '가상 폴더'를 도입했다(탐색 60초 초과·타임아웃 → 0.5~1초). 의미가 모호할 때는 하이브리드 검색, 표현이 일치할 때는 grep을 쓴다.", "grep 도구(grep_documents): ")
B("도구 사용 지침을 마크다운 스킬로 업무별(약관·계약 검토 등)로 제공하자 생소한 도구도 잘 사용했다. grep 단계에서 약 85%, 스킬 적용 후 Context Recall 100%·Answer Accuracy 99%·Precision 91%를 기록했고, 메모리가 쌓일수록 검색이 좋아졌다. 남은 과제는 도구·스킬 사용 시 약 50초의 지연이다.", "스킬과 성과: ")

S("3) AutoRAG Agent 소개 (김동규, 키노트)")
B("개인 PC의 폴더·메일·메신저를 옮기지 않고 제자리에서 검색하는 '개인 사서 에이전트'. 질문 하나가 8단계(라우팅→질문 분해→소스 선택→병렬 검색→읽기→빠른 답 후 검증→인용 정리→메모리)를 거치며, 결정 모델(Jev)이 라우팅·분해·증거 지지 판정을 맡는다. Claude Code 대비 약 2.6배 빠르고 약 1.5배 저렴하다고 소개하였다.")

H("2. AutoRAG Dazzi 활용")
S("1) Dazzi란")
P("Dazzi는 AutoRAG 오픈소스 엔진(TypeScript, Apache-2.0)을 뒤에 둔 공식 데스크톱 앱(Mac·Windows)으로, 파인더와 유사한 화면에서 파일 탐색·검색·AI 대화를 한 번에 한다. 저장소를 분석한 결과, 공개된 것은 엔진이며 앱 화면 소스는 포함되어 있지 않다(예전 AutoRAG는 'RAG 파이프라인 자동 최적화' 도구였으나 현재는 legacy로 이동).", after=2)
S("2) 핸즈온에서 확인한 주요 기능")
B("답변에 근거 번호가 붙고, 클릭하면 문서 내 근거 위치가 표시된다. 웹 검색과 로컬 파일을 함께 찾아 대조한다. 먼저 빠른 답을 낸 뒤 결정 모델이 추가 검색 필요 여부를 판단하고, 필요하면 수정한다.", "근거 표시 검색: ")
B("동일본(SHA-256)과 유사본(파싱 결과 겹침)을 묶어 Latest·Similar·Exact로 표시하고 변경점을 비교한다. 별도 오픈소스(dupey)로 분리되어 있다.", "중복·버전 관리: ")
B("HWP·PDF·DOCX는 kordoc 파서로 읽어 마크다운으로 저장하고, 이미지·스캔은 OCR을 옵션으로 켠다. 한국어 문서(중첩 표 등)를 겨냥한 점이 특징이다. 에이전트가 grep을 쓰면 원본이 아니라 파싱본에서 찾도록 자동 연결된다.", "한국어 파싱: ")
B("한국어에서는 BM25(상대적으로 약함)·학습형 희소 검색(SPLADE, 299MB)·밀집 임베딩(1.2GB, 선택) 중 SPLADE가 가장 좋았다고 한다(발표자 PC 폴더 약 2,000개·질문 594개 기준 R@5 0.825 vs BM25 0.732). 발표자도 '모든 데이터에 맞는 만능 방법은 없다'며 여러 방식을 함께 켜고 재순위하도록 했다.", "검색 방식: ")
B("검색 범위·제외 폴더(시스템·세션 기록 등)·최신화 주기 설정. 폴더 감시 자동화(스크린샷 이름 변경, 영수증→CSV 정리, HWP→PDF 변환, 논문 요약 등). 권한은 '읽기 전용'(OS 샌드박스로 수정 차단)과 '전체 허용' 중 선택.", "설정·자동화·권한: ")
B("릴레이 서버를 통해 Claude 등 외부 에이전트에서 내 PC를 검색할 수 있고(QR 원격 접속 포함), 개인정보는 탐지 모델로 가려 전송한다. 질문·발췌가 LLM으로 나가므로 보안이 중요하면 로컬 LLM·로컬 결정 모델을 연결한다(발표자 설명: 약 35B급 로컬 모델이면 상용 모델과 답변 품질 차이가 크지 않다고 함 — 미검증).", "외부 연동·보안: ")
IMGS(["a1.jpg","a2.jpg","a3.jpg"], ["[그림 4] 질문 하나가 지나가는 8단계(핸즈온 자료)","[그림 5] 한국어 검색: SPLADE 0.825 vs BM25 0.732","[그림 6] grep은 원본이 아닌 파싱본 위에서 수행"])
S("3) 당사 구성(교재 RAG)에 붙여 본 시험 결과")
P("오픈소스를 분석해 적용 가능한 방법을 당사 평가셋(100문항, 정답 쪽이 있는 94문항 기준)에서 로컬 환경으로 시험하였다.", after=2)
T([["시험 항목", "결과", "판단"],
   ["정확 문자열 검색(grep) 합치기", "상위 4쪽 안 정답 92→93, 나빠진 질문 0", "보조 채널 채택 후보"],
   ["표 행을 한 줄 문장으로 변환", "표 질문 1위 정답 37→33", "채택 안 함(현행 유지)"],
   ["인용 원장 검증", "검색 밖 쪽 인용 0건(92건 중)", "이미 충족, 추가 효과 없음"],
   ["로컬 모델 확률 판정", "오답 탐지 AUC 0.45(우연 수준)", "오답 탐지에 부적합"],
   ["SPLADE 희소 검색", "모델 설치 승인 후 시험 예정", "미완료"]], [5.2, 6.8, 5.0])
S("4) 적용 의견")
P("현재 AutoRAG의 기능들을 면밀히 살펴보고, 이를 당사 RAG에 어떻게 적용할 것인지 검토하고 있음.", after=2)
B("당사 RAG는 상위 4쪽 안 정답 92/94로 검색 수준이 이미 높아 검색 보강의 개선 폭은 제한적임. 정확 문자열 위주의 질문 세트를 별도로 구성하여 grep·SPLADE의 효과를 확인한 뒤 반영 여부를 결정할 계획임.")
B("강연에서 공통으로 강조한 '검색 범위 좁히기 → 정확 일치 → 앞뒤 문맥 확장', '문서 입수 시 사전 추출', '근거 위치 제시'는 교재(쪽 단위) RAG에도 적용 가능한 사항으로 판단함. 근거 위치 표시는 이미 구현되어 있음.")
B("질문·발췌가 외부로 전송되는 구성(클라우드 결정 모델, 릴레이, 호스팅 모델)은 당사 오프라인 원칙과 상충하므로 도입을 보류하고, 로컬 구성 범위 내에서만 활용함.")

H("3. 향후 계획")
B("AutoRAG 기능 검토 결과를 바탕으로 당사 적용 방안에 대한 내부 토의 및 테스트 진행.", "내부 토의 및 테스트: ")
B("SPLADE 및 grep 보조 채널 시험 완료(정확 문자열 질문 세트 작성 후 비교).", "시험 항목: ")
B("재순위 후보 수 확대, 채널 순위 교차 합치기 등 오픈소스 분석에서 도출한 항목을 순차 수행.", "추가 검토: ")
B("시험 결과와 적용 방안을 정리하여 별도 보고.", "결과 보고: ")
d.save(OUT); print("saved", OUT)
