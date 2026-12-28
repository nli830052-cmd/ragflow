"""'Jev 있음' 판정 계층: Jev 대신 이 PC의 gemma3n이 정해진 JSON으로만 판정한다 (기획서 8.3).
  J1 근거 적합성  : 검색된 조각마다 '질문의 답이 되는 근거인가' (사전 시험에서 채택한 v3)
  J2 근거 충분성  : 남은 조각만으로 답할 수 있나
  J3 답변 뒷받침  : 답의 문장 하나하나가 조각에 있는 내용인가
판정이 두 번 실패하면 '판정 없음'(조각 유지 / 충분 / 뒷받침됨)으로 두어 답은 계속 나간다."""
import json, re, time, urllib.request

CHUNK_CHARS = 1500                      # 쪽 청크는 길어야 약 1,000자
J1_RULES = """당신은 엄격한 근거 판정기입니다. 질문과 문서 조각들을 보고, 조각마다 아래 순서로 판정하세요.
1) subject_match: 조각이 질문이 묻는 '바로 그 대상'에 대한 내용인가?
   - 같은 계통·같은 기기·같은 부품이어야 합니다. 이름 일부가 같아도 다른 대상이면 false.
   - 예: 질문이 '안전주입펌프의 유량'인데 조각이 '충전펌프의 유량'이면 false.
   - 예: 질문이 '특정 종류(예: 부분강도)의 개수'인데 조각이 '전체 개수'나 '다른 종류의 개수'만 말하면 false.
2) has_answer: 질문이 묻는 '답 자체'(숫자·개수·이름·재질·이유·구성 등)가 조각에 글자로 적혀 있는가? 주제만 같고 답이 없으면 false.
3) quote: has_answer가 true면 답이 들어 있는 부분을 조각에서 글자 그대로 20~80자 복사하세요. 바꿔 쓰지 마세요. false면 빈 문자열.
4) relevant: subject_match와 has_answer가 모두 true일 때만 true.
확실하지 않으면 false로 하세요. JSON만 출력하세요."""
J2_RULES = """당신은 판정기입니다. 아래 [문서]만 보고 질문에 답할 수 있는지 판정하세요.
sufficient: 질문이 묻는 답(숫자·개수·이름·재질·이유·구성·그림 등)이 [문서]에 있으면 true. 주제만 비슷하고 답이 없거나, 다른 대상의 값만 있으면 false.
missing: false일 때 무엇이 없는지 한 줄. true면 빈 문자열.
JSON만 출력하세요."""
J3_RULES = """당신은 판정기입니다. 번호가 붙은 답변 문장마다 [문서]의 내용으로 뒷받침되는지 판정하세요.
supported: 문장의 사실·숫자·단위가 [문서]에 있으면 true(같은 뜻으로 바꿔 쓴 것은 true). [문서]에 없거나 다르면 false.
JSON만 출력하세요."""
FIG_Q = re.compile(r"그림|figure|도면|보여", re.I)
KEPT_LINE = re.compile(r"^\s*(출처\s*[:：]|!\[)")


