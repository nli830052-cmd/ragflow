"""범용성 비교용 공개 샘플 문서 세트(가상 내용). 형식별 문서 + 정확 식별자 + 질문/정답. Usage: python -X utf8 scripts/autorag_sample_corpus.py"""
import os, json, csv
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
import fitz
from PIL import Image, ImageDraw, ImageFont
R = r"C:\lyn\dify-lab\data\autorag\sample"; os.makedirs(R, exist_ok=True)
FONT = r"C:\Windows\Fonts\malgun.ttf"

# 1 docx 규정
d = Document(); d.add_heading("연차휴가 운영 규정 (문서번호 HR-2026-014)", 1)
for t in ["제1조(목적) 이 규정은 임직원의 연차휴가 부여와 사용 절차를 정한다.",
          "제2조(부여) 1년간 80퍼센트 이상 출근한 직원에게 15일의 연차휴가를 부여한다. 3년 이상 근속자는 2년마다 1일을 가산하며 상한은 25일이다.",
          "제3조(신청) 연차는 사용 3일 전까지 전자결재 양식 HR-F-07로 신청한다. 5일 이상 연속 사용은 부서장 사전 승인이 필요하다.",
          "제4조(이월) 미사용 연차는 다음 해 3월 31일까지 이월하여 사용할 수 있으며, 이후 소멸한다."]: d.add_paragraph(t)
d.save(f"{R}/연차휴가_운영규정.docx")
# 2 xlsx 점검대장
wb = Workbook(); ws = wb.active; ws.title = "점검대장"
ws.append(["장비코드", "장비명", "점검일", "측정압력(kgf/cm2)", "판정", "비고"])
rows = [("PMP-A-301", "냉각수 순환펌프 A", "2026-11-03", 12.4, "정상", ""), ("PMP-B-302", "냉각수 순환펌프 B", "2026-11-03", 9.1, "주의", "베어링 소음"),
        ("VLV-C-118", "격리밸브 C", "2026-11-05", 25.0, "정상", ""), ("VLV-C-119", "격리밸브 D", "2026-11-05", 24.7, "정상", ""),
        ("HX-D-077", "열교환기 D", "2026-11-09", 7.8, "불량", "튜브 누설 의심, 재점검 2026-11-20"), ("TNK-E-410", "보충수 탱크 E", "2026-11-11", 1.2, "정상", "")]
for r in rows: ws.append(r)
ws2 = wb.create_sheet("요약"); ws2.append(["구분", "건수"]); ws2.append(["정상", 4]); ws2.append(["주의", 1]); ws2.append(["불량", 1])
wb.save(f"{R}/장비점검대장_2026-11.xlsx")
# 3 pptx
p = Presentation()
for title, body in [("안전교육 개요", "대상: 신규 협력사 작업자 전원\n시간: 총 4시간 (이론 2, 실습 2)\n수료 기준: 평가 점수 80점 이상"),
                    ("밀폐공간 작업 수칙", "산소 농도 18퍼센트 이상 확인 후 진입\n감시인 1명 상시 배치\n비상 연락 번호 내선 7119")]:
    s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = title; s.placeholders[1].text = body
p.save(f"{R}/안전교육자료.pptx")
# 4 text PDF 계약서 v1/v2 + 5 scanned
def textpdf(path, lines):
    doc = fitz.open(); pg = doc.new_page()
    y = 80
    for l in lines: pg.insert_text((60, y), l, fontname="helv", fontfile=FONT, fontsize=11); y += 22
    doc.save(path)
