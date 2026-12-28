"""Render real rows of data/cache/pipeline.sqlite (and the real cache-hit log) as images for the report -> viewer/hansu_overview/db_*.png"""
import json, os, sqlite3
from PIL import Image, ImageDraw, ImageFont
DB = r"C:\lyn\dify-lab\data\cache\pipeline.sqlite"; O = r"C:\lyn\dify-lab\viewer\hansu_overview"
FONT = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f = ImageFont.truetype(FONT, 15); fb = ImageFont.truetype(FB, 15); ft = ImageFont.truetype(FB, 17); fm = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 14)
c = sqlite3.connect(DB)


def draw_table(title, sub, head, rows, widths, name, hl=None):
    W = sum(widths) + 2; rh = 30; H = 76 + rh * (len(rows) + 1) + 14
    im = Image.new("RGB", (W + 20, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W + 20, 34], fill="#2b2b2b"); d.text((12, 6), title, font=ft, fill="white")
    d.text((12, 40), sub, font=f, fill="#555")
    x0, y0 = 10, 70
    x = x0
    for h, w in zip(head, widths):
        d.rectangle([x, y0, x + w, y0 + rh], fill="#dfe6f3", outline="#8aa"); d.text((x + 6, y0 + 6), h, font=fb, fill="#123"); x += w
    for i, r in enumerate(rows):
        y = y0 + rh * (i + 1); x = x0
        for j, (v, w) in enumerate(zip(r, widths)):
            fill = "#fff4cc" if hl and hl(i, j) else ("#ffffff" if i % 2 == 0 else "#f6f8fb")
            d.rectangle([x, y, x + w, y + rh], fill=fill, outline="#ccd"); t = str(v)
            while d.textlength(t, font=f) > w - 10 and len(t) > 3: t = t[:-2]
            if t != str(v): t = t[:-1] + "…"
            d.text((x + 6, y + 6), t, font=f, fill="#111"); x += w
    im.save(f"{O}/{name}"); print("saved", name, im.size)


# 1 documents
rows = c.execute("SELECT doc_id, filename, pages, size_mb, substr(sha256,1,12)||'…', registered_at FROM documents ORDER BY doc_id").fetchall()
draw_table("documents 테이블 (pipeline.sqlite)", "파일마다 한 줄. 원본과 표지를 가린 사본은 파일 해시가 달라 별도 문서로 등록됨", ["doc_id", "filename", "pages", "size_mb", "sha256(앞 12자)", "registered_at"], rows, [60, 330, 60, 80, 150, 160], "db_documents.png")
# 2 doc_pages: same page hash across the two files, page 1 differs
rows = []
for p in (1, 2, 3, 26, 93):
    a = c.execute("SELECT page_hash FROM doc_pages WHERE doc_id=1 AND page=?", (p,)).fetchone()[0]; b = c.execute("SELECT page_hash FROM doc_pages WHERE doc_id=2 AND page=?", (p,)).fetchone()[0]
    rows.append((p, a[:16] + "…", b[:16] + "…", "같음 → 캐시 재사용" if a == b else "다름 → 새로 OCR"))
draw_table("doc_pages 테이블: 쪽 내용 해시 비교 (원본 doc 1 vs 가린 사본 doc 2)", "같은 내용의 쪽은 해시가 같아 OCR 결과를 공유함. 표지(1쪽)만 가려서 해시가 다름", ["page", "doc 1 (원본) 쪽 해시", "doc 2 (사본) 쪽 해시", "판정"], rows, [60, 250, 250, 190], "db_doc_pages.png", hl=lambda i, j: j == 3 and rows[i][3].startswith("다름"))
# 3 page_cache rows
rows = []
for p in (1, 26, 93, 106):
    h = c.execute("SELECT page_hash FROM doc_pages WHERE doc_id=1 AND page=?", (p,)).fetchone()[0]
    r = c.execute("SELECT step, version, result, sec, created_at FROM page_cache WHERE page_hash=?", (h,)).fetchone()
    res = json.loads(r[2]); first = res["lines"][0]["text"] if res["lines"] else ""
    rows.append((p, h[:10] + "…", r[0], len(res["lines"]), first[:18], r[3], r[4]))
draw_table("page_cache 테이블: 쪽별 OCR 결과 (일부)", "쪽 내용 해시 + 단계 + 방법 버전이 키. 결과 JSON에는 글줄의 위치·글자·인식 점수가 들어 있음", ["page", "page_hash", "step", "글줄 수", "첫 글줄(결과 JSON 안)", "sec", "created_at"], rows, [50, 130, 60, 80, 230, 60, 160], "db_page_cache.png")
# 4 real log of cache hits
lines = ["$ python scripts/ocr_cached.py 한수원_신입계통기초1(표준형)1.pdf        # 같은 PDF 다시 실행",
         "doc_id 1 (file already registered) sha256 d8ea9701f244… pages 106; page hashing 0s",
         "requested 106 pages: cache hits 106, to process 0",
         "pages with OCR result: 106 of 106                     ← 2.3초, OCR 없음", "",
         "$ python scripts/ocr_cached.py masked_한수원_신입계통기초1(표준형)1.pdf   # 표지를 가린 사본",
         "doc_id 2 (file already registered) sha256 3315487cbd1f… pages 106; page hashing 0s",
         "requested 106 pages: cache hits 105, to process 1 (pages [1])",
         "page 1: 4 lines, 3.6s  (1/1)                          ← 바뀐 표지 1쪽만 OCR",
         "pages with OCR result: 106 of 106                     ← 8.4초"]
im = Image.new("RGB", (1000, 46 + 24 * len(lines)), "#1e1e1e"); d = ImageDraw.Draw(im)
d.text((12, 8), "캐시 적중 확인 (실제 실행 기록)", font=ft, fill="#9cdcfe")
fk = ImageFont.truetype(FONT, 14)
for i, l in enumerate(lines): d.text((14, 40 + 24 * i), l, font=fk, fill="#d4d4d4" if not l.startswith("$") else "#dcdcaa")
im.save(f"{O}/db_cache_hit_log.png"); print("saved db_cache_hit_log.png", im.size)
