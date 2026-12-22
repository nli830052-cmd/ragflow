"""Automatic experiment report: reads report/experiments.json (+ Excel 개선이력) and writes ONE self-contained HTML
(images embedded, opens on any PC, no internet). (Excel trial log is no longer updated.)
Output: C:\\lyn\\dify-lab\\report\\RAG_실험보고서.html (+ copy in the Obsidian vault root)"""
import base64, collections, datetime, html, io, json, os, shutil
import openpyxl
from PIL import Image

R = r"C:\lyn\dify-lab\report"; REG = os.path.join(R, "experiments.json"); SUM = os.path.join(R, "summary.json")
XLSX = r"C:\lyn\dify-lab\RAG_스캔문서_실험기록.xlsx"
OUT = os.path.join(R, "RAG_실험보고서.html"); VAULT_COPY = r"C:\lyn\2026_RAG\2026_RAG\RAG_실험보고서.html"
esc = html.escape


def embed(path, maxw=1100):
    im = Image.open(path); im = im.convert("RGB")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "JPEG", quality=80); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


CAT = {"0": "0 진단", "1": "1 전처리", "2": "2 OCR", "3": "3 표·그림", "4": "4 청킹", "5": "5 검색", "6": "6 답변"}


def cat(stage):
    if stage.startswith("3→4"): return "합본"
    return CAT.get(stage[:1], stage)


def sync_excel(ex):
    """append registry entries that are not yet in the Excel 시행기록 sheet"""
    wb = openpyxl.load_workbook(XLSX); ws = wb["시행기록"]
    have = {int(r[0]) for r in ws.iter_rows(min_row=2, values_only=True) if r[0] is not None and str(r[0]).isdigit()}
    added = 0
    for e in ex:
        if e["no"] in have: continue
        ws.append([e["no"], e["date"], e["stage"], e["title"], " / ".join(e["process"]), "", " / ".join(e["results"]), e["status"], e["conclusion"]])
        added += 1
    if added: wb.save(XLSX)
    return added


def improvements():
    try:
        wb = openpyxl.load_workbook(XLSX, read_only=True); rows = list(wb["개선이력"].iter_rows(values_only=True))
        return rows[0], [r for r in rows[1:] if r[0] is not None]
    except Exception:
        return None, []


TYPE_KO = {"body": "본문", "table": "표", "figure": "그림", "unanswerable": "답 없음", "ambiguous": "대상 불명확"}


def qa_table(e):
    """all questions with every answer of the runs named in e["qa"] = {"label": graded json path, ...}"""
    if not e.get("qa"): return ""
    runs = {k: {r["id"]: r for r in json.load(open(v, encoding="utf-8"))} for k, v in e["qa"].items() if os.path.exists(v)}
    if not runs: return ""
    labels = list(runs); first = runs[labels[0]]
    def mark(r):
        if not r: return ""
        g = r.get("grade", {}); v = g.get("value", {}).get("v") == "ok"; errs = g.get("errors") or []
        return ("<span class='okm'>정답</span>" if v else "<span class='ngm'>틀림</span>") + ("".join(f"<div class='err'>{esc(x)}</div>" for x in errs) if errs else "")
    def ans(r):
        if not r: return ""
        a = esc(r["answer"]).replace(chr(10), "<br>")
        src = ", ".join(str(x["page"]) for x in r.get("sources", []) if x.get("page"))
        return f"{a}<div class='src'>검색된 쪽: {src or '-'}</div>"
    rows = []
    for i, r in first.items():
        t = "OCR 누락 문장" if r.get("set") == "gap" else TYPE_KO.get(r["type"], r["type"])
        cells = "".join(f"<td class='ans'>{ans(runs[k].get(i))}</td><td class='mk'>{mark(runs[k].get(i))}</td>" for k in labels)
        diff = len({(runs[k].get(i) or {}).get("grade", {}).get("value", {}).get("v") for k in labels}) > 1
        gold = f"<div class='src'>정답 쪽: {r.get('gold_page') or '-'}</div>"
        rows.append(f"<tr class='{'chg' if diff else ''}' data-t='{esc(t)}' data-chg='{int(diff)}'><td>#{i}</td><td>{esc(t)}</td><td>{esc(r['question'])}{gold}</td>{cells}</tr>")
    hdr = "".join(f"<th>{esc(k)} 답변</th><th>판정</th>" for k in labels)
    types = sorted({TYPE_KO.get(r["type"], r["type"]) if r.get("set") != "gap" else "OCR 누락 문장" for r in first.values()})
    btn = "".join(f"<button onclick=\"qf(this,'{esc(t)}')\">{esc(t)}</button>" for t in types)
    return (f"<details class='qa'><summary>질문별 전체 답변 보기 ({len(first)}문항 · 누르면 펼침)</summary>"
            f"<div class='qbar'><button onclick=\"qf(this,'')\">전체</button>{btn}<button onclick=\"qf(this,'chg')\">판정이 바뀐 것만</button></div>"
            f"<div class='qwrap'><table class='qt'><tr><th>번호</th><th>종류</th><th>질문</th>{hdr}</tr>{''.join(rows)}</table></div></details>")


