from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
wb = load_workbook(P); G = PatternFill("solid", fgColor="C6EFCE"); Y = PatternFill("solid", fgColor="FFEB9C")
def add(ws, vals, sc=None):
    r = ws.max_row + 1
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v); s = ws.cell(r - 1, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
    if sc: ws.cell(r, sc).fill = G if vals[sc - 1] == "완료" else Y

# ---- 개선이력 시트
if "개선이력" in wb.sheetnames: del wb["개선이력"]
ws = wb.create_sheet("개선이력", index=wb.sheetnames.index("시행기록") + 1)
F = "Arial"; thin = Side(style="thin", color="BBBBBB"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
hdr = ["번호", "단계", "관찰된 결과(문제)", "원인(확인/추정)", "개선을 위해 적용한 방법", "적용 후 결과", "판정", "남은 문제 / 다음"]
rows = [
 (1, "1 전처리", "p30·p70 두 쪽에서 원본 OCR은 그림 캡션과 일부 줄이 깨짐", "스캔 뒷면 글자 비침·음영 추정(미확인)", "배경 나눗셈 + Otsu 이진화(200dpi), 300dpi 변형도 시험", "2쪽 육안으로는 깨진 캡션·줄이 복구됨. 29쪽 비교에서 쪽마다 엇갈림. 정답 5쪽 비교: 본문 CER 이진화 27.4% > 원본 10.0%, 그림 라벨 포함 이진화 88~92% < 원본 100%", "효과 없음(오히려 악화). 2쪽 육안 판단은 정정", "이진화 미채택, 원본(회색조 200dpi) 기본. 두 방식 모두 줄을 무작위로 누락하는 문제는 원인 미확인"),
 (2, "1 전처리", "이진화가 색지 빈 쪽(p8, p34)에서 없는 글자를 생성", "균일한 색지의 미세한 얼룩을 글자로 오인(추정)", "원본 방식과 비교", "원본은 0자로 정상", "이진화 미채택의 근거", "빈 쪽 판별 규칙은 필요 시 추가"),
 (3, "2 OCR/3 표", "Docling(EasyOCR)이 한글 본문을 거의 못 읽음(p26 글자쌍 포함률 0%, p70 1%)", "Docling 이미지 렌더 배율 기본 2.0이 낮음(배율 4.0에서 해결되어 확인됨)", "배율 4.0으로 재변환", "p26 0%→43.6%, p93 32.9%→67.9%", "부분 개선", "쪽당 시간 증가. 여전히 RapidOCR(p26 88.9%)에 못 미침"),
 (4, "3 표", "Docling 표에서 '/'(2.36 / 1.28)와 '-'가 사라지거나 '1'로 읽힘", "Docling 내부 EasyOCR이 가는 기호를 못 읽음(확인됨)", "Docling 표 구조 + PC의 RapidOCR 글자를 결합(방법 2). 변형 A(칸을 잘라 OCR) / B(페이지 전체 OCR 후 위치로 칸 배정)", "p93 70칸 정확 일치: Docling 40칸(57%), 결합A 18칸(26%), 결합B 59칸(84%). '/' 칸 12/12 복원", "개선(결합B 채택). 결합A는 오히려 악화", "'-' 칸 2/13, 머리글 2/7 미해결"),
 (5, "3 표", "방법 1(Docling 내부 OCR 엔진을 RapidOCR로 교체)이 60초 내 응답 없음", "서버에 RapidOCR 한국어 모델이 없고 중국어(ch) 모델뿐(서버 파일 목록으로 확인)", "방법 1 제외, 방법 2 선택", "-", "제외", "-"),
 (6, "3 표 판정", "선(격자) 기반 표 쪽 자동 판정이 17쪽을 표로 판정", "격자 모양 그림(연료봉 배치, 노심 배치도, 증기발생기 그림)을 표로 오인(사용자 확인)", "사용자가 쪽별로 육안 확인, Claude가 일부 쪽 대조", "실제 표 12쪽, 오판정 5쪽(43, 89, 92, 94, 98), 정밀도 71%, 놓친 표 없음", "확정 목록 사용", "표 판정 자체 개선은 보류('글자가 들어 있는 칸' 요건 추가 아이디어)"),
 (7, "3 표", "복잡한 표(병합 칸, 2단 머리글)에서 결합B 빈 칸이 많음: p97 54/96(56%), p83 20/54(37%)", "Docling이 칸을 놓치면(구조로 잡은 비율 43~65%) 칸 경계를 보간해 글자가 엉뚱한 칸에 들어감(12쪽 상관 확인, 인과는 미검증)", "표 선(가로·세로 괘선)에서 칸 격자를 직접 검출. Docling은 표 위치만 사용. 경계에 선이 없으면 병합 칸으로 처리", "격자 칸 기준 빈 칸: p97 56%→24%, p83 37%→6%, p84 14%→4%. p93은 동일(정답 59/70 그대로). p97 행 구조가 실제 표와 일치(Shutdown 2행, Regulating 5행, P1·P2 2행)", "개선(3쪽 모두)", "p97 '38개33개37개'가 한 칸에 합쳐짐, p84 마지막 행 병합 오류, p83 일부 행 글자 위치 어긋남. 정답 표가 없어 칸 정확도는 p93만 측정"),
]
for c, h in enumerate(hdr, 1):
    x = ws.cell(1, c, h); x.font = Font(name=F, bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor="1F3864")
    x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); x.border = box
for r, row in enumerate(rows, 2):
    for c, v in enumerate(row, 1):
        x = ws.cell(r, c, v); x.font = Font(name=F, size=10); x.border = box; x.alignment = Alignment(wrap_text=True, vertical="top")
for i, w in enumerate([6, 12, 40, 40, 46, 52, 22, 44], 1): ws.column_dimensions["ABCDEFGH"[i - 1]].width = w
ws.freeze_panes = "A2"; ws.row_dimensions[1].height = 30
ws.cell(len(rows) + 3, 1, "문제 → 원인 → 방법 → 결과 순으로 쌓는 시트입니다. 새 개선 시도가 있을 때마다 행을 추가합니다. 원인 칸에 '추정'이라고 적은 것은 확인하지 못한 것입니다.").font = Font(name=F, size=9, italic=True)

# ---- 시행기록 / 계획 / 이슈
log = wb["시행기록"]; n = log.cell(log.max_row, 1).value + 1
add(log, [n, "2026-11-19", 3, "개선 시험: 표 선으로 칸 격자 검출 (p97, p83, p84 + 회귀 확인 p93)", "Docling 칸 좌표 대신 스캔의 괘선에서 칸 격자를 만들고, 경계에 선이 없으면 병합 칸으로 처리. 글자는 RapidOCR(전체 한 번 OCR 후 칸 배정). Docling은 표 위치(bbox)만 사용", "scripts/table_lines.py",
          "격자 칸 기준 빈 칸: p97 54/96(56%)→29/120(24%), p83 20/54(37%)→3/54(6%), p84 6/42(14%)→2/45(4%), p93 11/77→11/77(14%, 동일). p93 정답 대비 정확 일치 59/70 그대로(악화 없음). 독립 칸(병합 1개로 계산) 기준 빈 칸: p97 10/59, p83 2/39, p84 1/31, p93 11/69. OCR 시간 18~50초/쪽",
          "완료", "빈 칸 비율은 정확도가 아님(빈 칸이 정답인 곳도 있음). 남은 오류: p97 '38개33개37개' 한 칸에 합쳐짐, p84 마지막 행 병합 오류, p83 한 행의 글자 위치 어긋남. 상세는 개선이력 시트"], 8)
plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 3:
        plan.cell(r, 9, str(plan.cell(r, 9).value) + " / 표 선 기반 칸 검출로 복잡한 표 3쪽 개선(빈 칸 p97 56→24%, p83 37→6%, p84 14→4%, p93 동일). 상세: 개선이력 시트")
iss = wb["이슈·결정"]
for r in range(2, iss.max_row + 1):
    if "복잡한 표(병합 칸, 2단 머리글)" in str(iss.cell(r, 3).value):
        iss.cell(r, 4, str(iss.cell(r, 4).value)[:200] + " → 개선안 1(표 선으로 칸 검출)을 시험해 개선 확인. 남은 오류는 개선이력 시트 참조"); iss.cell(r, 5, "개선됨")
wb.save(P); print("saved", wb.sheetnames)
