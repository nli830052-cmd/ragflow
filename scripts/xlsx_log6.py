import json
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
add(log, [n, "2026-11-19", 3, "방법 2: Docling 표 구조 + RapidOCR 글자 결합 (p93)", "Docling 서버 내부 RapidOCR은 중국어(ch) 모델만 있음을 서버 안에서 확인해 방법 1(엔진 교체) 제외. 방법 2 구현: Docling json의 표 칸 좌표를 쓰고 글자는 PC의 RapidOCR(한국어 PP-OCRv5)로 채움. 변형 2가지",
          "scripts/table_hybrid.py, scripts/table_cell_eval.py",
          "p93 표 70칸(데이터 10행×7열) 정확 일치: Docling 배율4 40칸(57.1%) / 결합A(칸마다 잘라 OCR) 18칸(25.7%) / 결합B(전체 한 번 OCR 후 글자 위치로 칸 배정) 59칸(84.3%). '/' 포함 12칸: Docling 0/12, 결합A 2/12, 결합B 12/12. '-' 표시 13칸: 0/13, 2/13, 2/13. 머리글 7칸: Docling 7/7, 결합A 1/7, 결합B 2/7. 결합B 시간 48.9초(Docling 변환 372초는 별도)",
          "완료", "결합B가 숫자 칸에서 가장 우수. 약점: '-' 칸 누락, 머리글 글자 일부 누락. 정답 그리드는 사용자 검수 전. 표 1개(p93) 결과"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 9, "표(p93, 70칸): 결합B(Docling 구조 + RapidOCR 글자)가 84.3%로 최고, Docling 단독 57.1%. '/' 12/12 복원. 약점은 '-' 칸 2/13, 머리글 2/7(머리글은 Docling 7/7이 우수). Docling 구조 추출 372초/쪽이 병목. 그림: 캡션·영문 라벨은 RapidOCR로 대부분 인식, 비전 모델 설명 미시험")
iss = wb["이슈·결정"]
add(iss, ["2026-11-19", "표", "방법 1(Docling 내부 RapidOCR 엔진) 제외", "서버에 RapidOCR 한국어 모델이 없고 중국어(ch) 모델만 있음(서버 파일 목록 확인)", "결정"], 5)
add(iss, ["2026-11-19", "표", "결합B의 약점: '-' 칸 누락(13칸 중 2칸), 머리글 일부 누락", "머리글은 Docling 결과를, 숫자 칸은 결합B를 쓰는 조합 가능(미시험). '-'는 OCR이 가는 기호를 놓침", "확인 필요"], 5)
add(iss, ["2026-11-19", "속도", "표 구조를 위한 Docling 변환이 쪽당 약 372초(배율4)", "배율2는 약 30초이나 구조만 필요하면 배율2로도 충분한지 미시험. 표 쪽만 선별 적용 필요", "확인 필요"], 5)
wb.save(P); print("saved")
