"""One-off: remove the raw '대화 기록 (자동)' sections and put times into the existing timeline items (time + summary).
Times come from this session's transcript: each curated item is matched to the turn (same day) whose request+reply text overlaps most,
keeping chronological order. Days without a curated timeline get items generated the same way as the Stop hook."""
import datetime, glob, json, os, re, sys, collections
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import devlog_hook as H

T = max(glob.glob(r"C:\Users\user\.claude\projects\C--lyn-RAGFlow-ragflow\*.jsonl"), key=os.path.getmtime)
turns = []
for line in open(T, encoding="utf-8"):
    try: ev = json.loads(line)
    except Exception: continue
    ts = ev.get("timestamp"); c = (ev.get("message") or {}).get("content")
    if not ts: continue
    t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    if ev.get("type") == "user" and not ev.get("isMeta") and not ev.get("isCompactSummary"):
        if isinstance(c, list):
            if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in c): continue
            c = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
        if isinstance(c, str) and c.strip() and not c.strip().startswith(("<", "[Request interrupted", "This session is being continued", "Caveat:")):
            turns.append({"t": t, "u": c.strip(), "a": ""})
    elif ev.get("type") == "assistant" and turns and isinstance(c, list):
        x = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text").strip()
        if x: turns[-1]["a"] = x
byday = collections.defaultdict(list)
for tu in turns: byday[tu["t"].strftime("%Y-%m-%d")].append(tu)
bg = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
norm = lambda s: re.sub(r"[^가-힣A-Za-z0-9]", "", s)

for f in sorted(os.listdir(H.DAY_DIR)):
    if not f.endswith(".md"): continue
    day = f[:-3]; p = os.path.join(H.DAY_DIR, f); t = open(p, encoding="utf-8").read()
    t = re.sub(r"\n*## 🕒 대화 기록 \(자동\).*\Z", "\n", t, flags=re.S)                     # drop raw log
    t = t.replace("> 아래 타임라인은 **진행 순서대로** 정리한 것이고, 정확한 시각은 맨 아래 **🕒 대화 기록**에 있습니다. 근거: 실험 기록 Excel(시행기록)과 대화 내용.",
                  "> 각 항목: **시각 + 요약**. 시각은 대화 기록에서 그 일을 한 때를 찾아 넣었습니다(대략적인 시각). 근거: 실험 기록 Excel과 대화 내용.")
    items = list(re.finditer(r"^> \[!([a-z]+)\](-?) (\d+)\. (\[[^\]]+\]) (.*)$", t, re.M))
    tl = [x for x in byday.get(day, []) if len(x["a"]) > 0]
    if items:
        start = 0; new = t
        for m in items:
            body = new[m.end():].split("\n\n", 1)[0]
            key = bg(norm(m.group(5) + body))
            best, bi = -1, start
            for j in range(start, len(tl)):
                s = len(key & bg(norm(tl[j]["u"] + tl[j]["a"][:1500])))
                if s > best: best, bi = s, j
            hm = tl[bi]["t"].strftime("%H:%M") if tl else "--:--"
            if tl: start = bi
            old = m.group(0); rep = f"> [!{m.group(1)}]{m.group(2)} {m.group(3)}. **{hm}** {m.group(4)} {m.group(5)}"
            new = new.replace(old, rep, 1)
        t = new
    else:   # no curated timeline (e.g. 11-16, 11-17): generate like the hook
        gen = []
        for x in tl:
            if H.STATUS.search(H.clean(x["u"], 40)): continue
            kind, lab = H.kind_of(x["a"])
            gen.append(f"> [!{kind}]- {len(gen) + 1}. **{x['t'].strftime('%H:%M')}** [{lab}] {H.summary(x['a'])}\n> 요청: {H.clean(x['u'], 150)}\n")
        block = "## 타임라인\n\n> 각 항목: **시각 + 요약**(답변의 첫 문장). 누르면 그때의 요청이 보입니다.\n\n" + "\n".join(gen) + "\n"
        t = re.sub(r"## 타임라인\n.*?(?=## 메모)", lambda _m: block, t, flags=re.S) if "## 타임라인" in t else t.replace("## 메모", block + "## 메모", 1)
        t = re.sub(r"^항목수: \d+", f"항목수: {len(gen)}", t, count=1, flags=re.M)
    open(p, "w", encoding="utf-8").write(t.rstrip() + "\n")
    print(day, "curated" if items else "generated", len(items) or t.count("요청:"))
H.refresh_calendar()
