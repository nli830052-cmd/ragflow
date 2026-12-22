"""질문 검토 페이지: 질문마다 카드 한 장. EVAL_SET=eval200 → report/예상질문200_검토.html, EVAL_SET=evaltype → report/유형별질문_검토.html
카드: 질문, 기대 답과 근거 쪽(원본 스캔 열기), 엔진 답, 엔진이 가져온 근거 쪽(스캔 열기), 자동 표시(근거쪽 일치·핵심어 포함).
질문 유형별 체크 항목(근거 쪽·답 내용·숫자/단위/기호·그림·두 근거)에 체크하고, 문제가 있으면 '문제 있음'과 메모. [결과 복사]로 넘긴다 (브라우저에 자동 저장).
Usage: [EVAL_SET=evaltype] python -X utf8 scripts/build_eval200_review.py"""
import collections, html, json, os, re
SET = os.environ.get("EVAL_SET", "eval200")
TITLE, OUT = {"eval200": ("예상질문 200 검토", "예상질문200_검토.html"), "evaltype": ("유형별 질문 검토", "유형별질문_검토.html"), "eval100": ("핵심질문 100 검토", "핵심질문100_검토.html")}[SET]
R = r"C:\lyn\dify-lab\report"; E = html.escape
ROWS = [json.loads(l) for l in open(rf"C:\lyn\dify-lab\data\{SET}\results.jsonl", encoding="utf-8") if l.strip()]
BOOK = {0: "1권 1부", 1: "1권 2부", 2: "2권 1부", 3: "2권 2부", 4: "3권 1부", 5: "3권 2부"}
API = "http://127.0.0.1:8100"


def pname(p): return f"{BOOK.get(p // 1000, '?')} {p % 1000}쪽"


def plink(p): return f"<a href='{API}/page_img/p{p}.jpg' target='_blank'>{pname(p)}</a>"


def flag(v, yes, no):
    if v is None: return ""
    return f"<span class='fl {'ok' if v else 'bad'}'>{yes if v else no}</span>"


def checks(r):
    t = r["type"]
    if t == "답없음": return ["모른다고 답함(지어내지 않음)"]
    if t == "모호": return ["되묻거나 여러 후보를 보여줌"]
    c = ["근거 쪽 맞음", "답 내용 맞음"]
    if re.search(r"\d", r["expect"]): c.append("숫자·단위·기호(≤ < ± ×10ⁿ) 정확")
    if "그림" in t: c.append("그림을 제대로 보여줌")
    if "+" in t or t == "파일간": c.append("두 근거를 모두 반영")
    return c


ORDER = ["본문", "표", "그림", "본문+표", "표+표", "본문+그림", "파일간", "단위·표기", "답없음", "모호"]
ROWS.sort(key=lambda r: (ORDER.index(r["type"]) if r["type"] in ORDER else 99, r["id"]))
cards = []
for r in ROWS:
    lp = r.get("lib_pages") or ([r["lib_page"]] if r["lib_page"] else [])
    exp = " + ".join(plink(p) for p in lp) if lp else "(문서에 없음)"
    cb = "".join(f"<label class='ck'><input type='checkbox' data-c='{i}'> {E(c)}</label>" for i, c in enumerate(checks(r)))
    got = ", ".join(plink(p) for p in r.get("pages") or r.get("cited") or []) or "(없음)"
    top = "".join(f"<li>{plink(t['page'])} {E(t['text'][:110])}</li>" for t in r.get("top", []) if t.get("page") is not None)
    cards.append(f"""<div class="card" data-id="{r['id']}" data-ok="{1 if r['ok'] else 0}" data-t="{E(r['type'])}" data-n="{len(checks(r))}">
 <div class="head"><b>{r['id']}</b><span class="tag">{E(r['type'])}</span>{flag(r['page_ok'], '근거쪽 일치', '근거쪽 다름')}{flag(r['key_ok'], '핵심어 포함', '핵심어 없음')}<span class="sec">{r['sec']}초</span></div>
 <div class="q">{E(r['q'])}</div>
 <div class="grid"><div><div class="lbl">기대 답 · 근거 {exp}</div><div class="exp">{E(r['expect'])}</div></div>
  <div><div class="lbl">엔진 답 · 가져온 근거: {got}</div><div class="ans">{E(r['answer'])}</div></div></div>
 <details><summary>엔진이 찾은 근거 상위 5개</summary><ul>{top}</ul></details>
 <div class="rv">{cb}<label class="ck pb"><input type="checkbox" class="bad"> 문제 있음</label>
  <input type="text" class="memo" placeholder="문제 내용 (예: 답은 맞는데 근거 쪽이 엉뚱함)"></div></div>""")
