"""형광펜 위치 점검: 질문마다 근거 쪽 형광 표시(evidence.locate)가 정답 핵심어가 적힌 OCR 줄을 포함하는지 본다.
Usage: [EVAL_SET=eval200] .venv-eval/Scripts/python -X utf8 scripts/hl_audit.py  -> data/<SET>/hl_audit.json"""
import collections, json, os, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import evidence as EV
SET = os.environ.get("EVAL_SET", "eval200")
norm = lambda s: re.sub(r"\s+", "", s or "")
R = [json.loads(l) for l in open(rf"C:\lyn\dify-lab\data\{SET}\results.jsonl", encoding="utf-8")]
ocr = EV.load(); out = []
for r in R:
    if r["type"] in ("답없음", "모호"): continue
    exp = r.get("lib_pages") or ([r["lib_page"]] if r["lib_page"] else [])
    keys = [k for k in r["keys"].split(";") if k]
    ev = EV.locate(r["q"], r.get("answer_raw") or r["answer"], r.get("cited") or [])
    shown = {e["page"]: norm(e["text"]) for e in ev}
    # 줄 번호까지 비교: 칠한 줄(±1줄) 안에 핵심어 줄이 있으면 맞음
    boxes = {e["page"]: e["boxes"] for e in ev}
    res = {"id": r["id"], "type": r["type"], "q": r["q"], "exp": exp, "key_ok": r.get("key_ok"), "cited": r.get("cited"), "hl_pages": sorted(shown), "missing": []}
    for e in exp:
        near = [p for p in shown if abs(p - e) <= 1]
        holder = [l["t"][:60] for p in range(e - 1, e + 2) for l in ocr.get(p, {}).get("lines", []) if any(norm(a) in norm(l["t"]) for k in keys for a in k.split("|"))]
        got = " ".join(shown[p] for p in near)
        for p in near:                                                         # 칠한 줄 바로 위·아래 줄도 인정
            Ls = ocr[p]["lines"]; idx = [i for i, l in enumerate(Ls) if l["b"] in boxes[p]]
            got += " ".join(norm(Ls[j]["t"]) for i in idx for j in (i - 1, i + 1) if 0 <= j < len(Ls))
        if not all(any(norm(a) in got for a in k.split("|")) for k in keys):
            res["missing"].append({"page": e, "no_highlight": not near, "cited_has_gold": any(abs(c - e) <= 1 for c in (r.get("cited") or [])), "hl": [shown[p][:80] for p in near], "key_lines": holder[:3]})
    out.append(res)
bad = [o for o in out if o["missing"]]
json.dump(out, open(rf"C:\lyn\dify-lab\data\{SET}\hl_audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{SET}: 점검 {len(out)} | 형광펜이 핵심어 줄을 못 잡음 {len(bad)} (표시 없음 {sum(any(m['no_highlight'] for m in o['missing']) for o in bad)})")
c = collections.Counter(o["type"] for o in out); b = collections.Counter(o["type"] for o in bad)
for t in c: print(" ", t, f"{b[t]}/{c[t]}")
