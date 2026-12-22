"""Images for the caption fix (drawn as small HTML pages, captured with headless Chrome): before/after retrieval chart,
caption change table, original-scan crops."""
import html, json, os, subprocess
import fitz
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-27 캡션 수정"; D = r"C:\lyn\dify-lab\data\hansu"
TMP = r"C:\Users\user\AppData\Local\Temp\claude\964e26ec67e16a67\fb636b98-47c9-4f6f-bbc0-9cb544d18a18\scratchpad"
CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; esc = html.escape
CSS = "body{font-family:'Malgun Gothic';margin:16px;background:#fff;color:#111}h1{font-size:24px;color:#1f3864;margin:0 0 12px}table{border-collapse:collapse;font-size:18px}th{background:#1f3864;color:#fff;padding:8px 12px}td{border:1px solid #bbb;padding:7px 12px}"


def shot(name, body, w, h):
    p = os.path.join(TMP, name + ".html"); open(p, "w", encoding="utf-8").write(f"<meta charset=utf-8><style>{CSS}</style>{body}")
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}", f"--screenshot={os.path.join(OUT, name + '.png')}", "file:///" + p.replace("\\", "/")], capture_output=True)


r = json.load(open(f"{D}/caption_fix_eval.json", encoding="utf-8"))
cats = [("figure-caption", "그림 이름 질문"), ("body", "본문 질문"), ("table", "표 질문"), ("figure", "기존 그림 질문")]
rows = ""
for c, lab in cats:
    cells = ""
    for k, col in (("수정 전(H1)", "#9aa5b8"), ("수정 후(H4)", "#2b6cd9")):
        t = sum(1 for x in r[k] if x["type"] == c); n1 = sum(1 for x in r[k] if x["type"] == c and x["rank"] == 1); n4 = sum(1 for x in r[k] if x["type"] == c and x["rank"])
        cells += (f'<div class="bar"><span class="k">{k.split("(")[0]}</span><div class="tr"><div style="width:{n4/t*100:.0f}%;background:{col};opacity:.45"></div>'
                  f'<div style="position:absolute;left:0;top:0;height:100%;width:{n1/t*100:.0f}%;background:{col}"></div></div><b>1위 {n1}/{t} · 4위 안 {n4}/{t}</b></div>')
    rows += f'<div class="grp"><div class="lab">{lab}</div>{cells}</div>'
shot("01_검색_전후비교", f"""<style>.grp{{margin:14px 0}}.lab{{font-weight:bold;font-size:20px}}.bar{{display:flex;align-items:center;gap:10px;margin:4px 0;font-size:17px}}
.k{{width:70px}}.tr{{position:relative;width:560px;height:28px;background:#eef1f6}}.tr div{{height:100%}}</style>
<h1>캡션 수정 전후 — 질문에 맞는 조각을 찾았나 (벡터+리랭커, 상위 4개)</h1>{rows}
<p style="font-size:15px;color:#555">진한 막대 = 1위로 찾음, 옅은 막대 = 4위 안에서 찾음. 본문·표·기존 그림 질문은 그대로(나빠지지 않음).</p>""", 900, 640)

cf = json.load(open(f"{D}/caption_fix.json", encoding="utf-8")); bad = {76: "나빠짐 (원본은 HJTC)"}
tr = "".join(f'<tr><td>{c["page"]}쪽</td><td>{esc(c["old"])}</td><td>{esc(c["new"])}</td><td style="background:{"#ffd6d6" if c["page"] in bad else "#d9f2e1"}">{bad.get(c["page"], "좋아짐")}</td></tr>' for c in cf)
shot("02_캡션_변경표", f"<h1>그림 캡션이 바뀐 {len(cf)}곳 (우리 OCR 캡션 → kordoc 캡션)</h1><table><tr><th>쪽</th><th>수정 전</th><th>수정 후</th><th>판정</th></tr>{tr}</table>", 1250, 110 + 46 * len(cf))
doc = fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
doc[101].get_pixmap(dpi=90, clip=fitz.Rect(90, 90, 500, 625)).save(os.path.join(OUT, "03_102쪽_원본.png"))
doc[45].get_pixmap(dpi=150, clip=fitz.Rect(150, 680, 440, 715)).save(os.path.join(OUT, "04_46쪽_원본캡션.png"))
print(os.listdir(OUT))
