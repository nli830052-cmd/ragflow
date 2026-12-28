"""Human review of parsed tables (plan: '표는 사람 최종 검수').
  export : every structured table of the final parse -> one Obsidian note per table (original scan crop + parsed Markdown table to edit
           + automatic warnings) in the vault folder '2026-11-30 표 검수', plus a side-by-side HTML (report/표검수.html).
  import : notes whose front matter says '검수: 완료' -> data/hansu/table_overrides/pNNN.md (+ review_log.json).
           build_hybrid_kordoc.py swaps these human-checked tables in on every rebuild, so a re-parse never loses the fixes.
Usage: python -X utf8 scripts/table_review.py export | import"""
import base64, datetime, io, json, os, re, sys, html
import fitz
from PIL import Image
D = r"C:\lyn\dify-lab\data\hansu"; PDF = r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf"
VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-30 표 검수"; OVR = f"{D}/table_overrides"; HTML_OUT = r"C:\lyn\dify-lab\report\표검수.html"
CAP = re.compile(r"^[\[<〈(]\s*표\s*(\d+)\s*-\s*(\d+)\s*[\]>〉)]\s*(.*)$")


def tables():
    """[(page, caption_no, caption_title, md_table_lines)] from the final parse"""
    out = []
    for n in range(1, 107):
        L = open(f"{D}/hybrid_kordoc/p{n:03d}.txt", encoding="utf-8").read().split("\n")
        i = 0
        while i < len(L):
            if L[i].startswith("[표 구조화]") or L[i].startswith("|"):
                j = i + 1 if L[i].startswith("[표 구조화]") else i
                tb = []
                while j < len(L) and L[j].startswith("|"): tb.append(L[j]); j += 1
                cap = next((CAP.match(x.strip()) for x in L[:i][::-1] if CAP.match(x.strip())), None)
                out.append((n, f"{cap.group(1)}-{cap.group(2)}" if cap else "", cap.group(3).strip() if cap else "", tb)); i = j
            else: i += 1
    return out


def warnings(tb):
    """automatic hints for the reviewer (not proof of an error)"""
    W = []; rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in tb if not re.match(r"^\|\s*-", l)]
    if not rows: return ["표 내용이 비어 있음"]
    hdr, body = rows[0], rows[1:]
    if len({len(r) for r in rows}) > 1: W.append("행마다 칸 수가 다름 (칸이 밀렸을 수 있음)")
    for j in range(1, len(hdr)):
        if hdr[j] and hdr[j] == hdr[j - 1]: W.append(f"제목 칸 '{hdr[j]}'이 두 번 나옴 → 병합 칸(여러 칸을 묶은 제목)일 수 있음")
    for j in range(len(hdr)):
        col = [r[j] for r in body if j < len(r)]
        same = max((sum(1 for a, b in zip(col, col[1:]) if a and a == b and not re.match(r"^-?$", a)),), default=0)
        if same >= 2 and len(set(col)) <= max(2, len(col) // 3): W.append(f"'{hdr[j] or j + 1}' 칸에 같은 값이 여러 행 반복 → 여러 행을 묶은 병합 칸(합계)일 수 있음")
    if any(re.search(r"[^\x00-\x7F가-힣·°℃\-/().,%~±×²³μ'\"＂”“ ]", c) for r in rows for c in r): W.append("특수 문자가 섞임 (OCR 오독 확인)")
    if any(c == "" for r in body for c in r): W.append("빈 칸이 있음 (원본이 '-'인지 확인)")
    return W


def crop(n):
    d = json.load(open(f"{D}/docling_layout/p{n:03d}.json", encoding="utf-8")); H = d["page"]["height"]
    pg = fitz.open(PDF)[n - 1]
    if d["tables"]:
        b = d["tables"][0]["bbox"]; r = fitz.Rect(max(0, b["l"] - 12), max(0, H - b["t"] - 40), min(595, b["r"] + 12), min(842, H - b["b"] + 12))
    else: r = pg.rect
    pix = pg.get_pixmap(matrix=fitz.Matrix(2.5, 2.5), clip=r)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def md_to_html(tb):
    rows = [[html.escape(c.strip()) for c in l.strip().strip("|").split("|")] for l in tb if not re.match(r"^\|\s*-", l)]
    if not rows: return ""
    h = "".join(f"<th>{c}</th>" for c in rows[0]); b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[1:])
    return f"<table class='pt'><tr>{h}</tr>{b}</table>"


