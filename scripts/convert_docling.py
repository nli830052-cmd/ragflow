"""Convert a PDF to Markdown via local docling-serve in page chunks; resumable. Page breaks marked with <<<PAGE>>>.
Usage: python -X utf8 scripts/convert_docling.py data/river.pdf data/docling/chunks 610 40
"""
import json, os, subprocess, sys, time
pdf, outdir, total, step = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(outdir, exist_ok=True)
for s in range(1, total + 1, step):
    e = min(s + step - 1, total); f = f"{outdir}/p{s:04d}_{e:04d}.json"
    if os.path.exists(f): continue
    t = time.time()
    r = subprocess.run(["curl.exe", "-s", "-m", "3000", "-X", "POST", "http://localhost:" + os.environ.get("DOCLING_PORT","5001") + "/v1/convert/file", "-F", f"files=@{pdf}",
        "--form-string", "to_formats=md", "--form-string", "do_ocr=false", "--form-string", "table_mode=accurate", "--form-string", "pdf_backend=" + os.environ.get("DOCLING_BACKEND","pypdfium2"),
        "--form-string", f"page_range={s}", "--form-string", f"page_range={e}",
        "--form-string", "md_page_break_placeholder=<<<PAGE>>>", "--form-string", "image_export_mode=placeholder", "-o", f + ".tmp"])
    try:
        j = json.load(open(f + ".tmp", encoding="utf-8")); ok = j.get("status") == "success"
    except Exception as ex:
        ok = False; j = {"err": str(ex)}
    if ok: os.replace(f + ".tmp", f)
    short = ok and len(j["document"]["md_content"].split("<<<PAGE>>>")) < (e - s + 1)
    print(f"{s}-{e} ok={ok} page_parts={len(j['document']['md_content'].split('<<<PAGE>>>')) if ok else 0}/{e-s+1}{' SHORT' if short else ''} wall={time.time()-t:.0f}s proc={j.get('processing_time')} chars={len(j.get('document',{}).get('md_content','')) if ok else 0}", flush=True)
    if not ok: print("FAILED", str(j)[:300], flush=True); sys.exit(1)
print("CONVERT_DONE", flush=True)
