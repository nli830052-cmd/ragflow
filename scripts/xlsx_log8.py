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
add(log, [n, "2026-11-19", 3, "표 12쪽 일괄 처리 (Docling 배율4 + 결합B)", "확정 표 쪽 12쪽을 Docling(EasyOCR ko,en, 배율 4.0)으로 변환해 표 구조를 얻고 RapidOCR 글자를 채움(결합B)", "scripts/run_tables_all.sh, docling_scan.py, table_hybrid.py",
          "Docling 변환 쪽당 10~99초(전체 11쪽이 약 8분, 재시도 3쪽 별도). 앞서 쪽당 332~372초라고 쓴 값은 RapidOCR 엔진 지정 요청이 서버에 걸려 함께 돌던 시기의 측정이라 과대였을 가능성이 큼(미확인). 첫 실행에서 p57, p84, p97은 응답 파일 없이 실패(원인 미확인), 재시도 시 성공. 12쪽 모두 표 1개씩 인식. 결합B 격자 크기/빈 칸: p2 3x1/2칸, p41 6x2/0, p57 13x3/0, p66 11x2/1, p78 8x3/0, p83 18x3/20, p84 14x3/6, p87 6x3/2, p91 10x2/2, p93 11x7/11, p97 12x8/54(96칸 중), p99 12x4/11",
          "완료", "p83, p97은 빈 칸 비율이 높아 육안 확인 필요(화면 viewer/hansu_tables_all.html). 정답 표가 없어 칸 단위 정확도는 p93만 측정됨"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 9, str(plan.cell(r, 9).value) + " / 표 12쪽 처리 완료(Docling 변환 쪽당 10~99초로 재측정, 앞의 372초는 과대 가능). p83·p97 빈 칸 많음, 육안 확인 대기")
iss = wb["이슈·결정"]
for r in range(2, iss.max_row + 1):
    if "Docling(EasyOCR, 배율4)은 쪽당 332" in str(iss.cell(r, 3).value):
        iss.cell(r, 4, "11쪽 재측정에서 쪽당 10~99초. 처음의 332~372초는 서버에 멈춘 RapidOCR 요청이 함께 있던 시기 값일 가능성(미확인). 106쪽 전체도 현실적일 수 있음"); iss.cell(r, 5, "정정")
add(iss, ["2026-11-19", "Docling 서버", "첫 실행에서 3쪽(p57, p84, p97) 변환 실패", "응답 파일이 만들어지지 않음. 원인 미확인(서버 로그에는 이전 하천 문서의 'Invalid code point' 오류만 있음). 재시도하니 성공", "확인 필요"], 5)
ws = wb["링크"]; note = ws.cell(ws.max_row, 1).value; ws.cell(ws.max_row, 1).value = None; nr = ws.max_row + 1
for c, v in enumerate(["뷰어", "표 12쪽 결과 (스캔 | Docling | 결합B)", "열기", "3단계", "표 구조 + 글자 결과 확인", r"C:\lyn\dify-lab\viewer\hansu_tables_all.html"], 1):
    x = ws.cell(nr, c, v); s = ws.cell(2, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
ws.cell(nr, 3).hyperlink = "file:///C:/lyn/dify-lab/viewer/hansu_tables_all.html"; ws.cell(nr, 3).font = copy(ws.cell(2, 3).font)
ws.cell(nr + 2, 1, note).font = copy(ws.cell(2, 5).font)
wb.save(P); print("saved")
