"""형광펜 재계산(LLM 없이): 저장된 답·검색 근거로 출처 쪽과 형광 줄을 다시 정하고, 정답 핵심어 줄을 잡았는지 센다.
Usage: [EVAL_SET=eval200] .venv-eval/Scripts/python -X utf8 scripts/hl_replay.py [-v]"""
import collections, json, os, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV
SET = os.environ.get("EVAL_SET", "eval200"); VERBOSE = "-v" in sys.argv
norm = lambda s: re.sub(r"\s+", "", s or "")
CH = collections.defaultdict(list)
for l in open(r"C:\lyn\dify-lab\data\library\chunks.jsonl", encoding="utf-8"):
    c = json.loads(l); CH[c["page"]].append(c["content"])
R = [json.loads(l) for l in open(rf"C:\lyn\dify-lab\data\{SET}\results.jsonl", encoding="utf-8")]
ocr = EV.load(); tot = collections.Counter(); bad = []; TY = collections.defaultdict(lambda: [0, 0])
for r in R:
    if r["type"] in ("답없음", "모호") or (os.environ.get("ONLY_RIGHT", "1") == "1" and not r.get("key_ok")): continue
    exp = r.get("lib_pages") or ([r["lib_page"]] if r["lib_page"] else [])
    keys = [k for k in r["keys"].split(";") if k]; ans = r.get("answer_raw") or r["answer"]
    pages = list(dict.fromkeys(t["page"] for t in r["top"] if t.get("page")))
    ch = [(p, c) for p in pages for c in CH[p]]
    try:
        ans, tp = EV.fix_table_pages(ans, ch); cited = list(dict.fromkeys(tp[:3] + EV.source_pages(r["q"], ans, ch))); cited = EV.add_value_pages(r["q"], ans, ch, cited); cited, parts = EV.combined(r["q"], ans, ch, cited)
        ev = (EV.locate_clauses(parts) if parts else []) or EV.locate(r["q"], ans, cited)
        if not parts: cited, ev = EV.prune(r["q"], ans, cited, ev)
        else: ev += EV.locate(r["q"], ans, [p for p in cited if p not in {e["page"] for e in ev}])
        ev.sort(key=lambda e: cited.index(e["page"]) if e["page"] in cited else 99)
        ans, cited, ev, _ = EV.figure_sources(ans, ch, cited, ev)
    except Exception as e: cited, ev = [], []
    shown = {e["page"]: e for e in ev}; fails = []
    def covered(p):                                           # 칠한 줄(바로 위·아래 줄 포함)에 답의 핵심어가 모두 있는가
        if r["type"] == "그림" and p in exp and ("그림" in shown[p]["text"]): return True      # 그림 질문: 맞는 쪽의 그림 캡션 줄 또는 그림 틀(OCR이 번호를 잘못 읽어도 인정)
        Ls = ocr[p]["lines"]; idx = [i for i, l in enumerate(Ls) if l["b"] in shown[p]["boxes"]]
        got = norm(shown[p]["text"]) + "".join(norm(Ls[j]["t"]) for i in idx for j in (i - 1, i + 1) if 0 <= j < len(Ls))
        return all(any(norm(a) in got for a in k.split("|")) for k in keys)
    if not shown: fails.append("표시없음")
    elif not any(covered(p) for p in shown): fails.append("칠한줄틀림")
    ex = {e: [] for e in exp}
    if shown and not covered(ev[0]["page"]): tot["첫쪽틀림"] += 1
    tot["n"] += 1; tot["ok"] += not fails; TY[r["type"]][0] += 1; TY[r["type"]][1] += not fails
    for f in set(fails): tot[f] += 1
    if fails: bad.append((r["id"], r["type"], r["q"][:36], exp, cited, fails))
    if fails and os.environ.get("DETAIL") and r["id"] in os.environ["DETAIL"].split(","):
        for e in exp:
            print("  ==", r["id"], r["q"][:40], "| 키", keys, "| 답:", ans[:90].replace(chr(10), " "))
            print("   칠한 줄:", [(p, shown[p]["text"][:110]) for p in shown if abs(p - e) <= 1])
            print("   키가 있는 줄:", [l["t"][:70] for p in range(e - 1, e + 2) for l in ocr.get(p, {}).get("lines", []) if any(norm(a) in norm(l["t"]) for k in keys for a in k.split("|"))][:3])
print(f"{SET}: {tot['n']}개 중 형광펜 맞음 {tot['ok']} | 표시없음 {tot['표시없음']} | 칠한줄틀림 {tot['칠한줄틀림']} | 첫 쪽에 답이 없음 {tot['첫쪽틀림']}")
json.dump(TY, open(rf"C:\lyn\dify-lab\data\{SET}\hl_by_type.json", "w", encoding="utf-8"), ensure_ascii=False)
if VERBOSE:
    for b in bad: print(*b)
