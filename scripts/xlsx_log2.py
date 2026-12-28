import json
from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
FILL = {"완료": "C6EFCE", "진행": "FFEB9C"}
s = json.load(open(r"C:\lyn\dify-lab\data\hansu\ocr_stats.json"))
tb = round(sum(v["bin_s"] for v in s.values()), 1); tr = round(sum(v["raw_s"] for v in s.values()), 1)
wb = load_workbook(P)

log = wb["시행기록"]
for r in range(2, log.max_row + 1):
    if log.cell(r, 4).value == "29쪽 OCR 실행":
        log.cell(r, 7, f"두 방식 29쪽 완료(오류 없음). 총 시간 이진화 {tb}초 / 원본 {tr}초. 글자 수는 중앙값 기준 비슷(이진화/원본 1.008). 이진화가 글자를 잃은 쪽 4곳(p26 71%, p93 68%, p89 85%, p97 87%), 더 읽은 쪽 4곳(p23, p41, p63, p85). 이진화는 색지 빈 쪽(p8, p34)에서 없는 글자를 만들어 냄(p8: 58자, 원본은 0자로 정상). p93(표 쪽)은 이진화가 표 제목 '[표2-9]초기노심 연료집합체 장전 현황'을 놓침. 표는 두 방식 모두 칸 단위로 한 줄씩 풀려서 나옴")
        log.cell(r, 8, "완료").fill = PatternFill("solid", fgColor=FILL["완료"])
        log.cell(r, 9, "이진화가 항상 낫지 않음. 정확도(CER)는 정답 텍스트 필요")

ws = wb["OCR비교"]
for r in range(2, ws.max_row + 1):
    if ws.cell(r, 2).value == "원본 200dpi":
        ws.cell(r, 3, 29); ws.cell(r, 4, tr); ws.cell(r, 10, "29쪽 실행. 색지 빈 쪽 p8·p34는 0자로 정상 처리. p93 표 제목은 인식")
    if ws.cell(r, 2).value == "비침 제거·이진화":
        ws.cell(r, 3, 29); ws.cell(r, 4, tb); ws.cell(r, 10, "29쪽 실행. 색지 빈 쪽 p8·p34에서 잡음 글자 생성. p26·p93 등에서 줄 누락. p30·p70에서는 깨진 줄·캡션 복구")

plan = wb["단계별 계획"]
for r in range(2, plan.max_row + 1):
    if plan.cell(r, 1).value == 1:
        plan.cell(r, 9, "29쪽 비교 완료: 이진화가 일관되게 낫지 않음. 일부 쪽(p30, p70 캡션)은 복구, 일부(p26, p93)는 줄 누락, 색지 빈 쪽은 잡음 생성. CER 측정 필요")
    if plan.cell(r, 1).value == 2:
        plan.cell(r, 9, "RapidOCR 29쪽 완료(쪽당 약 18~20초, CPU). 표는 칸 구조 없이 한 줄씩 풀려 나옴. 띄어쓰기 소실·'o'→'0'. CER 미측정")
        plan.cell(r, 6, "진행")

iss = wb["이슈·결정"]
def add(vals):
    r = iss.max_row + 1
    for c, v in enumerate(vals, 1):
        x = iss.cell(r, c, v); src = iss.cell(r - 1, c)
        x.font = copy(src.font); x.border = copy(src.border); x.alignment = copy(src.alignment)
add(["2026-11-19", "전처리", "이진화가 색지 빈 쪽(p8, p34)에서 잡음 글자를 생성", "회색조 이미지를 배경 나눗셈·Otsu로 처리하면 균일한 색지의 미세한 얼룩을 글자로 만듦. 빈 쪽 판별(글자 0 또는 색 균일) 후 건너뛰는 규칙 필요", "확인됨"])
add(["2026-11-19", "전처리", "이진화가 일부 쪽(p26, p93)에서 줄을 누락", "표 쪽 제목과 본문 일부 줄이 사라짐. 이진화 임계값 문제로 추정(미검증)", "확인 필요"])
add(["2026-11-19", "표", "표가 칸 단위로 한 줄씩 풀려 나옴 (p93 초기노심 연료집합체 표)", "RapidOCR는 글자만 읽음. 표 구조 복원은 3단계에서 Docling 등으로 비교", "확인됨"])
wb.save(P); print("saved", tb, tr)
