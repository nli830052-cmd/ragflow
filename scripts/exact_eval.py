"""정확 문자열 채널 시험: 절 번호·문서번호·영문 용어 질문 28개. 두 매뉴얼 + 이전 9개 문서 조각(방해)을 한 컬렉션에 두고 채널 끔/켬 비교.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/exact_eval.py [--reindex]"""
import json, os, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
from engine import Engine
V = r"C:\lyn\RAGFlow\ragflow\data\scan_v"; OUT = V + "/EXACT"; os.makedirs(OUT, exist_ok=True); G, P = 10000, 11000
E = Engine(collection="exact_eval")
if "--reindex" in sys.argv:
    rows = [json.loads(l) for l in open(V + "/B0/chunks.jsonl", encoding="utf-8")]
    for l in open(V + "/PUMP/chunks.jsonl", encoding="utf-8"):
        r = json.loads(l); base = {"글로브밸브": G, "원심펌프": P}[r["doc"]]; unit = r["page"] % 1000; n = base + unit
        r["content"] = re.sub(r"^\[문서 \d+쪽\]", f"[문서 {n}쪽]", r["content"]); r["page"] = n; r["id"] = f"X{r['id']}"; rows.append(r)
    with open(OUT + "/chunks.jsonl", "w", encoding="utf-8") as f:
        for i, r in enumerate(rows): r["position"] = i; f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("index", E.index(OUT + "/chunks.jsonl"), flush=True)
g = lambda *u: [G + x for x in u]; p = lambda *u: [P + x for x in u]; ALLG = g(*range(1, 10)); ALLP = p(*range(1, 10))
Q = [("6.3.11 항은 뭘 요구해?", g(3)), ("7.3.11 항은 뭘 요구해?", p(3)), ("6.4.4 항 이물질유입방지 구역설정은 어떤 절차서를 따라?", g(3)), ("7.4.4 항 이물질유입방지 구역설정은 어떤 절차서를 따라?", p(3)),
     ("공화-기행-06은 어떤 절차서야?", g(3) + p(3)), ("공화-기행-03은 어떤 절차서야?", g(1) + p(1)), ("8.1.3 항 밸브 몸체 분해에서 첫 단계는?", g(5)), ("9.1.5 항 펌프 몸체 분해 첫 단계는?", p(6)),
     ("9.2.1 항 축 검사 항목은?", p(6)), ("8.2.5 항 자력밀봉식 가스켓 점검은?", g(7)), ("8.2.2 항 디스크 시트 점검 방법은?", g(6)), ("Blue Check는 어디에 쓰는 점검이야?", g(6)),
     ("P.T Check 결과는 누가 확인해?", p(7)), ("Jack-Up 볼트는 뭘 하는 거야?", g(6, 8)), ("Match Mark는 왜 해?", g(5)), ("(그림2) 축 휨 측정은 어떻게 해?", p(6)),
     ("(그림3) 임펠러 케이싱 링 간극 측정은?", p(6, 7)), ("10.1 항 성능시험 첫 단계는?", p(9)), ("9.3.2 항 펌프 몸체 조립 순서는?", p(8)), ("8.3.2 항 밸브 몸체 조립 순서는?", g(8)),
     ("7.10 항 중량물 취급 전에 뭘 해야 해?", g(4)), ("8.10 항 중량물 취급 전에 뭘 해야 해?", p(4)), ("TBM은 언제 해?", g(2) + p(1)), ("Self-Check 4단계가 뭐야?", g(4) + p(4)),
     ("Pressure Seal 보닛 분해 절차는?", g(6)), ("FME 구역설정은 어떤 절차서를 따라?", g(3) + p(3)), ("유지보수절차-표준-020 문서는 어떤 정비 절차서야?", ALLP), ("유지보수절차-표준-018 문서의 개정번호는?", ALLG)]
def run(on):
    os.environ["RAG_EXACT"] = "1" if on else "0"; res = []
    for q, gold in Q:
        sr = E.search(q); pages = [c["page"] for c in sr["chunks"]]
        rk = next((i + 1 for i, pg in enumerate(pages) if pg in gold), None); allc = [c["page"] for c in sr["candidates"]]
        res.append({"q": q, "gold": gold, "rank": rk, "in_cand": next((i + 1 for i, pg in enumerate(allc) if pg in gold), None), "exact": [c["page"] for c in sr["candidates"] if c.get("exact")][:5]})
    return res
off = run(False); on = run(True); json.dump({"off": off, "on": on}, open(OUT + "/result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
f = lambda r, k: sum(1 for x in r if x["rank"] and x["rank"] <= k)
print("질문", len(Q), "| 끔: 1위", f(off, 1), "상위4", f(off, 4), "| 켬: 1위", f(on, 1), "상위4", f(on, 4))
for a, b in zip(off, on):
    if a["rank"] != b["rank"]: print("변화", a["q"][:34], "| 끔", a["rank"], "→ 켬", b["rank"])