def name(n, no): return f"p{n:03d}" + (f"_표{no}" if no else "_표")


if sys.argv[1] == "export":
    os.makedirs(f"{VAULT}/img", exist_ok=True); T = tables(); index = []; cards = ""
    for n, no, title, tb in T:
        nm = name(n, no); im = crop(n); im.save(f"{VAULT}/img/{nm}.png")
        os.makedirs(f"{OVR}/auto", exist_ok=True)
        if not os.path.exists(f"{OVR}/p{n:03d}.md") and not os.path.exists(f"{OVR}/auto/p{n:03d}.md"):
            open(f"{OVR}/auto/p{n:03d}.md", "w", encoding="utf-8").write(chr(10).join(tb) + chr(10))   # automatic parse, kept for before/after
        W = warnings(tb); note = f"{VAULT}/{nm}.md"
        target = n not in (2,)                                     # p2 = 판권 (not knowledge)
        if os.path.exists(note) and re.search(r"^검수:\s*완료", open(note, encoding="utf-8").read(), re.M):   # front-matter line only (the help text also mentions it)
            status = "완료(보존)"                                     # never overwrite a reviewed note
        elif os.path.exists(note) and re.search(r"<!-- TABLE START -->\n(.*?)\n<!-- TABLE END -->", open(note, encoding="utf-8").read(), re.S).group(1).strip() != chr(10).join(tb).strip():
            status = "수정 중(보존)"                                  # edited but not marked done: keep the user's edits
        else:
            status = "미완료" if target else "대상 아님"
            open(note, "w", encoding="utf-8").write(f"""---
표: "{('표' + no) if no else '(제목 없음)'}"
쪽: {n}
검수: {status}
---
# {('[표 ' + no + '] ' + title) if no else '(제목 없는 표)'} — {n}쪽

> [!info] 검수 방법
> 1. 아래 **원본 이미지**와 **파싱 결과 표**를 비교합니다.
> 2. 틀린 칸은 **파싱 결과 표를 직접 고칩니다** (Markdown 표 형식 유지: `|` 로 칸 구분, 둘째 줄 `|---|`).
>    - 병합 칸(여러 행을 묶은 합계 등)은 제목에 뜻을 적어 주세요. 예: `수량 합계(B·B1·B2 묶음)`
>    - 원본이 빈칸 '-'이면 `-` 로 둡니다.
> 3. 다 고쳤으면 맨 위 `검수: 미완료` 를 **`검수: 완료`** 로 바꿉니다. 고칠 것이 없어도 `완료`로 바꿔 주세요.
> 4. 메모 칸에 바꾼 이유를 짧게 적으면 기록에 남습니다.

## 원본 (스캔)
![[img/{nm}.png]]

## 자동 점검 경고
{chr(10).join('- ⚠ ' + w for w in W) if W else '- 경고 없음'}

## 파싱 결과 (이 표를 고쳐 주세요)
<!-- TABLE START -->
{chr(10).join(tb)}
<!-- TABLE END -->

## 메모
-
""")
        index.append((nm, n, no, title, status, len(W)))
        b = io.BytesIO(); im2 = im.copy(); im2.thumbnail((900, 1400)); im2.save(b, "JPEG", quality=85)
        cards += f"""<section><h2>{html.escape(('[표 ' + no + '] ' + title) if no else '(제목 없는 표)')} <small>{n}쪽 · 검수 {status}</small></h2>
<div class='w'>{''.join('<span>⚠ ' + html.escape(w) + '</span>' for w in W) or '<span class=ok>경고 없음</span>'}</div>
<div class='g'><figure><img src='data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}'><figcaption>원본 스캔</figcaption></figure><div>{md_to_html(tb)}<p class=c>파싱 결과 — Obsidian <code>{nm}.md</code>에서 수정</p></div></div></section>"""
    rows = "".join(f"| [[{nm}]] | {n} | {('표' + no) if no else '-'} | {title} | {s} | {w} |\n" for nm, n, no, title, s, w in index)
    open(f"{VAULT}/00_표 검수 목록.md", "w", encoding="utf-8").write(f"""---
작성일: {datetime.date.today()}
tags: [RAG, 표검수]
---
# 표 검수 목록 (원자력계통기초 I)

- 최종 파싱 결과의 표 {len(index)}개입니다. 표마다 노트를 열어 **원본 이미지와 비교해 고친 뒤 `검수: 완료`**로 바꿔 주세요.
- 완료된 노트는 `table_review.py import`로 가져와 `data/hansu/table_overrides/`에 저장합니다. 파싱을 다시 돌려도 **사람이 고친 표가 우선 적용**됩니다.
- 자동 점검 경고는 '틀렸을 수 있는 곳' 힌트입니다. 틀렸다는 확정이 아닙니다.
- 나란히 보기: `C:\\lyn\\dify-lab\\report\\표검수.html`

| 노트 | 쪽 | 표 | 제목 | 검수 | 경고 수 |
|---|---|---|---|---|---|
{rows}""")
    page = f"""<!doctype html><html lang=ko><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>표 검수</title><style>
:root{{--line:#e5e7eb;--sub:#6b7280}}body{{margin:0;background:#f7f8fa;font:14px/1.6 'Malgun Gothic',system-ui,sans-serif;color:#1f2937}}main{{max-width:1500px;margin:auto;padding:28px 24px}}
h1{{font-size:24px;margin:0 0 4px}}.sub{{color:var(--sub);margin:0 0 20px}}section{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px 24px;margin:0 0 20px}}
h2{{font-size:17px;margin:0 0 8px}}h2 small{{font-weight:400;color:var(--sub);font-size:13px;margin-left:8px}}.g{{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start}}
figure{{margin:0}}img{{width:100%;border:1px solid var(--line);border-radius:8px}}figcaption,.c{{font-size:12.5px;color:var(--sub)}}
table.pt{{border-collapse:collapse;width:100%;font-size:13px}}table.pt td,table.pt th{{border:1px solid #d1d5db;padding:4px 6px;text-align:center}}table.pt th{{background:#eef2ff}}
.w span{{display:inline-block;background:#fef3c7;color:#92400e;border-radius:6px;padding:2px 8px;margin:0 6px 6px 0;font-size:12.5px}}.w .ok{{background:#dcfce7;color:#166534}}
@media(max-width:900px){{.g{{grid-template-columns:1fr}}}}</style></head><body><main>
<h1>표 검수 — 원본 vs 파싱 결과</h1><p class=sub>원자력계통기초 I · 표 {len(index)}개 · 수정은 Obsidian '2026-11-30 표 검수' 폴더의 표 노트에서 합니다</p>{cards}</main></body></html>"""
    open(HTML_OUT, "w", encoding="utf-8").write(page)
    print("exported", len(index), "tables ->", VAULT, "and", HTML_OUT)