n = len(ROWS); ok = sum(r["ok"] for r in ROWS); tc = collections.Counter(r["type"] for r in ROWS)
tbtn = "".join(f'<button class="f" data-k="t:{t}">{t} {tc[t]}</button>' for t in ORDER if tc[t])
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{TITLE}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f7f9;color:#1f2937;font:15px/1.6 system-ui,"Malgun Gothic",sans-serif}}
.top{{position:sticky;top:0;z-index:5;background:#0f172a;color:#e2e8f0;padding:12px 24px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}}
.top h1{{font-size:17px;margin:0 12px 0 0}}.sp{{flex:1}}#prog{{font-size:13px;color:#cbd5e1}}
.btn{{border:0;background:#2563eb;color:#fff;border-radius:8px;padding:7px 16px;font-size:14px;cursor:pointer}}
.wrap{{max-width:1100px;margin:0 auto;padding:18px 20px 60px}}
.intro{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin-bottom:14px}}
.fs{{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}}.f{{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:3px 12px;cursor:pointer;font-size:13px}}.f.on{{background:#1f2937;color:#fff}}
.card{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin-bottom:12px}}.card.done{{border-left:5px solid #16a34a}}.card.prob{{border-left:5px solid #dc2626}}
.head{{display:flex;gap:8px;align-items:center;flex-wrap:wrap}}.tag{{background:#eef2ff;color:#3730a3;border-radius:6px;padding:0 8px;font-size:12px}}.sec{{margin-left:auto;color:#9ca3af;font-size:12px}}
.fl{{border-radius:6px;padding:0 8px;font-size:12px}}.fl.ok{{background:#dcfce7;color:#166534}}.fl.bad{{background:#fee2e2;color:#991b1b}}
.q{{font-size:16px;font-weight:600;margin:8px 0}}.grid{{display:grid;grid-template-columns:1fr 1.4fr;gap:14px}}
.lbl{{font-size:12px;color:#6b7280;margin-bottom:2px}}.exp{{background:#f0fdf4;border-radius:8px;padding:8px 10px}}.ans{{background:#f8fafc;border-radius:8px;padding:8px 10px;white-space:pre-wrap}}
details{{margin-top:8px;font-size:13px;color:#4b5563}}.rv{{display:flex;gap:14px;align-items:center;margin-top:10px;flex-wrap:wrap}}.ck{{font-size:13px;white-space:nowrap}}.pb{{color:#b91c1c}}.memo{{flex:1;min-width:260px;border:1px solid #d1d5db;border-radius:8px;padding:6px 10px}}
a{{color:#2563eb}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body>
<div class="top"><h1>{TITLE}</h1><span id="prog"></span><span class="sp"></span><button class="btn" id="save">파일로 저장</button><button class="btn" id="copy">결과 복사</button></div>
<textarea id="box" style="display:none;width:100%;height:160px;margin:8px 0" readonly></textarea><div class="wrap"><div class="intro">교재 6개 파일 전체(한 교재)에서 쪽 수에 비례해 뽑은 질문입니다. 질문마다 <b>기대 답과 원본 근거 쪽</b>, <b>엔진 답과 엔진이 가져온 근거 쪽</b>을 나란히 보여 줍니다.
쪽 이름을 누르면 원본 스캔이 열립니다. 자동 표시: 엔진 근거가 기대 쪽 ±1쪽이면 '근거쪽 일치', 기대 답의 핵심어가 엔진 답에 있으면 '핵심어 포함'.
자동 판정 {ok}/{n} 통과. 카드마다 맞는 항목에 <b>체크</b>하세요(모두 체크하면 초록). 틀린 것이 있으면 <b>문제 있음</b>과 메모(빨강). 다 보신 뒤 [결과 복사]로 붙여 주세요. 체크는 이 브라우저에 저장됩니다.<br>
질문 유형: 본문(글), 표(표 한 칸), 그림(그림 보여주기·그림 안 글자), 본문+표 / 표+표 / 본문+그림(두 근거를 합쳐야 답), 파일간(다른 권의 두 쪽), 단위·표기(숫자·단위·부등호·지수 표기까지 정확한지), 답없음(교재에 없는 것), 모호(대상이 불분명).</div>
<div class="fs"><button class="f on" data-k="all">전체 {n}</button><button class="f" data-k="bad">자동 판정 X {n - ok}</button><button class="f" data-k="todo">아직 안 봄</button><button class="f" data-k="prob">문제 표시</button></div><div class="fs">{tbtn}</div>
{''.join(cards)}</div>
<script>
const K='review_{SET}';let S=JSON.parse(localStorage.getItem(K)||'{{}}');const save=()=>{{localStorage.setItem(K,JSON.stringify(S));fetch('/review-data/{SET}',{{method:'POST',body:JSON.stringify(S)}}).catch(()=>{{}});}};
const st=c=>{{const s=S[c.dataset.id]||{{}};const n=(s.c||[]).length;return s.b?'prob':(n>=+c.dataset.n?'done':(n||s.m?'part':''));}};
function paint(){{let d=0,p=0;document.querySelectorAll('.card').forEach(c=>{{const x=st(c);c.classList.toggle('done',x==='done');c.classList.toggle('prob',x==='prob');if(x==='done')d++;if(x==='prob')p++;}});document.getElementById('prog').textContent=`다 맞음 ${{d}} · 문제 ${{p}} / {n}`;}}
document.querySelectorAll('.card').forEach(c=>{{const id=c.dataset.id,s=S[id]||{{}};
 c.querySelectorAll('input[data-c]').forEach(x=>{{x.checked=(s.c||[]).includes(+x.dataset.c);x.onchange=()=>{{const o=S[id]||{{}};const a=new Set(o.c||[]);x.checked?a.add(+x.dataset.c):a.delete(+x.dataset.c);S[id]={{...o,c:[...a]}};save();paint();}};}});
 const b=c.querySelector('.bad');b.checked=!!s.b;b.onchange=()=>{{S[id]={{...(S[id]||{{}}),b:b.checked}};save();paint();}};
 c.querySelector('.memo').value=s.m||'';c.querySelector('.memo').oninput=e=>{{S[id]={{...(S[id]||{{}}),m:e.target.value}};save();paint();}};}});
document.querySelectorAll('.f').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.f').forEach(x=>x.classList.remove('on'));b.classList.add('on');const k=b.dataset.k;
 document.querySelectorAll('.card').forEach(c=>{{const x=st(c);c.style.display=(k==='all'||(k==='bad'&&c.dataset.ok==='0')||(k==='todo'&&!x)||(k==='prob'&&x==='prob')||(k==='t:'+c.dataset.t))?'':'none';}});}});
function dump(){{return [...document.querySelectorAll('.card')].filter(c=>st(c)).map(c=>{{const s=S[c.dataset.id];const L=[...c.querySelectorAll('input[data-c]')].map(x=>(x.checked?'✔':'✘')+x.parentNode.textContent.trim());return [c.dataset.id,c.dataset.t,s.b?'문제':'—',L.join(' / '),s.m||''].join('\\t');}}).join('\\n');}}
document.getElementById('copy').onclick=()=>{{const t=dump(),box=document.getElementById('box');box.style.display='block';box.value=t;box.focus();box.select();let ok=false;try{{ok=document.execCommand('copy');}}catch(e){{}}document.getElementById('prog').textContent=ok?'복사됨 '+t.split('\\n').length+'개':'아래 상자 내용을 직접 복사(Ctrl+C)하세요';}};
document.getElementById('save').onclick=()=>{{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([dump()],{{type:'text/plain;charset=utf-8'}}));a.download='review_{SET}.txt';a.click();}};
fetch('/review-data/{SET}').then(r=>r.json()).then(d=>{{if(Object.keys(S).length===0&&Object.keys(d).length){{S=d;localStorage.setItem(K,JSON.stringify(S));location.reload();}}}}).catch(()=>{{}});
paint();
</script></body></html>"""
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h)
print("written", f"{R}/{OUT}", n, "cards, auto ok", ok)
