"""LTR 시험 2단계: XGBoost 순위 모델을 질문 단위 5-겹 교차검증으로 학습·평가한다. 평가는 항상 '사람 정답/원본 조각' 기준.
정답표(라벨) 3종: A 사람 정답 / B 리랭커 확률 자동 판정(리랭커 점수 >= 기준, 학습 특징에서 리랭커 점수 제외) / 기준선(현재 엔진: 합산 상위 20 -> 리랭커)
Usage: .venv-eval/Scripts/python -X utf8 scripts/ltr_train.py  -> data/hansu/ltr/result.json"""
import json, math, sys
import numpy as np, xgboost as xgb
from sklearn.model_selection import GroupKFold
D = r"C:\lyn\dify-lab\data\hansu\ltr"
Q = [json.loads(l) for l in open(D + r"\features.jsonl", encoding="utf-8")]
KIND = {"본문": 0, "그림": 1, "표": 2, "표문장": 3}
F_ALL = ["dense_rank", "sparse_rank", "dense_raw", "sparse_raw", "dense_norm", "sparse_norm", "fused", "rerank", "len", "kind", "num_match", "abbr_match"]
def X(q, feats): return np.array([[(KIND.get(c["kind"], 0) if f == "kind" else c[f]) for f in feats] for c in q["cands"]], dtype=float)
allr = [c["rerank"] for q in Q for c in q["cands"]]; print("rerank score range", min(allr), max(allr), "questions", len(Q), "with gold", sum(any(c["label"] for c in q["cands"]) for q in Q))
Q = [q for q in Q if any(c["label"] for c in q["cands"])]          # 후보 80개 안에 정답이 없는 질문은 순위로 고칠 수 없으므로 학습·평가에서 뺀다 (별도 보고)

def metrics(order, labels):
    top4 = order[:4]; rel = [labels[i] for i in order]
    hit4 = int(any(labels[i] for i in top4)); first = next((r for r, v in enumerate(rel, 1) if v), None)
    dcg = sum(v / math.log2(r + 1) for r, v in enumerate(rel[:10], 1)); idcg = sum(1 / math.log2(r + 1) for r in range(1, min(sum(rel), 10) + 1))
    return hit4, 1 / first if first else 0, dcg / idcg if idcg else 0, int(first == 1) if first else 0
def baseline(q):                                                    # 현재 엔진: 합산 점수 상위 20 -> 리랭커 순
    idx = sorted(range(len(q["cands"])), key=lambda i: -q["cands"][i]["fused"])[:20]; return sorted(idx, key=lambda i: -q["cands"][i]["rerank"])
def pred_order(model, q, feats, pool=None):
    s = model.predict(xgb.DMatrix(X(q, feats))); idx = pool if pool is not None else range(len(q["cands"])); return sorted(idx, key=lambda i: -s[i])
def fit(train, feats, labeler, seed=0):
    Xs = np.vstack([X(q, feats) for q in train]); y = np.concatenate([labeler(q) for q in train]); g = [len(q["cands"]) for q in train]
    d = xgb.DMatrix(Xs, label=y); d.set_group(g)
    return xgb.train({"objective": "rank:pairwise", "eta": 0.1, "max_depth": 3, "subsample": 0.8, "colsample_bytree": 0.8, "seed": seed, "eval_metric": "ndcg@4"}, d, 150)
human = lambda q: np.array([c["label"] for q_ in [q] for c in q_["cands"]], dtype=float)
def auto(th): return lambda q: np.array([1.0 if c["rerank"] >= th else 0.0 for c in q["cands"]])
NO_RR = [f for f in F_ALL if f != "rerank"]
variants = {"기준선(현재 엔진)": None, "A 사람 정답 · 전체 특징": (F_ALL, human, "all"), "A 사람 정답 · 리랭커 점수 제외": (NO_RR, human, "all"),
            "A 사람 정답 · 합산 상위20 안에서": (F_ALL, human, "top20")}
for th in (0.5, 0.2, 0.8): variants[f"B 자동 판정(리랭커≥{th}) · 리랭커 제외"] = (NO_RR, auto(th), "all")
res = {}
gkf = GroupKFold(n_splits=5); groups = np.arange(len(Q)); rows = {k: [] for k in variants}
for tr, te in gkf.split(Q, groups=groups):
    train = [Q[i] for i in tr]
    for name, v in variants.items():
        if v is None:
            for i in te: rows[name].append((Q[i]["src"], metrics(baseline(Q[i]), [c["label"] for c in Q[i]["cands"]])))
            continue
        feats, lab, pool = v; m = fit(train, feats, lab)
        for i in te:
            q = Q[i]; p = sorted(range(len(q["cands"])), key=lambda j: -q["cands"][j]["fused"])[:20] if pool == "top20" else None
            rows[name].append((q["src"], metrics(pred_order(m, q, feats, p), [c["label"] for c in q["cands"]])))
for name, r in rows.items():
    res[name] = {}
    for src in ("human", "gen", "all"):
        m = np.array([x for s, x in r if src == "all" or s == src]); res[name][src] = {"n": len(m), "hit@4": round(m[:, 0].mean(), 4), "MRR": round(m[:, 1].mean(), 4), "nDCG@10": round(m[:, 2].mean(), 4), "top1": round(m[:, 3].mean(), 4)}
    print(f"{name:42s}", *[f"{s}: hit@4 {res[name][s]['hit@4']:.3f} MRR {res[name][s]['MRR']:.3f} nDCG {res[name][s]['nDCG@10']:.3f}" for s in ("human", "gen")])
res["_meta"] = {"questions_with_gold_in_candidates": len(Q)}
# label agreement: auto labels vs human labels (precision/recall of 'rerank >= th' as gold detector)
for th in (0.2, 0.5, 0.8):
    tp = fp = fn = 0
    for q in Q:
        for c in q["cands"]: a = c["rerank"] >= th; tp += a and c["label"]; fp += a and not c["label"]; fn += (not a) and c["label"]
    res[f"_agree_{th}"] = {"precision": round(tp / max(tp + fp, 1), 3), "recall": round(tp / max(tp + fn, 1), 3), "tp": int(tp), "fp": int(fp), "fn": int(fn)}; print("자동 판정 일치", th, res[f"_agree_{th}"])
json.dump(res, open(D + r"\result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
