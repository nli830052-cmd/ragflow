"""Query decomposition: a question that asks several separate things is split into short search queries; each is searched and the results are merged.

Two ways, both with the same safe fallback (the original question, one part):
  split_rules(q)          no model: splits on sentence ends '?', '.', and on '그리고/또/및/그럼' joining two question clauses
  split_llm(q, model)     a local model (Ollama) returns {"queries": [...]}; parsing failure, a single part, or more than MAX_PARTS -> the original question
search_multi(E, q, parts) top `per` chunks of every part, interleaved by rank, duplicates dropped, at most `total` chunks
"""
import json, re, time, urllib.request

MAX_PARTS = 4
PROMPT = ("사용자 질문이 서로 다른 사실을 여러 개 묻고 있으면 각각을 짧은 한국어 검색 질문으로 나누세요. 질문이 하나만 묻는다면 원래 질문 그대로 1개만 쓰세요.\n"
          "규칙: 최대 4개, 질문의 말을 바꾸거나 새 내용을 덧붙이지 마세요, 대명사·생략된 대상은 앞 문장의 말로 채우세요.\n"
          "출력은 JSON만: {\"queries\": [\"...\", \"...\"]}")
_END = re.compile(r"(?<=[?？])\s+|(?<=다\.)\s+|(?<=요\.)\s+")
_JOIN = re.compile(r"\s*(?:그리고|또한|또|그럼|그리고는|및)\s+(?=.{6,}(?:[?？]|나요|까요|가요|알려줘|인가요|해요|돼|야)\s*$)")


def split_rules(q):
    parts = []
    for seg in _END.split(q.strip()):
        parts += [p.strip(" ,") for p in _JOIN.split(seg) if len(p.strip(" ,")) >= 6]
    parts = [p if re.search(r"[?？]$", p) else p for p in parts]
    return parts[:MAX_PARTS] if 2 <= len(parts) <= MAX_PARTS else [q]


def split_llm(q, model, url="http://127.0.0.1:11434", timeout=120):
    body = {"model": model, "stream": False, "format": "json", "think": False, "options": {"temperature": 0, "num_predict": 220, "num_ctx": 2048},
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": q}]}
    try:
        r = urllib.request.Request(url + "/api/chat", data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        txt = json.loads(urllib.request.urlopen(r, timeout=timeout).read())["message"]["content"]
        qs = [x.strip() for x in json.loads(txt).get("queries", []) if isinstance(x, str) and len(x.strip()) >= 4]
        return qs if 2 <= len(qs) <= MAX_PARTS else [q]
    except Exception: return [q]


def search_multi(E, q, parts, per=2, total=4, **kw):
    """same result shape as E.search: {"query", "chunks", "candidates", "ms"}; one part -> the plain search"""
    if len(parts) < 2: return E.search(q, **kw)
    t0 = time.time(); res = [E.search(p, **kw)["chunks"] for p in parts]; seen, out = set(), []
    for rank in range(per):
        for r in res:
            if rank < len(r) and r[rank]["id"] not in seen: seen.add(r[rank]["id"]); out.append(r[rank])
    for r in res:                                                       # room left: continue with the next ranks
        for c in r[per:]:
            if len(out) >= total: break
            if c["id"] not in seen: seen.add(c["id"]); out.append(c)
    return {"query": q, "chunks": out[:total], "candidates": out, "ms": round((time.time() - t0) * 1000), "parts": parts}
