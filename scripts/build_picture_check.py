import json, os
import fitz
D = r"C:\lyn\dify-lab"
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
os.makedirs(f"{D}/viewer/hansu_pic", exist_ok=True)
L = {n: json.load(open(f"{D}/data/hansu/docling_layout/p{n:03d}.json")) for n in range(1, 107)}
conf = set(json.load(open(f"{D}/data/hansu/table_pages_confirmed.json"))["confirmed_table_pages"])
sc = 60 / 72.0
for n in range(1, 107):
    f = f"{D}/viewer/hansu_pic/p{n}.png"
    page = doc[n - 1]; H = page.rect.height
    pix = page.get_pixmap(dpi=60)
    page2 = fitz.open(); page2.insert_pdf(doc, from_page=n - 1, to_page=n - 1); p = page2[0]
    for pic in L[n]["pictures"]:
        b = pic["bbox"]
        if b: p.draw_rect(fitz.Rect(b["l"], H - b["t"], b["r"], H - b["b"]), color=(1, 0, 0), width=4)
    for t in L[n]["tables"]:
        b = t["bbox"]
        if b: p.draw_rect(fitz.Rect(b["l"], H - b["t"], b["r"], H - b["b"]), color=(0, 0, 1), width=4)
    p.get_pixmap(dpi=60).save(f)
def card(n):
    v = L[n]; tags = []
    if v["pictures"]: tags.append(f'그림 {len(v["pictures"])}')
    if v["tables"]: tags.append("표 " + ("(확인됨)" if n in conf else "(확인 목록 밖)"))
    return f'<a class="c" href="hansu_pic/p{n}.png" target="_blank"><img loading="lazy" src="hansu_pic/p{n}.png"><div>p.{n} <span>{" · ".join(tags)}</span></div></a>'
pic = [n for n in L if L[n]["pictures"]]; tabonly = [n for n in L if L[n]["tables"] and not L[n]["pictures"]]; rest = [n for n in L if not L[n]["pictures"] and not L[n]["tables"]]
open(f"{D}/viewer/hansu_picture_check.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>그림 판정 확인</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}.g{{display:flex;flex-wrap:wrap;gap:8px}}.c{{width:170px;background:#fff;border:1px solid #ddd;border-radius:6px;padding:4px;text-decoration:none;color:#222;font-size:12px}}.c img{{width:100%;display:block}}.c span{{color:#888;font-size:10px}}h3{{margin:18px 0 6px}}</style>
<h2>그림 판정 확인 (Docling 레이아웃, 106쪽)</h2><p>빨간 상자 = Docling이 그림으로 본 영역, 파란 상자 = 표로 본 영역. 클릭하면 크게 열립니다. ①은 그림이 있다고 본 쪽(그림이 아닌 영역이 잡혔는지, 상자가 그림 전체를 덮는지), ②는 표만 있다고 본 쪽, ③은 그림·표 없다고 본 쪽(놓친 그림이 있는지). 문서 내용이 들어 있어 로컬에만 있습니다.</p>
<h3>① 그림 있음 ({len(pic)}쪽)</h3><div class="g">{"".join(card(n) for n in pic)}</div>
<h3>② 표만 있음 ({len(tabonly)}쪽)</h3><div class="g">{"".join(card(n) for n in tabonly)}</div>
<h3>③ 그림·표 없음 ({len(rest)}쪽)</h3><div class="g">{"".join(card(n) for n in rest)}</div>''')
print(len(pic), len(tabonly), len(rest))
