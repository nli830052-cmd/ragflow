"""Local side-by-side parsing viewer: original page image | Dify default (pypdfium2) | Docling. Output: viewer/parsing_compare.html (contains document content; keep local)."""
import base64, fitz, html, json, os, re, sys
pages = [int(x) for x in sys.argv[1:]] or [25, 31, 54, 100, 126, 150, 174, 294, 318, 439]
pdf = fitz.open("data/river.pdf")
dify = json.load(open("data/pdfium_pages.json", encoding="utf-8"))
note = {25: "흐름도(그림 안에만 글자)", 31: "목록 + 순찰 빈도 표", 54: "일반 본문", 100: "본문 + 현장 사진 2장", 126: "본문 + 그림",
        150: "상태등급 표(A~E)", 174: "상태등급 표(병합 셀)", 294: "상태등급 표", 318: "표 + 본문", 439: "점검 양식(복잡한 표)"}
def esc(t): return html.escape(t)
cards = []
for n in pages:
    img = base64.b64encode(pdf[n - 1].get_pixmap(dpi=75).tobytes("png")).decode()
    dtxt = dify[n - 1]
    imgs = dtxt.count("![image]")
    dmd = open(f"data/docling/pages/p{n:03d}.md", encoding="utf-8").read() if os.path.exists(f"data/docling/pages/p{n:03d}.md") else "(변환 안 함)"
    cards.append(f'''<section id="p{n}"><h2>PDF {n}쪽 <small>{esc(note.get(n,""))}</small></h2>
<div class="row"><div class="col"><h3>원본 페이지</h3><img src="data:image/png;base64,{img}"></div>
<div class="col"><h3>Dify 기본 (pypdfium2) <small>{len(dtxt)}자</small></h3><pre>{esc(dtxt)}</pre></div>
<div class="col"><h3>Docling (표는 Markdown) <small>{len(dmd)}자</small></h3><pre>{esc(dmd)}</pre></div></div></section>''')
nav = " ".join(f'<a href="#p{n}">{n}</a>' for n in pages)
os.makedirs("viewer", exist_ok=True)
open("viewer/parsing_compare.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>파싱 결과 비교</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;background:#f5f6f8;color:#222}}header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px;z-index:5}}
header a{{margin-right:10px}}section{{padding:16px}}h2{{margin:8px 0}}h2 small,h3 small{{font-weight:400;color:#777;font-size:.75em}}.row{{display:flex;gap:12px;align-items:flex-start}}
.col{{flex:1;min-width:0;background:#fff;border:1px solid #ddd;border-radius:6px;padding:8px}}.col img{{width:100%}}pre{{white-space:pre-wrap;word-break:break-word;font-size:12px;max-height:900px;overflow:auto;margin:0}}
@media(max-width:1100px){{.row{{flex-direction:column}}}}</style>
<header><b>파싱 결과 비교</b> (로컬 파일, 문서 내용 포함) &nbsp; 이동: {nav}</header>{"".join(cards)}''')
print("viewer/parsing_compare.html", os.path.getsize("viewer/parsing_compare.html")//1024, "KB")
