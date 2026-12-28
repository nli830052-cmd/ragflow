"""보고서 서버(포트 8777): report/ 폴더를 보여 주고, 검토 페이지의 체크를 data/review/<set>.json 에 저장한다.
Usage: python -X utf8 scripts/report_server.py"""
import http.server, json, os, re, functools
ROOT = r"C:\lyn\dify-lab\report"; DATA = r"C:\lyn\dify-lab\data\review"; os.makedirs(DATA, exist_ok=True)


class H(http.server.SimpleHTTPRequestHandler):
    def _name(self):
        m = re.fullmatch(r"/review-data/(\w+)", self.path); return m and os.path.join(DATA, m.group(1) + ".json")

    def do_GET(self):
        n = self._name()
        if n is None: return super().do_GET()
        b = open(n, "rb").read() if os.path.exists(n) else b"{}"
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        n = self._name()
        if n is None: self.send_response(404); self.end_headers(); return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))); json.loads(body)
        if os.path.exists(n): os.replace(n, n + ".bak")
        open(n, "wb").write(body); self.send_response(204); self.end_headers()


http.server.ThreadingHTTPServer(("127.0.0.1", 8777), functools.partial(H, directory=ROOT)).serve_forever()
