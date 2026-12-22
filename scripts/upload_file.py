"""Upload a local file to Dify (datasets source) and print its upload id. Usage: python -X utf8 scripts/upload_file.py PATH  (env DIFY_EMAIL, DIFY_PASSWORD)"""
import base64, http.cookiejar, json, os, sys, urllib.request, uuid
BASE = "http://localhost:8080/console/api"
jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
def csrf(): return next((c.value for c in jar if "csrf" in c.name), "")
r = urllib.request.Request(BASE + "/login", method="POST", data=json.dumps({"email": os.environ["DIFY_EMAIL"], "password": base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode(), "language": "ko-KR", "remember_me": True}).encode(), headers={"Content-Type": "application/json"})
op.open(r, timeout=60)
path = sys.argv[1]; name = os.path.basename(path); data = open(path, "rb").read(); b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: text/plain\r\n\r\n").encode("utf-8") + data + f"\r\n--{b}--\r\n".encode()
req = urllib.request.Request(BASE + "/files/upload?source=datasets", method="POST", data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}", "X-CSRF-Token": csrf()})
print(json.load(op.open(req, timeout=120))["id"])
