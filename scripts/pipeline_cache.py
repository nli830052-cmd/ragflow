"""Page-content cache + document registry (SQLite).
Cache key = (hash of the page's rendered pixels, step, version).  The same scanned page is reused even when it sits in another file
(e.g. a copy of the PDF with only the cover edited), as long as the step version is the same.
DB file: C:\\lyn\\dify-lab\\data\\cache\\pipeline.sqlite
 documents(doc_id, sha256, filename, path, pages, size_mb, registered_at)      one row per distinct file
 doc_pages(doc_id, page, page_hash)                                           which content hash each page of each file has
 page_cache(page_hash, step, version, params, result, sec, created_at)         step results, UNIQUE(page_hash, step, version)"""
import hashlib, json, os, sqlite3, time

DB = r"C:\lyn\dify-lab\data\cache\pipeline.sqlite"
os.makedirs(os.path.dirname(DB), exist_ok=True)


def conn():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS documents(doc_id INTEGER PRIMARY KEY AUTOINCREMENT, sha256 TEXT UNIQUE, filename TEXT, path TEXT, pages INTEGER, size_mb REAL, registered_at TEXT);
    CREATE TABLE IF NOT EXISTS doc_pages(doc_id INTEGER, page INTEGER, page_hash TEXT, PRIMARY KEY(doc_id, page));
    CREATE TABLE IF NOT EXISTS page_cache(page_hash TEXT, step TEXT, version TEXT, params TEXT, result TEXT, sec REAL, created_at TEXT, UNIQUE(page_hash, step, version));
    CREATE INDEX IF NOT EXISTS ix_dp ON doc_pages(page_hash);""")
    return c


def sha256_file(path, block=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b: break
            h.update(b)
    return h.hexdigest()


def page_hash(pg):
    import fitz
    pix = pg.get_pixmap(dpi=72, colorspace=fitz.csGRAY)
    return hashlib.sha256(pix.samples).hexdigest()[:32]


def register_pdf(path):
    """Registers the file and the content hash of every page. Returns (doc_id, sha256, is_new, {page: page_hash})."""
    import fitz
    sha = sha256_file(path); c = conn(); pdf = fitz.open(path)
    row = c.execute("SELECT doc_id FROM documents WHERE sha256=?", (sha,)).fetchone()
    is_new = row is None
    if is_new:
        c.execute("INSERT INTO documents(sha256,filename,path,pages,size_mb,registered_at) VALUES(?,?,?,?,?,?)",
                  (sha, os.path.basename(path), path, len(pdf), round(os.path.getsize(path) / 2 ** 20, 1), time.strftime("%Y-%m-%d %H:%M:%S")))
        c.commit(); row = c.execute("SELECT doc_id FROM documents WHERE sha256=?", (sha,)).fetchone()
    doc_id = row[0]
    have = dict(c.execute("SELECT page, page_hash FROM doc_pages WHERE doc_id=?", (doc_id,)).fetchall())
    for i in range(len(pdf)):
        if i + 1 not in have:
            have[i + 1] = page_hash(pdf[i]); c.execute("INSERT OR REPLACE INTO doc_pages VALUES(?,?,?)", (doc_id, i + 1, have[i + 1]))
    c.commit()
    return doc_id, sha, is_new, have


def get(phash, step, version):
    r = conn().execute("SELECT result FROM page_cache WHERE page_hash=? AND step=? AND version=?", (phash, step, version)).fetchone()
    return json.loads(r[0]) if r else None


def put(phash, step, version, result, sec=0.0, params=None):
    c = conn()
    c.execute("INSERT OR REPLACE INTO page_cache VALUES(?,?,?,?,?,?,?)",
              (phash, step, version, json.dumps(params or {}, ensure_ascii=False), json.dumps(result, ensure_ascii=False), round(sec, 2), time.strftime("%Y-%m-%d %H:%M:%S")))
    c.commit()


def stats():
    c = conn(); out = []
    for d in c.execute("SELECT doc_id, filename, pages, size_mb FROM documents ORDER BY doc_id").fetchall():
        steps = c.execute("""SELECT pc.step, pc.version, COUNT(DISTINCT dp.page), ROUND(SUM(pc.sec)/60.0,1)
                             FROM doc_pages dp JOIN page_cache pc ON pc.page_hash=dp.page_hash WHERE dp.doc_id=? GROUP BY pc.step, pc.version""", (d[0],)).fetchall()
        out.append({"doc_id": d[0], "filename": d[1], "pages": d[2], "size_mb": d[3], "steps": [{"step": s, "version": v, "pages_with_result": n, "minutes_spent_on_these_pages": m} for s, v, n, m in steps]})
    return out


if __name__ == "__main__":
    print(json.dumps(stats(), ensure_ascii=False, indent=1))
