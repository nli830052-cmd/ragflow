import fitz, json, sys
src, out = sys.argv[1], sys.argv[2]
d = fitz.open(src)
pages = [{"page": i+1, "text": p.get_text("text")} for i, p in enumerate(d)]
json.dump(pages, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(len(pages), "pages;", sum(len(p["text"]) for p in pages), "chars;", sum(1 for p in pages if len(p["text"].strip())<30), "near-empty pages")
