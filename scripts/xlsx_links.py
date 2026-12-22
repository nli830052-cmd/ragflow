from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
P = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
wb = load_workbook(P)
if "링크" in wb.sheetnames: del wb["링크"]
ws = wb.create_sheet("링크", index=1)
F = "Arial"; thin = Side(style="thin", color="BBBBBB"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
rows = [
    ("뷰어", "스캔 PDF OCR 비교 (스캔 이미지 | 이진화 | 원본)", r"C:\lyn\dify-lab\viewer\hansu_ocr.html", "2단계", "29쪽의 OCR 결과를 원본 이미지와 나란히 확인"),
    ("뷰어", "정답 검수 (스캔 이미지 | 정답 텍스트)", r"C:\lyn\dify-lab\viewer\hansu_gt_review.html", "2단계", "5쪽 정답을 이미지와 줄별로 대조해 검수"),
    ("뷰어", "이전 실험: 하천 매뉴얼 파서 비교", r"C:\lyn\dify-lab\viewer\parsing_compare.html", "참고", "Dify 기본 파서 vs Docling (하천 매뉴얼)"),
    ("뷰어", "이전 실험: 질문 검토", r"C:\lyn\dify-lab\viewer\golden_review.html", "참고", "하천 매뉴얼 질문 82개 검토"),
    ("뷰어", "이전 실험: 답변 검토", r"C:\lyn\dify-lab\viewer\answers_review.html", "참고", "3개 LLM 답변 비교"),
    ("문서", "이전 실험 정리 문서", r"C:\lyn\dify-lab\EXPERIMENTS.md", "참고", "하천 매뉴얼 방법론 비교 결과"),
    ("데이터", "OCR 결과 폴더 (이진화)", r"C:\lyn\dify-lab\data\hansu\ocr30_bin", "2단계", "쪽별 텍스트 pNNN.txt"),
    ("데이터", "OCR 결과 폴더 (원본)", r"C:\lyn\dify-lab\data\hansu\ocr30_raw", "2단계", "쪽별 텍스트 pNNN.txt"),
    ("데이터", "정답 텍스트 폴더 (검수 전)", r"C:\lyn\dify-lab\data\hansu\gt", "2단계", "p026, p030, p063, p070, p093"),
    ("데이터", "정답 평가 점수", r"C:\lyn\dify-lab\data\hansu\gt_scores.json", "2단계", "쪽별 CER·포함률"),
    ("스크립트", "OCR 실행", r"C:\lyn\dify-lab\scripts\ocr_rapid.py", "2단계", "RapidOCR, --prep none|bin"),
    ("스크립트", "정답 평가", r"C:\lyn\dify-lab\scripts\ocr_gt_eval.py", "2단계", "정답 텍스트 포함, CER·포함률 계산"),
]
hdr = ["구분", "이름", "바로 열기(클릭)", "단계", "설명", "경로"]
for c, h in enumerate(hdr, 1):
    x = ws.cell(1, c, h); x.font = Font(name=F, bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor="1F3864")
    x.alignment = Alignment(horizontal="center", vertical="center"); x.border = box
for r, (k, n, p, s, d) in enumerate(rows, 2):
    uri = "file:///" + p.replace("\\", "/")
    vals = [k, n, "열기", s, d, p]
    for c, v in enumerate(vals, 1):
        x = ws.cell(r, c, v); x.font = Font(name=F, size=10); x.border = box; x.alignment = Alignment(vertical="top", wrap_text=True)
    ws.cell(r, 3).hyperlink = uri
    ws.cell(r, 3).font = Font(name=F, size=10, color="0563C1", underline="single")
for i, w in enumerate([10, 46, 14, 8, 44, 62], 1): ws.column_dimensions["ABCDEF"[i - 1]].width = w
ws.freeze_panes = "A2"
ws.cell(len(rows) + 3, 1, "뷰어는 문서 내용이 들어 있어 이 PC에서만 열립니다. 새 뷰어를 만들면 이 시트에 행을 추가합니다.").font = Font(name=F, size=9, italic=True)
wb.save(P); print("saved")
