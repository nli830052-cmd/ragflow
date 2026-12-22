"""Builds the experiment log workbook for the scanned-PDF (Hansu) RAG experiment.
Re-run after editing the data lists below. Usage: python -X utf8 scripts/build_hansu_xlsx.py"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
F = "Arial"
HEAD = PatternFill("solid", fgColor="1F3864"); INPUT = PatternFill("solid", fgColor="FFFF00")
thin = Side(style="thin", color="BBBBBB"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
STATUS_FILL = {"완료": "C6EFCE", "진행": "FFEB9C", "예정": "DDEBF7", "보류": "E7E6E6", "미실시": "DDEBF7", "실패": "FFC7CE"}

wb = Workbook()


def sheet(title, headers, rows, widths, first=False, status_col=None):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for c, h in enumerate(headers, 1):
        x = ws.cell(1, c, h); x.font = Font(name=F, bold=True, color="FFFFFF"); x.fill = HEAD
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); x.border = BOX
    for r, row in enumerate(rows, 2):
        for c, v in enumerate(row, 1):
            x = ws.cell(r, c, v); x.font = Font(name=F, size=10); x.border = BOX
            x.alignment = Alignment(vertical="top", wrap_text=True)
        if status_col:
            s = ws.cell(r, status_col)
            if s.value in STATUS_FILL: s.fill = PatternFill("solid", fgColor=STATUS_FILL[s.value])
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"; ws.row_dimensions[1].height = 30
    return ws


# ---- 1. 안내
ws = wb.active; ws.title = "안내"
info = [
    ("스캔 PDF RAG 실험 기록", None),
    ("대상 문서", "한수원_신입계통기초1(표준형)1.pdf (원자력계통기초 I, 106쪽, 120MB, 순수 스캔)"),
    ("목적", "스캔 문서(한글 본문 + 표 + 그림)에 RAG 방법론을 단계별로 적용·비교하고, 각 단계의 시행 과정과 결과를 기록한다."),
    ("범위", "전체 106쪽 중 약 30쪽 표본으로 먼저 비교한다. 전체 처리는 방법이 정해진 뒤에 한다."),
    ("환경", "Windows 11, RTX 4060 8GB(임베딩·리랭커·LLM 공유), Dify 1.19.0 로컬, 문서는 외부로 보내지 않음"),
    ("시트 구성", "단계별 계획 / 시행기록 / 문서진단 / OCR비교 / 이슈·결정"),
    ("상태 값", "완료 · 진행 · 예정 · 보류 · 실패"),
    ("입력 셀", "노란색 셀은 측정 후 채우는 칸입니다. 계산 칸(쪽당 시간 등)은 수식이라 입력하지 않습니다."),
    ("작성일", "2026-11-19 (이후 시행 때마다 갱신)"),
    ("주의", "'예정' 항목의 결과는 아직 측정하지 않은 것입니다. 빈 칸을 추정값으로 채우지 않습니다."),
]
for i, (k, v) in enumerate(info, 1):
    a = ws.cell(i, 1, k); a.font = Font(name=F, bold=True, size=14 if i == 1 else 10)
    if v: b = ws.cell(i, 2, v); b.font = Font(name=F, size=10); b.alignment = Alignment(wrap_text=True, vertical="top")
ws.column_dimensions["A"].width = 16; ws.column_dimensions["B"].width = 100

# ---- 2. 단계별 계획
plan = [
    (0, "문서 진단", "-", "글자 레이어 유무, 해상도, 이미지 비율", "PyMuPDF (scripts/inspect_pdf.py)", "완료", "스캔본 확인. 문서진단 시트 참조"),
    (1, "전처리", "원본 / 비침 제거·이진화 / 해상도 축소(600→300dpi)", "OCR 오류율(CER), 쪽당 시간", "OpenCV", "예정", "뒷면 글자가 비치는 쪽 포함"),
    (2, "파싱·OCR", "RapidOCR(글자만) / Docling(구조 포함) / MinerU(설치 가능 시)", "CER, 표 구조 복원, 그림 캡션·영문 라벨 인식, 시간", "RapidOCR(PP-OCRv5 한국어), Docling GPU 서버", "진행", "RapidOCR 설치 완료, 동작 확인 중"),
    (3, "표·그림 처리", "표: OCR만 vs 구조 인식 / 그림: 캡션만 vs 비전 모델 설명", "표 칸 대응 정확도, 그림 관련 질문 해결 여부", "Docling TableFormer, Ollama 비전 모델(선택)", "예정", "OCR 결과를 본 뒤 비전 모델 필요 여부 판단"),
    (4, "청킹", "Dify 기본(512) vs 제목 기준 구조 청킹", "Recall@K, Precision@K, MRR (오타 허용 판정)", "Dify, scripts/run_eval.py(수정 필요)", "예정", "OCR 오타 때문에 정확 일치 판정 대신 유사도 판정 필요"),
    (5, "임베딩·검색", "Vector vs Vector+Rerank", "Recall@K, MRR", "bge-m3(GPU), bge-reranker-v2-m3(GPU)", "예정", "Dify 키워드 검색은 한국어 미지원(Jieba)이라 Hybrid 대신 Rerank"),
    (6, "답변 생성", "로컬 LLM + 출처 표시", "근거 포함 답변 비율, 거절 정확도, 환각", "Ollama (phi4-mini, gemma3n 등)", "예정", "이전 하천 매뉴얼 실험과 같은 방식"),
    (7, "그림 검색(Visual RAG)", "ColPali 등 페이지 이미지 검색", "-", "-", "보류", "8GB GPU 여유 부족. 그림 질문 비중 확인 후 결정"),
]
sheet("단계별 계획", ["단계", "항목", "비교 대상", "측정 지표", "사용 도구", "상태", "비고"], plan, [7, 16, 46, 36, 36, 9, 46], status_col=6)

# ---- 3. 시행기록
log = [
    (1, "2026-11-19", 0, "문서 진단", "PDF 메타·글자 레이어·이미지 확인 (5쪽 간격 22쪽 표본)", "scripts/inspect_pdf.py", "106쪽, 120MB. 표본 22쪽 모두 글자 0자, 전 쪽이 한 장짜리 JPEG(4961x7016). 복합기(Samsung) 스캔", "완료", "Dify 기본 파서로는 추출 불가"),
    (2, "2026-11-19", 0, "내용 확인", "p3(표지), p30(본문), p70(그림 포함) 이미지 확인", "PyMuPDF 렌더링 70dpi", "한국어 본문 중심. 뒷면 글자 비침. 표지에 포스트잇. p70에 영문 라벨 그림과 한글 캡션", "완료", "표 비중은 아직 세지 않음"),
    (3, "2026-11-19", 0, "도구 확인", "PC에 OCR 도구 유무 확인", "import 검사", "tesseract, easyocr, rapidocr, paddleocr, docling 모두 없음. onnxruntime 1.20.1, torch 2.12(CUDA) 있음", "완료", ""),
    (4, "2026-11-19", 2, "RapidOCR 설치", "pip install rapidocr", "scripts/ocr_rapid.py", "설치됨", "완료", ""),
    (5, "2026-11-19", 2, "RapidOCR 동작 확인", "한국어 PP-OCRv5로 p30, p70 시험", "scripts/ocr_rapid.py", "1차 'Invalid OCR configuration' 오류: 검출 모델 기본 크기(small)가 v5에 없음. mobile로 지정하도록 수정함. 수정 후 실행 결과는 확인하지 못함", "진행", "재실행 필요"),
]
sheet("시행기록", ["번호", "일자", "단계", "시행 내용", "상세", "스크립트/도구", "결과 요약", "상태", "비고"],
      [(a, b, c, d, e, f, g, h, i) for a, b, c, d, e, f, g, h, i in [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]) for r in log]],
      [6, 12, 6, 18, 36, 26, 60, 8, 24], status_col=8)

# ---- 4. 문서진단
diag = [
    ("총 쪽수", 106, "쪽", "PyMuPDF"), ("파일 크기", 119923833, "byte", "파일 속성"),
    ("표본 쪽수", 22, "쪽", "5쪽 간격 추출"), ("글자 레이어 있는 쪽(표본)", 0, "쪽", "50자 이상 기준"),
    ("전면 이미지 쪽(표본)", 22, "쪽", "이미지 면적 80% 초과"),
    ("이미지 크기", "4961 x 7016", "px", "JPEG, A4 기준 약 600dpi"), ("생성 장비", "Samsung MFP (X401LX)", "", "PDF 메타데이터"),
]
ws = sheet("문서진단", ["항목", "값", "단위", "측정 방법"], diag, [30, 28, 8, 28])
ws.cell(10, 1, "글자 레이어 비율(표본)").font = Font(name=F, bold=True, size=10)
ws.cell(10, 2, "=B5/B4").number_format = "0%"; ws.cell(10, 2).font = Font(name=F, size=10)
ws.cell(11, 1, "쪽당 평균 용량(MB)").font = Font(name=F, bold=True, size=10)
ws.cell(11, 2, "=B3/1048576/B2").number_format = "0.00"; ws.cell(11, 2).font = Font(name=F, size=10)

# ---- 5. OCR비교 (측정 후 입력)
hdr = ["엔진", "전처리", "표본 쪽수", "총 시간(초)", "쪽당 시간(초)", "정답 있는 쪽 수", "CER 평균", "영문 라벨 인식", "표 구조 복원", "메모"]
cmp_rows = [
    ("RapidOCR(PP-OCRv5 한국어)", "원본 200dpi"), ("RapidOCR(PP-OCRv5 한국어)", "비침 제거·이진화"),
    ("RapidOCR(PP-OCRv5 한국어)", "300dpi 축소"), ("Docling(GPU)", "원본"), ("MinerU", "원본(설치 가능 시)"),
]
ws = sheet("OCR비교", hdr, [(e, p, None, None, None, None, None, None, None, "미실시") for e, p in cmp_rows], [28, 20, 10, 12, 12, 14, 10, 14, 14, 30])
for r in range(2, 2 + len(cmp_rows)):
    ws.cell(r, 5, f'=IFERROR(D{r}/C{r},"")').number_format = "0.0"
    for c in (3, 4, 6, 7, 8, 9): ws.cell(r, c).fill = INPUT
    ws.cell(r, 7).number_format = "0.0%"
    for c in (5,): ws.cell(r, c).font = Font(name=F, size=10)
ws.cell(2 + len(cmp_rows) + 1, 1, "CER = 문자 오류율(정답 대비 치환·삭제·삽입 글자 수 / 정답 글자 수). 정답은 5쪽을 옮겨 적은 텍스트 기준이며 사용자 검수 전 값은 잠정치입니다.").font = Font(name=F, size=9, italic=True)

# ---- 6. 이슈·결정
issues = [
    ("2026-11-19", "OCR 엔진", "PaddleOCR 본체 대신 RapidOCR 사용", "CUDA 13 환경과의 충돌 위험·설치 부담. 같은 PP-OCRv5 모델을 ONNX로 사용", "결정"),
    ("2026-11-19", "OCR 엔진", "EasyOCR 비교 제외", "사용자 요청: RapidOCR만 사용", "결정"),
    ("2026-11-19", "검색", "Hybrid(BM25) 대신 Rerank로 보완", "Dify 키워드 검색은 중국어 분절기(Jieba)를 써서 한국어를 못 잡음(이전 실험에서 확인)", "결정"),
    ("2026-11-19", "그림 검색", "ColPali(Visual RAG) 보류", "8GB GPU를 임베딩·리랭커·LLM이 공유 중", "보류"),
    ("2026-11-19", "RapidOCR", "'Invalid OCR configuration' 오류", "Det.model_type 기본값이 v5에 없는 값. mobile로 지정 후 재시험 필요", "미해결"),
    ("2026-11-19", "평가", "정확 일치 판정은 OCR 오타에 약함", "근거 문구 포함 여부 판정을 유사도 기반으로 바꿔야 함", "예정"),
]
sheet("이슈·결정", ["일자", "구분", "내용", "근거/원인", "상태"], issues, [12, 14, 40, 70, 10])

wb.save(OUT)
print("saved", OUT)
