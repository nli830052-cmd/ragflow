"""채팅 화면 캡처: 질문을 주소(?q=)로 넣어 headless Chrome으로 답과 근거 하이라이트 화면을 PNG로 저장한다.
Usage: python -X utf8 scripts/capture_ui.py <out_dir> <file.json>   (file.json = [{"id": "...", "q": "..."}, ...])  이미 있는 PNG는 건너뜀"""
import json, os, subprocess, sys, urllib.parse
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
out, src = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
prof = os.path.join(out, "_profile")
for it in json.load(open(src, encoding="utf-8")):
    png = os.path.join(out, it["id"] + ".png")
    if os.path.exists(png): continue
    url = "http://127.0.0.1:8100/?" + urllib.parse.urlencode({"q": it["q"], "open": "1"})
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}", "--window-size=1500,950",
                    "--virtual-time-budget=120000", f"--screenshot={png}", url], timeout=300, capture_output=True)
    print(it["id"], "OK" if os.path.exists(png) else "실패", it["q"][:40], flush=True)
