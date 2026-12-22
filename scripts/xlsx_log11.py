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
add(log, [n, "2026-11-20", 3, "선 기반 칸 검출을 나머지 표 8쪽(2, 41, 57, 66, 78, 87, 91, 99)에 적용", "표 12쪽 전체에서 이전(결합B) 방식과 선 기반 방식을 같은 기준(격자 칸 기준 빈 칸 비율)으로 비교", "scripts/table_lines.py",
          "12쪽 중 나빠진 쪽 없음(p2 제외, 아래). 격자 칸 빈 칸: p41 0→0%, p57 0→0%, p66 5→5%, p78 0→0%, p87 11→11%(동일), p91 10→5%, p99 23→12%(개선), p83 37→6%, p84 14→4%, p97 56→24%, p93 14→14%(동일). p2는 5/6칸 빔: 성명·사번·학번을 적는 빈 양식이라 오른쪽 칸은 정상이지만 '사번','학번' 라벨을 읽지 못함(성명만 읽힘). 격자가 3x1→3x2로 바뀜",
          "완료", "정확도가 아닌 빈 칸 비율 지표. 칸 정확도는 정답 표가 있는 p93에서만 측정(59/70 동일). 개선 쪽: p83, 84, 91, 97, 99. 쪽 p2는 표 쪽이라기보다 양식이며 표지 포스트잇으로 일부 가려짐"], 8)
ws = wb["개선이력"]
r = ws.max_row - 1   # last data row sits before the footnote (footnote is 2 rows below)
# find last data row (column A numeric)
last = max(i for i in range(2, ws.max_row + 1) if isinstance(ws.cell(i, 1).value, int))
note_row = last + 2
note = ws.cell(note_row, 1).value; ws.cell(note_row, 1).value = None
nr = last + 1
vals = [8, "3 표", "선 기반 방식(개선 7)이 3쪽에서만 검증됨. 나머지 표 쪽에서도 일관되게 좋은지 불명", "-", "나머지 표 8쪽(2, 41, 57, 66, 78, 87, 91, 99)에 같은 방식 적용 후 12쪽 전체 비교",
        "나빠진 쪽 없음. 개선: p83, p84, p91(10→5%), p97, p99(23→12%). 동일: p41, p57, p66, p78, p87, p93. p2는 빈 양식이라 별도(성명 외 라벨 '사번','학번' 미인식)", "12쪽에서 일관되게 개선 또는 동일", "p97·p84·p83의 병합 오류, p99 빈 칸 6/39 원인 미확인. 정답 표가 p93뿐이라 정확도는 미검증 → 필요 시 1~2쪽 정답 표 추가 제작"]
for c, v in enumerate(vals, 1):
    x = ws.cell(nr, c, v); s = ws.cell(last, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
ws.cell(nr + 2, 1, note).font = copy(ws.cell(2, 3).font)
plan = wb["단계별 계획"]
for rr in range(2, plan.max_row + 1):
    if plan.cell(rr, 1).value == 3:
        plan.cell(rr, 9, str(plan.cell(rr, 9).value) + " / 표 12쪽 전체에 선 기반 방식 적용: 나빠진 쪽 없음(개선 5쪽, 동일 6쪽, p2는 양식)")
wb.save(P); print("saved")
