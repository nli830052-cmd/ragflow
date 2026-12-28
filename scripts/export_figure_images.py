"""Save each figure (box + caption band below) as a 170dpi PNG and add image info to the figure chunks.
Output: data/hansu/figure_img/pNNN_k.png, data/hansu/figure_chunks.jsonl (adds image_file, image_rel, image_md)."""
import json, os
import fitz
from book_cfg import D, IMG_URL
from book_cfg import PDF  # 책은 BOOK 환경변수 (scripts/book_cfg.py)
doc = fitz.open(PDF); os.makedirs(f"{D}/figure_img", exist_ok=True)
A = json.load(open(f"{D}/figures/_all_full.json", encoding="utf-8"))
rows = [json.loads(l) for l in open(f"{D}/figure_chunks.jsonl", encoding="utf-8")]
box = {(int(n), f["idx"]): f["bbox_pt"] for n, v in A.items() for f in v}
tot = 0
for c in rows:
    n, k = c["pdf_page"], c["figure_idx"]; l, t, r, b = box[(n, k)]
    clip = fitz.Rect(max(0, l - 8), max(0, t - 8), min(595, r + 8), min(842, b + 40))   # figure + caption band
    f = f"{D}/figure_img/p{n:03d}_{k}.png"
    doc[n - 1].get_pixmap(dpi=170, clip=clip).save(f)
    c["image_file"] = f; c["image_rel"] = f"figure_img/p{n:03d}_{k}.png"; c["image_md"] = f"![그림 p.{n}]({IMG_URL}p{n:03d}_{k}.png)"; c["image_url"] = f"{IMG_URL}p{n:03d}_{k}.png"
    tot += os.path.getsize(f)
with open(f"{D}/figure_chunks.jsonl", "w", encoding="utf-8") as fo:
    for c in rows: fo.write(json.dumps(c, ensure_ascii=False) + chr(10))
print(len(rows), "images", round(tot / 1e6, 1), "MB")