def build():
    ex = json.load(open(REG, encoding="utf-8")); sm = json.load(open(SUM, encoding="utf-8"))
    added = 0   # Excel sync turned off (user request 2026-11-27)
    stages = sorted(dict.fromkeys(cat(e["stage"]) for e in ex), key=lambda x: (not x[:1].isdigit(), x))
    byday = collections.OrderedDict()
    for e in ex: byday.setdefault(e["date"], []).append(e)

    flow = "".join(f'<div class="fb"><div class="fk">{esc(k)}</div><div class="fv">{esc(v)}</div></div>' + ('<span class="ar">→</span>' if i < len(sm["pipeline"]) - 1 else "")
                   for i, (k, v) in enumerate(sm["pipeline"]))
    kpi = "".join(f'<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>' for a, b, c in sm["key_numbers"])
    nextt = "".join(f"<li>{esc(x)}</li>" for x in sm["next"])
    oss = "".join(f"<tr><td><b>{esc(o['name'])}</b></td><td>{esc(o['use'])}</td><td>{esc(o['why'])}</td><td>{esc(o['license'])}</td><td>{esc(o['offline'])}</td><td>{esc(o['ref'])}</td></tr>" for o in sm.get("oss", []))
    days = "".join(f'<a class="day" href="#d{d}"><b>{d[5:]}</b> {len(v)}건<div class="small">{esc(", ".join(sorted(set(cat(e["stage"]) for e in v)))[:60])}</div></a>' for d, v in byday.items())

    secs = []
    for d, lst in byday.items():
        cards = []
        for e in lst:
            imgs = "".join(f'<figure><img src="{embed(im["path"])}" onclick="zoom(this)"><figcaption>{esc(im["caption"])}</figcaption></figure>'
                           for im in e["images"] if os.path.exists(im["path"]))
            st = e["status"]; cls = "bad" if st in ("정정", "무효") else ("warn" if st not in ("완료",) else "ok")
            cards.append(f'''<article class="card" data-stage="{esc(cat(e["stage"]))}" data-text="{esc((e["title"] + " ".join(e["results"] + e.get("why", []) + e.get("changes", [])) + e["conclusion"]).lower())}" id="e{e["no"]}">
<div class="ch"><span class="no">#{e["no"]}</span><span class="stg">{esc(e["stage"]) + ("단계" if e["stage"][:1].isdigit() else "")}</span><span class="st {cls}">{esc(st)}</span><h3>{esc(e["title"])}</h3></div>
<div class="cb"><div class="col">{"".join(f"<li>{esc(x)}</li>" for x in e.get("why", []) if x) and f'<div class="lb">목적·이유</div><ul>' + "".join(f"<li>{esc(x)}</li>" for x in e.get("why", []) if x) + "</ul>"}<div class="lb">방법·과정</div><ul>{"".join(f"<li>{esc(x)}</li>" for x in e["process"] if x)}</ul>
<div class="lb">결과</div><ul class="res">{"".join(f"<li>{esc(x)}</li>" for x in e["results"] if x)}</ul>
{"".join(f"<li>{esc(x)}</li>" for x in e.get("changes", []) if x) and f'<div class="lb">고친 것</div><ul>' + "".join(f"<li>{esc(x)}</li>" for x in e.get("changes", []) if x) + "</ul>"}{"".join(f"<li>{esc(x)}</li>" for x in e.get("limits", []) if x) and f'<div class="lb">한계·하지 않은 것</div><ul>' + "".join(f"<li>{esc(x)}</li>" for x in e.get("limits", []) if x) + "</ul>"}
{f'<div class="concl"><b>결론·비고</b> {esc(e["conclusion"])}</div>' if e["conclusion"] else ""}</div>
{f'<div class="imgs">{imgs}</div>' if imgs else ""}</div>{qa_table(e)}</article>''')
        secs.append(f'<section id="d{d}"><h2 class="dh">{d}</h2>{"".join(cards)}</section>')

    import glob as _g
    sections = [open(f, encoding="utf-8").read() for f in sorted(_g.glob(os.path.join(R, "sections", "*.html")))]
    sec_links = "".join(f'<a href="#{m}"><b>{t}</b></a>' for sx in sections for m, t in __import__("re").findall(r'<h2 id="([^"]+)">([^<]+)</h2>', sx)[:1])
    hdr, imp = improvements()
    imp_html = ("<table class='imp'><tr>" + "".join(f"<th>{esc(str(h or ''))}</th>" for h in hdr) + "</tr>" +
                "".join("<tr>" + "".join(f"<td>{esc(str(c or ''))}</td>" for c in r) + "</tr>" for r in imp) + "</table>") if hdr else "<p>(없음)</p>"
    chips = "".join(f'<button class="chip" onclick="flt(this,\'{esc(s)}\')">{esc(s)}</button>' for s in stages)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    CSS = """:root{--fs:17px;--bg:#eef1f6;--card:#fff;--ink:#111;--line:#c9d0dc;--navy:#1f3864;--sub:#555}
body{font-family:'Malgun Gothic',sans-serif;margin:0;background:var(--bg);color:var(--ink);font-size:var(--fs);line-height:1.6}
header{position:sticky;top:0;z-index:20;background:var(--navy);color:#fff;padding:8px 18px;box-shadow:0 2px 6px #0003}
header h1{margin:0;font-size:22px}.hrow{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:14px;margin-top:4px}
header a{color:#ffe}.hrow input{font-size:15px;padding:3px 8px;width:220px}.hrow button{font-size:14px}
.chip{background:#fff;border:1px solid #889;border-radius:12px;padding:1px 10px;cursor:pointer}.chip.on{background:#ffd54f}
.wrap{max-width:1500px;margin:auto;padding:10px 18px 60px}h2{color:var(--navy);border-bottom:3px solid var(--navy);padding-bottom:4px;margin-top:34px}
.box{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:10px 0}
.flow{display:flex;align-items:stretch;flex-wrap:wrap;gap:6px}.fb{background:#e8eefc;border:2px solid var(--navy);border-radius:8px;padding:6px 12px;min-width:120px}
.fk{font-size:13px;color:var(--sub)}.fv{font-weight:bold}.ar{align-self:center;font-size:24px;color:var(--navy)}
table{border-collapse:collapse;background:var(--card)}th{background:var(--navy);color:#fff;padding:6px 10px}td{border:1px solid var(--line);padding:5px 10px;vertical-align:top}
.days{display:flex;flex-wrap:wrap;gap:8px}.day{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px 12px;text-decoration:none;color:var(--ink);min-width:120px}
.small{font-size:13px;color:var(--sub)}.dh{position:sticky;top:78px;background:var(--bg);z-index:5}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:12px 0;overflow:hidden}
.ch{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:8px 14px;background:#f4f6fb;border-bottom:1px solid var(--line)}.ch h3{margin:0;font-size:calc(var(--fs) + 2px)}
.no{font-weight:bold;color:var(--navy)}.stg{background:#dde6f7;border-radius:4px;padding:0 8px;font-size:14px}.st{border-radius:4px;padding:0 8px;font-size:14px;color:#fff}
.st.ok{background:#2e9d57}.st.bad{background:#d33}.st.warn{background:#e0a000}
.cb{display:flex;gap:16px;padding:10px 14px;flex-wrap:wrap}.col{flex:1 1 480px;min-width:0}.imgs{flex:1 1 480px;display:flex;flex-direction:column;gap:8px}
.lb{font-weight:bold;color:var(--navy);margin-top:4px}ul{margin:2px 0 6px;padding-left:22px}.res li{margin:2px 0}
.concl{background:#eaf7ee;border-left:5px solid #2e9d57;padding:6px 10px;margin-top:6px}
figure{margin:0;background:#fafafa;border:1px solid var(--line);padding:4px}figure img{width:100%;max-height:560px;object-fit:contain;cursor:zoom-in;display:block}figcaption{font-size:14px;color:var(--sub);text-align:center}
.imp td{font-size:calc(var(--fs) - 2px)}
details.qa{margin:0 14px 12px;border-top:1px solid var(--line);padding-top:6px}details.qa summary{cursor:pointer;font-weight:bold;color:var(--navy);font-size:calc(var(--fs) + 1px)}
.qbar{margin:8px 0}.qbar button{margin-right:6px;font-size:14px}.qwrap{max-height:80vh;overflow:auto;border:1px solid var(--line)}
.qt{font-size:calc(var(--fs) - 2px);width:100%}.qt th{position:sticky;top:0}.qt td.ans{min-width:280px}.qt td.mk{min-width:70px}
.qt tr.chg td{background:#fff8e1}.okm{color:#1b7a3d;font-weight:bold}.ngm{color:#c00;font-weight:bold}.err{font-size:12px;color:#a35a00}.src{font-size:12px;color:#666;margin-top:4px}#lb{display:none;position:fixed;inset:0;background:#000c;z-index:99;align-items:center;justify-content:center;cursor:zoom-out}#lb img{max-width:96vw;max-height:94vh;background:#fff}
@media (max-width:700px){.wrap{padding:8px 12px}.dh{top:120px}}
@media print{header{position:static}.dh{position:static}.card{break-inside:avoid}}"""
    JS = """<script>
function fs(d){const r=document.documentElement;let v=parseInt(getComputedStyle(r).getPropertyValue('--fs'))+d;r.style.setProperty('--fs',Math.max(12,Math.min(28,v))+'px')}
let stg=null;function flt(b,s){document.querySelectorAll('.chip').forEach(c=>c.classList.remove('on'));if(stg===s){stg=null}else{stg=s;b.classList.add('on')}apply()}
function apply(){const q=(document.getElementById('q').value||'').toLowerCase();document.querySelectorAll('.card').forEach(c=>{const ok=(!stg||c.dataset.stage===stg)&&(!q||c.dataset.text.includes(q));c.style.display=ok?'':'none'});
document.querySelectorAll('section[id^=d]').forEach(s=>{s.style.display=[...s.querySelectorAll('.card')].some(c=>c.style.display!=='none')?'':'none'})}
function qf(b,t){const tb=b.closest('details').querySelector('table');tb.querySelectorAll('tr[data-t]').forEach(r=>{r.style.display=(!t||(t==='chg'?r.dataset.chg==='1':r.dataset.t===t))?'':'none'})}
function openqa(n){document.getElementById('q').value='';stg=null;apply();const d=document.querySelector('#e'+n+' details.qa');if(d){d.open=true;setTimeout(()=>d.scrollIntoView({block:'start'}),50)}}
function zoom(i){const l=document.getElementById('lb');l.firstChild.src=i.src;l.style.display='flex'}
</script>"""
    page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RAG 실험 보고서</title><style>{CSS}</style></head><body>
