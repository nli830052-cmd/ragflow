"""Claude Code Stop hook: after each reply, add ONE timeline item "time + summary" to today's Obsidian dev-journal note.
  item = callout  "> [!kind]- N. **HH:MM** [분류] <요약 = 답변의 첫 문장>"  with the (masked, shortened) request inside.
Status-check turns ("진행중?", "아직?") are skipped. No raw conversation log is kept.
Writes to C:/lyn/2026_RAG/2026_RAG/개발일지/일별/YYYY-MM-DD.md (creates the day note if missing) and refreshes the calendar links.
Never blocks the conversation: any error is swallowed (exit 0)."""
import calendar, datetime, json, os, re, sys

VAULT = r"C:\lyn\2026_RAG\2026_RAG\개발일지"
DAY_DIR = os.path.join(VAULT, "일별")
CAL = os.path.join(VAULT, "00_개발일지 달력.md")
SECRET = re.compile(r"((?:비번|비밀번호|패스워드|password|passwd|pw|토큰|token|api[ _-]?key)\s*(?:은|는|이|가|:|=)\s*)(\S+)", re.I)
STATUS = re.compile(r"^(아직|진행|끝났|다 ?됐|됐어|완료)[^가-힣]{0,3}.{0,12}[?？]?$|진행\s*중\s*[?？이야여]*$|아직도")
CATS = [("bug", "장애", r"꺼져|꺼짐|오류|에러|실패|멈춰|죽었|안 ?됨|접속할 수 없"), ("warning", "정정", r"정정|틀렸|잘못|무효|맞는 지적|사과"),
        ("question", "확인 요청", r"할까요|될까요|알려 주세요|확인해 주세요"), ("success", "완료", r"했습니다|만들었습니다|끝났습니다|넣었습니다|완료")]


def clean(t, n):
    t = SECRET.sub(lambda m: m.group(1) + "(가림)", t or "")
    t = re.sub(r"<[^>]{1,40}>", " ", t)
    t = re.sub(r"[`*#>|]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return (t[:n] + "…") if len(t) > n else t


def sentences(text):
    text = re.sub(r"```.*?```", " ", text or "", flags=re.S)
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("|", "#", "```")) or re.match(r"^[-:| ]+$", line): continue
        line = re.sub(r"^(?:[-*•]\s+|\d{1,2}[.)]\s+)", "", line)
        for sen in re.split(r"(?<=[.!?。])\s+", line):
            sen = clean(sen, 200)
            if len(sen) >= 8: out.append(sen)
    return out


def summary(reply):
    """title: first sentences joined until ~110 chars, so it reads as a full thought"""
    ss = sentences(reply); title = ""
    for sen in ss:
        if title and len(title) + len(sen) > 110: break
        title = (title + " " + sen).strip()
        if len(title) >= 45: break
    return clean(title, 130)


def details(reply, title, k=4):
    """key points for the callout body: next sentences / bullet lines after the title"""
    pts = [s for s in sentences(reply) if s not in title][:k]
    return pts


def kind_of(reply):
    head = " ".join(sentences(reply)[:2])
    for kind, lab, pat in CATS:
        if re.search(pat, head): return kind, lab
    return "info", "진행"


def last_turn(path):
    """(user_text, assistant_text) of the latest turn in the transcript."""
    try: lines = open(path, encoding="utf-8").read().splitlines()[-600:]
    except Exception: return "", ""
    reply, user = "", ""
    for line in reversed(lines):
        try: ev = json.loads(line)
        except Exception: continue
        c = (ev.get("message") or {}).get("content")
        if ev.get("type") == "assistant" and not reply and isinstance(c, list):
            reply = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text").strip()
        elif ev.get("type") == "user" and reply and not ev.get("isMeta"):
            if isinstance(c, list):
                if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in c): continue
                c = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
            if isinstance(c, str) and c.strip() and not c.strip().startswith(("<", "[Request interrupted")):
                user = c.strip(); break
    return user, reply


def ensure_day(date):
    os.makedirs(DAY_DIR, exist_ok=True)
    p = os.path.join(DAY_DIR, f"{date}.md")
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(f"---\n날짜: {date}\n제목: (작성 전)\n태그: []\n항목수: 0\ntags: [개발일지]\n---\n# {date}\n\n"
                                             f"> [!abstract] 오늘 요약\n> (작성 전)\n\n## 타임라인\n\n> 각 항목: **시각 + 요약**(답변의 첫 문장). 누르면 그때의 요청이 보입니다.\n\n## 메모\n- \n")
    return p


def add_item(p, hm, kind, lab, summ, req, pts=()):
    t = open(p, encoding="utf-8").read()
    n = len(re.findall(r"^> \[![a-z]+\]-? \d+\.", t, re.M)) + 1
    item = f"> [!{kind}]- {n}. **{hm}** [{lab}] {summ}\n> 요청: {req}\n\n"
    i = t.find("## 메모")
    t = t[:i] + item + t[i:] if i >= 0 else t.rstrip() + "\n\n" + item
    t = re.sub(r"^항목수: \d+", f"항목수: {n}", t, count=1, flags=re.M)
    open(p, "w", encoding="utf-8").write(t)


def refresh_calendar():
    if not os.path.exists(CAL): return
    t = open(CAL, encoding="utf-8").read()
    days = {f[:-3] for f in os.listdir(DAY_DIR) if re.match(r"\d{4}-\d{2}-\d{2}\.md$", f)}
    def repl(m):
        y, mo = int(m.group(1)), int(m.group(2))
        out = [f"### {y}년 {mo}월", "", "| 일 | 월 | 화 | 수 | 목 | 금 | 토 |", "|:-:|:-:|:-:|:-:|:-:|:-:|:-:|"]
        for week in calendar.Calendar(firstweekday=6).monthdatescalendar(y, mo):
            out.append("| " + " | ".join(" " if d.month != mo else (f"**[[{d.isoformat()}\\|{d.day}]]** 🟢" if d.isoformat() in days else str(d.day)) for d in week) + " |")
        return "\n".join(out) + "\n"
    t2 = re.sub(r"### (\d{4})년 (\d{1,2})월\n\n\|[^\n]*\n\|[^\n]*\n(?:\|[^\n]*\n)+", repl, t)
    if t2 != t: open(CAL, "w", encoding="utf-8").write(t2)


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    data = json.loads(raw) if raw.strip() else {}
    user, reply = last_turn(data.get("transcript_path", ""))
    if not reply or not user or STATUS.search(clean(user, 40)): return
    now = datetime.datetime.now()
    kind, lab = kind_of(reply)
    title = summary(reply)
    add_item(ensure_day(now.strftime("%Y-%m-%d")), now.strftime("%H:%M"), kind, lab, title, clean(user, 150), details(reply, title))
    refresh_calendar()


if __name__ == "__main__":
    try: main()
    except Exception as e:
        try: open(os.path.join(VAULT, "_hook_error.log"), "a", encoding="utf-8").write(f"{datetime.datetime.now()} {e!r}\n")
        except Exception: pass
    sys.exit(0)
