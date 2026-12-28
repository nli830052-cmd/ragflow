"""Document Processing variants from PDF text (PyMuPDF). R0 raw / R1 header,footer,page-number removal / R2 R1 + line reflow.
Writes data/clean/river_R{0,1,2}.txt and a stats json."""
import fitz, json, re, sys
d = fitz.open("data/river.pdf")
HDR = re.compile(r"^\s*하천\s*유지[･·]?\s*보수\s*매뉴얼\s*$")
PGNUM = re.compile(r"^\s*\d{1,3}\s*$|^\s*\d{1,3}\s*/\s*\d{1,3}\s*$")
RUNHEAD = re.compile(r"^\s*(제\s*\d+\s*장(\s+\S.*)?|부록\s*[ⅠⅡⅢⅣⅤⅥⅦⅧ]+\.\s*\S.*)\s*$")
BULLET = re.compile(r"^\s*([•∙·○●■□▶◆◇※\-]|[①-⑳]|\d+[\.\)]|[가-힣][\.\)]|\(\d+\))\s*")
END = re.compile(r"[\.\?\!:다음함임됨음]\s*$|[\)\]】>]\s*$")
def page_lines(p): return [l.rstrip() for l in p.get_text("text").split("\n")]
def r0(p): return "\n".join(page_lines(p))
def r1(p):
    ls = [l for l in page_lines(p) if l.strip()]
    out = []
    for i, l in enumerate(ls):
        if HDR.match(l) or PGNUM.match(l): continue
        if i <= 3 and RUNHEAD.match(l) and len(l) < 60: continue  # running chapter header near page top
        out.append(l)
    return "\n".join(out)
def reflow(text):
    paras, cur = [], ""
    for l in text.split("\n"):
        l = re.sub(r"\s+", " ", l.replace("", "•").replace("", "•")).strip()
        if not l: continue
        if cur and (BULLET.match(l) or END.search(cur)):
            paras.append(cur); cur = l
        else:
            cur = (cur + " " + l) if cur else l
    if cur: paras.append(cur)
    return "\n\n".join(paras)
raw = [r0(p) for p in d]; c1 = [r1(p) for p in d]; c2 = [reflow(t) for t in c1]
for name, pages in (("R0", raw), ("R1", c1), ("R2", c2)):
    open(f"data/clean/river_{name}.txt", "w", encoding="utf-8").write("\n\n".join(pages))
st = {n: sum(len(t) for t in p) for n, p in (("R0", raw), ("R1", c1), ("R2", c2))}
json.dump(st, open("data/clean/stats.json", "w"), indent=1); print(st)
