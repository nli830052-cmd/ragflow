"""HTTP API + browser UI of the own RAG engine (127.0.0.1 only). Nothing needs the internet.
  GET  /                       chat UI (대화 · 관리자 1~20위 · 피드백 기록)
  GET  /health                 services reachable?
  POST /search {"q": "..."}    reranked candidates (top 20) + the 4 chunks given to the LLM
  POST /ask    {"q": "...", "jev": false}    answer + chunks + timing (+ judgments)
  GET  /admin                  관리자 검증 대시보드 (대화 기록 + 자동 경고)   GET /admin/turns   POST /admin/mark
  POST /feedback               👍/👎 and 근거 맞음/틀림 -> appended to the feedback file (jsonl)
  GET  /feedback               latest feedback entries
  /live/*                      upload · inbox watching · documents list · ask with sources (see live.py)
  GET  /page_img/p047.jpg      original scanned page      GET /figs/p046_0.png   cut-out figure
Run: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py rag_engine/api.py"""
import datetime, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from engine import Engine, CFG, HERE
from turnlog import TurnLog, LABEL, LEVEL

app = FastAPI(title="hansu RAG engine")
E = Engine()
UI = CFG["ui"]
os.makedirs(os.path.dirname(UI["feedback"]), exist_ok=True)
TL = TurnLog(os.path.join(os.path.dirname(UI["feedback"]), "turns.jsonl"))
import library as LIB
LIB.books(CFG.get("library"))
import live
live.mount(app, CFG)                                  # /live/*: upload, inbox watching, incremental analysis (see live.py)
for _b in LIB.books():                        # 책별 그림 (1권 2부: /figs/b12/p046_0.png); 1권 1부는 아래 /figs 그대로
    if _b["img_prefix"]: app.mount("/figs/" + _b["img_prefix"].strip("/"), StaticFiles(directory=_b["figures"]), name="figs_" + _b["book"])
app.mount("/figs", StaticFiles(directory=UI["figures"]), name="figs")


@app.get("/page_img/p{n}.jpg")
def page_img(n: int):
    """원본 쪽 이미지: 엔진 쪽 번호(1047 = 1권 2부 47쪽)로 책을 찾아 보낸다"""
    f = LIB.page_file(n) if LIB.books() else os.path.join(UI["page_img"], f"p{n:03d}.jpg")
    if not f or not os.path.exists(f): raise HTTPException(404, "no page")
    return FileResponse(f)


@app.get("/library")
def library():
    """책 목록 (화면의 쪽 이름·앞뒤 넘기기용)"""
    return [{"book": b["book"], "base": b["base"], "label": b["label"], "name": b.get("name", b["title"]), "title": b["title"], "pages": len(os.listdir(b["page_img"]))} for b in LIB.books()]


class Q(BaseModel):
    q: str
    jev: bool = False                   # judgment layer on (judge.py)
    history: List[dict] = []            # last turns from the screen: [{q, a, asked_back}] (followup.py)
    session: str = ""                   # conversation id from the screen (admin log)
    turn: int = 0
    books: List[int] = []               # 찾을 책: 책 시작 쪽 번호(/library의 base), 빈 목록 = 전체


class FB(BaseModel):
    question: str
    answer: str = ""
    pages: List[int] = []
    rating: Optional[str] = None        # up | down
    grounded: Optional[str] = None      # yes | no  (is the cited source page really the basis?)
    comment: str = ""
    turn_id: str = ""


class Mark(BaseModel):
    id: str
    status: str                         # 확인함 | 문제 | 시험 질문으로
    note: str = ""


@app.on_event("startup")
def warm_up():
    """the first question after a restart took ~30 s (LLM load 22 s, Kiwi / OCR line positions ~10 s): ask one question in the background, not logged"""
    import threading
    threading.Thread(target=lambda: E.ask("RCP 몇 단이야?"), daemon=True).start()


@app.get("/")
def index(): return FileResponse(os.path.join(HERE, "ui", "index.html"))


@app.get("/health")
def health():
    st = {}
    for name, url in [("qdrant", CFG["qdrant"]["url"] + "/healthz"), ("embed", CFG["embed"]["url"] + "/health"), ("rerank", CFG["rerank"]["url"] + "/health"), ("llm", CFG["llm"]["url"] + "/api/version")]:
        try: urllib.request.urlopen(url, timeout=3); st[name] = "ok"
        except Exception as e: st[name] = f"down: {e}"
    st["collection"] = E.col; st["model"] = CFG["llm"]["model"]; st["search"] = CFG["search"]
    return st


@app.post("/search")
def search(b: Q): return E.search(b.q, books=b.books or None)


@app.post("/ask")
def ask(b: Q):
    t0 = time.time()
    try: r = E.ask(b.q, b.jev, b.history, books=b.books or None)
    except Exception as e:
        TL.write(b.session, b.turn, b.q, error=f"{type(e).__name__}: {e}", sec=round(time.time() - t0, 1))
        raise HTTPException(500, f"{type(e).__name__}: {e}")
    r["answer_raw"] = r["answer"]; r["answer"] = LIB.display(r["answer"])      # '문서 1047쪽' -> '1권 2부 47쪽' (화면용; 시험은 엔진 답을 그대로 씀)
    r["turn_id"] = TL.write(b.session, b.turn, b.q, r)
    return r


@app.get("/admin")
def admin(): return FileResponse(os.path.join(HERE, "ui", "admin.html"))


@app.get("/admin/turns")
def admin_turns(limit: int = 1000): return {"turns": TL.read(UI["feedback"], limit), "labels": LABEL, "levels": LEVEL}


@app.post("/admin/mark")
def admin_mark(m: Mark): TL.mark(m.id, m.status, m.note); return {"saved": True}


@app.post("/feedback")
def feedback(b: FB):
    rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **b.dict()}
    with open(UI["feedback"], "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"saved": True}


@app.get("/feedback")
def feedback_list(limit: int = 100):
    if not os.path.exists(UI["feedback"]): return []
    rows, seen, out = [json.loads(l) for l in open(UI["feedback"], encoding="utf-8") if l.strip()], set(), []
    for r in reversed(rows):                      # one line per answer: the latest click wins (each click appends a record)
        k = (r["question"], r["answer"])
        if k not in seen: seen.add(k); out.append(r)
    return out[:limit]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=CFG["api"]["host"], port=CFG["api"]["port"], log_level="warning")
