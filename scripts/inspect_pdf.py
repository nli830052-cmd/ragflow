"""Quick profile of a PDF: pages, size, text layer per page, image coverage. Usage: python -X utf8 scripts/inspect_pdf.py PDF [sample_every]"""
import sys, fitz, statistics

path = sys.argv[1]
step = int(sys.argv[2]) if len(sys.argv) > 2 else 1
d = fitz.open(path)
print("pages", len(d), "meta", {k: v for k, v in d.metadata.items() if v})
rows = []
for i in range(0, len(d), step):
    p = d[i]
    t = p.get_text().strip()
    imgs = p.get_images(full=True)
    area = 0
    for im in imgs:
        for r in p.get_image_rects(im[0]):
            area += r.width * r.height
    cov = area / (p.rect.width * p.rect.height)
    rows.append((i + 1, len(t), len(imgs), round(cov, 2), p.rect.width, p.rect.height))
n = len(rows)
nt = sum(1 for r in rows if r[1] >= 50)
print(f"sampled {n} pages; with text layer (>=50 chars): {nt} ({nt/n:.0%}); median chars {statistics.median(r[1] for r in rows)}")
print(f"pages with full-page image (cov>0.8): {sum(1 for r in rows if r[3] > 0.8)}; median cov {statistics.median(r[3] for r in rows)}")
print("page size", rows[0][4:], )
for r in rows[:12]: print("p%d chars=%d imgs=%d cov=%.2f" % r[:4])
