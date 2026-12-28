"""Thumbnail sheet to verify the table-page detector: viewer/hansu_table_check.html"""
import json, os
import fitz

D = r"C:\lyn\dify-lab"
r = json.load(open(f"{D}/data/hansu/table_pages.json"))
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
os.makedirs(f"{D}/viewer/hansu_thumb", exist_ok=True)
for i in range(len(doc)):
    f = f"{D}/viewer/hansu_thumb/p{i + 1}.jpg"
    if not os.path.exists(f): doc[i].get_pixmap(dpi=50).save(f)


def card(n):
    v = r[str(n)]
    return (f'<a class="c" href="hansu_thumb/p{n}.jpg" target="_blank"><img loading="lazy" src="hansu_thumb/p{n}.jpg">'
            f'<div>p.{n} <span>선 가로{v["h"]}·세로{v["v"]}·교차{v["cross"]}</span></div></a>')


yes = [n for n in range(1, 107) if r[str(n)]["table"]]
no = [n for n in range(1, 107) if not r[str(n)]["table"]]
near = [n for n in no if r[str(n)]["h"] >= 2 or r[str(n)]["cross"] >= 1]
rest = [n for n in no if n not in near]
html = f'''<!doctype html><meta charset="utf-8"><title>표 판정 확인</title>
<style>body{{font-family:system-ui,"Malgun Gothic",sans-serif;margin:0;padding:12px;background:#f5f6f8;color:#222}}.g{{display:flex;flex-wrap:wrap;gap:8px}}.c{{width:170px;background:#fff;border:1px solid #ddd;border-radius:6px;padding:4px;text-decoration:none;color:#222;font-size:12px}}.c img{{width:100%;display:block}}.c span{{color:#888;font-size:10px}}h3{{margin:18px 0 6px}}</style>
<h2>표 판정 확인 (106쪽)</h2><p>그림을 클릭하면 크게 열립니다. ①은 표로 판정한 쪽(표가 아닌 쪽이 섞였는지), ②는 선이 일부 잡힌 의심 쪽, ③은 표 아님으로 판정한 쪽(표인데 놓친 쪽이 있는지) 확인해 주세요. 문서 내용이 들어 있어 로컬에만 있습니다.</p>
<h3>① 표로 판정 ({len(yes)}쪽)</h3><div class="g">{"".join(card(n) for n in yes)}</div>
<h3>② 표 아님이지만 선이 일부 잡힌 쪽 ({len(near)}쪽)</h3><div class="g">{"".join(card(n) for n in near)}</div>
<h3>③ 표 아님으로 판정 (나머지 {len(rest)}쪽)</h3><div class="g">{"".join(card(n) for n in rest)}</div>'''
open(f"{D}/viewer/hansu_table_check.html", "w", encoding="utf-8").write(html)
print(len(yes), len(near), len(rest))
