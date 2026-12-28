"""Convert selected single pages with docling-serve (GPU, pypdfium2 backend) -> data/docling/pages/pNNN.md"""
import json, os, subprocess, sys
pages = [int(x) for x in sys.argv[1:]]
os.makedirs("data/docling/pages", exist_ok=True)
for n in pages:
    out = f"data/docling/pages/p{n:03d}.json"
    subprocess.run(["curl.exe", "-s", "-m", "300", "-X", "POST", "http://localhost:5002/v1/convert/file", "-F", "files=@data/river.pdf",
        "--form-string", "to_formats=md", "--form-string", "do_ocr=false", "--form-string", "table_mode=accurate",
        "--form-string", "pdf_backend=pypdfium2", "--form-string", f"page_range={n}", "--form-string", f"page_range={n}",
        "--form-string", "image_export_mode=placeholder", "-o", out])
    try:
        j = json.load(open(out, encoding="utf-8")); md = j["document"]["md_content"] if j.get("status") == "success" else ""
    except Exception: md = ""
    open(f"data/docling/pages/p{n:03d}.md", "w", encoding="utf-8").write(md); print(n, len(md), flush=True)
