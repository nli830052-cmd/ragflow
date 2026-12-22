"""Dazzi를 격리 작업공간(펌프·밸브 2문서)에서 16문항으로 측정. Usage: python -X utf8 scripts/dazzi_pump.py <lite|search> <local|cloud>"""
import json, os, re, subprocess, sys, time
mode, home = sys.argv[1], sys.argv[2]; R = r"C:\lyn\dazzi-app"; H = f"{R}\home_pump2_{home}"
env = dict(os.environ, AUTORAG_HOME=H, AUTORAG_CONFIG=H + r"\config.json", NODE_NO_WARNINGS="1", AUTORAG_PROVIDER_LOCAL_SERVER_API_KEY="ollama")
A = r"C:\lyn\autorag-lab\node_modules\.bin\autorag.cmd"; V = r"C:\lyn\RAGFlow\ragflow\data\scan_v\PUMP"
qs = json.load(open(V + r"\questions.json", encoding="utf-8")); out = f"{V}\dazzi_{mode}_{home}.json"; res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else []
done = {r["id"] for r in res}; docname = {"글로브밸브": "Globe Valve", "원심펌프": "원심펌프"}
for q in qs:
    if q["id"] in done: continue
    cmd = [A, "lite", "retrieve", q["question"], "--top-k", "5", "--json"] if mode == "lite" else [A, "search", q["question"], "--json"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, cwd=f"{R}\ws_pump2_{home}", timeout=600); s = p.stdout; j = json.loads(s[s.index('{"results"') if '{"results"' in s else s.rindex("\n{") if "\n{" in s else s.index("{"):])
    except Exception as e: res.append({"id": q["id"], "err": repr(e)[:200], "sec": round(time.time() - t0)}); print(q["id"], "ERR", repr(e)[:100], flush=True); json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False); continue
    hits = j.get("results", []); srcs = [os.path.basename(h.get("source", "")) for h in hits]
    gdoc = next((i + 1 for i, sname in enumerate(srcs) if docname[q["doc"]] in sname), None)
    gkey = next((i + 1 for i, h in enumerate(hits) if all(k.lower() in h.get("content", "").lower() for k in q["keys"][:1])), None)
    ans = j.get("answer", "")
    res.append({"id": q["id"], "n": len(hits), "doc_rank": gdoc, "key_rank": gkey, "answer": ans, "has_answer": bool(ans) and "without a final answer" not in ans, "sec": round(time.time() - t0)})
    print(q["id"], "hits", len(hits), "doc@", gdoc, "key@", gkey, res[-1]["sec"], "s", flush=True); json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("DONE", sum(1 for r in res if r.get("key_rank")), "/", len(qs), "key found")
