"""Tiny Dify console API helper: from dify_api import call. env DIFY_EMAIL / DIFY_PASSWORD."""
import base64, http.cookiejar, json, os, time, urllib.request
BASE = "http://localhost:8080/console/api"
jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
def call(m, p, b=None, tries=3):
    for i in range(tries):
        try:
            csrf = next((c.value for c in jar if "csrf" in c.name), "")
            r = urllib.request.Request(BASE + p, method=m, data=None if b is None else json.dumps(b).encode(), headers={"Content-Type": "application/json", "X-CSRF-Token": csrf})
            raw = op.open(r, timeout=180).read(); return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{m} {p} -> HTTP {e.code}: {e.read().decode('utf-8','replace')[:400]}")
        except Exception:
            if i == tries - 1: raise
            time.sleep(3)
call("POST", "/login", {"email": os.environ["DIFY_EMAIL"], "password": base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode(), "language": "ko-KR", "remember_me": True})
