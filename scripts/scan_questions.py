"""청크마다 로컬 gemma3n으로 질문 1개 + 정답 핵심어를 만든다 (외부 전송 없음, 결과는 파일로만).
유형: 문서마다 앞에서 N쪽을 골라 자동 질문. Usage: python -X utf8 scripts/scan_questions.py [per_doc=6]"""
import json, os, re, sys, random, urllib.request
OUT = os.environ.get("SCAN_OUT", r"C:\lyn\RAGFlow\ragflow\data\scan_eval"); PER = int(sys.argv[1]) if len(sys.argv) > 1 else 6
rows = [json.loads(l) for l in open(f"{OUT}/chunks.jsonl", encoding="utf-8")]
random.seed(int(os.environ.get("SCAN_SEED", "7")))
def ask(prompt):
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps({"model": "gemma3n:e4b", "stream": False, "options": {"temperature": 0, "num_predict": 300, "num_ctx": 4096},
         "messages": [{"role": "user", "content": prompt}]}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"]
P = ("아래는 문서의 한 쪽이다. 이 쪽 내용만 보고 답할 수 있는 질문 1개와, 정답에 반드시 들어가는 핵심어(숫자·이름·용어) 1~2개를 만들어라.\n"
     "질문은 '이 쪽' '위 표' 같은 지시어 없이, 이 문서를 모르는 사람이 물어도 이해되게 쓴다. 쪽 번호·문서명은 쓰지 않는다.\n"
     '출력은 JSON 한 줄만: {{"q": "...", "keys": ["...", "..."]}}\n\n[쪽 내용]\n{t}')
qs = []; by = {}
for r in rows: by.setdefault(r["doc"], []).append(r)
EXC = set(q["page"] for q in json.load(open(os.environ["SCAN_EXCLUDE"], encoding="utf-8"))) if os.environ.get("SCAN_EXCLUDE") else set()
for doc, rs in by.items():
    rs = [r for r in rs if len(r["content"]) > 250 and r["page"] not in EXC]; random.shuffle(rs)
    for r in rs[:PER]:
        try:
            t = ask(P.format(t=r["content"].split("\n", 2)[2][:1800])); m = re.search(r"\{.*\}", t, re.S); j = json.loads(m.group(0))
            if j.get("q") and j.get("keys"): qs.append({"id": len(qs) + 1, "doc": doc, "page": r["page"], "question": j["q"], "keys": j["keys"]})
        except Exception as e: pass
    print(doc, sum(1 for q in qs if q["doc"] == doc), flush=True)
json.dump(qs, open(f"{OUT}/questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("questions", len(qs))
