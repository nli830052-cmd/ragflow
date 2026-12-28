"""Retrieval evaluation against a Dify knowledge base (hit-testing API).
env: DIFY_EMAIL, DIFY_PASSWORD. A chunk is relevant if its whitespace-stripped text contains any evidence phrase.
Usage: python -X utf8 scripts/run_eval.py --dataset ID --name LABEL --method vector|fulltext|hybrid [--k 10] [--meta k=v ...]
"""
import argparse, base64, csv, http.cookiejar, json, os, re, statistics, time, urllib.request
from datetime import datetime

BASE = "http://localhost:8080/console/api"
TEI_PROVIDER = "langgenius/huggingface_tei/huggingface_tei"
def strip(s):
    """Normalize for evidence matching: drop page markers, markdown table separator rows, and | # * so markdown and plain-text parsers compare equally."""
    s = s.replace("<<<PAGE>>>", "")
    s = re.sub(r"(?m)^\s*\|?[\s:\-|]+\|?\s*$", "", s)
    return re.sub(r"[\s|#*]+", "", s)

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def call(method, path, body=None):
    csrf = next((c.value for c in jar if "csrf" in c.name), "")
    req = urllib.request.Request(BASE + path, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-CSRF-Token": csrf})
    return json.load(op.open(req, timeout=300))

def login():
    pw = base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode()
    call("POST", "/login", {"email": os.environ["DIFY_EMAIL"], "password": pw, "language": "ko-KR", "remember_me": True})

def retrieval_model(method, k, rerank=None):
    base = {"reranking_enable": False, "top_k": k, "score_threshold_enabled": False}
    if method == "vector": return {**base, "search_method": "semantic_search"}
    if method == "fulltext": return {**base, "search_method": "full_text_search"}
    if method == "hybrid":
        return {**base, "search_method": "hybrid_search", "reranking_mode": "weighted_score",
                "weights": {"weight_type": "customized",
                            "vector_setting": {"vector_weight": 0.7, "embedding_provider_name": TEI_PROVIDER, "embedding_model_name": "bge-m3"},
                            "keyword_setting": {"keyword_weight": 0.3}}}
    if method in ("vector_rerank", "hybrid_rerank", "fulltext_rerank"):
        sm = {"vector_rerank": "semantic_search", "hybrid_rerank": "hybrid_search", "fulltext_rerank": "full_text_search"}[method]
        return {"search_method": sm, "top_k": k, "score_threshold_enabled": False, "reranking_enable": True,
                "reranking_mode": "reranking_model",
                "reranking_model": {"reranking_provider_name": TEI_PROVIDER, "reranking_model_name": "bge-reranker-v2-m3"}}
    raise SystemExit("unknown method " + method)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--method", default="vector"); ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--golden", default="eval/golden.json"); ap.add_argument("--meta", nargs="*", default=[])
    a = ap.parse_args()
    login()
    gold = json.load(open(a.golden, encoding="utf-8"))["questions"]
    ks = [x for x in (1, 3, 5, 10) if x <= a.k]  # metrics are computed on the first K of the returned list
    rows = []
    for q in gold:
        t = time.perf_counter()
        r = call("POST", f"/datasets/{a.dataset}/hit-testing", {"query": q["q"], "retrieval_model": retrieval_model(a.method, a.k)})
        ms = (time.perf_counter() - t) * 1000
        recs = r.get("records", [])
        rel = [any(strip(e) in strip(x["segment"]["content"]) for e in q["evidence"]) for x in recs]
        first = next((i + 1 for i, v in enumerate(rel) if v), None)
        row = {"id": q["id"], "type": q["type"], "gold_page": q["gold_page"], "latency_ms": round(ms),
               "first_rel_rank": first or "", "rr": round(1 / first, 4) if first else 0.0,
               "top1_score": round(recs[0]["score"], 4) if recs else "", "n_returned": len(recs)}
        for k in ks:
            row[f"hit@{k}"] = int(any(rel[:k])); row[f"prec@{k}"] = round(sum(rel[:k]) / k, 3)
        rows.append(row)
    n = len(rows)
    summary = {"name": a.name, "method": a.method, "dataset": a.dataset, "k": a.k, "n_questions": n,
               "time": datetime.now().isoformat(timespec="seconds"), "meta": dict(m.split("=", 1) for m in a.meta),
               "MRR": round(statistics.mean(r["rr"] for r in rows), 4),
               "latency_ms_mean": round(statistics.mean(r["latency_ms"] for r in rows)),
               "latency_ms_p95": sorted(r["latency_ms"] for r in rows)[int(n * 0.95) - 1]}
    for k in ks:
        summary[f"Recall@{k}"] = round(statistics.mean(r[f"hit@{k}"] for r in rows), 4)
        summary[f"Precision@{k}"] = round(statistics.mean(r[f"prec@{k}"] for r in rows), 4)
    by = {}
    for r in rows: by.setdefault(r["type"], []).append(r["hit@5"] if 5 in ks else r["hit@3"])
    summary["Recall@5_by_type"] = {t: round(statistics.mean(v), 3) for t, v in by.items()}
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S"); out = f"eval/results/{stamp}_{a.name}"
    with open(out + "_detail.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump(summary, open(out + "_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1)); print("saved", out)

main()
