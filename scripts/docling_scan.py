"""Docling-serve (GPU, EasyOCR ko+en, accurate tables) on selected pages of the scanned PDF.
Usage: python -X utf8 scripts/docling_scan.py --pages 93,26 --out data/hansu/docling [--port 5002]
Makes a 1-page PDF per page (PyMuPDF), POSTs it, saves pNNN.md / pNNN.json, prints time per page."""
import argparse, json, os, subprocess, time
import fitz

PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
ap = argparse.ArgumentParser()
ap.add_argument("--pages", required=True); ap.add_argument("--out", required=True); ap.add_argument("--port", default="5002")
ap.add_argument("--ocr", default="true"); ap.add_argument("--engine", default=""); ap.add_argument("--lang", default=""); ap.add_argument("--scale", default=""); ap.add_argument("--backend", default="pypdfium2")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
src = fitz.open(PDF)
times = {}
for n in [int(x) for x in a.pages.split(",")]:
    one = f"{a.out}/_p{n:03d}.pdf"
    d = fitz.open(); d.insert_pdf(src, from_page=n - 1, to_page=n - 1); d.save(one, garbage=3, deflate=True)
    t = time.perf_counter()
    r = subprocess.run(["curl.exe", "-s", "-m", "900", "-X", "POST", f"http://localhost:{a.port}/v1/convert/file", "-F", f"files=@{one}",
                        "--form-string", "to_formats=md", "--form-string", "to_formats=json", "--form-string", f"do_ocr={a.ocr}", "--form-string", "force_ocr=true",
                        "--form-string", "table_mode=accurate", "--form-string", f"pdf_backend={a.backend}", "--form-string", "image_export_mode=placeholder",
                        "-o", f"{a.out}/_p{n:03d}.resp"] + (["--form-string", f"ocr_engine={a.engine}"] if a.engine else []) + sum([["--form-string", f"ocr_lang={l}"] for l in a.lang.split(",") if l], []) + (["--form-string", f"images_scale={a.scale}"] if a.scale else []), capture_output=True)
    dt = time.perf_counter() - t
    try:
        j = json.load(open(f"{a.out}/_p{n:03d}.resp", encoding="utf-8"))
        doc = j["document"]
        open(f"{a.out}/p{n:03d}.md", "w", encoding="utf-8").write(doc.get("md_content") or "")
        json.dump(doc.get("json_content"), open(f"{a.out}/p{n:03d}.json", "w", encoding="utf-8"), ensure_ascii=False)
        times[n] = {"sec": round(dt, 1), "md_chars": len(doc.get("md_content") or ""), "status": j.get("status")}
    except Exception as e:
        times[n] = {"sec": round(dt, 1), "error": str(e)[:200], "raw": open(f"{a.out}/_p{n:03d}.resp", "rb").read()[:300].decode("utf-8", "replace")}
    print(n, times[n], flush=True)
json.dump(times, open(f"{a.out}/_timing.json", "w"), indent=1)
