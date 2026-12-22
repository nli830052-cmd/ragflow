"""Live library API: upload / folder -> analysis (Parsed Mirror) -> searchable, with source pages. Mounted by api.py under /live.

  POST   /live/upload            multipart file  -> saved to the inbox folder, analysis starts in the background
  GET    /live/docs              every document with its state: 분석 중 / 검색 준비 완료 / 중복 / 실패 / OCR 대기, units, chunks
  DELETE /live/docs?path=REL     remove the file from the inbox and from the index
  POST   /live/sync              rescan the inbox now
  POST   /live/ask {"q": ...}    answer + sources [{file, unit, label, section, text}] (citations resolved to file and unit)
  GET    /live/source?file=&unit=        the parsed text of one unit
  GET    /live/page.png?file=&unit=      the original PDF page (PDF only)
The inbox folder is also watched: files copied into it are analysed after a short quiet period.
"""
import os, re, sys, threading, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "ingest"))
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

router = APIRouter(prefix="/live")
S = {"lib": None, "lock": threading.Lock(), "syncing": False, "last": None, "error": None}
LABEL = {"page": "쪽", "scan": "쪽", "slide": "슬라이드", "sheet": "시트 구간", "section": "절"}


class LiveQ(BaseModel):
    q: str
    jev: bool = False


