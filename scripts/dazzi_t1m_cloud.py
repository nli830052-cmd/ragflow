"""Dazzi(AutoRAG) 클라우드 모델로 T1M 설명서 5문항. Usage: python -X utf8 scripts/dazzi_t1m_cloud.py"""
import json, os, subprocess, time
Q = [("표", "로봇 프로그램에서 Point는 최대 몇 개까지 지원하나요?"),
     ("그림", "제어기를 설치할 때 주변에 확보해야 하는 공간 그림을 보여줘"),
     ("내용", "로봇 보수·점검 전에 제어기 전원을 끄고 몇 분 이상 기다려야 하나요?"),
     ("내용", "로봇이 구동 중일 때 제어기 전원을 끄면 Z축은 어떻게 되나요?"),
     ("내용", "제어기를 설치할 수 없는 환경은 어디인가요?")]
env = dict(os.environ, NODE_NO_WARNINGS="1")
out = []
for typ, q in Q:
    t = time.time()
    p = subprocess.run([r"C:\lyn\autorag-lab\node_modules\.bin\autorag.cmd", "search", q, "--json", "--top-k", "5"], cwd=r"C:\lyn\dazzi-app\ws_t1m", env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    sec = round(time.time() - t, 1); lines = [l for l in p.stdout.splitlines() if l.strip().startswith("{")]
    ans = ""; res = []
    try:
        txt = p.stdout[p.stdout.index('{\n'):] if '{\n' in p.stdout else lines[-1]
        j = json.loads(txt) if txt.strip().endswith("}") else json.loads(lines[-1])
        ans = j.get("answer", ""); res = j.get("results", [])
    except Exception as e: ans = f"[parse] {e} | {p.stdout[-300:]} | {p.stderr[-200:]}"
    out.append({"type": typ, "q": q, "answer": ans, "results": res, "sec": sec, "rc": p.returncode})
    print(typ, sec, "s rc", p.returncode, "|", ans.replace("\n", " ")[:280], flush=True)
    json.dump(out, open(r"C:\lyn\dify-lab\data\manual\dazzi_cloud_t1m.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
