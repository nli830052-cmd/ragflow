"""Export the final parse of volume 1 as ONE Markdown file with the document's heading structure, tables and figures
(images copied next to it, relative links -> opens anywhere: Obsidian, VS Code, GitHub, no server needed).
Input : data/hansu/hansu_1권_제목구조.md (build_heading_md.py) + data/hansu/figure_img/*.png
Output: data/hansu/md_export/원자력계통기초I_파싱결과.md + img/   (and a copy in the Obsidian vault)"""
import os, re, shutil
D = r"C:\lyn\dify-lab\data\hansu"; OUT = f"{D}/md_export"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-27 파싱결과 MD"
src = open(f"{D}/hansu_1권_제목구조.md", encoding="utf-8").read()
for d in (OUT, VAULT):
    os.makedirs(f"{d}/img", exist_ok=True)
out = []; used = set()
for L in src.split("\n"):
    m = re.match(r"<!-- 문서 (\d+)쪽 -->", L)
    if m: out.append(f"\n<sub>— 문서 {m.group(1)}쪽 —</sub>\n"); continue
    if L.startswith("[표 구조화]"): continue
    m = re.match(r"^\[문서 (\d+)쪽 그림\] (.*)$", L)
    if m:
        cap, _, labels = m.group(2).partition(" | 그림 안 글자: ")
        out.append(f"**{cap.strip() or '(캡션 없음)'}** <sub>(문서 {m.group(1)}쪽 그림)</sub>")
        if labels: out.append(f"\n> 그림 안 글자: {labels}\n")
        continue
    m = re.match(r"^!\[([^\]]*)\]\(http://127\.0\.0\.1:8099/([^)]+)\)", L)
    if m:
        used.add(m.group(2)); out.append(f"![{m.group(1)}](img/{m.group(2)})"); continue
    if re.match(r"^\[표\s*\d", L): out.append(f"**{L}**"); continue
    out.append(L)
text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
head = ("---\n제목: 원자력계통기초 I (표준형) — 파싱 결과\n원본: 한수원_신입계통기초1(표준형)1.pdf (스캔 106쪽)\n"
        "파싱: 본문 kordoc OCR + 표·그림 우리 방식(Docling 영역 + 선 검출 + RapidOCR) + 그림 캡션 kordoc + 오독 교정 사전 9종\n"
        "제목: 제N장 #, 제N절 ##, 1. ###, 가. ####, (1) #####, (가) ######\n생성: build_heading_md.py → export_parse_md.py\n---\n\n")
for d in (OUT, VAULT):
    open(f"{d}/원자력계통기초I_파싱결과.md", "w", encoding="utf-8").write(head + text)
    for f in used: shutil.copy(f"{D}/figure_img/{f}", f"{d}/img/{f}")
print("chars", len(text), "headings", len(re.findall(r"^#{1,6} ", text, re.M)), "tables rows", len(re.findall(r"^\|", text, re.M)),
      "figures", len(used), "->", OUT, "and", VAULT)
