"""Export the chunks of a Dify knowledge base (default: H5 = current best) to JSONL, so the own engine indexes exactly the same chunks
(reproduction test). Output data/hansu/engine/chunks_<KB>.jsonl  {id, doc, position, content}
Usage: source scripts/_env.sh; python -X utf8 scripts/engine_export_chunks.py [KB name]   (one-time; Dify is not needed afterwards)"""
import json, os, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"
kb = sys.argv[1] if len(sys.argv) > 1 else "H5_하이브리드v5_오독교정_1024"
ds = json.load(open(f"{D}/chunk_exp_kbs.json", encoding="utf-8"))[kb]["dataset"]
os.makedirs(f"{D}/engine", exist_ok=True)
rows = []
docs = call("GET", f"/datasets/{ds}/documents?page=1&limit=100")["data"]
for d in docs:
    page = 1
    while True:
        r = call("GET", f"/datasets/{ds}/documents/{d['id']}/segments?page={page}&limit=100")
        for s in r["data"]:
            if s.get("enabled", True):
                rows.append({"id": s["id"], "doc": d["name"], "position": s["position"], "content": s["content"]})
        if not r.get("has_more") and page * 100 >= r.get("total", 0): break
        if not r["data"]: break
        page += 1
rows.sort(key=lambda x: (x["doc"], x["position"]))
out = f"{D}/engine/chunks_{kb.split('_')[0]}.jsonl"
with open(out, "w", encoding="utf-8") as f:
    for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
print("docs", len(docs), "chunks", len(rows), "->", out)
