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
add(log, [n, "2026-11-19", 3, "Docling(GPU, EasyOCR 한+영, 표 accurate) 3쪽 시험", "p93(표), p26(본문), p70(그림)을 1쪽짜리 PDF로 변환해 Docling 서버(port 5002) 호출. 서버 OCR 엔진은 EasyOCR(ko,en)임을 설정에서 확인",
              "scripts/docling_scan.py", "시간: p93 30.2초, p26 71.7초, p70 10.2초. 글자쌍 포함률(정답 대비): p26 0.0%(RapidOCR 88.9%), p70 0.9%(91.0%), p93 32.9%(75.0%). p93 표는 행·열 구조가 Markdown 표로 복원됨(수량·농축도 열 대응 유지)했으나 한글 머리글('연료집합체 형태' 등)과 캡션 누락, 'B1'→'Bl' 등 오인식, 일부 칸 비어 있음. 본문(p26)은 17자만 출력",
              "완료", "Docling+EasyOCR은 이 스캔의 한글 본문 인식에 부적합. 원인(해상도 등)은 미확인. 표 구조 복원 능력은 확인됨"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 6, "진행"); plan.cell(r, 6).fill = Y
        plan.cell(r, 9, "표: Docling이 p93 표의 행·열 구조를 복원(글자는 EasyOCR 한글 인식 실패로 많이 누락). RapidOCR은 글자는 읽지만 표를 한 칸씩 한 줄로 풀어 놓음. 그림: 캡션·영문 라벨은 RapidOCR로 대부분 인식. 비전 모델 설명은 미시험")
    if plan.cell(r, 1).value == 2:
        plan.cell(r, 9, str(plan.cell(r, 9).value) + " / Docling(EasyOCR) 한글 본문 인식은 거의 실패(글자쌍 포함률 p26 0%, p70 1%): RapidOCR이 우세")
ov = wb["OCR비교"]
for r in range(2, ov.max_row + 1):
    if ov.cell(r, 1).value == "Docling(GPU)":
        ov.cell(r, 3, 3); ov.cell(r, 4, 112.1); ov.cell(r, 6, 3); ov.cell(r, 10, "3쪽(p26,p70,p93). 글자쌍 포함률 0%/1%/33%. 표 구조는 복원. CER 미계산(본문 순서 무의미)")
iss = wb["이슈·결정"]
add(iss, ["2026-11-19", "표", "Docling은 표 구조는 복원하나 한글 인식이 약함, RapidOCR은 글자는 읽으나 표 구조 없음", "두 장점을 결합(Docling 표 영역 + RapidOCR 글자)하는 방법이 후보. 구현 비용 큼. 먼저 Docling 인식 실패 원인(렌더 해상도 설정 등)을 확인할지 결정 필요", "미해결"], 5)
wb.save(P); print("saved")
