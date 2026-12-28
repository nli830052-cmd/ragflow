"""진행현황_요약.md → 진행현황_요약.html (한 파일, 그림은 JPEG로 줄여 안에 포함 → 다른 PC로 복사해도 그대로 열림).
Usage: python -X utf8 scripts/build_summary_html.py   (그림 줄이기에 PyMuPDF(fitz)가 있는 시스템 python 사용)"""
import base64, html, os, re
D = r"C:\lyn\dify-lab\report\진행현황_요약"
md = open(f"{D}/진행현황_요약.md", encoding="utf-8").read()
try:
    import fitz
except Exception: fitz = None
CACHE = {}


def img_uri(path):
    if path in CACHE: return CACHE[path]
    raw = open(path, "rb").read(); mime = "image/png"
    if fitz:
        try: raw = fitz.Pixmap(path).tobytes("jpeg", jpg_quality=78); mime = "image/jpeg"
        except Exception: pass
    CACHE[path] = f"data:{mime};base64," + base64.b64encode(raw).decode()
    return CACHE[path]


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: f"<img alt='{m.group(1)}' src='{img_uri(os.path.join(D, m.group(2)))}'>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


out, toc, i, L = [], [], 0, md.split("\n")
ul = False
while i < len(L):
    s = L[i]
    if s.startswith("|") and i + 1 < len(L) and re.match(r"^\|[\s\-|:]+\|$", L[i + 1]):
        head = [c.strip() for c in s.strip("|").split("|")]; i += 2; rows = []
        while i < len(L) and L[i].startswith("|"): rows.append([c.strip() for c in L[i].strip("|").split("|")]); i += 1
        out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
        continue
    if re.match(r"^\s*([-*]|\d+\.)\s", s):
        tag = "ol" if re.match(r"^\s*\d+\.\s", s) else "ul"; items = []
        while i < len(L) and re.match(r"^\s*([-*]|\d+\.)\s", L[i]): items.append(re.sub(r"^\s*([-*]|\d+\.)\s", "", L[i])); i += 1
        out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        continue
    m = re.match(r"^(#{1,3})\s+(.*)", s)
    if m:
        n = len(m.group(1)); t = m.group(2)
        if n == 2: toc.append(t); out.append(f"<h2 id='s{len(toc)}'>{inline(t)}</h2>")
        else: out.append(f"<h{n}>{inline(t)}</h{n}>")
    elif s.startswith(">"):
        q = []
        while i < len(L) and L[i].startswith(">"): q.append(L[i].lstrip("> ")); i += 1
        out.append("<blockquote>" + "<br>".join(inline(x) for x in q) + "</blockquote>"); continue
    elif s.startswith("!["): out.append(f"<div class='shot'>{inline(s)}</div>")
    elif s.strip():
        para = [s.rstrip()]
        while i + 1 < len(L) and L[i + 1].strip() and not re.match(r"^(#|\||>|!\[|\s*([-*]|\d+\.)\s)", L[i + 1]): i += 1; para.append(L[i].rstrip())
        out.append("<p>" + "<br>".join(inline(x.rstrip(" ")) for x in para) + "</p>")
    i += 1

CSS = """*{box-sizing:border-box}body{margin:0;font:15px/1.65 'Malgun Gothic','Apple SD Gothic Neo',sans-serif;color:#1e293b;background:#f1f5f9}
.wrap{display:flex;max-width:1280px;margin:0 auto}nav{position:sticky;top:0;align-self:flex-start;width:230px;padding:24px 14px;height:100vh;overflow:auto}
nav b{display:block;margin-bottom:10px;color:#0f172a}nav a{display:block;font-size:13px;color:#475569;text-decoration:none;padding:5px 8px;border-radius:6px}nav a:hover{background:#e2e8f0}
main{flex:1;min-width:0;padding:24px 28px 80px;background:#fff;box-shadow:0 0 0 1px #e2e8f0}
h1{font-size:26px;margin:0 0 6px;color:#0f172a}h2{font-size:20px;margin:36px 0 10px;padding-bottom:6px;border-bottom:2px solid #2563eb;color:#1e3a8a}h3{font-size:16px;margin:26px 0 8px;color:#1e3a8a}
blockquote{margin:12px 0;padding:10px 14px;background:#eff6ff;border-left:4px solid #2563eb;border-radius:0 8px 8px 0;font-size:14px}
table{border-collapse:collapse;margin:12px 0;font-size:14px;width:100%}th{background:#1e3a8a;color:#fff;text-align:left;padding:7px 10px}td{border:1px solid #e2e8f0;padding:6px 10px;vertical-align:top}tr:nth-child(even) td{background:#f8fafc}
code{background:#f1f5f9;border-radius:4px;padding:1px 5px;font-size:13px}li{margin:3px 0}
.shot img{width:100%;border:1px solid #cbd5e1;border-radius:8px;margin:6px 0 18px}
@media print{nav{display:none}body{background:#fff}.shot img{break-inside:avoid}}"""
nav = "".join(f"<a href='#s{n + 1}'>{html.escape(t)}</a>" for n, t in enumerate(toc))
page = f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>스캔 교재 질의응답 개발 진행 현황</title><style>{CSS}</style></head><body><div class='wrap'><nav><b>목차</b>{nav}</nav><main>{''.join(out)}</main></div></body></html>"
open(f"{D}/진행현황_요약.html", "w", encoding="utf-8").write(page)
print("written", len(page) // 1024, "KB", "images", len(CACHE), "fitz" if fitz else "png-원본")
