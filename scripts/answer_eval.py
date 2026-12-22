"""Step 6: answer-generation eval through a Dify chat app (KB = structure-separated 1024, vector+rerank, top_k 3).
Scores the FINAL answer (text after </think>): key values present (spaces ignored) / expected image link / refusal for unanswerable; also images attached to non-figure questions.
Usage: python -X utf8 scripts/answer_eval.py --models gemma3n:e4b,qwen3:4b   (env DIFY_EMAIL, DIFY_PASSWORD)"""
import argparse, json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import figure_app_eval as F
D = F.D
KEYS = {1:["대용적","소용적"],2:["핵연료재장전"],3:["냉각"],4:["안전주입탱크"],5:["네개|4개"],6:["6개"],7:["4개","2개"],8:["1700","12시간"],9:["75"],10:["산화알루미늄|Al"],11:["8개"],12:["코일"],
 13:["2,?815"],14:["2,?500|175\.8"],15:["621\.2|327\.3"],16:["0\.826"],17:["지르칼로이"],18:["409\.36"],19:["인코넬","1\.452"],20:["45"],
 31:["연성"],32:["스테인리스|스테인레스"],33:["노심지지통","상부안내구조물"],34:["12"],35:["0\.73"],36:["45\.9|0\.735"],37:["158\.2|2,?250"],38:["330,?000|90,?010"],39:["24\.20|9\.527"],40:["342\.9"],41:["32"],42:["10개"]}
ap = argparse.ArgumentParser(); ap.add_argument("--models", required=True); ap.add_argument("--prompt", default="v1"); ap.add_argument("--tag", default=""); ap.add_argument("--top-k", type=int, default=3); a = ap.parse_args()
PROMPT_V2 = chr(10).join([
 "당신은 원자력 계통 기초 교재에 대해 답하는 도우미입니다. 반드시 아래 [문서]에 있는 내용만 근거로 한국어로 간결하게 답하세요. 문서에 답이 없으면 '문서에서 찾을 수 없습니다.'라고만 답하세요.",
 "표 값을 묻는 질문은 [문서]의 표(| 로 된 줄)에서 해당 행과 열의 값을 찾아 단위와 함께 답하세요.",
 "사용자가 질문에서 '그림', '사진', '도면', '보여줘', '어떻게 생겼는지'처럼 그림을 직접 요청한 경우에만, 질문과 직접 관련된 그림의 '![그림 p.숫자](http://...png)' 줄을 한 글자도 바꾸지 말고 답변 맨 아래에 그대로 한 줄로 적으세요. 그림을 요청하지 않은 질문(값, 이유, 개수, 정의 등)에는 이미지 줄을 절대 적지 마세요.",
 "그림 캡션과 문서 쪽 번호도 함께 알려 주세요."])
if a.prompt == "v2": F.PROMPT = PROMPT_V2
F.TOPK = a.top_k
OLD_DS = F.DS; NEW_DS = json.load(open(f"{D}/chunk_exp_kbs.json"))["C3_구조분리_1024"]["dataset"]; F.DS = NEW_DS
Q = json.load(open(f"{D}/questions.json", encoding="utf-8"))
IMG = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")
for model in a.models.split(","):
    F.NUM_PREDICT = 2048 if "qwen3" in model else 1024
    print("model", model, F.call("POST", f"/apps/{F.APP}/model-config", F.config(model)), flush=True)
    out = []
    for q in Q:
        try: ans, sec = F.ask(q["question"])
        except Exception as e: ans, sec = f"[ERROR] {e}", 0
        fin = F.final_text(ans); imgs = IMG.findall(fin); s = re.sub(r"\s+", "", IMG.sub("", fin))
        if q["type"] == "figure": ok = f"http://127.0.0.1:8099/{q['evidence']}.png" in imgs
        elif q["type"] == "unanswerable": ok = bool(re.search(r"찾을수없", s))
        else: ok = bool(fin) and all(re.search(k, s) for k in KEYS[q["id"]])
        out.append({"id": q["id"], "set": q["set"], "type": q["type"], "q": q["question"], "ok": ok, "images": imgs, "sec": round(sec, 1), "final": fin, "model": model, "empty": not fin})
        print(model, q["id"], q["type"], "OK" if ok else "-", f"{sec:.0f}s", flush=True)
        json.dump(out, open(f"{D}/answer_eval_{model.replace(':','_')}{a.tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
F.DS = OLD_DS; F.NUM_PREDICT = 600; F.TOPK = 3
print("restore", F.call("POST", f"/apps/{F.APP}/model-config", F.config("gemma3n:e4b")))
