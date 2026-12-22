"""Create the document inventory workbook (template + first row = the scanned textbook). Dropdowns come from the 코드표 sheet."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter as L

OUT = r"C:\lyn\dify-lab\docs_inventory\RAG_문서목록.xlsx"
F = "맑은 고딕"
GROUPS = [  # (group, color, [(column, width, code-list or None, help)])
    ("① 식별", "1F4E78", [
        ("문서ID", 11, None, "실물·문서에 붙이는 고정 번호(파일명과 별개). 예: HNP-0001"), ("문서명", 34, None, ""),
        ("파일명", 30, None, "스캔/원본 파일명"), ("저장 경로", 38, None, ""),
        ("쪽수", 7, None, "자동 채움 가능"), ("용량(MB)", 9, None, "자동 채움 가능"), ("해시(SHA-256 앞 12자)", 16, None, "중복·변경 감지")]),
    ("② 실물·성격", "375623", [
        ("분류", 14, "분류", "계통기초 / 절차서 / 도면 / 매뉴얼 ..."), ("문서 성격", 12, "문서성격", "교재 / 절차서 / 도면 / 보고서 / 매뉴얼"),
        ("원본 형태", 12, "원본형태", "종이 / 제본 / 도면 / 디지털 원본"), ("보관 위치", 18, None, "서가·캐비닛·담당자(실물)"),
        ("개정번호·발행일", 14, None, ""), ("담당 부서", 12, None, ""),
        ("보안등급", 11, "보안등급", "외부 서비스 사용 가능 여부 판단"), ("최신본 여부", 10, "예아니오", "")]),
    ("③ 문서 특징(처리 방식을 정함)", "7F6000", [
        ("글자 레이어", 11, "글자레이어", "스캔(없음)이면 OCR 필수"), ("파일 형식", 10, "파일형식", ""),
        ("스캔 품질", 9, "상중하", "해상도·기울어짐·번짐·뒷면 비침"), ("표 비중", 8, "없음상중하", ""),
        ("표 복잡도", 10, "표복잡도", "병합 셀 많으면 구조화 오류 증가"), ("그림 비중", 8, "없음상중하", ""),
        ("그림 안 글자", 10, "예아니오", "영문 라벨 등"), ("수식·기호·단위", 11, "없음상중하", "/ - 윗첨자 등 OCR 취약"),
        ("주 언어", 10, "언어", ""), ("제목 체계(장·절)", 11, "예아니오", "제목 기준 청킹 가능 여부"),
        ("인쇄 쪽≠PDF 쪽", 11, "예아니오", "출처 쪽 번호 보정 필요"), ("머리·꼬리글 반복", 11, "예아니오", "잡음 제거 필요"),
        ("알려진 문제", 36, None, "막혔던 점(병합 셀, 캡션 누락 등)")]),
    ("④ 처리 상태", "7030A0", [
        ("우선순위", 8, "상중하", ""), ("권장 처리 방식", 26, None, "특징에서 도출. 예: OCR→표구조화→구조분리청킹"),
        ("진단", 8, "상태", ""), ("OCR", 8, "상태", ""), ("표·그림", 8, "상태", ""), ("합본", 8, "상태", ""),
        ("색인(KB)", 8, "상태", ""), ("검증", 8, "상태", "질문 세트로 평가"), ("지식베이스 ID", 20, None, ""),
        ("마지막 처리일", 12, None, ""), ("평가 결과", 26, None, "질문 세트 정답률 등"), ("비고", 30, None, "")]),
]
CODES = {
    "분류": ["계통기초", "절차서", "도면", "매뉴얼", "보고서", "규정·지침", "기타"],
    "문서성격": ["교재", "절차서", "도면", "보고서", "매뉴얼", "기타"],
    "원본형태": ["종이", "제본", "도면(대형)", "마이크로필름", "디지털 원본"],
    "보안등급": ["공개", "사내", "사내 한정(외부 서비스 금지)", "기밀"],
    "예아니오": ["예", "아니오", "확인필요"],
    "글자레이어": ["있음", "없음(스캔)", "일부", "확인필요"],
    "파일형식": ["PDF", "한글", "워드", "엑셀", "이미지", "기타"],
    "상중하": ["상", "중", "하", "확인필요"],
    "없음상중하": ["없음", "하", "중", "상"],
    "표복잡도": ["없음", "단순", "병합 셀 많음", "확인필요"],
    "언어": ["한글", "한영 혼용", "영문", "한자 혼용"],
    "상태": ["미착수", "진행", "완료", "해당없음", "보류"],
}
FIRST = {
    "문서ID": "HNP-0001", "문서명": "원자력계통기초 I (신입 계통기초, 표준형)", "파일명": "한수원_신입계통기초1(표준형)1.pdf",
    "저장 경로": r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료", "쪽수": 106, "용량(MB)": 120,
    "분류": "계통기초", "문서 성격": "교재", "원본 형태": "디지털 원본", "보안등급": "사내 한정(외부 서비스 금지)", "최신본 여부": "확인필요",
    "글자 레이어": "없음(스캔)", "파일 형식": "PDF", "스캔 품질": "중", "표 비중": "중", "표 복잡도": "병합 셀 많음",
    "그림 비중": "상", "그림 안 글자": "예", "수식·기호·단위": "중", "주 언어": "한영 혼용", "제목 체계(장·절)": "예",
    "인쇄 쪽≠PDF 쪽": "예", "머리·꼬리글 반복": "예",
    "알려진 문제": "병합 셀 오류(p83·84·97), 캡션 잘림·번호 오류(p46·47·63·64·88), 캡션 누락(p75·98·102), 본문 띄어쓰기 소실",
    "우선순위": "상", "권장 처리 방식": "RapidOCR → 표 구조화(Docling+격자) → 그림 조각 → 구조분리 1024 + rerank",
    "진단": "완료", "OCR": "완료", "표·그림": "완료", "합본": "완료", "색인(KB)": "완료", "검증": "진행",
    "지식베이스 ID": "92645696-89f8-44a3-9025-50840afeab6a", "마지막 처리일": "2026-11-24",
    "평가 결과": "질문 46개: gemma3n 43/46, qwen3 38/46 (검색 hit@5 41/41)", "비고": "실험 기록: RAG_스캔문서_실험기록.xlsx",
}

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "문서목록"
thin = Side(style="thin", color="BFBFBF")
bd = Border(left=thin, right=thin, top=thin, bottom=thin)

lists = {k: '"' + ",".join(v) + '"' for k, v in CODES.items()}

col = 1
colmap = {}
for g, color, cols in GROUPS:
    ws.cell(1, col, g)
    ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col + len(cols) - 1)
    for k in range(col, col + len(cols)):
        c = ws.cell(1, k)
        c.fill = PatternFill("solid", fgColor=color)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
    for name, w, lst, hlp in cols:
        c = ws.cell(2, col, name)
        c.font = Font(name=F, bold=True)
        c.fill = PatternFill("solid", fgColor="D9E1F2")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = bd
        if hlp:
            from openpyxl.comments import Comment
            c.comment = Comment(hlp, "RAG")
        ws.column_dimensions[L(col)].width = w
        colmap[name] = col
        if lst:
            dv = DataValidation(type="list", formula1=lists[lst], allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{L(col)}3:{L(col)}500")
        col += 1
ws.row_dimensions[2].height = 32
ws.freeze_panes = "C3"
ws.auto_filter.ref = f"A2:{L(col - 1)}2"
for k, v in FIRST.items():
    c = ws.cell(3, colmap[k], v)
    c.alignment = Alignment(wrap_text=True, vertical="top")
for r in range(3, 23):
    for k in range(1, col):
        ws.cell(r, k).border = bd
        ws.cell(r, k).font = Font(name=F)

wb.save(OUT)
print(OUT, "cols", col - 1)
