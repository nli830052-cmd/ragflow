"""Effect of the OCR fix dictionary (H4 -> H5): pump/head/valve questions, answer page must appear in top 4.
Vector+reranker and full-text (keyword) search. Also regression on questions.json. Output data/hansu/fix_dict_eval.json"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"; reg = json.load(open(f"{D}/chunk_exp_kbs.json"))
KB = {"교정 전(H4)": reg["H4_하이브리드v4_캡션최종_1024"]["dataset"], "교정 후(H5)": reg["H5_하이브리드v5_오독교정_1024"]["dataset"]}
Q = [("원자로냉각재펌프는 몇 대야?", 17), ("원자로냉각재펌프의 임펠러는 어디에 붙어 있어?", 19), ("충전펌프는 무슨 역할을 해?", 21),
     ("주급수펌프는 어디로 물을 보내?", 10), ("원자로냉각재펌프 밀봉 방식은?", 19), ("상부헤드 위에는 무엇이 설치돼 있어?", 12),
     ("원자로용기 헤더에서 무엇을 유지해?", 38), ("안전밸브 노즐에 수위가 도달하면 안 되는 이유", 52), ("원자로냉각재펌프의 최소유량 제한치", 47),
     ("텅스텐 카바이드는 어디에 쓰여?", 19)]
sq = lambda s: re.sub(r"\s+", "", s)
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
modes = {"벡터+리랭커": {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR},
         "키워드": {"search_method": "full_text_search", "reranking_enable": False}}
res = {}
for kb, ds in KB.items():
    for mn, m in modes.items():
        rm = dict(m, top_k=4, score_threshold_enabled=False, score_threshold=0); rows = []
        for q, pg in Q:
            recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": q, "retrieval_model": rm}).get("records", [])
            rank = next((i + 1 for i, r in enumerate(recs) if f"[문서 {pg}쪽" in r["segment"]["content"]), None)
            rows.append({"q": q, "page": pg, "rank": rank})
        res[f"{kb}|{mn}"] = rows
        print(kb, mn, "hit@1", sum(1 for r in rows if r["rank"] == 1), "hit@4", sum(1 for r in rows if r["rank"]), "/", len(rows), flush=True)
    # regression on the standard set (vector+reranker)
    rm = dict(modes["벡터+리랭커"], top_k=4, score_threshold_enabled=False, score_threshold=0); hit = tot = 0
    for q in json.load(open(f"{D}/questions.json", encoding="utf-8")):
        if q["type"] == "unanswerable": continue
        key = q["evidence"] + ".png" if q["type"] == "figure" else sq(q["evidence"]).replace("범프", "펌프")
        recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": q["question"], "retrieval_model": rm}).get("records", [])
        tot += 1; hit += any(key in sq(r["segment"]["content"]) for r in recs)
    res[f"{kb}|기존질문"] = {"hit4": hit, "n": tot}; print(kb, "기존 질문 hit@4", hit, "/", tot, flush=True)
json.dump(res, open(f"{D}/fix_dict_eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
