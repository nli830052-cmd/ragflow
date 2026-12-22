from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
wb = load_workbook(P); G = PatternFill("solid", fgColor="C6EFCE"); Y = PatternFill("solid", fgColor="FFEB9C")
def add(ws, vals, sc=None):
    r = ws.max_row + 1
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v); s = ws.cell(r - 1, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
    if sc: ws.cell(r, sc).fill = G if vals[sc - 1] == "완료" else Y
log = wb["시행기록"]; n = log.cell(log.max_row, 1).value + 1
add(log, [n, "2026-11-20", 3, "그림 쪽 자동 판정: Docling 레이아웃(OCR 끔) 106쪽 전체", "표 때의 선 기반 판정이 격자 그림에 속은 점을 고려해 Docling의 그림/표 영역 탐지를 사용. OCR을 꺼서 쪽당 약 4초. 첫 시도(106쪽 한 번에 묶은 호출)는 응답 없이 멈춰 쪽별 재개 가능한 스크립트로 바꿈",
          "scripts/layout_scan.py, scripts/build_picture_check.py",
          "106쪽 완료(실패 0). 그림이 있는 쪽 48쪽, 표가 있는 쪽 15쪽, 그림+표 동시 2쪽(p78, p93). 표 검증: 사용자 확인 표 12쪽을 모두 잡음(놓침 0), 확인 목록 밖에서 표로 잡은 쪽 3쪽(p5, p7, p35). 선 기반 판정(오판정 5쪽)보다 오판정 적음. 그림은 사용자 확인 대기(화면: viewer/hansu_picture_check.html, 빨간 상자=그림, 파란 상자=표)",
          "완료", "그림 판정 정확도는 미확인. p5, p7, p35가 실제 표인지 확인 필요. Docling이 그림 안 영문 라벨 텍스트를 그림 영역으로 묶는지/표지·포스트잇을 그림으로 잡는지도 화면에서 확인 필요"], 8)
ws = wb["개선이력"]
last = max(i for i in range(2, ws.max_row + 1) if isinstance(ws.cell(i, 1).value, int)); note = ws.cell(last + 2, 1).value; ws.cell(last + 2, 1).value = None
vals = [last, "3 표 판정", "(개선 6의 후속) 선 기반 표 판정이 격자 그림을 표로 오판정(정밀도 71%)", "격자 모양 그림에 속음(확인됨)", "Docling 레이아웃 탐지(OCR 끔)로 표·그림 영역을 직접 판정", "사용자 확인 표 12쪽 모두 탐지(놓침 0). 목록 밖 표 3쪽(p5, p7, p35)은 확인 필요. 오판정이 5쪽→최대 3쪽으로 감소(3쪽이 실제 표인지에 따라 달라짐)", "개선 가능성(확인 대기)", "p5, p7, p35 확인. 표 판정은 Docling 레이아웃을 기본으로 사용 권장"]
nr = last + 1; vals[0] = ws.cell(last, 1).value + 1
for c, v in enumerate(vals, 1):
    x = ws.cell(nr, c, v); s = ws.cell(last, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
ws.cell(nr + 2, 1, note).font = copy(ws.cell(2, 3).font)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 9, str(plan.cell(r, 9).value) + " / 그림 쪽 자동 판정 48쪽(Docling 레이아웃), 사용자 확인 대기")
ws2 = wb["링크"]; note2 = ws2.cell(ws2.max_row, 1).value; ws2.cell(ws2.max_row, 1).value = None; r2 = ws2.max_row + 1
for c, v in enumerate(["뷰어", "그림 판정 확인 (빨간 상자=그림, 파란 상자=표)", "열기", "3단계", "Docling 레이아웃 탐지 결과 확인", r"C:\lyn\dify-lab\viewer\hansu_picture_check.html"], 1):
    x = ws2.cell(r2, c, v); s = ws2.cell(2, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
ws2.cell(r2, 3).hyperlink = "file:///C:/lyn/dify-lab/viewer/hansu_picture_check.html"; ws2.cell(r2, 3).font = copy(ws2.cell(2, 3).font)
ws2.cell(r2 + 2, 1, note2).font = copy(ws2.cell(2, 5).font)
wb.save(P); print("saved")
