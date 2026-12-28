"""Figure-output evaluation through the Dify chat app, for several LLMs.
Questions: one per captioned figure ("<caption title> 그림 보여줘") + paraphrases + non-figure (negative) questions.
Metrics per model: image_hit (expected image link in answer), extra_images (links to other figures), refusal, negatives_with_image.
Usage: python -X utf8 scripts/figure_app_eval.py --models gemma3n:e4b,phi4-mini [--limit N] ; env DIFY_EMAIL, DIFY_PASSWORD"""
import argparse, json, re, sys, time, urllib.request
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from dify_api import call, op, BASE, jar

D = r"C:\lyn\dify-lab\data\hansu"
APP = open(f"{D}/figure_app_id").read().strip()
DS = "ca480c5e-40dc-407d-b472-d7c8f2b816b1"
PROMPT = ("당신은 원자력 계통 기초 교재에 대해 답하는 도우미입니다. 반드시 아래 [문서]에 있는 내용만 근거로 한국어로 간결하게 답하세요. 문서에 답이 없으면 '문서에서 찾을 수 없습니다.'라고만 답하세요.\n"
          "[문서] 안에 '![그림 p.숫자](http://...png)' 형태의 이미지 줄이 있고 질문과 직접 관련된 그림이면, 답변 맨 아래에 그 이미지 줄을 한 글자도 바꾸지 말고 그대로 한 줄로 적어 그림을 보여 주세요. 관련 없는 그림은 적지 마세요.\n"
          "그림 캡션(예: [그림 2-17] ...)과 문서 쪽 번호도 함께 알려 주세요.")


NUM_PREDICT = 600
TOPK = 3


def final_text(a):
    """text after the last </think> (qwen3 thinking models); full text otherwise"""
    return a.split("</think>")[-1].strip() if "</think>" in a else a


def config(model):
    return {"pre_prompt": PROMPT, "prompt_type": "simple", "chat_prompt_config": {}, "completion_prompt_config": {}, "user_input_form": [], "dataset_query_variable": "",
            "opening_statement": "", "suggested_questions": [], "more_like_this": {"enabled": False}, "speech_to_text": {"enabled": False}, "text_to_speech": {"enabled": False, "voice": "", "language": ""},
            "retriever_resource": {"enabled": True}, "sensitive_word_avoidance": {"enabled": False, "type": "", "configs": []}, "suggested_questions_after_answer": {"enabled": False},
            "file_upload": {"image": {"enabled": False, "number_limits": 3, "detail": "high", "transfer_methods": ["remote_url", "local_file"]}},
            "dataset_configs": {"retrieval_model": "multiple", "top_k": TOPK, "score_threshold_enabled": False, "score_threshold": 0, "reranking_mode": "reranking_model", "reranking_enable": True,
                                "reranking_model": {"reranking_provider_name": "langgenius/huggingface_tei/huggingface_tei", "reranking_model_name": "bge-reranker-v2-m3"},
                                "datasets": {"datasets": [{"dataset": {"enabled": True, "id": DS}}]}},
            "agent_mode": {"enabled": False, "tools": []},
            "model": {"provider": "langgenius/ollama/ollama", "name": model, "mode": "chat", "completion_params": {"temperature": 0, "num_predict": NUM_PREDICT}}}


def ask(q, timeout=900):
    csrf = next((c.value for c in jar if "csrf" in c.name), "")
    body = {"inputs": {}, "query": q, "response_mode": "streaming", "conversation_id": "", "user": "tester"}
    r = urllib.request.Request(f"{BASE}/apps/{APP}/chat-messages", method="POST", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "X-CSRF-Token": csrf})
    ans = ""; t = time.time()
    for line in op.open(r, timeout=timeout):
        line = line.decode("utf-8", "replace").strip()
        if not line.startswith("data:"): continue
        try: ev = json.loads(line[5:])
        except Exception: continue
        if ev.get("event") == "message": ans += ev.get("answer", "")
    return ans.strip(), time.time() - t


def questions():
    rows = [json.loads(l) for l in open(f"{D}/figure_chunks.jsonl", encoding="utf-8")]
    qs = []
    for c in rows:
        if not c["caption"]: continue
        title = re.sub(r"^[^가-힣A-Za-z]*(그림|표)?\s*\d*\s*[-−–]?\s*\d*\s*[\]〕)]?\s*", "", c["caption"]).strip(" ,")
        if len(title) < 3: continue
        qs.append({"type": "figure", "q": f"{title} 그림 보여줘", "expect": c["image_url"], "page": c["pdf_page"]})
    para = [("원자로용기 내부에서 노심지지통과 스너버가 어떻게 결합돼 있는지 그림으로 보여줘", "p070_0"), ("증기발생기 안쪽 구조를 그림으로 설명해줘", "p016_0"),
            ("제어봉이 어떻게 구동되는지 그림이 있으면 보여줘", "p103_0"), ("연료봉 구조 그림", "p081_0")]
    for q, f in para: qs.append({"type": "figure_paraphrase", "q": q, "expect": f"http://127.0.0.1:8099/{f}.png", "page": int(f[1:4])})
    for q in ["원자력발전소 직원이 지켜야 할 안전 수칙은?", "오늘 서울 날씨 알려줘", "이 문서의 저자는 누구야?", "원자로냉각재펌프의 정격 용량은 얼마야?",
              "가압기 압력은 몇 kg/cm2야?", "한수원의 올해 매출은?", "제어봉 집합체는 총 몇 개야?", "안녕하세요"]:
        qs.append({"type": "negative", "q": q, "expect": None, "page": None})
    return qs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--models", required=True); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--num-predict", type=int, default=600)
    a = ap.parse_args(); NUM_PREDICT = a.num_predict
    qs = questions()
    if a.limit: qs = [x for x in qs if x["type"] == "figure"][:a.limit] + [x for x in qs if x["type"] != "figure"]
    print("questions", len(qs), flush=True)
    for model in a.models.split(","):
        r = call("POST", f"/apps/{APP}/model-config", config(model)); print("model", model, r, flush=True)
        out = []
        for i, q in enumerate(qs, 1):
            try: ans, sec = ask(q["q"])
            except Exception as e: ans, sec = f"[ERROR] {e}", 0
            imgs = re.findall(r"!\[[^\]]*\]\((http[^)]+)\)", final_text(ans))   # score the FINAL answer only (not the thinking text)
            hit = bool(q["expect"]) and q["expect"] in imgs
            out.append({**q, "model": model, "answer": ans, "images": imgs, "hit": hit, "extra": [u for u in imgs if u != q["expect"]], "sec": round(sec, 1),
                        "refusal": bool(re.search(r"찾을\s*수\s*없", final_text(ans))), "final": final_text(ans), "num_predict": NUM_PREDICT})
            print(model, i, q["type"], "hit" if hit else "-", len(imgs), f"{sec:.0f}s", flush=True)
            json.dump(out, open(f"{D}/figure_eval_{model.replace(':', '_')}.json", "w"), ensure_ascii=False, indent=1)
    NUM_PREDICT = 600
    call("POST", f"/apps/{APP}/model-config", config("gemma3n:e4b")); print("restored gemma3n:e4b (num_predict 600)")
