import sys, json, re, time, urllib.request; sys.path.insert(0,"scripts")
import dify_api
from dify_api import call, op, BASE, jar
APP=open("data/hansu/figure_app_id").read().strip()
def ask(q):
    csrf=next((c.value for c in jar if "csrf" in c.name),"")
    body={"inputs":{},"query":q,"response_mode":"streaming","conversation_id":"","user":"tester"}
    r=urllib.request.Request(f"{BASE}/apps/{APP}/chat-messages",method="POST",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-CSRF-Token":csrf})
    t=time.time(); ans=""; res=None
    for line in op.open(r,timeout=600):
        line=line.decode("utf-8","replace").strip()
        if not line.startswith("data:"): continue
        try: ev=json.loads(line[5:])
        except Exception: continue
        if ev.get("event")=="message": ans+=ev.get("answer","")
        if ev.get("event")=="message_end": res=ev.get("metadata",{}).get("retriever_resources")
    return ans.strip(), time.time()-t, res
Q=sys.argv[1:] or ["스너버가 어떻게 생겼는지 그림으로 보여줘","증기발생기 구조도를 보여줘","제어봉 구동장치 그림 보여줘","원자로냉각재펌프의 정격 용량은 얼마야?"]
out=[]
for q in Q:
    a,s,res=ask(q); imgs=re.findall(r"!\[[^\]]*\]\((http[^)]+)\)",a)
    print("Q:",q,f"({s:.0f}s)"); print("A:",a[:600]); print("이미지 링크:",imgs,"| 검색출처 수:",len(res or []),"\n")
    out.append({"q":q,"answer":a,"images":imgs,"sec":round(s,1),"sources":[ (x.get("content") or "")[:80] for x in (res or [])]})
json.dump(out,open("data/hansu/figure_app_test.json","w"),ensure_ascii=False,indent=1)
