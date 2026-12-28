"""Docling layout only (no OCR): pictures / tables / text-block bboxes for every page. Resumable.
Usage: python -X utf8 scripts/layout_scan.py --out data/hansu/docling_layout [--pages 1,2,3]"""
import argparse, json, os, subprocess, time
import fitz
from book_cfg import PDF  # 책은 BOOK 환경변수 (scripts/book_cfg.py)
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--pages", default=""); ap.add_argument("--port", default="5002", help="5002 = GPU 컨테이너, 5001 = CPU 컨테이너")
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
src = fitz.open(PDF)
pages = [int(x) for x in a.pages.split(",")] if a.pages else list(range(1, len(src) + 1))
for n in pages:
    out = f"{a.out}/p{n:03d}.json"
    if os.path.exists(out): continue
    one = f"{a.out}/_p{n:03d}.pdf"
    d = fitz.open(); d.insert_pdf(src, from_page=n - 1, to_page=n - 1); d.save(one, garbage=3, deflate=True)
    t = time.perf_counter()
    subprocess.run(["curl.exe", "-s", "-m", "600", "-X", "POST", f"http://localhost:{a.port}/v1/convert/file", "-F", f"files=@{one}", "--form-string", "to_formats=json",
                    "--form-string", "do_ocr=false", "--form-string", "pdf_backend=pypdfium2", "-o", f"{a.out}/_p{n:03d}.resp"], capture_output=True)
    try:
        doc = json.load(open(f"{a.out}/_p{n:03d}.resp", encoding="utf-8"))["document"]["json_content"]
        keep = {"pictures": [{"bbox": p["prov"][0]["bbox"] if p.get("prov") else None, "label": p.get("label")} for p in doc.get("pictures", [])],
                "tables": [{"bbox": p["prov"][0]["bbox"] if p.get("prov") else None} for p in doc.get("tables", [])],
                "n_texts": len(doc.get("texts", [])), "page": doc["pages"].get("1", {}).get("size")}
        json.dump(keep, open(out, "w"), indent=1)
        os.remove(f"{a.out}/_p{n:03d}.resp"); os.remove(one)
        print(n, f"{time.perf_counter() - t:.1f}s pics={len(keep['pictures'])} tables={len(keep['tables'])}", flush=True)
    except Exception as e:
        print(n, "FAIL", str(e)[:120], flush=True)
