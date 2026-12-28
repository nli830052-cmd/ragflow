"""Compare three local LLMs on questions_local.json. Console shows numbers only; textbook text stays in the local files.
  retrieve          (engine venv, TEI up)  fix the search results once -> inputs.json, prints Recall
  answer MODEL_KEY  (engine venv)          answers for one model      -> answers_<key>.json
Settings are the same for every model: temperature 0, seed 30, context 32K, thinking off, same system prompt."""
import base64, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = {"qwen38": "hf.co/bartowski/Qwen3.8-27B-GGUF:Q6_K",
          "gemma4": "hf.co/bartowski/google_gemma-4-31B-it-GGUF:Q5_K_M",
          "qwen36": "qwen3.6:35b-a3b"}
OLLAMA = "http://127.0.0.1:11434"
path = lambda n: os.path.join(HERE, n)
load = lambda n: json.load(open(path(n), encoding="utf-8"))
save = lambda n, x: json.dump(x, open(path(n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def post(api, body):
    req = urllib.request.Request(OLLAMA + api, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))


def retrieve():
    sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
    from engine import Engine
    E, out, hit = Engine(), [], {}
    for q in load("questions_local.json"):
        sr = E.search(q["question"])
        pages = [c["page"] for c in sr["chunks"]]
        gold = [{"content": c} for c in q["contexts"]]
        msgs = {"gold": E.messages(q["question"], gold), "rag": E.messages(sr["query"], sr["chunks"])}
        out.append({"no": q["no"], "type": q["type"], "question": q["question"], "reference": q["answer"], "pages": q["pages"],
                    "rag_pages": pages, "msgs": msgs, "rag_contexts": [c["content"] for c in sr["chunks"]], "gold_contexts": q["contexts"]})
        if q["pages"]:
            found = sum(p in pages for p in q["pages"]) / len(q["pages"])
            hit.setdefault(q["type"], []).append(found)
    save("inputs.json", out)
    for k, v in hit.items():
        print(f"recall {k}: {sum(v) / len(v):.2f} (n={len(v)})")
    every = [x for v in hit.values() for x in v]
    print(f"recall all: {sum(every) / len(every):.2f} (n={len(every)})")


def image_file(page):
    books = json.load(open(r"C:\lyn\dify-lab\data\library\library.json", encoding="utf-8"))
    b = max((b for b in books if b["base"] < page), key=lambda b: b["base"])
    return os.path.join(b["page_img"], f"p{page - b['base']:03d}.jpg")


def answer(key):
    model, rows, out = MODELS[key], load("inputs.json"), []
    vision = "vision" in post("/api/show", {"model": model}).get("capabilities", [])
    opts = {"temperature": 0, "seed": 30, "num_ctx": 32768, "num_predict": 1024}
    post("/api/chat", {"model": model, "messages": [{"role": "user", "content": "안녕"}], "stream": False, "think": False, "options": opts})   # load before timing
    ps = next((m for m in post_get("/api/ps")["models"] if m["name"] == model or m["model"] == model), {})
    meta = {"model": model, "vision": vision, "vram_gb": round(ps.get("size_vram", 0) / 1e9, 1), "size_gb": round(ps.get("size", 0) / 1e9, 1),
            "ollama": post_get("/api/version")["version"]}
    for r in rows:
        modes = dict(r["msgs"])
        if r["type"] == "도면·그림" and vision:
            img = base64.b64encode(open(image_file(r["pages"][0]), "rb").read()).decode()
            modes["image"] = [dict(modes["gold"][0]), dict(modes["gold"][1], images=[img])]
        for mode, msgs in modes.items():
            try:
                t = post("/api/chat", {"model": model, "messages": msgs, "stream": False, "think": False, "options": opts})
                text = t["message"]["content"].split("</think>")[-1].strip()
                out.append({"no": r["no"], "mode": mode, "answer": text,
                            "first_s": (t.get("prompt_eval_duration") or 0) / 1e9, "total_s": (t["total_duration"] - t.get("load_duration", 0)) / 1e9,
                            "tok_s": t["eval_count"] / (t["eval_duration"] / 1e9) if t.get("eval_duration") else 0})
            except Exception as e:
                out.append({"no": r["no"], "mode": mode, "answer": "", "error": type(e).__name__})
            save(f"answers_{key}.json", {"meta": meta, "rows": out})
    ok = [x for x in out if "error" not in x]
    avg = lambda f: sum(x[f] for x in ok) / max(len(ok), 1)
    print(key, meta, f"answers {len(ok)} errors {len(out) - len(ok)} first {avg('first_s'):.2f}s total {avg('total_s'):.2f}s tok/s {avg('tok_s'):.1f}", flush=True)
    post("/api/generate", {"model": model, "keep_alive": 0})


def post_get(api):
    return json.load(urllib.request.urlopen(OLLAMA + api, timeout=30))


if __name__ == "__main__":
    retrieve() if sys.argv[1] == "retrieve" else answer(sys.argv[2])
