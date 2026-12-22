"""판정 모델(Jev 방식, 예/아니오 확률) 어댑터: Laya / Kev 서버의 /v1/systemone(noul)로 judge.py의 J1·J2·J3를 대신한다.
환경변수 RAG_JUDGE=laya|kev, RAG_JUDGE_URL(기본: laya 8201, kev 8202), RAG_J1/RAG_J2/RAG_J3(기준 확률, 기본 0.5 / 0.5 / 0.5)."""
import json, os, re, urllib.request

BACKEND = os.environ.get("RAG_JUDGE", "laya")
URL = os.environ.get("RAG_JUDGE_URL", {"laya": "http://127.0.0.1:8201", "kev": "http://127.0.0.1:8202"}[BACKEND])
T1, T2, T3 = (float(os.environ.get(k, "0.5")) for k in ("RAG_J1", "RAG_J2", "RAG_J3"))
CHUNK_CHARS = 1500
Q1 = "이 문서 조각에 질문이 묻는 답(숫자·이름·이유·구성 등)이 직접 적혀 있는가? 주제만 비슷하고 답이 없거나 다른 대상의 내용이면 아니오."
Q2 = "아래 문서만 읽고 질문에 답할 수 있는가? 답이 없거나 다른 대상의 값만 있으면 아니오."
Q3 = "답변 문장의 사실·숫자·단위가 문서에 있는 내용인가? 문서에 없거나 다르면 아니오."
USE = os.environ.get("RAG_JUDGE_USE", "j1,j2,j3").split(",")   # 쓸 판정만 골라 붙임 (예: j3)
LOG = []   # (kind, probability) of every decision, for the report


def noul(state, instructions, model="kev-latest"):
    body = {"state": state, "questions": {"q": {"type": "noul", "instructions": instructions}}}
    if BACKEND == "kev": body["model"] = model
    r = urllib.request.Request(URL + "/v1/systemone", data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "application/json"})
    a = json.loads(urllib.request.urlopen(r, timeout=300).read())["answers"]["q"]
    return float(a["noul"])


def relevant(cfg, q, chunks):
    import judge as JG
    if "j1" not in USE: return [(c, True, "판정 안 함") for c in chunks]
    res = []
    for c in chunks:
        if JG.FIG_Q.search(q) and ".png" not in c["content"]: res.append((c, False, "그림 질문인데 그림 없는 조각")); continue
        p = noul(f"질문: {q}\n\n문서 조각:\n{c['content'][:CHUNK_CHARS]}", Q1); LOG.append(("j1", p))
        res.append((c, p >= T1, f"근거 확률 {p:.2f}"))
    return res


def sufficient(cfg, q, chunks):
    if not chunks: return False, "근거로 남은 조각이 없음"
    if "j2" not in USE: return True, "판정 안 함"
    p = noul(f"질문: {q}\n\n[문서]\n" + "\n\n".join(c["content"][:CHUNK_CHARS] for c in chunks), Q2); LOG.append(("j2", p))
    return p >= T2, f"충분 확률 {p:.2f}"


def supported(cfg, q, answer, chunks):
    import judge as JG
    doc = "\n\n".join(c["content"][:CHUNK_CHARS] for c in chunks); out = []
    for s in JG.sentences(answer):
        p = noul(f"[문서]\n{doc}\n\n답변 문장: {s}", Q3); LOG.append(("j3", p))
        out.append({"text": s, "supported": p >= T3, "p": round(p, 3)})
    return out