textpdf(f"{R}/용역계약서_v1.pdf", ["용역계약서 (계약번호 CT-2026-0381) 초안", "계약금액: 일금 이억 오천만 원 (250,000,000원)", "계약기간: 2026-09-01 ~ 2027-02-28", "지체상금률: 1일 0.1퍼센트", "검수: 납품 후 10일 이내"])
textpdf(f"{R}/용역계약서_v2.pdf", ["용역계약서 (계약번호 CT-2026-0381) 수정본", "계약금액: 일금 이억 칠천만 원 (270,000,000원)", "계약기간: 2026-09-01 ~ 2027-03-31", "지체상금률: 1일 0.1퍼센트", "검수: 납품 후 14일 이내"])
img = Image.new("RGB", (1240, 700), "white"); dr = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, 34)
for i, l in enumerate(["작업허가서 (스캔본)", "허가번호 WP-2026-5530", "작업구역: 터빈건물 지하 1층 펌프실", "작업기간: 2026-12-02 ~ 2026-12-04", "책임자: 박지훈 과장 (내선 7240)"]): dr.text((80, 80 + i * 90), l, fill="black", font=f)
img = img.rotate(0.6, fillcolor="white"); img.save(f"{R}/작업허가서_스캔.png"); doc = fitz.open(); pg = doc.new_page(width=620, height=350); pg.insert_image(pg.rect, filename=f"{R}/작업허가서_스캔.png"); doc.save(f"{R}/작업허가서_스캔.pdf"); os.remove(f"{R}/작업허가서_스캔.png")
# 6 md, 7 csv, 8 txt
open(f"{R}/주간회의록_1214.md", "w", encoding="utf-8").write("# 주간회의록 (2026-12-14)\n\n- 참석: 김민수, 이서연, 박지훈\n- 안건1: 열교환기 D(HX-D-077) 재점검 일정을 11월 20일에서 12월 18일로 변경\n- 안건2: 신규 협력사 안전교육은 12월 22일 오전 9시 대강당에서 실시\n- 결정: 예비 펌프 발주는 다음 회의에서 재논의\n")
with open(f"{R}/부품목록.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh); w.writerow(["부품번호", "품명", "단가(원)", "재고"]); [w.writerow(r) for r in [("BRG-6210", "볼베어링 6210", 18500, 42), ("SEAL-M32", "메커니컬실 M32", 126000, 7), ("GSK-FL-150", "플랜지 가스켓 150A", 8900, 120)]]
open(f"{R}/제어시스템_로그.txt", "w", encoding="utf-8").write("2026-12-10 03:12:44 INFO  scan cycle ok\n2026-12-10 03:12:51 ERROR E-4172 analog input out of range (CH-12)\n2026-12-10 03:13:02 WARN  retry 1/3\n2026-12-10 03:13:20 INFO  recovered, operator ack: kimms\n")

Q = [  # (질문, 정답 문서, 정답 키워드, 유형)
 ("연차휴가 신청은 며칠 전까지 어떤 양식으로 하나요?", "연차휴가_운영규정.docx", "3일", "문장"),
 ("3년 이상 근속자의 연차 상한은 며칠인가요?", "연차휴가_운영규정.docx", "25일", "문장"),
 ("미사용 연차는 언제까지 이월할 수 있나요?", "연차휴가_운영규정.docx", "3월 31일", "문장"),
 ("HR-2026-014 문서는 무엇에 관한 규정인가요?", "연차휴가_운영규정.docx", "연차휴가", "식별자"),
 ("PMP-B-302 펌프의 점검 판정과 비고는?", "장비점검대장_2026-11.xlsx", "주의", "표/식별자"),
 ("열교환기 D(HX-D-077)의 측정압력은 얼마인가요?", "장비점검대장_2026-11.xlsx", "7.8", "표/식별자"),
 ("점검 결과 불량 판정을 받은 장비는 무엇인가요?", "장비점검대장_2026-11.xlsx", "HX-D-077", "표"),
 ("11월에 점검한 장비 중 정상 판정은 몇 건인가요?", "장비점검대장_2026-11.xlsx", "4", "표"),
 ("안전교육 수료 기준 점수는 몇 점인가요?", "안전교육자료.pptx", "80", "문장"),
 ("밀폐공간 작업 시 산소 농도는 몇 퍼센트 이상이어야 하나요?", "안전교육자료.pptx", "18", "문장"),
 ("밀폐공간 비상 연락 내선 번호는?", "안전교육자료.pptx", "7119", "식별자"),
 ("계약번호 CT-2026-0381의 최종 계약금액은?", "용역계약서_v2.pdf", "270,000,000", "버전"),
 ("계약번호 CT-2026-0381의 최종 계약기간 종료일은?", "용역계약서_v2.pdf", "2027-03-31", "버전"),
 ("용역계약서 초안과 수정본의 검수 기간 차이는?", "용역계약서_v2.pdf", "14일", "버전"),
 ("지체상금률은 얼마인가요?", "용역계약서_v2.pdf", "0.1", "중복"),
 ("작업허가번호 WP-2026-5530의 작업구역은 어디인가요?", "작업허가서_스캔.pdf", "펌프실", "스캔/식별자"),
 ("작업허가서의 책임자는 누구인가요?", "작업허가서_스캔.pdf", "박지훈", "스캔"),
 ("작업허가서의 작업기간은?", "작업허가서_스캔.pdf", "12-04", "스캔"),
 ("열교환기 재점검 일정은 언제로 바뀌었나요?", "주간회의록_1214.md", "12월 18일", "문장"),
 ("신규 협력사 안전교육은 언제 어디서 하나요?", "주간회의록_1214.md", "12월 22일", "문장"),
 ("BRG-6210 부품의 재고 수량은?", "부품목록.csv", "42", "표/식별자"),
 ("메커니컬실 M32의 단가는?", "부품목록.csv", "126000", "표"),
 ("에러 코드 E-4172는 어떤 오류인가요?", "제어시스템_로그.txt", "out of range", "식별자"),
 ("E-4172 오류 발생 후 누가 확인(ack)했나요?", "제어시스템_로그.txt", "kimms", "식별자"),
]
json.dump([{"q": q, "doc": d_, "kw": k, "type": t} for q, d_, k, t in Q], open(r"C:\lyn\dify-lab\data\autorag\sample_questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(os.listdir(R)), "files,", len(Q), "questions")