<header><h1>스캔 PDF RAG 실험 보고서 — {esc(sm["doc"])}</h1>
<div class="hrow">자동 생성 {now} · 시험 {len(ex)}건 · <a href="#sum">결론</a><a href="#days">날짜별</a>{sec_links}<a href="#qaidx"><b>질문별 답변</b></a><a href="#log">시험 기록</a><a href="#oss">오픈소스</a><a href="#imp">개선 이력</a>
<input id="q" placeholder="검색 (예: 표, kordoc, CER)" oninput="apply()"> 단계: {chips}
글자 <button onclick="fs(-2)">작게</button><button onclick="fs(2)">크게</button></div></header>
<div class="wrap">
<h2 id="sum">1. 현재 결론</h2><div class="box"><b>지금까지 확정된 방식</b><div class="flow" style="margin-top:8px">{flow}</div></div>
<div class="box"><b>핵심 숫자</b><table style="margin-top:6px"><tr><th>항목</th><th>결과</th><th>근거 시험</th></tr>{kpi}</table></div>
<div class="box"><b>다음 할 일</b><ul>{nextt}</ul></div>
<h2 id="days">2. 날짜별 진행</h2><div class="days">{days}</div>
{"".join(sections)}
<h2 id="qaidx">질문별 답변 바로가기</h2><div class="box">질문마다 실제 답변·판정·검색된 쪽을 볼 수 있는 시험입니다. 누르면 그 시험의 답변 표가 바로 펼쳐집니다.<ul>{"".join(f'<li><a href="#e{e["no"]}" onclick="openqa({e["no"]})">#{e["no"]} {esc(e["title"])}</a></li>' for e in reversed(ex) if e.get("qa"))}</ul></div>
<h2 id="log">3. 시험 기록 (과정 + 결과 + 이미지)</h2><p class="small">이미지를 누르면 크게 보입니다. 상태가 빨간 '정정'인 시험은 결론을 뒤집거나 무효로 한 것입니다.</p>
{"".join(secs)}
<h2 id="oss">4. 사용한 오픈소스와 사용 이유</h2><table class="imp"><tr><th>이름</th><th>어디에 썼나</th><th>왜 썼나</th><th>라이선스</th><th>오프라인</th><th>근거 시험</th></tr>{oss}</table>
<h2 id="imp">5. 개선 이력 (문제 → 원인 → 적용 → 결과)</h2>{imp_html}
<h2>6. 이 보고서는 어떻게 만들어지나</h2><div class="box small">기록 파일 <code>{esc(REG)}</code>에 시험 한 건씩 쌓이고, <code>build_auto_report.py</code>가 이 HTML을 다시 만듭니다.
이미지는 파일 안에 들어 있어 이 HTML 하나만 다른 PC로 옮겨도 그대로 보입니다(인터넷 불필요).</div>
</div><div id="lb" onclick="this.style.display='none'"><img></div>{JS}</body></html>"""
    open(OUT, "w", encoding="utf-8").write(page)
    try: shutil.copy(OUT, VAULT_COPY)
    except Exception as e: print("vault copy failed", e)
    print("saved", OUT, f"{os.path.getsize(OUT)/1e6:.1f}MB", "entries", len(ex), "excel rows added", added)


if __name__ == "__main__":
    build()
