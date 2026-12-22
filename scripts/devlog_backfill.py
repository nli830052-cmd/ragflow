"""Backfill the '대화 기록 (자동)' section of each day note from this session's transcript timestamps (local time)."""
import datetime, glob, json, os, re, sys, collections
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import devlog_hook as H
T = max(glob.glob(r"C:\Users\user\.claude\projects\C--lyn-RAGFlow-ragflow\*.jsonl"), key=os.path.getmtime)
turns = []   # [time, user_text, last_assistant_text]
for line in open(T, encoding="utf-8"):
    try: ev = json.loads(line)
    except Exception: continue
    ts = ev.get("timestamp")
    if not ts: continue
    t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    msg = ev.get("message") or {}; c = msg.get("content")
    if ev.get("type") == "user":
        if ev.get("isMeta") or ev.get("isCompactSummary"): continue
        if isinstance(c, list):
            if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in c): continue
            c = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
        if not isinstance(c, str): continue
        s = c.strip()
        if not s or s.startswith(("<", "[Request interrupted", "This session is being continued", "Caveat:")): continue
        turns.append([t, H.clean(s, 300), ""])
    elif ev.get("type") == "assistant" and turns and isinstance(c, list):
        txt = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text").strip()
        if txt: turns[-1][2] = txt
byday = collections.defaultdict(list)
for t, u, a in turns: byday[t.strftime("%Y-%m-%d")].append((t, u, a))
for day, items in sorted(byday.items()):
    p = H.ensure_day(day)
    body = open(p, encoding="utf-8").read()
    head, sep, tail = body.partition(H.SECTION)
    lines = [f"- **{t.strftime('%H:%M')}** 🙋 요청: {u}" + (f"\n  - **답변** 🤖 {H.clean(a, 220)}" if a else "") for t, u, a in items]
    intro = "\n> 대화할 때마다 자동으로 시각과 함께 기록됩니다(🙋 요청 / 🤖 답변 첫 부분). 이 날짜 이전 기록은 대화 기록 파일에서 시각을 읽어 채웠습니다.\n\n"
    open(p, "w", encoding="utf-8").write(head + H.SECTION + intro + "\n".join(lines) + "\n")
    print(day, len(items))
H.refresh_calendar()
