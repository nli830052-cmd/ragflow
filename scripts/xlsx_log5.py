from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
wb = load_workbook(P)
G = PatternFill("solid", fgColor="C6EFCE"); Y = PatternFill("solid", fgColor="FFEB9C")
def add(ws, vals, sc=None):
    r = ws.max_row + 1
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v); s = ws.cell(r - 1, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
    if sc: ws.cell(r, sc).fill = G if vals[sc - 1] == "완료" else Y
log = wb["시행기록"]; n = log.cell(log.max_row, 1).value + 1
add(log, [n, "2026-11-19", 3, "Docling 원인 확인: 이미지 배율 4.0 / RapidOCR 엔진 지정", "p26, p93을 Docling EasyOCR(ko,en) 배율 4.0으로 재변환. Docling 서버가 RapidOCR 엔진도 지원하므로 ocr_engine=rapidocr, ocr_lang=korean도 시도",
          "scripts/docling_scan.py --engine --lang --scale",
          "배율 4.0: p26 글자쌍 포함률 0%→43.6%(RapidOCR 88.9%), 쪽당 332초. p93은 표 머리글('연료집합체 형태', '수 량')과 캡션 '[표 2-9]'가 복원되고 행·열 구조 유지, 글자쌍 포함률 32.9%→67.9%, 372초. 남은 오류: 'B1'→'BI', 'C1'→'CI', 일부 칸 빔('236','184/52'), 슬래시 누락. RapidOCR 엔진 지정은 60초 내 응답 없음(서버가 중국어(ch) 모델을 불러옴, 한국어 모델 미지원 추정, 미확정)",
          "완료", "원인은 렌더 배율이 낮았기 때문(해결됨). 단 속도가 쪽당 약 5~6분으로 106쪽 약 10시간 추정(미측정 추정)이라 비현실적"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 9, "표: Docling(EasyOCR, 배율4)이 p93 표의 머리글·행열 구조를 복원(글자쌍 67.9%)하나 쪽당 372초. RapidOCR은 빠르고(18초) 글자 우수하나 표 구조 없음. 결합(Docling 구조 + RapidOCR 글자) 또는 표 쪽만 Docling 적용 검토 중. 그림: 캡션·영문 라벨은 RapidOCR로 대부분 인식, 비전 모델 설명 미시험")
iss = wb["이슈·결정"]
for r in range(2, iss.max_row + 1):
    if iss.cell(r, 2).value == "표" and "Docling은 표 구조는 복원" in str(iss.cell(r, 3).value):
        iss.cell(r, 4, "Docling 한글 인식 실패 원인은 렌더 배율(2.0)이었고 4.0에서 개선됨. 그러나 쪽당 5~6분. 표가 있는 쪽만 Docling을 쓰는 방식 또는 Docling 표 구조 + RapidOCR 글자 결합을 비교해야 함")
add(iss, ["2026-11-19", "속도", "Docling(EasyOCR, 배율4)은 쪽당 332~372초", "RapidOCR 쪽당 약 18초의 약 20배. 전체 106쪽에 적용하기 어려움. 표 쪽 선별 후 적용이 현실적", "확인됨"], 5)
wb.save(P); print("saved")
