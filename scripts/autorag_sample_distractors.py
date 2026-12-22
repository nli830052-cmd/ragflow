"""샘플 세트에 비슷한 형식·표현의 방해 문서(가상) 추가 → 변별력 있는 비교. Usage: python -X utf8 scripts/autorag_sample_distractors.py"""
import os, random, csv
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
import fitz
from PIL import Image, ImageDraw, ImageFont
R = r"C:\lyn\dify-lab\data\autorag\sample"; random.seed(7); FONT = r"C:\Windows\Fonts\malgun.ttf"
os.makedirs(R + r"\_x", exist_ok=True)
topics = ["휴직", "출장", "보안", "복리후생", "교육훈련", "근무시간", "급여", "복무", "포상", "퇴직", "건강검진", "차량운행"]
for i, t in enumerate(topics):  # docx 규정
    d = Document(); d.add_heading(f"{t} 운영 규정 (문서번호 HR-2026-{20+i:03d})", 1)
    for n, s in enumerate([f"제1조(목적) 이 규정은 {t}에 관한 절차를 정한다.", f"제2조(부여) 1년간 {random.choice([70,75,85,90])}퍼센트 이상 출근한 직원에게 {random.choice([5,7,10,12,20])}일을 부여한다. 상한은 {random.choice([20,30,40])}일이다.",
                           f"제3조(신청) 사용 {random.choice([1,2,5,7])}일 전까지 전자결재 양식 HR-F-{random.randint(10,40)}로 신청한다.", f"제4조(이월) 미사용분은 다음 해 {random.choice([1,2,6,9])}월 {random.choice([15,28,30])}일까지 사용할 수 있다."], 1): d.add_paragraph(s)
    d.save(f"{R}/_x/{t}_운영규정.docx")
for m in range(1, 9):  # xlsx 점검대장
    wb = Workbook(); ws = wb.active; ws.title = "점검대장"; ws.append(["장비코드", "장비명", "점검일", "측정압력(kgf/cm2)", "판정", "비고"])
    for k in range(6): ws.append([f"{random.choice(['PMP','VLV','HX','TNK'])}-{random.choice('ABCDE')}-{random.randint(100,499)}", f"장비 {k+1}", f"2026-{m+1:02d}-{random.randint(1,28):02d}", round(random.uniform(1, 30), 1), random.choice(["정상", "정상", "주의", "불량"]), ""])
    ws2 = wb.create_sheet("요약"); ws2.append(["구분", "건수"]); ws2.append(["정상", random.randint(2, 5)])
    wb.save(f"{R}/_x/장비점검대장_2026-{m+1:02d}.xlsx") if m + 1 != 11 else wb.save(f"{R}/_x/장비점검대장_2026-{m+1:02d}_b.xlsx")
for k in range(6):  # pptx
    p = Presentation(); s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = f"{random.choice(['고소작업','화기작업','전기작업','중량물취급','방사선','소방'])} 안전교육 {k+1}"
    s.placeholders[1].text = f"대상: 작업자\n시간: 총 {random.choice([2,3,6,8])}시간\n수료 기준: 평가 점수 {random.choice([60,70,75,90])}점 이상\n비상 연락 번호 내선 {random.randint(7000,7999)}"; p.save(f"{R}/_x/안전교육_{k+1}.pptx")
def textpdf(path, lines):
    doc = fitz.open(); pg = doc.new_page(); y = 80
    for l in lines: pg.insert_text((60, y), l, fontname="helv", fontfile=FONT, fontsize=11); y += 22
    doc.save(path)
for k in range(10):  # 계약서
    a = random.randint(10, 90) * 10_000_000; textpdf(f"{R}/_x/용역계약서_{k+1}.pdf", [f"용역계약서 (계약번호 CT-2026-{300+k:04d})", f"계약금액: {a:,}원", f"계약기간: 2026-0{random.randint(1,9)}-01 ~ 2027-0{random.randint(1,9)}-28", f"지체상금률: 1일 0.{random.choice(['05','10','15','20'])}퍼센트", f"검수: 납품 후 {random.choice([7,10,14,20])}일 이내"])
for k in range(6):  # 스캔
    img = Image.new("RGB", (1240, 700), "white"); dr = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, 34)
    for i, l in enumerate([f"작업허가서 (스캔본)", f"허가번호 WP-2026-{4000+k*37}", f"작업구역: {random.choice(['보조건물 2층','원자로건물 급수펌프실','냉각탑 상부','변전소'])}", f"작업기간: 2026-11-{random.randint(1,20):02d} ~ 2026-11-{random.randint(21,28):02d}", f"책임자: {random.choice(['김도윤','이하준','최서윤','정민재'])} 과장 (내선 {random.randint(7000,7999)})"]): dr.text((80, 80 + i * 90), l, fill="black", font=f)
    tmp = f"{R}/_x/s{k}.png"; img.save(tmp); doc = fitz.open(); pg = doc.new_page(width=620, height=350); pg.insert_image(pg.rect, filename=tmp); doc.save(f"{R}/_x/작업허가서_스캔_{k+1}.pdf"); os.remove(tmp)
for k in range(8):  # md
    open(f"{R}/_x/회의록_{k+1}.md", "w", encoding="utf-8").write(f"# 회의록 (2026-11-{k+3:02d})\n\n- 참석: {random.choice(['김민수','이서연','박지훈'])}, 정하늘\n- 안건: 장비 HX-D-{random.randint(100,199)} 점검 일정을 11월 {random.randint(10,28)}일로 조정\n- 교육은 12월 {random.randint(1,28)}일 오후 {random.randint(1,5)}시 소회의실에서 실시\n")
for k in range(5):
    with open(f"{R}/_x/부품목록_{k+1}.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh); w.writerow(["부품번호", "품명", "단가(원)", "재고"]); [w.writerow([f"{random.choice(['BRG','SEAL','GSK','VLV'])}-{random.randint(1000,9999)}", "부품", random.randint(1,30)*1000, random.randint(0, 200)]) for _ in range(4)]
for k in range(8):
    open(f"{R}/_x/제어로그_{k+1}.txt", "w", encoding="utf-8").write(f"2026-12-0{k+1} 03:12:51 ERROR E-{random.randint(4000,4999)} analog input out of range (CH-{random.randint(1,30)})\n2026-12-0{k+1} 03:13:20 INFO  recovered, operator ack: {random.choice(['leejs','parkhj','choiyr'])}\n")
print(len(os.listdir(R + r"\_x")), "distractor files")
