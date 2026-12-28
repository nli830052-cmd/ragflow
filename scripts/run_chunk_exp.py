"""Step 4/5 experiment: build KBs with different chunking, evaluate retrieval on data/hansu/questions.json via Dify hit-testing.
Metric: evidence phrase (spaces ignored) present in top-k chunks (hit@1/3/5); figure questions: expected image file in top-k; unanswerable: top score only.
Usage: python -X utf8 scripts/run_chunk_exp.py build|eval   (env DIFY_EMAIL, DIFY_PASSWORD)"""
import json, os, re, subprocess, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
D = r"C:\lyn\dify-lab\data\hansu"; S = r"C:\lyn\dify-lab\scripts"
VARIANTS = [
 ("C1_합본_512", "hansu_합본.txt", ["--mode", "general", "--size", "512", "--overlap-pct", "10"]),
 ("C2_합본_1024", "hansu_합본.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("C3_구조분리_1024", "hansu_합본_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("C4_합본_부모자식", "hansu_합본.txt", ["--mode", "parent_child", "--size", "1024", "--child-size", "256"]),
 ("C6_구조분리_표v2_1024", "hansu_합본_구조분리_표v2.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("C7_구조분리_표v3_1024", "hansu_합본_구조분리_표v3.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("C8_구조분리_표v3_쪽표시_1024", "hansu_합본_구조분리_표v3_쪽표시.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("K1_kordoc_1024", "kordoc_원자력계통기초I_1.md", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("K2_kordoc_페이지구조_1024", "kordoc_페이지구조.md", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("K3_kordoc_gfm_페이지구조_1024", "kordoc_gfm_페이지구조.md", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H1_하이브리드_kordoc본문_1024", "hansu_하이브리드_kordoc본문_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H2_하이브리드v2_캡션수정_1024", "hansu_하이브리드v2_캡션수정_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H3_하이브리드v3_캡션띄어쓰기_1024", "hansu_하이브리드v3_캡션띄어쓰기_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H4_하이브리드v4_캡션최종_1024", "hansu_하이브리드v4_캡션최종_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H5_하이브리드v5_오독교정_1024", "hansu_하이브리드v5_오독교정_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H6_제목구조_1024", "hansu_제목구조_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H7_제목구조v2_표제목_1024", "hansu_제목구조v2_표제목_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H8_제목구조v3_표제목_1024", "hansu_제목구조v3_표제목_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("H9_제목구조v4_표제목_1024", "hansu_제목구조v4_표제목_구조분리.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
 ("C5_구조분리_표문장_1024", "hansu_합본_구조분리_표문장.txt", ["--mode", "general", "--size", "1024", "--overlap-pct", "10"]),
]
REG = f"{D}/chunk_exp_kbs.json"
if sys.argv[1] == "build":
    reg = json.load(open(REG)) if os.path.exists(REG) else {}
    for name, fn, args in VARIANTS:
        if name in reg: continue
        fid = subprocess.check_output([sys.executable, "-X", "utf8", f"{S}/upload_file.py", f"{D}/kbfiles/{fn}"], text=True, encoding="utf-8").strip().splitlines()[-1]
        o = subprocess.check_output([sys.executable, "-X", "utf8", f"{S}/build_kb.py", "--file-id", fid] + args, text=True, encoding="utf-8").strip().splitlines()[-1]
        reg[name] = json.loads(o); print(name, reg[name], flush=True)
        json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1)
else:
    from dify_api import call
    reg = json.load(open(REG)); Q = json.load(open(f"{D}/questions.json", encoding="utf-8"))
    sq = lambda s: re.sub(r"\s+", "", s)
    RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
    res = {}
    for name, info in reg.items():
        for mode in ("semantic", "semantic+rerank"):
            rm = {"search_method": "semantic_search", "reranking_enable": mode != "semantic", "top_k": 5, "score_threshold_enabled": False, "score_threshold": 0}
            if mode != "semantic": rm.update({"reranking_mode": "reranking_model", "reranking_model": RR})
            rows = []
            for q in Q:
                r = call("POST", f"/datasets/{info['dataset']}/hit-testing", {"query": q["question"], "retrieval_model": rm})
                recs = r.get("records", [])
                cont = [sq(x["segment"]["content"]) for x in recs]
                if q["type"] == "figure": key = q["evidence"] + ".png"
                elif q["evidence"]: key = sq(q["evidence"])
                else: key = None
                rank = next((i + 1 for i, c in enumerate(cont) if key and key in c), None)
                rows.append({"id": q["id"], "set": q["set"], "type": q["type"], "rank": rank, "top_score": recs[0]["score"] if recs else None, "n": len(recs)})
            res[f"{name}|{mode}"] = rows
            for st in ("basic", "hard"):
                pos = [x for x in rows if x["type"] != "unanswerable" and x["set"] == st]
                h = lambda k, t=None: sum(1 for x in pos if (t is None or x["type"] == t) and x["rank"] and x["rank"] <= k)
                cnt = lambda t=None: sum(1 for x in pos if t is None or x["type"] == t)
                print(f"{st:5s} {name:18s} {mode:16s} hit@1 {h(1)}/{cnt()} hit@3 {h(3)}/{cnt()} hit@5 {h(5)}/{cnt()} | " + " ".join(f"{t}:{h(5,t)}/{cnt(t)}" for t in ("body", "table", "figure")), flush=True)
    json.dump(res, open(f"{D}/chunk_exp_results.json", "w"), ensure_ascii=False, indent=1)
