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
add(log, [n, "2026-11-19", 3, "표 12쪽 육안 확인 및 빈 칸 원인 분석", "사용자가 viewer/hansu_tables_all.html을 보고 확인. 이후 Docling이 잡은 칸 수와 결합B 빈 칸 비율을 쪽별로 비교", "scripts/build_tables_viewer.py",
          "사용자 확인: ∅는 실제로 못 채운 칸이 맞음. 결합B가 Docling 단독보다 글자가 많음. p84 이후 빈 칸이 많음. 분석: Docling이 구조로 잡은 칸의 비율이 높은 쪽(83~100%: p2, 41, 57, 66, 78, 87, 91)은 빈 칸 0~11%(p2 제외), 낮은 쪽(43~70%: p83, 84, 93, 97, 99)은 빈 칸 14~56%. 예: p97은 96칸 중 41칸만 구조로 잡혀 빈 칸 54칸(56%). p97은 병합 칸과 2단 머리글이 있는 복잡한 표이며 결합B 결과에서 '38개33개37개'처럼 여러 열이 한 칸에 합쳐짐",
          "완료", "추정 원인: Docling이 칸을 놓치면 결합B가 칸 경계를 보간해 추정하므로 글자가 엉뚱한 칸에 들어가거나 빈 칸이 생김(12쪽 상관만 확인, 인과는 미검증). OCR이 글자를 못 읽은 것과는 구분 필요"], 8)
iss = wb["이슈·결정"]
add(iss, ["2026-11-19", "표", "복잡한 표(병합 칸, 2단 머리글)에서 결합B 빈 칸 많음", "Docling 구조가 불완전할 때 칸 경계 추정이 어긋남. 개선안 후보: ①스캔 이미지의 표 선에서 칸 격자를 직접 검출 ②빈 칸 비율이 높은 쪽을 낮은 신뢰로 표시하고 사람이 확인 ③해당 쪽은 표를 포기하고 RapidOCR 텍스트 사용", "확인 필요"], 5)
wb.save(P); print("saved")
