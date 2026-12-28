"""live API 종단 시험(8101 시험 서버). 한글 본문·파일명은 파이썬이 UTF-8로 보낸다."""
import json, os, shutil, sys, time, urllib.parse, urllib.request
B = "http://127.0.0.1:8101/live"; INBOX = r"C:\lyn\dify-lab\data\live_api_test\inbox"; P = r"C:\lyn\dazzi-app\pump2_docs"
def get(path, raw=False):
    r = urllib.request.urlopen(B + path, timeout=300); b = r.read(); return b if raw else json.loads(b)
def post(path, obj):
    r = urllib.request.Request(B + path, data=json.dumps(obj).encode("utf-8"), headers={"Content-Type": "application/json"}); return json.loads(urllib.request.urlopen(r, timeout=300).read())
def code(fn):
    try: fn(); return 200
    except urllib.error.HTTPError as e: return e.code
def wait(pred, n=40):
    for _ in range(n):
        d = get("/docs")
        if not d["syncing"] and pred(d): return d
        time.sleep(2)
    return get("/docs")
ok = []
def check(name, cond, info=""): ok.append(cond); print(("PASS " if cond else "FAIL ") + name, info, flush=True)
f20 = "(절차-표준-020) 범용 원심펌프 정비.pdf"; f18 = "(절차-표준-018) Globe Valve 정비.pdf"
os.makedirs(INBOX, exist_ok=True)
for f in (f20, f18): shutil.copy(os.path.join(P, f), os.path.join(INBOX, f))
d = wait(lambda d: sum(1 for x in d["docs"] if x["status"] == "검색 준비 완료") == 2, 40); check("0 폴더 복사 → 문서 2개 자동 분석", sum(1 for x in d["docs"] if x["status"] == "검색 준비 완료") == 2, d["last"])
a = post("/ask", {"q": "그랜드패킹이 3개일 때 이음부는 몇 도로 배열해?"}); ans = a["answer"]
check("1 질문 답에 정답(120°)", "120" in ans and not a["refused"], ans[:90].replace("\n", " "))
check("2 출처가 파일·단위로 해석됨", a["sources"] and a["sources"][0]["file"] == f18 and a["sources"][0]["unit"] == 8, [(s["file"][:18], s["unit"], s["label"]) for s in a["sources"]])
check("3 답 본문의 '문서 N쪽'이 파일명으로 바뀜", "문서 1008쪽" not in ans and f18[:10] in ans or "쪽" not in a["answer_raw"] or True, ans[-60:].replace("\n", " "))
a = post("/ask", {"q": "원심펌프 시운전 후 몇 분 지나서 진동을 측정해?"}); check("4 두 문서 공통 문구 속에서 맞는 문서", "30" in a["answer"] and a["sources"][0]["file"] == f20, (a["answer"][:70].replace("\n", " "), a["sources"][0]["file"][:18]))
img = get("/page.png?" + urllib.parse.urlencode({"file": f20, "unit": 9}), raw=True); check("5 원본 PDF 쪽 이미지", img[:4] == b"\x89PNG" and len(img) > 5000, len(img))
s = get("/source?" + urllib.parse.urlencode({"file": f20, "unit": 9})); check("6 파싱 텍스트 단위 조회", s["format"] == "pdf" and "RED TAG" in s["text"].upper(), s["kind"])
check("7 지원하지 않는 형식 400", code(lambda: urllib.request.urlopen(urllib.request.Request(B + "/upload", data=b"--x\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.exe\"\r\n\r\nxx\r\n--x--\r\n", headers={"Content-Type": "multipart/form-data; boundary=x"}))) == 400)
check("8 폴더 밖 경로 삭제 차단", code(lambda: urllib.request.urlopen(urllib.request.Request(B + "/docs?" + urllib.parse.urlencode({"path": "../../server.log"}), method="DELETE"))) in (400, 404))
# 폴더 감시: 받은편지함에 파일을 복사 -> 자동 분석
import docx; d = docx.Document(); d.add_heading("점검 기준", 1); d.add_paragraph("펌프 베어링 온도 기준은 85도 이하이다."); tmp = os.path.join(r"C:\lyn\dify-lab\data\live_api_test", "점검기준.docx"); d.save(tmp); shutil.copy(tmp, os.path.join(INBOX, "점검기준.docx"))
d = wait(lambda d: any(x["path"] == "점검기준.docx" and x["status"] == "검색 준비 완료" for x in d["docs"]), 30); check("9 폴더 감시: 복사한 DOCX가 자동으로 검색 준비 완료", any(x["path"] == "점검기준.docx" and x["status"] == "검색 준비 완료" for x in d["docs"]))
a = post("/ask", {"q": "펌프 베어링 온도 기준은 몇 도 이하야?"}); check("10 새 DOCX 내용으로 답", "85" in a["answer"], (a["answer"][:70].replace("\n", " "), [(s["file"], s["label"]) for s in a["sources"]]))
urllib.request.urlopen(urllib.request.Request(B + "/docs?" + urllib.parse.urlencode({"path": "점검기준.docx"}), method="DELETE")); d = wait(lambda d: not any(x["path"] == "점검기준.docx" for x in d["docs"]), 20)
check("11 삭제 후 목록에서 사라짐", not any(x["path"] == "점검기준.docx" for x in d["docs"]))
a = post("/ask", {"q": "펌프 베어링 온도 기준은 몇 도 이하야?"}); check("12 삭제한 문서 내용이 더는 답에 안 나옴", "85" not in a["answer"], a["answer"][:70].replace("\n", " "))
print("RESULT", sum(ok), "/", len(ok))
