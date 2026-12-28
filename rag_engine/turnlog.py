"""관리자 검증용 대화 기록: /ask 한 번 = 한 줄(jsonl, 이 PC에만 저장). 기록할 때 자동 경고를 함께 붙인다.
경고는 '틀렸다'는 뜻이 아니라 사람이 먼저 볼 턴을 고르는 표시다.
  error        답을 만들다 오류                      (오류)
  ungrounded   답의 숫자가 검색된 조각에 없음          (경고: 지어낸 값일 수 있음)
  no_source    답했는데 근거 쪽이 없음                (경고)
  low_search   1위 조각의 리랭커 점수가 낮음            (경고: 검색이 엉뚱했을 수 있음)
  slow         20초 넘게 걸림                        (경고)
  off_topic    물은 항목(용량·재질·직경 …)이 답에 없음   (경고: 다른 것을 답했을 수 있음)
  ask_again    같은 대화에서 되물음이 두 번 연속        (경고: 사용자가 막힘)
  refused      '찾을 수 없습니다'                    (확인: 잘못된 거절일 수 있음)
  rewritten    후속 질문을 바꿔서 답함                 (확인: 바뀐 질문이 맞는지)
피드백(👎 / 근거 틀림)은 읽을 때 turn_id로 붙인다.
한 턴의 전체 흐름도 남긴다: 바뀐 질문·검색용 질문, 후보 20개(순위·점수), 답변 모델에 준 조각 전체, LLM 원래 답, 후처리 단계별 답, 단계별 시간, 토큰 수."""
import datetime, json, os, re, secrets

LEVEL = {"off_topic": "경고", "error": "오류", "ungrounded": "경고", "no_source": "경고", "low_search": "경고", "slow": "경고", "ask_again": "경고",
         "refused": "확인", "rewritten": "확인", "down": "경고", "bad_source": "경고"}
LABEL = {"off_topic": "물은 항목이 답에 없음", "error": "오류", "ungrounded": "근거 없는 숫자", "no_source": "근거 쪽 없음", "low_search": "검색 점수 낮음", "slow": "느림(20초+)",
         "ask_again": "되물음 반복", "refused": "거절", "rewritten": "질문 바꿈", "down": "사용자 👎", "bad_source": "사용자: 근거 틀림"}
LOW_RERANK, SLOW_SEC = 0.2, 20
NUM = re.compile(r"\d+(?:[.,]\d+)*")
sq = lambda s: re.sub(r"[\s,]", "", s or "")


def _numbers(answer, question):
    body = re.split(r"출처\s*[:：]", re.sub(r"!\[[^\]]*\]\([^)]*\)", "", answer))[0]
    asked = {sq(n) for n in NUM.findall(question)}
    return [n for n in dict.fromkeys(sq(x) for x in NUM.findall(body)) if n not in asked and not re.fullmatch(r"[0-9]", n)]


def _asked_attrs(question):
    """attribute words the question asks about (용량, 재질, 직경 …), not '몇 / 얼마'"""
    import clarify, followup
    clarify.missing_subject("")
    return {t.form for t in clarify._kiwi.tokenize(question) if t.tag.startswith("NN") and t.form in clarify.ATTR and t.form not in followup.GENERIC}


def flags(rec, chunks, prev=None):
    f = []
    if rec.get("error"): return ["error"]
    if rec.get("asked_back"):
        return ["ask_again"] if prev and prev.get("asked_back") else []
    if rec.get("refused"): f.append("refused")
    else:
        text = sq(" ".join(c.get("content", "") for c in chunks))
        miss = [n for n in _numbers(rec["answer"], rec["question"]) if n not in text]
        if miss: f.append("ungrounded"); rec["missing_numbers"] = miss
        if not rec.get("cited"): f.append("no_source")
        A = _asked_attrs(rec["question"]); body = sq(rec["answer"])
        if A and not any(a in body for a in A): f.append("off_topic"); rec["asked_attrs"] = sorted(A)
    if chunks and (chunks[0].get("rerank") or 0) < LOW_RERANK and not rec.get("refused"): f.append("low_search")
    if (rec.get("sec") or 0) > SLOW_SEC: f.append("slow")
    if rec.get("resolved_by"): f.append("rewritten")
    return f


class TurnLog:
    def __init__(self, path):
        self.path = path; os.makedirs(os.path.dirname(path), exist_ok=True)
        self.marks = os.path.join(os.path.dirname(path), "turn_marks.jsonl")
        self.last = {}                                    # session -> previous record (for ask_again)

    def write(self, session, turn, asked, r=None, error=None, sec=None):
        rec = {"id": datetime.datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(2), "time": datetime.datetime.now().isoformat(timespec="seconds"),
               "session": session or "-", "turn": turn, "asked": asked}
        chunks = []
        if r:
            chunks = r.get("chunks") or []
            rec.update({"question": r["question"], "resolved_by": r.get("resolved_by", ""), "answer": r["answer"], "refused": r.get("refused", False),
                        "asked_back": r.get("asked_back", False), "cited": r.get("cited", []), "sec": r.get("sec"), "search_ms": r.get("search_ms"),
                        "jev": r.get("jev"), "query": r.get("query"), "model": r.get("model"), "prompt_file": r.get("prompt_file"), "prompt_tokens": r.get("prompt_tokens"), "gen_tokens": r.get("gen_tokens"),
                        "steps": r.get("steps"), "stages": r.get("stages"), "raw": r.get("raw"),
                        "chunks": [{"rank": c.get("rank"), "page": c.get("page"), "rerank": c.get("rerank"), "dense_rank": c.get("dense_rank"), "sparse_rank": c.get("sparse_rank"), "content": c.get("content") or ""} for c in chunks],
                        "candidates": [{"rank": c.get("rank"), "page": c.get("page"), "rerank": c.get("rerank"), "dense_rank": c.get("dense_rank"), "sparse_rank": c.get("sparse_rank"), "head": (c.get("content") or "")[:80]} for c in (r.get("candidates") or [])]})
        else: rec.update({"question": asked, "answer": "", "error": error, "sec": sec})
        rec["flags"] = flags(rec, chunks, self.last.get(session))
        self.last[session] = rec
        with open(self.path, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec["id"]

    def read(self, feedback_path, limit=1000):
        rows = [json.loads(l) for l in open(self.path, encoding="utf-8") if l.strip()] if os.path.exists(self.path) else []
        fb = {}
        if os.path.exists(feedback_path):
            for l in open(feedback_path, encoding="utf-8"):
                if l.strip():
                    x = json.loads(l)
                    if x.get("turn_id"): fb[x["turn_id"]] = x            # the latest click wins
        mk = {}
        if os.path.exists(self.marks):
            for l in open(self.marks, encoding="utf-8"):
                if l.strip(): x = json.loads(l); mk[x["id"]] = x
        for r in rows:
            f = fb.get(r["id"])
            if f:
                r["feedback"] = {"rating": f.get("rating"), "grounded": f.get("grounded")}
                if f.get("rating") == "down" and "down" not in r["flags"]: r["flags"].append("down")
                if f.get("grounded") == "no" and "bad_source" not in r["flags"]: r["flags"].append("bad_source")
            if r["id"] in mk: r["mark"] = mk[r["id"]]
        return rows[-limit:][::-1]

    def mark(self, rid, status, note=""):
        with open(self.marks, "a", encoding="utf-8") as f:
            f.write(json.dumps({"id": rid, "status": status, "note": note, "time": datetime.datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False) + "\n")