def _chat(cfg, prompt, schema, predict):
    body = {"model": cfg["model"], "messages": [{"role": "user", "content": prompt}], "format": schema, "stream": False,
            "options": {"temperature": 0, "num_predict": predict}}
    for _ in range(2):
        r = urllib.request.Request(cfg["url"] + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try: return json.loads(json.loads(urllib.request.urlopen(r, timeout=600).read())["message"]["content"])
        except (ValueError, KeyError): pass
    return None


def _obj(props): return {"type": "object", "properties": props, "required": list(props)}


def _quoted(quote, chunk):
    """the copied evidence really is in the chunk: all its numbers, or >= 60% of its words (spaces / commas ignored)"""
    norm = lambda s: re.sub(r"[\s,]", "", s or "").lower()
    c = norm(chunk); toks = re.findall(r"[0-9]+(?:\.[0-9]+)?|[가-힣]{2,}|[A-Za-z]{2,}", quote or "")
    nums = [t for t in toks if t[0].isdigit()]; words = [t for t in toks if not t[0].isdigit()]
    if nums and all(norm(n) in c for n in nums): return True
    return bool(words) and sum(norm(w) in c for w in words) / len(words) >= 0.6


def relevant(cfg, q, chunks):
    """J1 -> [(chunk, keep, reason)]"""
    ids = [f"c{i}" for i in range(1, len(chunks) + 1)]
    one = _obj({"subject_match": {"type": "boolean"}, "has_answer": {"type": "boolean"}, "quote": {"type": "string"}, "relevant": {"type": "boolean"}})
    out = _chat(cfg, J1_RULES + f"\n\n질문: {q}\n\n" + "\n\n".join(f"[{i}]\n{c['content'][:CHUNK_CHARS]}" for i, c in zip(ids, chunks)), _obj({i: one for i in ids}), 900)
    res = []
    for i, c in zip(ids, chunks):
        j = (out or {}).get(i)
        if not j: res.append((c, True, "판정 없음"))
        elif FIG_Q.search(q) and ".png" not in c["content"]: res.append((c, False, "그림 질문인데 그림 없는 조각"))
        elif not j.get("relevant"): res.append((c, False, "관련 없음"))
        elif not _quoted(j.get("quote"), c["content"]): res.append((c, False, "옮겨 적은 근거가 조각에 없음"))
        else: res.append((c, True, "근거 있음"))
    return res


def sufficient(cfg, q, chunks):
    """J2 -> (bool, what is missing)"""
    if not chunks: return False, "근거로 남은 조각이 없음"
    out = _chat(cfg, J2_RULES + f"\n\n질문: {q}\n\n[문서]\n" + "\n\n".join(c["content"][:CHUNK_CHARS] for c in chunks),
                _obj({"sufficient": {"type": "boolean"}, "missing": {"type": "string"}}), 200)
    return (True, "판정 없음") if out is None else (bool(out["sufficient"]), out.get("missing", ""))


def sentences(answer):
    """the answer's own sentences; the '출처:' line and figure lines are not judged"""
    out = []
    for line in answer.split("\n"):
        if KEPT_LINE.match(line): continue
        body = re.split(r"\s*출처\s*[:：]", line)[0]
        out += [s.strip() for s in re.split(r"(?<=[다요][.])\s+|(?<=[a-z][.])\s+(?=[A-Z])", body) if len(s.strip()) > 1]
    return out


def supported(cfg, q, answer, chunks):
    """J3 -> [{"text", "supported"}]"""
    S = sentences(answer)
    if not S: return []
    ids = [f"s{i}" for i in range(1, len(S) + 1)]
    out = _chat(cfg, J3_RULES + f"\n\n질문: {q}\n\n답변 문장:\n" + "\n".join(f"[{i}] {s}" for i, s in zip(ids, S)) + "\n\n[문서]\n" + "\n\n".join(c["content"][:CHUNK_CHARS] for c in chunks),
                _obj({i: _obj({"supported": {"type": "boolean"}}) for i in ids}), 60 + 30 * len(ids))
    return [{"text": s, "supported": bool((out or {}).get(i, {"supported": True}).get("supported", True))} for i, s in zip(ids, S)]


def gather(cfg, q, chunks, candidates):
    """J1 -> J2, and once more over the next 4 candidates when the evidence is not enough. -> (chunks for the answer, enough, log)"""
    log = {"j1": [], "j2": [], "sec": {}}

    def step(name, fn, *a):
        t = time.time(); r = fn(cfg, q, *a); log["sec"][name] = round(log["sec"].get(name, 0) + time.time() - t, 1); return r

    def judge(batch):
        res = step("j1", relevant, batch)
        log["j1"] += [{"page": c["page"], "rank": c["rank"], "keep": k, "why": w} for c, k, w in res]
        return [c for c, k, _ in res if k]

    kept = judge(chunks)
    ok, missing = step("j2", sufficient, kept); log["j2"].append({"sufficient": ok, "missing": missing})
    more = candidates[len(chunks):len(chunks) + 4]
    if not ok and more:
        added = judge(more)
        if added:
            kept = (kept + added)[:4]
            ok, missing = step("j2", sufficient, kept); log["j2"].append({"sufficient": ok, "missing": missing})
    return kept, ok, log


def check_answer(cfg, q, answer, chunks, log):
    """J3: unsupported sentences are taken out of the answer; nothing supported left -> refusal. Figure requests are not judged
    (their sentences only point at the figure). -> (answer, refused)"""
    if FIG_Q.search(q): return answer, False
    t = time.time(); res = supported(cfg, q, answer, chunks); log["j3"] = res; log["sec"]["j3"] = round(time.time() - t, 1)
    bad = [x["text"] for x in res if not x["supported"]]
    if not bad: return answer, False
    if len(bad) == len(res): return "문서에서 찾을 수 없습니다.", True
    for s in bad: answer = answer.replace(s, "")
    return re.sub(r"\n{2,}", "\n", answer).strip(), False


import os as _os
if _os.environ.get("RAG_JUDGE", "gemma") != "gemma":   # 판정 모델(Laya/Kev)로 J1·J2·J3 교체: judge_dm.py
    from judge_dm import relevant, sufficient, supported
