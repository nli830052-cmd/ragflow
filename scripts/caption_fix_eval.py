"""Caption fix effect: retrieval before (H1) vs after (H2) on figure-name questions + regression on questions.json.
Vector + reranker, top 4 (same as the QA setup). Output data/hansu/caption_fix_eval.json"""
import json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call
D = r"C:\lyn\dify-lab\data\hansu"
reg = json.load(open(f"{D}/chunk_exp_kbs.json"))
KB = {"수정 전(H1)": reg["H1_하이브리드_kordoc본문_1024"]["dataset"], "수정 후(H4)": reg["H4_하이브리드v4_캡션최종_1024"]["dataset"]}
CAPQ = [("부분강 제어봉 집합체 구조 그림 보여줘", "p102_0.png"), ("그림 2-41은 무엇을 보여주는 그림이야?", "p102_0.png"),
        ("홀다운링 그림 보여줘", "p075_0.png"), ("노심지지통 정렬키는 어떻게 생겼어? 그림으로 보여줘", "p075_0.png"),
        ("노심슈라우드 집합체와 하부지지구조물 그림", "p073_0.png"), ("안내관과 상단 고정체의 연결부위 그림 보여줘", "p088_1.png"),
        ("일반적인 초기노심 장전모형 그림", "p093_0.png"), ("펌프케이싱, 확산판, 흡입배관 그림", "p047_0.png"),
        ("열전대(HJTC) 안내통로 그림 보여줘", "p076_1.png"), ("그림 2-21 홀다운링", "p075_0.png"), ("원자로용기 및 노심지지통과 출구노즐 접촉부 그림", "p063_0.png")]
Q = [{"id": f"c{i+1}", "type": "figure-caption", "question": q, "key": k} for i, (q, k) in enumerate(CAPQ)]
sq = lambda s: re.sub(r"\s+", "", s)
for q in json.load(open(f"{D}/questions.json", encoding="utf-8")):
    if q["type"] == "unanswerable": continue
    Q.append({"id": q["id"], "type": q["type"], "question": q["question"], "key": q["evidence"] + ".png" if q["type"] == "figure" else sq(q["evidence"])})
RR = {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"}
rm = {"search_method": "semantic_search", "reranking_enable": True, "reranking_mode": "reranking_model", "reranking_model": RR, "top_k": 4, "score_threshold_enabled": False, "score_threshold": 0}
res = {}
for name, ds in KB.items():
    rows = []
    for q in Q:
        recs = call("POST", f"/datasets/{ds}/hit-testing", {"query": q["question"], "retrieval_model": rm}).get("records", [])
        cont = [sq(x["segment"]["content"]) for x in recs]
        rank = next((i + 1 for i, c in enumerate(cont) if q["key"] in c), None)
        rows.append({**q, "rank": rank, "top": recs[0]["segment"]["content"][:150] if recs else ""})
    res[name] = rows
    for t in ("figure-caption", "body", "table", "figure"):
        sub = [r for r in rows if r["type"] == t]
        print(f"{name} {t:15s} hit@1 {sum(1 for r in sub if r['rank'] == 1)}/{len(sub)}  hit@4 {sum(1 for r in sub if r['rank'])}/{len(sub)}", flush=True)
json.dump(res, open(f"{D}/caption_fix_eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
a, b = res["수정 전(H1)"], res["수정 후(H4)"]
for x, y in zip(a, b):
    if bool(x["rank"]) != bool(y["rank"]) or x["rank"] != y["rank"]: print("  changed", x["id"], x["question"][:30], x["rank"], "->", y["rank"])
