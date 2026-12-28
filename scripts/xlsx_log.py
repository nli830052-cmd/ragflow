"""Append-only updates to RAG_스캔문서_실험기록.xlsx (keeps manual edits)."""
from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
wb = load_workbook(P)
ws = wb["단계별 계획"]
hdr = [c.value for c in ws[1]]
assert "비교 이유" not in hdr, "already added"
why = {
    0: "방법론 선택의 출발점. 글자 레이어가 없으면 기본 파서로는 아무것도 추출되지 않음",
    1: "이 스캔은 뒷면 글자가 비치고 음영이 있어 OCR 오인식 원인이 될 수 있음. 전처리가 실제로 도움이 되는지, 얇은 글자·선을 지우는 부작용은 없는지 확인",
    2: "OCR 품질이 이후 모든 단계(청킹·검색·답변)의 상한선. 글자만 읽는 엔진과 구조까지 인식하는 파서의 차이를 확인",
    3: "표는 칸 구조가 풀리면 '항목→값' 대응이 틀어지고(이전 하천 문서 사례), 그림은 텍스트로 검색 불가. 각각 어떤 방법이 필요한지 확인",
    4: "OCR 텍스트를 어떻게 나누느냐가 검색 성능에 직결. 이전 실험에서 청킹 방식에 따라 MRR이 크게 달라짐",
    5: "스캔 문서는 OCR 오타가 있어 키워드 검색이 약함. 임베딩 검색과 Rerank가 오타를 얼마나 보완하는지 확인",
    6: "검색이 맞아도 모델이 근거대로 답하는지, 없을 때 거절하는지는 별개 문제",
    7: "그림 자체를 보고 답해야 하는 질문이 많은 경우에만 필요. 먼저 필요성부터 확인",
}
col = 8
h = ws.cell(1, col, "비교 이유"); src = ws.cell(1, col - 1)
h.font = copy(src.font); h.fill = copy(src.fill); h.alignment = copy(src.alignment); h.border = copy(src.border)
col2 = 9
h2 = ws.cell(1, col2, "결과 요약(현재까지)"); h2.font = copy(src.font); h2.fill = copy(src.fill); h2.alignment = copy(src.alignment); h2.border = copy(src.border)
res = {
    0: "스캔본 확인(글자 0자). 기본 파서 사용 불가",
    1: "2쪽 시험: 200dpi+이진화가 깨진 캡션·줄 복구, 300dpi는 느리고 캡션 소실. 29쪽 비교는 진행 중(미확정)",
    2: "RapidOCR 가동 확인. 한글 본문 대부분 인식, 띄어쓰기 소실·'o'→'0' 문제. CER 미측정",
    3: "미실시", 4: "미실시", 5: "미실시", 6: "미실시", 7: "보류",
}
for r in range(2, ws.max_row + 1):
    k = ws.cell(r, 1).value
    for c, d in ((8, why), (9, res)):
        x = ws.cell(r, c, d.get(k, "")); s = ws.cell(r, 7)
        x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
ws.column_dimensions["H"].width = 60; ws.column_dimensions["I"].width = 50
ws.cell(2, 1).value  # keep

# 시행기록: 30쪽 -> 29쪽 정정
log = wb["시행기록"]
for r in range(2, log.max_row + 1):
    if log.cell(r, 4).value == "30쪽 OCR 실행":
        log.cell(r, 4, "29쪽 OCR 실행")
        log.cell(r, 5, "표본 29쪽(균등 추출 28쪽 중 p70이 지정 쪽과 겹쳐 29쪽): 이진화 200dpi와 원본 200dpi 두 방식")
        log.cell(r, 7, "이진화 방식 29쪽 완료(오류 없음). 원본 방식 진행 중. 두 방식을 돌리는 이유: 이진화 효과를 같은 쪽에서 비교하기 위함")
wb.save(P); print("saved")
