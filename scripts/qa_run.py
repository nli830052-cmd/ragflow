"""Run ALL questions (46 original + extra) through the Dify chat app (final config: structure-separated KB, rerank, prompt v2, top_k 4) with gemma3n:e4b.
Saves answer text, images, retrieved source pages/scores and an automatic correctness flag -> data/hansu/qa_all_gemma3n.json
Usage: python -X utf8 scripts/qa_run.py [--model gemma3n:e4b]   (env DIFY_EMAIL, DIFY_PASSWORD)"""
import argparse, ast, json, re, sys, time, urllib.request
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import figure_app_eval as F
D = F.D
ap = argparse.ArgumentParser(); ap.add_argument("--model", default="gemma3n:e4b"); ap.add_argument("--tag", default=""); ap.add_argument("--prompt", default="v2"); ap.add_argument("--only", default=""); ap.add_argument("--kb", default="C3_구조분리_1024"); ap.add_argument("--fixes", action="store_true"); a = ap.parse_args()
src = open(r"C:\lyn\dify-lab\scripts\answer_eval.py", encoding="utf-8").read()
KEYS = ast.literal_eval(src[src.index("KEYS = ") + 7: src.index("\nap = argparse")].strip())
PV2 = re.search(r"PROMPT_V2 = chr\(10\)\.join\(\[(.*?)\]\)", src, re.S).group(1)
F.PROMPT = "\n".join(ast.literal_eval("[" + PV2 + "]"))
PROMPT_V4 = F.PROMPT + "\n" + "\n".join([
    "답변 형식(반드시 지키세요):",
    "첫 줄: 질문이 묻는 대상을 문장에 넣은 완전한 한 문장으로 답합니다. 예) '연료봉의 전체 길이는 409.36cm(161.168인치)입니다.' 대상 없이 숫자만 쓰지 마세요.",
    "마지막 줄: '출처: ' 뒤에 값을 가져온 [문서] 조각의 표·그림 이름과 쪽을 적습니다. 예) '출처: 표2-5, 문서 83쪽' 또는 '출처: 문서 26쪽'. 쪽 번호는 [문서] 조각 맨 앞의 [문서 N쪽]에서 가져옵니다.",
    "문서에 답이 없으면 '문서에서 찾을 수 없습니다.'만 쓰고 출처와 그림을 쓰지 않습니다."])
PROMPT_V5 = PROMPT_V4.replace("마지막 줄: '출처: ' 뒤에", "출처 줄: '출처: ' 뒤에") + chr(10) + chr(10).join([
    "그림 줄 위치: 그림을 요청한 질문이면 '출처:' 줄 바로 다음, 답변의 맨 마지막에 '![그림 p.숫자](http://...png)' 줄을 그대로 붙입니다. 출처를 적었다고 그림 줄을 빼지 마세요.",
    "그림을 요청하지 않은 질문이나 문서에 답이 없는 질문에는 그림 줄을 적지 않습니다."])
if a.prompt == "v4": F.PROMPT = PROMPT_V4
PROMPT_V6 = PROMPT_V5 + chr(10) + chr(10).join([
    "질문이 묻는 값(숫자·이름·재질 등)이 [문서]에 없으면, 관련된 다른 설명을 늘어놓지 말고 '문서에서 찾을 수 없습니다.'만 쓰세요.",
    "표 값이 '645(358.3)'처럼 괄호를 포함하면, 괄호 밖 값은 앞 단위(예: BTU/lb), 괄호 안 값은 괄호 안 단위(예: kcal/kg)입니다. 질문이 묻는 단위의 값을 고르세요. 'BTU/lb(kcal/kg)'는 엔탈피, 'lb/ft3(g/cm3)'는 밀도의 단위입니다.",
    "[문서] 조각 맨 앞의 [위치: …]는 그 내용이 문서의 어느 장·절·항에 있는지 알려 줍니다. 질문의 대상과 위치가 맞는 조각의 값을 쓰세요."])
