"""우리 엔진용 변환기: 여러 형식의 문서 → chunks.jsonl (쪽/시트/슬라이드 단위, 쪽 표기 유지). 스캔 PDF는 RapidOCR(PP-OCRv5).
Usage: python -X utf8 scripts/sample_to_chunks.py <dir> <out.jsonl>"""
import os, sys, json, csv, subprocess, tempfile
import fitz
src, out = sys.argv[1], sys.argv[2]
rows = []
def add(doc, n, label, text):
    text = text.strip()
    if text: rows.append({"id": f"{doc}#{n}", "doc": doc, "position": len(rows), "content": f"[문서 {n}쪽]\n{label}\n{text}", "page": n})
files = sorted(os.path.relpath(os.path.join(dp, x), src) for dp, _, fs in os.walk(src) for x in fs)
for rel in files:
    p = os.path.join(src, rel); fn = os.path.basename(rel); ext = fn.rsplit(".", 1)[-1].lower()
    if ext == "docx":
        from docx import Document
        d = Document(p); add(fn, 1, fn, "\n".join(x.text for x in d.paragraphs))
    elif ext == "xlsx":
        from openpyxl import load_workbook
        for k, ws in enumerate(load_workbook(p, data_only=True).worksheets, 1):
            lines = [" | ".join("" if c is None else str(c) for c in r) for r in ws.iter_rows(values_only=True)]
            add(fn, k, f"{fn} / 시트 {ws.title}", "\n".join(lines))
    elif ext == "pptx":
        from pptx import Presentation
        for k, s in enumerate(Presentation(p).slides, 1):
            add(fn, k, fn, "\n".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame))
    elif ext == "pdf":
        d = fitz.open(p)
        for k, pg in enumerate(d, 1):
            t = pg.get_text()
            if len(t.strip()) < 10:  # 스캔 → OCR
                with tempfile.TemporaryDirectory() as td:
                    subprocess.run([sys.executable, "-X", "utf8", r"C:\lyn\dify-lab\scripts\ocr_rapid.py", p, td, "--pages", str(k), "--dpi", "200"], check=True, capture_output=True)
                    f = os.path.join(td, f"p{k:03d}.txt"); t = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
            add(fn, k, fn, t)
    elif ext == "csv":
        add(fn, 1, fn, open(p, encoding="utf-8-sig").read())
    elif ext in ("md", "txt"):
        add(fn, 1, fn, open(p, encoding="utf-8").read())
with open(out, "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "chunks")
