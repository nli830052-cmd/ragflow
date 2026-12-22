"""오려낸 표·그림 영역을 로컬 qwen3.5:9b(이미지 입력)으로 읽어 글로 옮긴다. 외부 전송 없음, 결과는 파일로만. 이어하기 지원.
Usage: python -X utf8 scripts/scan_vlm.py [limit]"""
import base64, json, os, re, sys, time, urllib.request
import cv2
import numpy as np
CROP = r"C:\lyn\RAGFlow\ragflow\data\scan_regions"; OUT = r"C:\lyn\RAGFlow\ragflow\data\scan_vlm"; os.makedirs(OUT, exist_ok=True)
RG = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_v\R1\regions.json", encoding="utf-8"))
PROMPT = ("이 이미지는 문서의 한 영역이다. 표라면 마크다운 표로, 그림이나 도식이면 무엇을 나타내는지 한두 문장으로 설명한 뒤 보이는 글자와 숫자를 옮겨라. "
          "보이지 않는 내용을 지어내지 마라. 한국어로 답하라.")
def ask(path):
    g = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR); h, w = g.shape[:2]; s = 1024 / max(h, w)
    if s < 1: g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    b64 = base64.b64encode(cv2.imencode(".png", g)[1].tobytes()).decode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps({"model": "qwen3.5:9b", "stream": False, "think": False, "options": {"temperature": 0, "num_predict": 700, "num_ctx": 4096},
         "messages": [{"role": "user", "content": PROMPT, "images": [b64]}]}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))["message"]["content"].strip()
todo = []
for key, regs in RG.items():
    d, pg = key.split(":")
    for i, r in enumerate(regs):
        if r["label"] in ("table", "figure"): todo.append((d, int(pg), i, r["label"]))
lim = int(sys.argv[1]) if len(sys.argv) > 1 else len(todo); t0 = time.time(); done = 0
for d, pg, i, lb in todo[:lim]:
    f = os.path.join(OUT, f"{d}_p{pg:03d}_r{i}.json")
    if os.path.exists(f): continue
    p = os.path.join(CROP, d, f"p{pg:03d}_r{i}.png"); t = time.time()
    try: txt = ask(p)
    except Exception as e: txt = ""; print("ERR", repr(e)[:150])
    json.dump({"doc": d, "page": pg, "region": i, "label": lb, "text": txt, "sec": round(time.time() - t, 1)}, open(f, "w", encoding="utf-8"), ensure_ascii=False); done += 1
    print(d, pg, i, lb, round(time.time() - t, 1), "s", len(txt), "자", flush=True)
print("DONE", done, "건", round(time.time() - t0), "초 / 대상", len(todo))