if a.prompt == "v5": F.PROMPT = PROMPT_V5
if a.prompt == "v6": F.PROMPT = PROMPT_V6
assert (a.prompt not in ("v4", "v5", "v6")) or ("출처: " in F.PROMPT), "v4/v5 prompt not applied"
assert (a.prompt not in ("v5", "v6")) or ("그림 줄 위치" in F.PROMPT), "v5 prompt not applied"
assert (a.prompt != "v6") or ("괄호 밖 값" in F.PROMPT), "v6 prompt not applied"
if a.fixes:
    import answer_fixes as AF
    print("fixes ON: query abbreviation expansion + figure post-processing; abbreviations", len(AF.ABBR), flush=True)
print("prompt", a.prompt, "applied; length", len(F.PROMPT), "kb", a.kb, flush=True)
F.TOPK = 4; F.DS = json.load(open(f"{D}/chunk_exp_kbs.json"))[a.kb]["dataset"]; F.NUM_PREDICT = 1024
Q = json.load(open(f"{D}/questions.json", encoding="utf-8")); Q += json.load(open(f"{D}/questions_extra.json", encoding="utf-8")) + json.load(open(f"{D}/questions_amb.json", encoding="utf-8")) + json.load(open(f"{D}/questions_gap.json", encoding="utf-8"))
if a.only: keep = set(json.load(open(a.only))); Q = [q for q in Q if q["id"] in keep]
IMG = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")
print("model", a.model, F.call("POST", f"/apps/{F.APP}/model-config", F.config(a.model)), flush=True)


def ask(q):
    csrf = next((c.value for c in F.jar if "csrf" in c.name), "")
    body = {"inputs": {}, "query": q, "response_mode": "streaming", "conversation_id": "", "user": "qa"}
    r = urllib.request.Request(f"{F.BASE}/apps/{F.APP}/chat-messages", method="POST", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-CSRF-Token": csrf})
    ans, res, t = "", [], time.time()
    for line in F.op.open(r, timeout=900):
        line = line.decode("utf-8", "replace").strip()
        if not line.startswith("data:"): continue
        try: ev = json.loads(line[5:])
        except Exception: continue
        if ev.get("event") == "message": ans += ev.get("answer", "")
        if ev.get("event") == "message_end": res = (ev.get("metadata") or {}).get("retriever_resources") or []
    return ans.strip(), res, time.time() - t


out = []
for q in Q:
    try: ans, res, sec = ask(AF.expand_query(q["question"]) if a.fixes else q["question"])
    except Exception as e: ans, res, sec = f"[ERROR] {e}", [], 0
    fin = F.final_text(ans)
    if a.fixes: fin = AF.fix_figure(q["question"], fin, res)
    imgs = IMG.findall(fin); s = re.sub(r"\s+", "", IMG.sub("", fin))
    keys = KEYS.get(q["id"], q.get("keys", []))
    if q["type"] == "figure": ok = f"http://127.0.0.1:8099/{q['evidence']}.png" in imgs
    elif q["type"] == "unanswerable": ok = bool(re.search(r"찾을수없", s))
    elif q["type"] == "ambiguous": ok = bool(fin) and (bool(re.search(r"어떤|어느|구체적|알려\s?주|무엇의|대상", s)) or len(set(re.findall(r"\d+\.?\d*", s))) >= 3)   # asks back or lists several candidates (loose auto-check)
    else: ok = bool(fin) and all(re.search(k, s) for k in keys)
    srcs = []
    for r_ in res:
        m = re.match(r"\[문서 (\d+)쪽", r_.get("content", "")); srcs.append({"page": int(m.group(1)) if m else None, "score": round(r_.get("score") or 0, 2), "snippet": r_.get("content", "")[:160]})
    out.append({"id": q["id"], "set": q["set"], "type": q["type"], "style": q.get("style", ""), "question": q["question"], "answer": fin, "images": imgs, "ok": ok, "gold_page": q.get("page"), "prompt": a.prompt, "kb": a.kb, "fixes": a.fixes, "sources": srcs, "sec": round(sec, 1)})
    print(q["id"], q["type"], "OK" if ok else "-", f"{sec:.0f}s", flush=True)
    json.dump(out, open(f"{D}/qa_all_{a.model.replace(':', '_')}{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
F.DS = "ca480c5e-40dc-407d-b472-d7c8f2b816b1"; F.TOPK = 3; F.NUM_PREDICT = 600
import importlib; F.PROMPT = open(r"C:\lyn\dify-lab\scripts\figure_app_eval.py", encoding="utf-8").read() and F.PROMPT
print("done", len(out), flush=True)
