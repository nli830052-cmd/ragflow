"""형광펜 확인용: 질문 번호의 노란 표시를 원본 스캔 위에 그려 PNG로 저장. Usage: hl_render.py <SET> <outdir> Q001 Q002 ..."""
import json, os, re, sys, collections
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV

SET, OUT, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
CH = collections.defaultdict(list)
for l in open(r"C:\lyn\dify-lab\data\library\chunks.jsonl", encoding="utf-8"):
    c = json.loads(l); CH[c["page"]].append(c["content"])
R = {json.loads(l)["id"]: json.loads(l) for l in open(rf"C:\lyn\dify-lab\data\{SET}\results.jsonl", encoding="utf-8")}
lib = json.load(open(r"C:\lyn\dify-lab\data\library\library.json", encoding="utf-8")) if os.path.exists(r"C:\lyn\dify-lab\data\library\library.json") else None
import urllib.request
DUMP = {}
for qid in ids:
    r = R[qid]; ans = r.get("answer_raw") or r["answer"]
    pages = list(dict.fromkeys(t["page"] for t in r["top"] if t.get("page"))); ch = [(p, c) for p in pages for c in CH[p]]
    ans, tp = EV.fix_table_pages(ans, ch); cited = list(dict.fromkeys(tp[:3] + EV.source_pages(r["q"], ans, ch))); cited, parts = EV.combined(r["q"], ans, ch, cited)
    ev = (EV.locate_clauses(parts) if parts else []) or EV.locate(r["q"], ans, cited)
    if not parts: cited, ev = EV.prune(r["q"], ans, cited, ev)
    ans, cited, ev, _ = EV.figure_sources(ans, ch, cited, ev)
    DUMP[qid] = {"q": r["q"], "ans": ans, "ev": ev[:2]}
    print(qid, r["q"][:30], "| 답:", ans[:60].replace(chr(10), " "), "| 쪽:", [e["page"] for e in ev])

json.dump(DUMP, open(os.path.join(OUT, "hl_dump.json"), "w", encoding="utf-8"), ensure_ascii=False)
