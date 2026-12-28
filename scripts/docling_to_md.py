"""Join docling chunk JSONs into one markdown file (page-break markers removed). Usage: docling_to_md.py chunks_dir out.md"""
import glob, json, re, sys
parts = []
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    md = json.load(open(f, encoding="utf-8"))["document"]["md_content"]
    parts.append(md.replace("<<<PAGE>>>", "\n\n"))
open(sys.argv[2], "w", encoding="utf-8").write("\n\n".join(parts))
print(sys.argv[2], sum(len(p) for p in parts), "chars from", len(parts), "chunks")
