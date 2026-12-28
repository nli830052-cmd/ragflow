"""Incremental indexing: a folder of documents -> Parsed Mirror -> vector collection, touching only what changed.

manifest.json (next to the mirrors) keeps, per file path: sha256, doc_id, doc_no, units, status.
  new path / changed hash  -> (old points of that doc are deleted) -> parse -> embed -> upsert
  path gone                -> its points are deleted, entry marked removed
  same hash under another path -> not indexed again, entry marked duplicate_of
  parse failure            -> entry marked failed with the reason, the rest of the folder still runs
doc_no is assigned once and never reused, so '[문서 N쪽]' citations stay stable across re-syncs.

Usage: python -X utf8 rag_engine/ingest/sync.py <folder> [--col NAME] [--state DIR] [--watch]
"""
import json, os, subprocess, sys, time, uuid

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import engine as EN
import mirror as MI
import layout as LY
from qdrant_client import models as M

DEFAULT_AVGDL = 60.0
OCR_PY = os.environ.get("RAG_OCR_PYTHON", r"C:\lyn\dify-lab\.venv-ocr\Scripts\python.exe")
OCR_RUN = os.path.join(HERE, "ocr_run.py")
OCR_TIMEOUT_PER_PAGE = 30


def _pid(chunk_id): return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


