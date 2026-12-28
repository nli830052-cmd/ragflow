"""Minimal read-only SQLite viewer served on 127.0.0.1:8100 (tables list, schema, first rows). Only for taking screenshots of data/cache/pipeline.sqlite.
Usage: python -X utf8 scripts/db_viewer.py   ->  http://127.0.0.1:8100/  (/t/<table>)"""
import html, json, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote

DB = r"C:\lyn\dify-lab\data\cache\pipeline.sqlite"
CSS = """body{font-family:'Malgun Gothic',sans-serif;margin:0;background:#f4f5f7;color:#222;font-size:14px}.top{background:#2b2b2b;color:#fff;padding:8px 14px;font-weight:bold}
.wrap{display:flex}.side{width:230px;background:#fff;border-right:1px solid #ccc;min-height:92vh;padding:8px}.side a{display:block;padding:5px 8px;color:#123;text-decoration:none;border-radius:4px}.side a.on{background:#dfe6f3;font-weight:bold}
.main{padding:12px 16px;flex:1;overflow:auto}table{border-collapse:collapse;background:#fff;font-size:13px}th{background:#dfe6f3;padding:4px 8px;border:1px solid #9ab;text-align:left}td{padding:3px 8px;border:1px solid #ccd;max-width:420px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sch{background:#fff;border:1px solid #ccd;padding:6px 10px;font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;margin:8px 0}.small{color:#666;font-size:12px}h3{margin:6px 0}"""


def page(table=None):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    table = table or tabs[0]
    side = "".join(f'<a class="{"on" if t == table else ""}" href="/t/{t}">{t} <span class="small">({c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]}행)</span></a>' for t in tabs)
    schema = c.execute("SELECT sql FROM sqlite_master WHERE name=?", (table,)).fetchone()[0]
    cur = c.execute(f"SELECT * FROM {table} LIMIT 14"); cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    def fmt(v):
        s = str(v)
        if len(s) > 60: s = s[:60] + "…"
        return html.escape(s)
    body = "<table><tr>" + "".join(f"<th>{html.escape(x)}</th>" for x in cols) + "</tr>" + "".join("<tr>" + "".join(f"<td>{fmt(v)}</td>" for v in r) + "</tr>" for r in rows) + "</table>"
    return (f"<!doctype html><meta charset=utf-8><title>pipeline.sqlite</title><style>{CSS}</style><div class=top>SQLite 뷰어 (읽기 전용) — {DB}</div>"
            f"<div class=wrap><div class=side><div class=small>테이블</div>{side}</div><div class=main><h3>{table}</h3><div class=small>스키마</div><div class=sch>{html.escape(schema)}</div>"
            f"<div class=small>앞의 {len(rows)}행</div>{body}</div></div>")


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        t = unquote(self.path[3:]) if self.path.startswith("/t/") else None
        try: out = page(t).encode("utf-8"); code = 200
        except Exception as e: out = f"error: {e}".encode(); code = 500
        self.send_response(code); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass


HTTPServer(("127.0.0.1", 8100), H).serve_forever()
