"""샘플 문서 2종(글로브밸브·원심펌프) 16문항: 같은 답변 모델·프롬프트로 검색 엔진만 바꿔 비교. 모두 로컬.
B = 우리 검색 4조각 + 원 답변, C = Dazzi(lite retrieve) 상위 4조각 + 원 답변. 결과는 PUMP_B / PUMP_C 폴더. Usage: python -X utf8 scripts/pump_compare.py"""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from engine import Engine, _post, CFG
V = r"C:\lyn\RAGFlow\ragflow\data\scan_v"; P = f"{V}\PUMP"; R = r"C:\lyn\dazzi-app"; H = f"{R}/home_pump2_local"
qs = json.load(open(f"{P}/questions.json", encoding="utf-8")); rows = [json.loads(l) for l in open(f"{P}/chunks.jsonl", encoding="utf-8")]
norm = lambda s: re.sub(r"[\s·,.\-()\[\]|:]", "", s).lower(); pagetxt = {r["page"]: norm(r["content"].split("\n", 2)[2]) for r in rows}
E = Engine(collection="pump_ours"); L = CFG["llm"]; opts = {"temperature": L["temperature"], "num_predict": L["num_predict"], "num_ctx": L.get("num_ctx", 8192)}
def llm(q, chunks):
    r = _post(L["url"] + "/api/chat", {"model": L["model"], "messages": E.messages(q, chunks), "stream": False, "options": opts}, timeout=900)
    return r["message"]["content"].split("</think>")[-1].strip() if r else "문서에서 찾을 수 없습니다."
def page_of(text):
    t = norm(text)
    for key in (t[:50], t[len(t) // 2:len(t) // 2 + 50]):
        for pg, pt in pagetxt.items():
            if key and key in pt: return pg
    return None
env = dict(os.environ, AUTORAG_HOME=H, AUTORAG_CONFIG=H + r"\config.json", NODE_NO_WARNINGS="1", AUTORAG_PROVIDER_LOCAL_SERVER_API_KEY="ollama")
A = r"C:\lyn\autorag-lab\node_modules\.bin\autorag.cmd"; cache = f"{P}/dazzi_chunks.json"; dz = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
for q in qs:
    if str(q["id"]) in dz: continue
    p = subprocess.run([A, "lite", "retrieve", q["question"], "--top-k", "5", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=f"{R}\ws_pump2_local", timeout=300)
    j = json.loads(p.stdout[p.stdout.index("{"):]); dz[str(q["id"])] = [h["content"] for h in j.get("results", [])]; json.dump(dz, open(cache, "w", encoding="utf-8"), ensure_ascii=False); print("dz", q["id"], len(dz[str(q["id"])]), flush=True)
for arm in ("B", "C"):
    od = f"{V}/PUMP_{arm}"; os.makedirs(od, exist_ok=True); shutil.copy(f"{P}/chunks.jsonl", f"{od}/chunks.jsonl"); res = []
    for q in qs:
        t = time.time()
        if arm == "B": ch = E.search(q["question"])["chunks"][:4]; pages = [c["page"] for c in ch]
        else: texts = dz[str(q["id"])][:4]; ch = [{"content": x} for x in texts]; pages = [page_of(x) for x in texts]
        ans = llm(q["question"], ch); rank = next((i + 1 for i, pg in enumerate(pages) if pg == q["page"]), None)
        refused = "찾을 수 없" in ans or "알 수 없" in ans; kh = sum(1 for k in q["keys"] if norm(k) in norm(ans))
        res.append({**q, "rank": rank, "answer": ans, "refused": refused, "keyhit": kh, "ok": kh == len(q["keys"]) and not refused, "sec": round(time.time() - t, 1), "n_chunk_chars": sum(len(c["content"]) for c in ch)}); print(arm, q["id"], "rank", rank, res[-1]["ok"], flush=True)
    json.dump(res, open(f"{od}/results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("DONE")