def _run_sync():
    """one analysis pass at a time; a second request while one runs waits for it, then rescans (so nothing dropped in meanwhile is missed)"""
    with S["lock"]:
        S["syncing"] = True; S["error"] = None
        try: S["last"] = S["lib"].sync()
        except Exception as e: S["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        finally: S["syncing"] = False
    return S["last"]


def _bg(): threading.Thread(target=_run_sync, daemon=True).start()


def _entry_by_no(no):
    for rel, e in S["lib"].mf["files"].items():
        if e.get("doc_no") == no and e["status"] in ("indexed", "duplicate"): return rel, e
    return None, None


def _mirror(doc_id):
    p = os.path.join(S["lib"].state, "mirror", doc_id + ".json")
    if not os.path.exists(p): raise HTTPException(404, "mirror not found")
    return json.load(open(p, encoding="utf-8"))


def _resolve(page):
    """engine page number (doc_no * 1000 + unit) -> (file path, unit, kind label, section)"""
    rel, e = _entry_by_no(page // 1000)
    if not rel: return None
    m = _mirror(e["doc_id"]); u = next((x for x in m["units"] if x["unit"] == page % 1000), None)
    return {"file": rel, "unit": page % 1000, "label": LABEL.get(u["kind"] if u else "page", "쪽"), "kind": u["kind"] if u else None, "section": (u or {}).get("section", ""), "doc_id": e["doc_id"]}


def _state_of(e, rel):
    st = e["status"]
    if st == "indexed": return "OCR 대기" if e.get("ocr_pending") else "검색 준비 완료"
    return {"duplicate": "중복(같은 내용)", "failed": "실패", "removed": "삭제됨"}.get(st, st)


def _safe(rel):
    full = os.path.abspath(os.path.join(S["lib"].folder, rel))
    if os.path.commonpath([full, S["lib"].folder]) != S["lib"].folder: raise HTTPException(400, "path outside the inbox")
    return full


def _fix_name(n):
    """a client may send a Korean file name as cp949/UTF-8 bytes read as latin-1 ('ÀýÂ÷...'): turn it back when that yields Hangul"""
    if n and all(ord(c) < 256 for c in n) and any(ord(c) > 127 for c in n):
        for enc in ("utf-8", "cp949"):
            try:
                t = n.encode("latin-1").decode(enc)
                if re.search(r"[가-힣]", t): return t
            except Exception: continue
    return n


@router.post("/upload")
async def upload(file: UploadFile = File(...)):
    import mirror as MI
    name = os.path.basename(_fix_name(file.filename or "").replace("\\", "/")).strip()
    if not name or os.path.splitext(name)[1].lower() not in MI.EXT: raise HTTPException(400, "unsupported file type: " + os.path.splitext(name)[1])
    dest = _safe(name); tmp = dest + ".part"
    with open(tmp, "wb") as f:
        while True:
            b = await file.read(1 << 20)
            if not b: break
            f.write(b)
    os.replace(tmp, dest); _bg()
    return {"file": name, "status": "분석 중", "bytes": os.path.getsize(dest)}


@router.get("/docs")
def docs():
    F = S["lib"].mf["files"]
    rows = [{"path": rel, "status": _state_of(e, rel), "format": e.get("format"), "units": e.get("units"), "chunks": e.get("chunks"), "ocr_pending": len(e.get("ocr_pending") or []),
             "error": e.get("error"), "indexed_at": e.get("indexed_at"), "duplicate_of": e.get("duplicate_of")} for rel, e in sorted(F.items()) if e["status"] != "removed"]
    return {"syncing": S["syncing"], "last": S["last"], "error": S["error"], "count": len(rows), "docs": rows}


@router.delete("/docs")
def delete(path: str):
    full = _safe(path)
    if not os.path.isfile(full): raise HTTPException(404, "file not found")
    os.remove(full); _bg(); return {"removed": path, "status": "색인에서 제거 중"}


@router.post("/sync")
def sync_now(): _bg(); return {"status": "분석 중"}


@router.post("/ask")
def ask(b: LiveQ):
    t0 = time.time(); E = S["lib"].E
    try: r = E.ask(b.q, b.jev)
    except Exception as e: raise HTTPException(500, f"{type(e).__name__}: {e}")
    pages = [p for p in (r.get("cited") or []) if isinstance(p, int)] or [c["page"] for c in r.get("chunks", [])[:2] if c.get("page")]
    src = []
    for p in dict.fromkeys(pages):
        info = _resolve(p)
        if info: src.append({**info, "page": p})
    ans = r["answer"]
    for p in dict.fromkeys(re.findall(r"문서\s*(\d{4,})\s*쪽", ans)):
        info = _resolve(int(p))
        if info: ans = re.sub(rf"문서\s*{p}\s*쪽", f"{os.path.basename(info['file'])} {info['unit']}{info['label']}", ans)
    return {"answer": ans, "answer_raw": r["answer"], "refused": r.get("refused"), "sources": src, "sec": round(time.time() - t0, 1), "chunks": [{"page": c["page"], "rerank": c.get("rerank")} for c in r.get("chunks", [])]}


@router.get("/source")
def source(file: str, unit: int):
    rel = file.replace("\\", "/"); e = S["lib"].mf["files"].get(rel)
    if not e or e["status"] not in ("indexed", "duplicate"): raise HTTPException(404, "document not indexed")
    m = _mirror(e["doc_id"]); u = next((x for x in m["units"] if x["unit"] == unit), None)
    if not u: raise HTTPException(404, "unit not found")
    return {"file": rel, "format": m["format"], **u}


@router.get("/page.png")
def page_png(file: str, unit: int, dpi: int = 110):
    rel = file.replace("\\", "/"); e = S["lib"].mf["files"].get(rel)
    if not e or e.get("format") != "pdf": raise HTTPException(404, "not a PDF")
    import fitz
    doc = fitz.open(_safe(rel))
    if not 1 <= unit <= len(doc): raise HTTPException(404, "page out of range")
    return Response(doc[unit - 1].get_pixmap(dpi=min(max(dpi, 50), 200)).tobytes("png"), media_type="image/png")


def mount(app, cfg):
    """call once from api.py; the inbox is scanned at start and then watched"""
    from sync import Library, watch
    conf = dict(cfg.get("live") or {})
    conf["folder"] = os.environ.get("RAG_LIVE_FOLDER") or conf.get("folder"); conf["collection"] = os.environ.get("RAG_LIVE_COLLECTION") or conf.get("collection", "library_live")
    if not conf["folder"]: return
    folder = conf["folder"]; os.makedirs(folder, exist_ok=True)
    S["lib"] = Library(folder, conf["collection"], conf.get("state"))
    app.include_router(router); _bg()
    if conf.get("watch", True): threading.Thread(target=watch, args=(S["lib"],), kwargs={"run": _run_sync}, daemon=True).start()
