"""Structure-separated merged text: every table block and figure block becomes its own paragraph (blank-line separated) with a [문서 N쪽] prefix."""
import re
from book_cfg import D, pages   # 책은 BOOK 환경변수 (scripts/book_cfg.py)
out = []; nt = nf = 0
for n in range(1, pages() + 1):
    lines = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n")[1:]
    body, blocks, i = [], [], 0
    while i < len(lines):
        L = lines[i]
        if L.startswith("[표 구조화]"):
            cap = body.pop() if body and re.match(r"^\s*[<\[]\s*표", body[-1]) else ""
            j = i + 1
            while j < len(lines) and lines[j].startswith("|"): j += 1
            blocks.append("\n".join(x for x in [f"[문서 {n}쪽 표]", cap] + lines[i:j] if x)); nt += 1; i = j; continue
        if L.startswith(f"[문서 {n}쪽 그림]"):
            j = i
            while j < len(lines) and not lines[j].startswith("![그림"): j += 1
            blocks.append("\n".join(lines[i:j + 1])); nf += 1; i = j + 1; continue
        body.append(L); i += 1
    paras = [f"[문서 {n}쪽]\n" + "\n".join(body)] + blocks
    out.append("\n\n".join(paras))
open(f"{D}/hybrid_kordoc_struct.txt", "w", encoding="utf-8").write("\n\n".join(out))
print("tables", nt, "figures", nf)
