"""Metrics for diag20_<tag>.json: @4, @20, MRR, nDCG@10 for the production setting, the wide rerank, vector only and keyword only."""
import json, math, sys
D = r"C:\lyn\dify-lab\data\hansu\engine"


def metrics(tag):
    R = [r for r in json.load(open(f"{D}/diag20_{tag}.json", encoding="utf-8")) if r["prod_rank"] != "na"]
    n = len(R); m = {"n": n}
    for key in ("prod_rank", "wide_rank", "dense_rank", "sparse_rank"):
        rk = [r[key] for r in R]
        m[key] = {"@1": sum(1 for x in rk if x == 1), "@4": sum(1 for x in rk if x and x <= 4), "@20": sum(1 for x in rk if x and x <= 20),
                  "MRR": round(sum(1 / x for x in rk if x) / n, 3)}
    nd = []
    for r in R:
        dcg = sum(1 / math.log2(t["rank"] + 1) for t in r["top"][:10] if t["rel"])
        idcg = sum(1 / math.log2(i + 2) for i in range(min(r["n_rel"] or 0, 10)))
        nd.append(dcg / idcg if idcg else 0)
    m["nDCG@10"] = round(sum(nd) / n, 3)
    m["by_type"] = {}
    for ty in sorted({r["type"] for r in R}):
        s = [r for r in R if r["type"] == ty]
        m["by_type"][ty] = {"n": len(s), "prod@4": sum(1 for r in s if r["prod_rank"]), "wide@4": sum(1 for r in s if r["wide_rank"] and r["wide_rank"] <= 4),
                            "wide@20": sum(1 for r in s if r["wide_rank"])}
    m["miss_prod"] = [(r["id"], r["type"], r["wide_rank"], r["dense_rank"], r["sparse_rank"]) for r in R if not r["prod_rank"]]
    return m


if __name__ == "__main__":
    res = {t: metrics(t) for t in sys.argv[1:] or ["E1", "R1"]}
    json.dump(res, open(f"{D}/diag20_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
