import base64, http.cookiejar, json, os, sys, time, urllib.request
BASE="http://localhost:8080/console/api"
jar=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
def call(m,p,b=None,tries=4):
    for i in range(tries):
        try:
            csrf=next((c.value for c in jar if "csrf" in c.name),"")
            r=urllib.request.Request(BASE+p,method=m,data=None if b is None else json.dumps(b).encode(),headers={"Content-Type":"application/json","X-CSRF-Token":csrf})
            return json.load(op.open(r,timeout=120))
        except (ConnectionResetError, urllib.error.URLError) as e:
            if i == tries - 1: raise
            time.sleep(3)
call("POST","/login",{"email":os.environ["DIFY_EMAIL"],"password":base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode(),"language":"ko-KR","remember_me":True})
ds=sys.argv[1]
d=call("GET",f"/datasets/{ds}")
print("name",d["name"],"| docs",d.get("document_count"),"| words",d.get("word_count"))
docs=call("GET",f"/datasets/{ds}/documents?page=1&limit=10")["data"]
for x in docs: print(x["name"],x["indexing_status"],"segments",x.get("segment_count",None) or x.get("word_count"), x.get("error"))
if len(sys.argv) > 2 and sys.argv[2] == "retry":
    ids = [x["id"] for x in docs if x["indexing_status"] == "error"]
    print("retry", ids, call("POST", f"/datasets/{ds}/retry", {"document_ids": ids}))
    for _ in range(60):
        time.sleep(5)
        st = call("GET", f"/datasets/{ds}/documents?page=1&limit=10")["data"][0]
        if st["indexing_status"] in ("completed", "error"): break
    print("after retry:", st["indexing_status"], "segments", st.get("segment_count"), (st.get("error") or "")[:200])
