import html, os, re
D = r"C:\lyn\dify-lab"
H = f"{D}/data/hansu"

def rd(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None

def md_html(t):
    """minimal markdown -> html: pipe tables become real tables, the rest stays text"""
    out, rows = [], []
    def flush():
        nonlocal rows
        if rows:
            body = "".join("<tr>" + "".join(f"<td>{html.escape(c.strip())}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f"<table>{body}</table>"); rows = []
    for line in t.split("\n"):
        if line.strip().startswith("|"):
            cells = line.strip().strip("|").split("|")
            if all(re.fullmatch(r"\s*-+\s*", c) for c in cells): continue
            rows.append(cells)
        else:
            flush()
            if line.strip(): out.append(f"<div>{html.escape(line)}</div>")
    flush()
    return "".join(out)

cols = [("RapidOCR (원본)", lambda n: rd(f"{H}/ocr30_raw/p{n:03d}.txt"), False),
        ("Docling · EasyOCR · 배율 2.0", lambda n: rd(f"{H}/docling/p{n:03d}.md"), True),
        ("Docling · EasyOCR · 배율 4.0", lambda n: rd(f"{H}/docling_de4/p{n:03d}.md"), True),
        ("결합B: Docling 표 구조 + RapidOCR 글자", lambda n: rd(f"{H}/hybrid/p{n:03d}_table_full.md"), True)]
cards = []
for n, desc in ((93, "표 + 그림"), (26, "순수 본문"), (70, "본문 + 그림")):
    cells = ""
    for name, get, is_md in cols:
        t = get(n)
        body = "<i>(이 쪽은 이 설정으로 실행하지 않음)</i>" if t is None else (md_html(t) if is_md else f"<pre>{html.escape(t)}</pre>")
        cells += f'<div><div class="t">{name}</div>{body}</div>'
    cards.append(f'<section id="p{n}"><h3>p.{n} <span class="m">{desc}</span></h3><div class="row"><div><div class="t">스캔 이미지</div><img src="hansu_gt/p{n}.png"></div>{cells}</div></section>')
open(f"{D}/viewer/hansu_step3.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>3단계 표·그림 파싱 비교</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px 12px;margin:12px 0}}.row{{display:flex;gap:10px;align-items:flex-start}}.row>div{{flex:1;min-width:0;font-size:13px}}
img{{width:100%;border:1px solid #ccc}}pre{{white-space:pre-wrap;margin:0;background:#fafafa;border:1px solid #e3e3e3;padding:6px;line-height:1.5}}.t{{font-weight:600;font-size:12px;color:#245;margin-bottom:4px}}.m{{font-size:12px;color:#777;font-weight:400}}
table{{border-collapse:collapse;margin:6px 0;font-size:12px}}td{{border:1px solid #999;padding:2px 6px}}</style>
<h2>3단계 표·그림 파싱 비교 — p93(표), p26(본문), p70(그림)</h2>
<p>Docling은 표를 실제 표 형태로 그려 줍니다(RapidOCR은 칸 구조 없이 줄로만 나옴). 배율 4.0은 p26, p93만, 결합B는 p93 표만 실행했습니다. 쪽당 시간: RapidOCR 약 18초, Docling 배율 2.0은 10~72초, 배율 4.0은 332~372초. 문서 내용이 들어 있어 로컬에만 있습니다.</p>{"".join(cards)}''')
print("ok")
