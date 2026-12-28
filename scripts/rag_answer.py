"""RAG answer generation: retrieve through Dify (hit-testing, optional rerank) -> local LLM (Ollama) -> answers.jsonl
Usage: python -X utf8 scripts/rag_answer.py --dataset ID --name LABEL --model qwen3:4b --topn 4 [--rerank] [--golden eval/golden_all.json] [--limit N]
env: DIFY_EMAIL, DIFY_PASSWORD. Nothing leaves the machine (Dify, Ollama are local)."""
import argparse, base64, http.cookiejar, json, os, re, time, urllib.request
from datetime import datetime

BASE = "http://localhost:8080/console/api"
OLLAMA = "http://localhost:11434"
TEI = "langgenius/huggingface_tei/huggingface_tei"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

SYSTEM = ("당신은 하천 유지·보수 매뉴얼에 대해 답하는 도우미입니다. 반드시 아래 [문서]에 적힌 내용만 근거로 한국어로 간결하게 답하세요. "
          "[문서]에 답이 없으면 추측하지 말고 정확히 '문서에서 찾을 수 없습니다.'라고만 답하세요. "
          "답변 끝에 근거로 사용한 문서 번호를 [1], [2] 형식으로 표시하세요.")


NOTHINK = ""


def call(method, path, body=None):
    csrf = next((c.value for c in jar if "csrf" in c.name), "")
    req = urllib.request.Request(BASE + path, method=method, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "X-CSRF-Token": csrf})
    return json.load(op.open(req, timeout=300))


def login():
    pw = base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode()
    call("POST", "/login", {"email": os.environ["DIFY_EMAIL"], "password": pw, "language": "ko-KR", "remember_me": True})


def retrieve(ds, q, rerank, pool):
    rm = {"search_method": "semantic_search", "top_k": pool, "score_threshold_enabled": False, "reranking_enable": bool(rerank)}
    if rerank:
        rm.update({"reranking_mode": "reranking_model",
                   "reranking_model": {"reranking_provider_name": TEI, "reranking_model_name": "bge-reranker-v2-m3"}})
    else:
        rm["reranking_enable"] = False
    return call("POST", f"/datasets/{ds}/hit-testing", {"query": q, "retrieval_model": rm}).get("records", [])


def clean(t):
    t = re.sub(r"!\[image\]\([^)]*\)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def generate(model, context, question, num_ctx, think, num_predict):
    payload = {"model": model, "stream": False, **({"think": True} if think else {}),
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": f"[문서]\n{context}\n\n[질문]\n{question}"}],
               "options": {"temperature": 0, "num_ctx": num_ctx, "num_predict": num_predict}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    t = time.perf_counter()
    d = json.load(urllib.request.urlopen(req, timeout=600))
    return d["message"]["content"].strip(), time.perf_counter() - t, d.get("eval_count", 0), d.get("prompt_eval_count", 0), (d["message"].get("thinking") or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True); ap.add_argument("--name", required=True); ap.add_argument("--model", default="qwen3:4b")
    ap.add_argument("--topn", type=int, default=4); ap.add_argument("--rerank", action="store_true"); ap.add_argument("--pool", type=int, default=30)
    ap.add_argument("--golden", default="eval/golden_all.json"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--num-ctx", type=int, default=4096); ap.add_argument("--think", action="store_true"); ap.add_argument("--ids-file", default=""); ap.add_argument("--num-predict", type=int, default=400)
    a = ap.parse_args()
    login()
    qs = json.load(open(a.golden, encoding="utf-8"))["questions"]
    if a.ids_file:
        want = set(open(a.ids_file, encoding="utf-8").read().split())
        qs = [q for q in qs if q["id"] in want]
    if a.limit: qs = qs[:a.limit]
    os.makedirs("eval/answers", exist_ok=True)
    out = f"eval/answers/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{a.name}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for i, q in enumerate(qs, 1):
            t0 = time.perf_counter()
            recs = retrieve(a.dataset, q["q"], a.rerank, a.pool if a.rerank else a.topn)[:a.topn]
            t_ret = time.perf_counter() - t0
            ctx = "\n\n".join(f"[{k}] {clean(r['segment']['content'])}" for k, r in enumerate(recs, 1))
            ans, t_gen, n_out, n_in, think_txt = generate(a.model, ctx, q["q"], a.num_ctx, a.think, a.num_predict)
            row = {"id": q["id"], "type": q.get("type"), "q": q["q"], "gold_page": q.get("gold_page"), "evidence": q.get("evidence"),
                   "answer": ans, "thinking_chars": len(think_txt), "t_retrieve_s": round(t_ret, 2), "t_generate_s": round(t_gen, 2), "tokens_out": n_out, "tokens_in": n_in,
                   "sources": [{"rank": k, "score": round(r["score"], 4), "text": clean(r["segment"]["content"])} for k, r in enumerate(recs, 1)]}
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            print(f"{i}/{len(qs)} {q['id']} gen={t_gen:.1f}s out={n_out}tok", flush=True)
    print("saved", out)


main()
