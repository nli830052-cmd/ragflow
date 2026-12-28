import html, os, re, json
import fitz
D = r"C:\lyn\dify-lab"; H = f"{D}/data/hansu"
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
os.makedirs(f"{D}/viewer/hansu_tbl", exist_ok=True)
rd = lambda p: open(p, encoding="utf-8").read() if os.path.exists(p) else None

def tbl(t):
    rows = []
    for line in t.split("\n"):
        if line.strip().startswith("|"):
            c = line.strip().strip("|").split("|")
            if all(re.fullmatch(r"\s*-+\s*", x) for x in c): continue
            rows.append(c)
    return "<table>" + "".join("<tr>" + "".join(f"<td>{html.escape(x.strip()) or '<i>∅</i>'}</td>" for x in r) + "</tr>" for r in rows) + "</table>"

pages = json.load(open(f"{H}/table_pages_confirmed.json"))["confirmed_table_pages"]
cards = []
for n in pages:
    f = f"{D}/viewer/hansu_tbl/p{n}.png"
    if not os.path.exists(f): doc[n - 1].get_pixmap(dpi=85).save(f)
    d = rd(f"{H}/docling_de4/p{n:03d}.md"); h = rd(f"{H}/hybrid/p{n:03d}_table_full.md")
    g = json.load(open(f"{H}/hybrid/p{n:03d}_table_full.json", encoding="utf-8"))["grid"] if h else []
    empty = sum(1 for r in g for c in r if not (c or "").strip()); tot = sum(len(r) for r in g)
    dtab = "".join(tbl(d)) if d else "-"
    ln = rd(f"{H}/hybrid/p{n:03d}_table_lines.md")
    lcol = f'<div><div class="t">개선: 표 선으로 칸 검출 + RapidOCR 글자</div>{tbl(ln)}</div>' if ln else ""
    cards.append(f'<section id="p{n}"><h3>p.{n} <span class="m">결합B 표 {len(g)}행×{len(g[0]) if g else 0}열, 빈 칸 {empty}/{tot}</span></h3><div class="row"><div><div class="t">스캔 이미지</div><img src="hansu_tbl/p{n}.png"></div>'
                 f'<div><div class="t">Docling(EasyOCR 글자)</div>{dtab}</div><div><div class="t">결합B: Docling 구조 + RapidOCR 글자</div>{tbl(h) if h else "-"}</div>{lcol}</div></section>')
nav = " ".join(f'<a href="#p{n}">{n}</a>' for n in pages)
open(f"{D}/viewer/hansu_tables_all.html", "w", encoding="utf-8").write(f'''<!doctype html><meta charset="utf-8"><title>표 12쪽 결과</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}nav{{position:sticky;top:0;background:#fff;border:1px solid #ddd;padding:6px 10px;margin-bottom:10px;font-size:13px}}nav a{{margin-right:8px}}section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px 12px;margin:12px 0}}.row{{display:flex;gap:10px;align-items:flex-start}}.row>div{{flex:1;min-width:0;font-size:12px}}img{{width:100%;border:1px solid #ccc}}.t{{font-weight:600;color:#245;margin-bottom:4px}}.m{{font-size:12px;color:#777;font-weight:400}}table{{border-collapse:collapse;margin:4px 0}}td{{border:1px solid #999;padding:2px 5px}}td i{{color:#bbb}}</style>
<h2>표 12쪽 — 스캔 | Docling | 결합B | (p83, 84, 93, 97) 선 기반 개선</h2><p>∅는 빈 칸입니다. 결합B는 Docling이 잡은 표 구조에 RapidOCR 글자를 채운 결과입니다. 78쪽·93쪽은 그림이 같이 있어 표 부분만 해당합니다. 문서 내용이 들어 있어 로컬에만 있습니다.</p><nav>{nav}</nav>{"".join(cards)}''')
print("ok", len(pages))
