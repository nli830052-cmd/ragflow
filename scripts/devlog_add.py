"""Add ONE conclusion-level item to today's Obsidian dev-journal timeline (called by Claude when a piece of development reaches a result).
Usage: python devlog_add.py <kind:success|warning|bug|info|question> "<분류>" "<제목: 결론 한 줄>" "<핵심1>" ["<핵심2>" ...]   (핵심은 최대 3개)"""
import datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import devlog_hook as H
kind, cat, title, pts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:7]
now = datetime.datetime.now(); p = H.ensure_day(now.strftime("%Y-%m-%d")); t = open(p, encoding="utf-8").read()
n = len(re.findall(r"^> \[![a-z]+\]-? \d+\.", t, re.M)) + 1
item = f"> [!{kind}]- {n}. **{now.strftime('%H:%M')}** [{cat}] {H.clean(title, 120)}\n" + "".join(f"> - {H.clean(x, 160)}\n" for x in pts) + "\n"
i = t.find("## 메모"); t = (t[:i] + item + t[i:]) if i >= 0 else t.rstrip() + "\n\n" + item
t = re.sub(r"^항목수: \d+", f"항목수: {n}", t, count=1, flags=re.M); open(p, "w", encoding="utf-8").write(t)
H.refresh_calendar(); print("added", n, title)
