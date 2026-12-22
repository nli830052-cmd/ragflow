"""AutoRAG lite retrieve로 샘플 24문항 측정. Usage: python -X utf8 scripts/autorag_sample_test.py <ws> <out.json> [mode]"""
import json, os, subprocess, sys, time
ws, out = sys.argv[1], sys.argv[2]
env = dict(os.environ, AUTORAG_HOME=r"C:\lyn\autorag-lab\home", AUTORAG_CONFIG=r"C:\lyn\autorag-lab\home\config.json", NODE_NO_WARNINGS="1")
A = r"C:\lyn\autorag-lab\node_modules\.bin\autorag.cmd"
Q = json.load(open(r"C:\lyn\dify-lab\data\autorag\sample_questions.json", encoding="utf-8"))
res = []
for i, q in enumerate(Q):
    t0 = time.time()
    p = subprocess.run([A, "lite", "retrieve", q["q"], "--top-k", "5", "--json"], capture_output=True, text=True, encoding="utf-8", env=env, cwd=ws, timeout=300)
    try: j = json.loads(p.stdout[p.stdout.index("{"):])
    except Exception as e: res.append({**q, "err": (p.stderr or p.stdout)[-300:]}); print(i, "ERR"); continue
    hits = [(os.path.basename(r["source"]), r.get("method"), r["content"]) for r in j.get("results", [])]
    rank = next((k + 1 for k, h in enumerate(hits) if h[0] == q["doc"]), None)
    kw = next((k + 1 for k, h in enumerate(hits) if q["kw"] in h[2]), None)
    res.append({**q, "rank_doc": rank, "rank_kw": kw, "methods": sorted({h[1] for h in hits}), "top": [h[0] for h in hits], "sec": round(time.time() - t0, 1)})
    print(i, q["type"], "doc@", rank, "kw@", kw, f"{time.time()-t0:.1f}s")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ok = [r for r in res if "err" not in r]
print("doc top1", sum(1 for r in ok if r["rank_doc"] == 1), "top5", sum(1 for r in ok if r["rank_doc"]), "kw top5", sum(1 for r in ok if r["rank_kw"]), "/", len(res))
