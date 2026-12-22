"""예상질문 200개 실행: data/eval200/part*.tsv 의 질문을 엔진 API(/ask, 포트 8100)에 하나씩 묻고 결과를 저장한다.
검증 대시보드(http://127.0.0.1:8100/admin)에 세션 '예상질문200'으로 남는다. 이미 답한 질문은 건너뛰므로 끊겨도 다시 실행하면 이어서 한다.
자동 표시: 근거쪽 일치(정답 쪽 모두 ±1쪽이 인용·상위 근거에 있음), 핵심어 포함(정답 핵심어가 답에 있음).
Usage: [EVAL_SET=evaltype] python -X utf8 scripts/eval200_run.py [--redo]   -> data/<SET>/results.jsonl"""
import csv, glob, json, os, re, sys, time, urllib.request

SET = os.environ.get("EVAL_SET", "eval200")   # eval200 | evaltype(유형별)
DIR = rf"C:\lyn\dify-lab\data\{SET}"
SESSION = {"eval200": "예상질문200", "evaltype": "유형별질문"}.get(SET, SET)
BASE = {"b11": 0, "b12": 1000, "b21": 2000, "b22": 3000, "b31": 4000, "b32": 5000}
OUT = f"{DIR}/results.jsonl"


def questions():
    qs = []
    for f in sorted(glob.glob(f"{DIR}/part*.tsv")):
        for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
            r["expect"] = r.pop("answer")
            # page: "45" | "119;123" (같은 파일 여러 쪽) | "b11:57;b21:35" (파일 간)
            r["lib_pages"] = [BASE[x.split(":")[0]] + int(x.split(":")[1]) if ":" in x else BASE.get(r["book"], 0) + int(x) for x in (r["page"] or "").split(";") if x and x != "0"]
            r["lib_page"] = r["lib_pages"][0] if r["lib_pages"] else 0
            qs.append(r)
    for i, q in enumerate(qs, 1): q["id"] = f"Q{i:03d}"
    return qs


def norm(s): return re.sub(r"\s+", "", s or "")


def grade(q, r):
    ans = r.get("answer_raw") or r.get("answer") or ""
    if q["type"] == "답없음": return {"page_ok": None, "key_ok": bool(r.get("refused")), "ok": bool(r.get("refused"))}
    if q["type"] == "모호": ok = bool(r.get("asked_back")) or len(re.findall(r"^\s*[-*\d]", ans, re.M)) >= 2; return {"page_ok": None, "key_ok": ok, "ok": ok}
    keys = [k for k in q["keys"].split(";") if k]
    key_ok = all(any(norm(a) in norm(ans) for a in k.split("|")) for k in keys)
    pages = set(r.get("cited") or []) | {c.get("page") for c in (r.get("chunks") or [])[:5]}
    page_ok = all(any(p is not None and abs(p - e) <= 1 for p in pages) for e in q["lib_pages"])   # 기대 쪽 모두
    return {"page_ok": page_ok, "key_ok": key_ok, "ok": page_ok and key_ok, "pages": sorted(p for p in pages if p is not None)}


def main():
    qs = questions(); done = {}
    if os.path.exists(OUT) and "--redo" not in sys.argv:
        done = {json.loads(l)["id"]: 1 for l in open(OUT, encoding="utf-8") if l.strip()}
    else: open(OUT, "w").close()
    print("질문", len(qs), "| 이미 답함", len(done))
    for i, q in enumerate(qs, 1):
        if q["id"] in done: continue
        t0 = time.time()
        body = json.dumps({"q": q["q"], "session": SESSION, "turn": i}).encode("utf-8")
        try: r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8100/ask", body, {"Content-Type": "application/json"}), timeout=600))
        except Exception as e: r = {"answer": f"(오류) {e}", "cited": [], "chunks": []}
        g = grade(q, r)
        rec = {**q, "answer": r.get("answer", ""), "answer_raw": r.get("answer_raw", ""), "cited": r.get("cited", []), "refused": r.get("refused"), "asked_back": r.get("asked_back"),
               "top": [{"page": c.get("page"), "text": (c.get("content") or c.get("text") or "")[:160]} for c in (r.get("chunks") or [])[:5]], "turn_id": r.get("turn_id", ""), "sec": round(time.time() - t0, 1), **g}
        with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{q['id']} {'O' if g['ok'] else 'X'} 쪽{'O' if g['page_ok'] else ('-' if g['page_ok'] is None else 'X')} 핵심어{'O' if g['key_ok'] else 'X'} {rec['sec']}s  {q['q'][:40]}", flush=True)
    R = [json.loads(l) for l in open(OUT, encoding="utf-8")]
    print(f"합계 {sum(r['ok'] for r in R)}/{len(R)} | 근거쪽 일치 {sum(bool(r['page_ok']) for r in R)} | 핵심어 {sum(bool(r['key_ok']) for r in R)}")


if __name__ == "__main__":
    main()
