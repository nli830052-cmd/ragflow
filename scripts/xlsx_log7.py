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
add(log, [n, "2026-11-19", 3, "표 쪽 자동 판정 (106쪽 전체)", "100dpi 회색조에서 긴 가로선(폭 18% 이상)과 세로선(높이 6% 이상)을 찾고, 가로 3개 이상·세로 3개 이상·교차점 6개 이상이면 표 쪽으로 판정",
          "scripts/detect_tables.py", "표로 판정: 17쪽(16%) — 2, 41, 43, 57, 66, 78, 83, 84, 87, 89, 91, 92, 93, 94, 97, 98, 99. 알려진 5쪽 확인: p93 표(가로12·세로11·교차78), p26·p30·p63·p70은 표 아님으로 정상 판정. 표 쪽만 Docling(배율4, 쪽당 약 372초)을 쓰면 약 1시간 45분(계산값, 미측정)",
          "완료", "선이 없는 표는 놓칠 수 있고, 표가 아닌 쪽(예: p2)이 섞일 수 있음. 사용자 육안 확인 필요"], 8)
n += 1
add(log, [n, "2026-11-19", 3, "표 판정 확인 화면 제작", "표로 판정한 쪽, 의심 쪽, 표 아님 쪽을 축소 이미지로 나눠 보여 주는 화면", "scripts/build_table_check.py", "viewer/hansu_table_check.html 생성 중(이 기록 시점에 생성 결과 미확인)", "진행", "사용자가 표 판정이 맞는지 확인"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        v = str(plan.cell(r, 9).value)
        plan.cell(r, 9, v + " / 표 쪽 17/106쪽(16%) 자동 판정, 사용자 확인 대기")
iss = wb["이슈·결정"]
add(iss, ["2026-11-19", "표", "표 쪽만 Docling 구조를 적용하는 방향", "표 쪽이 106쪽 중 17쪽(16%). 나머지는 RapidOCR(쪽당 약 18초). 판정 정확도는 사용자 확인 후 확정", "확인 필요"], 5)
if "링크" in wb.sheetnames:
    ws = wb["링크"]; note = ws.cell(ws.max_row, 1).value; ws.cell(ws.max_row, 1).value = None
    nr = ws.max_row + 1
    for c, v in enumerate(["뷰어", "표 판정 확인 (표/의심/비표 축소 이미지)", "열기", "3단계", "표 쪽 17/106쪽 판정이 맞는지 확인", r"C:\lyn\dify-lab\viewer\hansu_table_check.html"], 1):
        x = ws.cell(nr, c, v); s = ws.cell(2, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
    ws.cell(nr, 3).hyperlink = "file:///C:/lyn/dify-lab/viewer/hansu_table_check.html"; ws.cell(nr, 3).font = copy(ws.cell(2, 3).font)
    ws.cell(nr + 2, 1, note).font = copy(ws.cell(2, 5).font)
wb.save(P); print("saved")
