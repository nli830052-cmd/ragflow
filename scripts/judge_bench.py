"""Judge-model benchmark for the Jev-style judgment layer (plan v5, section 8.3): which local Ollama model to use and how long it takes.
J1 (are these retrieved chunks evidence for the question? one call judges all top-4 chunks) and J3 (is each answer sentence supported by the chunks?),
forced JSON output via Ollama structured outputs (format = JSON schema), temperature 0.
Sample: 24 questions (the 12 current wrong answers + 12 correct ones of every type) from the current best run (H5 hybrid, prompt v6).
Chunks: the same top-4 chunks the answer used (hybrid + reranker, from data/hansu/top20_sample.json, collected once).
J1 label: chunk contains the gold evidence phrase / gold figure file. J3 label: grader verdict of the answer (ok = supported).
Output data/hansu/judge_bench.json.  Run: python -X utf8 scripts/offline_guard.py scripts/judge_bench.py"""
import json, re, time, urllib.request, sys
D = r"C:\lyn\dify-lab\data\hansu"
MODELS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["gemma3n:e4b", "qwen3:4b", "qwen3:8b", "phi4-mini:latest", "qwen3.5:9b"]
S = json.load(open(f"{D}/top20_sample.json", encoding="utf-8"))
sq = lambda s: re.sub(r"\s+", "", s or "")

J1_SCHEMA = {"type": "object", "properties": {"judgments": {"type": "array", "items": {"type": "object", "properties": {
    "chunk_id": {"type": "string"}, "relevant": {"type": "boolean"}, "score": {"type": "number"}}, "required": ["chunk_id", "relevant", "score"]}}},
    "required": ["judgments"]}
J3_SCHEMA = {"type": "object", "properties": {"sentences": {"type": "array", "items": {"type": "object", "properties": {
    "text": {"type": "string"}, "supported": {"type": "boolean"}}, "required": ["text", "supported"]}}, "all_supported": {"type": "boolean"}},
    "required": ["sentences", "all_supported"]}


def chat(model, prompt, schema):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "format": schema, "stream": False, "think": False,
            "options": {"temperature": 0, "num_predict": 600}, "keep_alive": "10m"}
    t = time.time()
    r = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                                                  headers={"Content-Type": "application/json"}), timeout=600).read())
    wall = time.time() - t
    try: out = json.loads(r["message"]["content"]); ok = True
    except Exception: out, ok = None, False
    return out, ok, wall, r.get("load_duration", 0) / 1e9


def j1_prompt(q, chunks):
    parts = [f"[{c['id']}]\n{c['text'][:1500]}" for c in chunks]
    return ("당신은 판정기입니다. 아래 질문에 대해, 각 문서 조각이 질문에 직접 답하는 근거인지 판정하세요.\n"
            "relevant: 질문이 묻는 값·내용이 그 조각에 실제로 있으면 true, 비슷한 주제지만 답이 없으면 false.\n"
            "score: 0~1 사이 확신도. 모든 조각을 빠짐없이 판정하고 JSON만 출력하세요.\n\n"
            f"질문: {q}\n\n" + "\n\n".join(parts))


def j3_prompt(q, ans, chunks):
    ctx = "\n\n".join(c["text"][:1500] for c in chunks)
    return ("당신은 판정기입니다. 답변을 문장 단위로 나누고, 각 문장이 아래 [문서] 내용으로 뒷받침되는지 판정하세요.\n"
            "supported: 문장의 사실·숫자가 [문서]에 있으면 true, 없거나 다르면 false. '출처:' 줄과 그림 링크 줄은 판정하지 말고 빼세요.\n"
            "JSON만 출력하세요.\n\n"
            f"질문: {q}\n\n답변:\n{ans}\n\n[문서]\n{ctx}")


res = {}
for m in MODELS:
    rows = []; cold = None
    for i, s in enumerate(S):
        chunks = s["chunks"]
        o1, ok1, w1, l1 = chat(m, j1_prompt(s["question"], chunks), J1_SCHEMA)
        if i == 0: cold = l1
        pred = {}
        if ok1:
            for j in o1.get("judgments", []): pred[str(j.get("chunk_id"))] = bool(j.get("relevant"))
        j1 = [{"id": c["id"], "gold": c["gold"], "pred": pred.get(c["id"])} for c in chunks]
        o3, ok3, w3, l3 = chat(m, j3_prompt(s["question"], s["answer"], chunks), J3_SCHEMA)
        allsup = o3.get("all_supported") if ok3 and isinstance(o3, dict) else None
        rows.append({"id": s["id"], "j1": j1, "j1_ok": ok1, "j1_sec": round(w1 - (l1 if i == 0 else 0), 2), "j3_all": allsup, "j3_gold": s["answer_ok"],
                     "j3_ok": ok3, "j3_sec": round(w3, 2)})
        print(m, s["id"], "j1", round(w1, 1), "s", sum(1 for x in j1 if x["pred"] == x["gold"]), "/", len(j1), "j3", round(w3, 1), allsup, s["answer_ok"], flush=True)
    cells = [x for r in rows for x in r["j1"]]
    agree = sum(1 for x in cells if x["pred"] == x["gold"])
    tp = sum(1 for x in cells if x["gold"] and x["pred"]); fn = sum(1 for x in cells if x["gold"] and not x["pred"])
    fp = sum(1 for x in cells if not x["gold"] and x["pred"])
    j3 = [r for r in rows if r["j3_all"] is not None]
    summ = {"cold_load_sec": round(cold, 1), "j1_cells": len(cells), "j1_agree": agree, "j1_gold_kept": tp, "j1_gold_dropped": fn, "j1_wrong_kept": fp,
            "json_fail": sum(1 for r in rows if not r["j1_ok"]) + sum(1 for r in rows if not r["j3_ok"]),
            "j1_med_sec": sorted(r["j1_sec"] for r in rows)[len(rows) // 2], "j3_med_sec": sorted(r["j3_sec"] for r in rows)[len(rows) // 2],
            "j3_agree": sum(1 for r in j3 if r["j3_all"] == r["j3_gold"]), "j3_n": len(j3)}
    res[m] = {"summary": summ, "rows": rows}
    print("==", m, summ, flush=True)
    json.dump(res, open(f"{D}/judge_bench.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", data=json.dumps({"model": m, "keep_alive": 0}).encode()), timeout=60)
    except Exception: pass
