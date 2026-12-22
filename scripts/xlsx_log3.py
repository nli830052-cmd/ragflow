import json
from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
sc = json.load(open(r"C:\lyn\dify-lab\data\hansu\gt_scores.json"))
wb = load_workbook(P)
if "정답평가" in wb.sheetnames: del wb["정답평가"]
ws = wb.create_sheet("정답평가", index=wb.sheetnames.index("OCR비교") + 1)
F = "Arial"; thin = Side(style="thin", color="BBBBBB"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
hdr = ["쪽", "쪽 유형", "CER 이진화", "CER 원본", "글자쌍 포함률 이진화", "글자쌍 포함률 원본", "라벨 포함률 이진화", "라벨 포함률 원본", "비고"]
typ = {26: "순수 본문", 30: "순수 본문 + 글머리 목록", 63: "그림 + 본문", 70: "본문 + 그림", 93: "표 + 그림(노심 배치도)"}
note = {26: "이진화가 표제 문장 2줄 누락", 30: "", 63: "원본이 본문 1줄 통째로 누락", 70: "", 93: "표는 한 칸씩 풀려 나옴. 노심 배치도 안 글자는 정답에서 제외"}
for c, h in enumerate(hdr, 1):
    x = ws.cell(1, c, h); x.font = Font(name=F, bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor="1F3864")
    x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); x.border = box
for r, n in enumerate(sorted(map(int, sc)), 2):
    b, w = sc[str(n)]["bin"], sc[str(n)]["raw"]
    vals = [n, typ[n], b.get("CER"), w.get("CER"), b["bigram_recall"], w["bigram_recall"], b.get("label_recall"), w.get("label_recall"), note[n]]
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v); x.font = Font(name=F, size=10); x.border = box; x.alignment = Alignment(wrap_text=True, vertical="top")
        if c in (3, 4, 5, 6, 7, 8) and v is not None: x.number_format = "0.0%"
last = 1 + len(sc)
ws.cell(last + 1, 1, "평균").font = Font(name=F, bold=True, size=10)
for c in (3, 4, 5, 6, 7, 8):
    L = "ABCDEFGH"[c - 1]
    x = ws.cell(last + 1, c, f"=AVERAGE({L}2:{L}{last})"); x.number_format = "0.0%"; x.font = Font(name=F, bold=True, size=10)
notes = [
    "정답 텍스트는 Claude가 스캔 이미지를 보고 옮겨 적은 것이며 사용자 검수 전입니다(data/hansu/gt/). 오기가 있으면 점수가 달라집니다.",
    "CER = 편집거리/정답 글자 수(공백 제외, 낮을수록 좋음). 글 순서가 섞이는 쪽(그림·표 포함)은 계산하지 않고 순서 무관 지표를 사용했습니다.",
    "글자쌍 포함률 = 정답의 연속 두 글자 조합 중 OCR 결과에 있는 비율(높을수록 좋음, 순서 무관). 라벨 포함률 = 그림 영문 라벨 단어 중 OCR에 있는 비율.",
    "CER은 본문 2쪽(p26, p30)만이고 표본이 매우 작아 일반화할 수 없습니다.",
]
for i, t in enumerate(notes):
    ws.cell(last + 3 + i, 1, t).font = Font(name=F, size=9, italic=True)
for i, w in enumerate([6, 24, 11, 11, 14, 14, 14, 14, 44], 1): ws.column_dimensions[chr(64 + i)].width = w
ws.freeze_panes = "A2"; ws.row_dimensions[1].height = 32

# OCR비교 sheet: link values
ov = wb["OCR비교"]
for r in range(2, ov.max_row + 1):
    p = ov.cell(r, 2).value
    if p == "비침 제거·이진화": ov.cell(r, 6, 5); ov.cell(r, 7, f"=정답평가!C{last+1}")
    if p == "원본 200dpi": ov.cell(r, 6, 5); ov.cell(r, 7, f"=정답평가!D{last+1}")
    if p in ("비침 제거·이진화", "원본 200dpi"):
        ov.cell(r, 7).number_format = "0.0%"
        ov.cell(r, 10, (ov.cell(r, 10).value or "") + " / CER은 본문 2쪽(p26,p30) 평균, 표본 작음")
