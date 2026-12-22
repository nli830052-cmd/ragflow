"""두 매뉴얼 16문항: 이전 프롬프트(교재용) vs 새 프롬프트(일반 문서용)로 답하고, 새 답의 인용 쪽마다 근거 줄을 노랗게 표시한 쪽 이미지를 만든다. -> data/scan_v/PUMP_HL/set.json
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/hl_set_run.py"""
import base64, json, os, re, sys, time
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine"); os.environ["RAG_EXACT"] = "1"
import engine as EN, highlight as HL
PDF = {1: r"C:/lyn/i3dweb_mock/docs/유지보수메뉴얼/(절차-표준-018) Globe Valve 정비.pdf", 2: r"C:/lyn/i3dweb_mock/docs/유지보수메뉴얼/(절차-표준-020) 범용 원심펌프 정비.pdf"}
V = r"C:\lyn\RAGFlow\ragflow\data\scan_v"; OUT = V + "/PUMP_HL"; os.makedirs(OUT, exist_ok=True)
Q = json.load(open(V + "/PUMP/questions.json", encoding="utf-8")); E = EN.Engine(collection="pump_ours")
old = open(os.path.join(EN.HERE, "prompt_v6.txt"), encoding="utf-8").read(); new = open(os.path.join(EN.HERE, "prompt_doc.txt"), encoding="utf-8").read(); assert E.prompt == new
norm = lambda s: re.sub(r"[\s·,.\-()\[\]|:]", "", s).lower(); res = []
for q in Q:
    row = {"id": q["id"], "doc": q["doc"], "page": q["page"], "question": q["question"], "keys": q["keys"]}
    for tag, pr in (("old", old), ("new", new)):
        E.prompt = pr; r = E.ask(q["question"]); ans = r["answer"]
        row[tag] = {"answer": ans, "refused": r["refused"], "cited": r["cited"], "top": [c["page"] for c in r["chunks"]], "hit": sum(1 for k in q["keys"] if norm(k) in norm(ans)), "sec": r["sec"]}
    imgs = []
    for pg in (row["new"]["cited"] or [])[:2]:
        d, u = pg // 1000, pg % 1000
        if d not in PDF: continue
        lines = HL.pdf_lines(PDF[d], u); idx = HL.locate(q["question"], row["new"]["answer"], lines)
        png = HL.render(PDF[d], u, [lines[i][1] for i in idx], dpi=80)
        imgs.append({"page": pg, "file": os.path.basename(PDF[d]), "unit": u, "lines": [lines[i][0] for i in idx], "png": base64.b64encode(png).decode()})
    row["imgs"] = imgs; res.append(row)
    print(q["id"], "old", row["old"]["hit"], "new", row["new"]["hit"], "/", len(q["keys"]), "| 줄", [len(i["lines"]) for i in imgs], flush=True)
json.dump(res, open(OUT + "/set.json", "w", encoding="utf-8"), ensure_ascii=False)
tot = lambda t: (sum(1 for r in res if r[t]["hit"] == len(r["keys"]) and not r[t]["refused"]), sum(1 for r in res if r[t]["refused"]))
print("정답(핵심어 전부) old/new", tot("old")[0], tot("new")[0], "/", len(res), "| 거절 old/new", tot("old")[1], tot("new")[1])