class Library:
    def __init__(self, folder, collection="library_live", state_dir=None):
        self.folder = os.path.abspath(folder); self.col = collection
        self.state = state_dir or os.path.join(self.folder, ".rag_state"); os.makedirs(os.path.join(self.state, "mirror"), exist_ok=True)
        self.mf_path = os.path.join(self.state, "manifest.json")
        self.mf = json.load(open(self.mf_path, encoding="utf-8")) if os.path.exists(self.mf_path) else {"next_doc_no": 1, "avgdl": None, "files": {}}
        self.E = EN.Engine(collection=collection)

    # ---- storage ----
    def _save(self):
        tmp = self.mf_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(self.mf, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.mf_path)

    def _ensure_collection(self):
        qc = self.E.qc
        if qc.collection_exists(self.col): return
        qc.create_collection(self.col, vectors_config={"dense": M.VectorParams(size=EN.CFG["embed"]["dim"], distance=M.Distance.COSINE)},
                             sparse_vectors_config={"bm25": M.SparseVectorParams(modifier=M.Modifier.IDF)})
        qc.create_payload_index(self.col, "doc_id", M.PayloadSchemaType.KEYWORD)

    def _delete_doc(self, doc_id):
        if self.E.qc.collection_exists(self.col):
            self.E.qc.delete(self.col, points_selector=M.FilterSelector(filter=M.Filter(must=[M.FieldCondition(key="doc_id", match=M.MatchValue(value=doc_id))])), wait=True)

    def _index_rows(self, rows):
        self._ensure_collection()
        toks = [EN.tokens(r["content"]) for r in rows]
        if self.mf["avgdl"] is None: self.mf["avgdl"] = (sum(map(len, toks)) / len(toks)) if toks else DEFAULT_AVGDL
        vecs = EN.embed([r["content"] for r in rows]); pts = []
        for r, t, v in zip(rows, toks, vecs):
            pts.append(M.PointStruct(id=_pid(r["id"]), vector={"dense": v, "bm25": EN.doc_sparse(t, self.mf["avgdl"])},
                                     payload={"chunk_id": r["id"], "position": 0, "page": r["page"], "content": r["content"], "doc": r["doc"], "doc_id": r["doc_id"], "kind": r.get("kind"),
                                              "chapter": None, "section": None, "heading": None, "user_id": None, "grade": None}))
        for i in range(0, len(pts), 64): self.E.qc.upsert(self.col, pts[i:i + 64], wait=True)

    # ---- scan ----
    def _files(self):
        out = {}
        for root, dirs, names in os.walk(self.folder):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for n in names:
                if n.startswith(("~$", ".")) or os.path.splitext(n)[1].lower() not in MI.EXT: continue
                out[os.path.relpath(os.path.join(root, n), self.folder).replace("\\", "/")] = os.path.join(root, n)
        return out

    def sync(self):
        """returns counts: added, changed, removed, duplicate, failed, unchanged, ocr_pending (units waiting for OCR)"""
        t0 = time.time(); files = self._files(); F = self.mf["files"]; res = {"added": 0, "changed": 0, "removed": 0, "duplicate": 0, "failed": 0, "unchanged": 0, "ocr_pending": 0}
        for rel in [r for r, e in F.items() if r not in files and e["status"] != "removed"]:
            e = F[rel]; others = [r2 for r2, e2 in F.items() if r2 != rel and r2 in files and e2.get("doc_id") == e.get("doc_id") and e2["status"] in ("indexed", "duplicate")]
            if e["status"] == "indexed":
                if others:                                                   # a copy of the same content stays: it becomes the indexed entry, nothing is re-embedded
                    keep = others[0]; F[keep] = dict(e, size=F[keep].get("size"), mtime=F[keep].get("mtime"), status="indexed")
                    for r2 in others[1:]: F[r2]["duplicate_of"] = keep
                else: self._delete_doc(e["doc_id"])
            F[rel] = {"status": "removed", "sha256": e.get("sha256"), "doc_id": e.get("doc_id"), "doc_no": e.get("doc_no")}; res["removed"] += 1
        for rel, path in sorted(files.items()):
            e = F.get(rel); size = os.path.getsize(path); mt = os.path.getmtime(path)
            if e and e["status"] in ("indexed", "duplicate", "failed") and e.get("size") == size and e.get("mtime") == mt: res["unchanged"] += 1; continue       # cheap check first, hash only when size/time moved
            try: digest = MI.sha256(path)
            except OSError as ex: F[rel] = {"status": "failed", "error": str(ex)[:200]}; res["failed"] += 1; continue
            if e and e["sha256"] == digest and e["status"] in ("indexed", "duplicate"): e["size"], e["mtime"] = size, mt; res["unchanged"] += 1; continue
            twin = next((r2 for r2, e2 in F.items() if r2 != rel and e2.get("sha256") == digest and e2["status"] == "indexed" and r2 in files), None)
            if twin:
                if e and e.get("status") == "indexed": self._delete_doc(e["doc_id"])
                F[rel] = {"status": "duplicate", "sha256": digest, "duplicate_of": twin, "size": size, "mtime": mt, "doc_id": F[twin]["doc_id"]}; res["duplicate"] += 1; continue
            try:
                m = MI.build(path)
                ocr_error = None
                if m["ocr_pending"]:
                    try: m = self._ocr_fill(m, path)
                    except Exception as ex: ocr_error = f"{type(ex).__name__}: {str(ex)[:160]}"            # the text pages stay searchable; the scanned ones stay pending
                if e and e.get("doc_id"): self._delete_doc(e["doc_id"])
                doc_no = e["doc_no"] if e and e.get("doc_no") else self.mf["next_doc_no"]
                if not (e and e.get("doc_no")): self.mf["next_doc_no"] += 1
                rows = MI.to_chunks(m, doc_no, key=os.path.splitext(os.path.basename(path))[0])
                if rows: self._index_rows(rows)
                MI.save(m, os.path.join(self.state, "mirror"))
                F[rel] = {"status": "indexed", "sha256": digest, "doc_id": m["doc_id"], "doc_no": doc_no, "format": m["format"], "units": len(m["units"]), "chunks": len(rows),
                          "ocr_pending": m["ocr_pending"], "ocr_error": ocr_error, "size": size, "mtime": mt, "indexed_at": time.strftime("%Y-%m-%d %H:%M:%S")}
                res["changed" if e and e.get("doc_id") else "added"] += 1
            except Exception as ex:
                F[rel] = {"status": "failed", "sha256": digest, "error": f"{type(ex).__name__}: {str(ex)[:160]}", "size": size, "mtime": mt, "doc_no": (e or {}).get("doc_no")}; res["failed"] += 1
            self._save()                                                      # after every document: a crash loses at most one
        res["ocr_pending"] = sum(len(e.get("ocr_pending") or []) for e in F.values() if e["status"] == "indexed")
        self._save(); res["sec"] = round(time.time() - t0, 1); return res

    def _ocr_fill(self, m, path):
        """scanned pages of a PDF: OCR in the GPU environment, then layout (page kind + reading order) turns the boxes into text. Pages that fail stay pending."""
        pend = list(m["ocr_pending"]); out = os.path.join(self.state, "ocr_tmp", m["doc_id"] + ".json")
        subprocess.run([OCR_PY, "-X", "utf8", OCR_RUN, path, out, ",".join(map(str, pend))], check=True, capture_output=True, timeout=120 + OCR_TIMEOUT_PER_PAGE * len(pend))
        data = json.load(open(out, encoding="utf-8")); os.remove(out)
        for u in m["units"]:
            pg = data.get(str(u["unit"]))
            if u["ocr_pending"] and pg is not None:
                kind, _ = LY.classify(pg); u["text"] = LY.reading_text(pg, kind).strip(); u["kind"] = kind; u["ocr_pending"] = False; u["source"]["ocr"] = True
        m["ocr_pending"] = [u["unit"] for u in m["units"] if u["ocr_pending"]]
        return m

    def status(self):
        F = self.mf["files"]; c = {}
        for e in F.values(): c[e["status"]] = c.get(e["status"], 0) + 1
        return {"files": c, "chunks": sum(e.get("chunks", 0) for e in F.values() if e["status"] == "indexed"), "failed": {r: e["error"] for r, e in F.items() if e["status"] == "failed"}}


def watch(lib, quiet=3.0, poll=2.0, run=None):
    """re-sync (run(), default lib.sync) after the folder has been quiet for `quiet` seconds (a copy in progress is not parsed half-written)"""
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    last = {"t": None}
    class H(FileSystemEventHandler):
        def on_any_event(self, ev):
            if not ev.is_directory and ".rag_state" not in ev.src_path: last["t"] = time.time()
    ob = Observer(); ob.schedule(H(), lib.folder, recursive=True); ob.start(); print("watching", lib.folder, flush=True)
    try:
        while True:
            time.sleep(poll)
            if last["t"] and time.time() - last["t"] >= quiet: last["t"] = None; print(time.strftime("%H:%M:%S"), (run or lib.sync)(), flush=True)
    finally: ob.stop(); ob.join()


if __name__ == "__main__":
    a = sys.argv[1:]; col = a[a.index("--col") + 1] if "--col" in a else "library_live"; st = a[a.index("--state") + 1] if "--state" in a else None
    lib = Library(a[0], col, st); print(lib.sync(), flush=True)
    if "--watch" in a: watch(lib)