# fix: CER avg in sheet refers to only the two pages having CER (AVERAGE ignores blanks)

log = wb["시행기록"]
n = log.cell(log.max_row, 1).value + 1
r = log.max_row + 1
vals = [n, "2026-11-19", 1, "정답 대비 정확도 평가 (5쪽)", "대표 5쪽(p26, p30, p63, p70, p93) 정답을 스캔 이미지 보고 옮겨 적어 두 방식을 비교", "scripts/ocr_gt_eval.py",
        "CER(본문 2쪽 평균): 원본 10.0% < 이진화 27.4%. p26은 이진화 42.0%/원본 13.1%, p30은 12.8%/6.9%. 글자쌍 포함률은 원본이 p26·p30·p70·p93에서 높고 이진화는 p63에서 높음(원본이 본문 한 줄 누락). 그림 라벨 포함률은 원본 p63·p70이 100%, 이진화는 92%·88%. 즉 이진화가 평균적으로 낫지 않음",
        "완료", "정답이 사용자 검수 전. 표본 5쪽. 앞선 '이진화가 낫다'는 2쪽 육안 판단은 정정함"]
for c, v in enumerate(vals, 1):
    x = log.cell(r, c, v); s = log.cell(r - 1, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
log.cell(r, 8).fill = PatternFill("solid", fgColor="C6EFCE")

plan = wb["단계별 계획"]
for rr in range(2, plan.max_row + 1):
    if plan.cell(rr, 1).value == 1:
        plan.cell(rr, 9, "5쪽 정답 비교: 이진화가 평균적으로 더 나쁨(본문 CER 27.4% 대 10.0%). 2쪽 육안에서 이진화가 낫다고 한 것은 정정. 이진화는 채택하지 않고 원본(회색조) 기본값 유지 권장. 단 표본 5쪽, 정답 검수 전")
        plan.cell(rr, 6, "완료"); plan.cell(rr, 6).fill = PatternFill("solid", fgColor="C6EFCE")
    if plan.cell(rr, 1).value == 2:
        plan.cell(rr, 9, "RapidOCR(원본) 본문 CER 약 10%, 그림 영문 라벨 거의 전부 인식. 두 방식 모두 줄을 무작위로 누락. 표는 칸 구조 없이 풀려 나옴. 띄어쓰기 소실·'o'→'0'")

iss = wb["이슈·결정"]
def add(vals):
    r = iss.max_row + 1
    for c, v in enumerate(vals, 1):
        x = iss.cell(r, c, v); s = iss.cell(r - 1, c); x.font = copy(s.font); x.border = copy(s.border); x.alignment = copy(s.alignment)
add(["2026-11-19", "전처리", "이진화 미채택, 원본(회색조 200dpi)을 기본으로", "5쪽 정답 비교에서 이진화가 평균적으로 더 나쁨. 2쪽 육안으로 '이진화가 낫다'고 한 판단은 표본이 작아서 틀렸음", "결정"])
add(["2026-11-19", "OCR 품질", "두 방식 모두 본문 줄을 무작위로 누락(원본 p63 1줄, 이진화 p26 2줄)", "원인 미확인. 줄 단위 검출 단계 문제로 추정(미검증). 검색에서 근거 줄이 빠지면 답을 못 찾을 수 있음", "확인 필요"])
add(["2026-11-19", "정답 텍스트", "정답은 Claude가 옮겨 적은 것이며 검수 전", "오기가 있으면 CER이 틀림. 사용자 검수 필요(data/hansu/gt/p026.txt 등 5개)", "확인 필요"])
wb.save(P); print("saved")