elif sys.argv[1] == "import":
    os.makedirs(OVR, exist_ok=True); logp = f"{OVR}/review_log.json"
    log = json.load(open(logp, encoding="utf-8")) if os.path.exists(logp) else []
    got = 0
    for f in sorted(os.listdir(VAULT)):
        if not f.startswith("p") or not f.endswith(".md"): continue
        t = open(f"{VAULT}/{f}", encoding="utf-8").read()
        if not re.search(r"^검수:\s*완료", t, re.M): continue
        tb = re.search(r"<!-- TABLE START -->\n(.*?)\n<!-- TABLE END -->", t, re.S).group(1).strip()
        n = int(re.search(r"^쪽:\s*(\d+)", t, re.M).group(1)); memo = t.split("## 메모", 1)[-1].strip()
        autof = f"{OVR}/auto/p{n:03d}.md"
        old = open(autof, encoding="utf-8").read().strip() if os.path.exists(autof) else "\n".join(next((tbl for p, no, ti, tbl in tables() if p == n), [])).strip()
        open(f"{OVR}/p{n:03d}.md", "w", encoding="utf-8").write(tb + "\n")
        title = re.search(r"^# (.+)$", t, re.M).group(1)
        memo = re.sub(r"^-\s*$", "", memo, flags=re.M).strip()
        log = [x for x in log if x["page"] != n]          # one (latest) record per table
        log.append({"page": n, "title": title, "note": f, "at": datetime.datetime.now().isoformat(timespec="seconds"), "changed": old != tb, "memo": memo[:500], "reviewer": (re.search(r"^검수자:\s*(.+)$", t, re.M).group(1).strip() if re.search(r"^검수자:", t, re.M) else "사용자")})
        got += 1
    json.dump(log, open(logp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("imported", got, "reviewed tables ->", OVR)
