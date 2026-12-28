"""핵심어 일치 채점이 엄격하므로, 로컬 gemma3n이 '정답 쪽 원문'과 답변을 비교해 의미가 맞는지 2차 채점. 본문은 화면에 찍지 않는다."""
import json, os, re, urllib.request
OUT = os.environ.get("SCAN_OUT", r"C:\lyn\RAGFlow\ragflow\data\scan_eval")
res = json.load(open(f"{OUT}/results.json", encoding="utf-8")); ch = {json.loads(l)["page"]: json.loads(l)["content"] for l in open(f"{OUT}/chunks.jsonl", encoding="utf-8")}
def ask(p):
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps({"model": "gemma3n:e4b", "stream": False, "options": {"temperature": 0, "num_predict": 120, "num_ctx": 4096},
         "messages": [{"role": "user", "content": p}]}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"]
P = ("질문, 정답 쪽 원문, 시스템 답변이 있다. 답변이 원문에 근거해 질문에 올바르게 답했는지 판정하라. 원문은 OCR이라 글자 오류가 있을 수 있다. "
     "'문서에서 찾을 수 없다'는 답은 틀린 것이다. 출력은 JSON 한 줄: {{\"verdict\": \"correct|partial|wrong\"}}\n\n[질문]\n{q}\n\n[정답 쪽 원문]\n{t}\n\n[시스템 답변]\n{a}")
for r in res:
    if r.get("error") or not r.get("answer"): r["judge"] = "wrong"; continue
    try:
        t = ask(P.format(q=r["question"], t=ch[r["page"]].split("\n", 2)[2][:1800], a=r["answer"][:1200])); m = re.search(r"correct|partial|wrong", t.split("verdict")[-1]); r["judge"] = m.group(0) if m else "wrong"
    except Exception: r["judge"] = "wrong"
json.dump(res, open(f"{OUT}/results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter; print(Counter(r["judge"] for r in res), "| retrieved:", Counter(r["judge"] for r in res if r.get("rank")), "| not retrieved:", Counter(r["judge"] for r in res if not r.get("rank")))
