"""시험 질문 128개를 직접 물어보며 확인할 수 있는 목록 페이지(report/질문목록.html)를 만든다.
Usage: python -X utf8 scripts/build_question_list.py"""
import ast, html, json, re, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
from stage_nav import CSS, topbar
import qa_judge as J

ROOT = r"C:\lyn\dify-lab"; D = ROOT + r"\data\hansu"
src = open(ROOT + r"\scripts\answer_eval.py", encoding="utf-8").read()
KEYS = ast.literal_eval(src[src.index("KEYS = ") + 7: src.index("\nap = argparse")].strip())
Q = []
for f in ["questions", "questions_extra", "questions_amb", "questions_gap"]:
    Q += json.load(open(f"{D}\\{f}.json", encoding="utf-8"))
R = {x["id"]: x for x in json.load(open(D + r"\qa_graded_gemma3n_e4b_F1.json", encoding="utf-8"))}
for x in R.values():                                  # 답 없음·모호 질문은 엄격 기준으로 다시 판정
    if x["type"] == "unanswerable": x["ok"] = J.refusal_only(x["answer"])
    if x["type"] == "ambiguous": x["ok"] = J.ambiguous_kind(x["answer"]) != "단정"
TYPE = {"body": "본문", "table": "표", "figure": "그림", "unanswerable": "답 없음", "ambiguous": "모호"}
API = "http://127.0.0.1:8100"
E = html.escape


def key_text(k):
    return " 또는 ".join(p.replace(",?", ",").replace("\\", "").replace("?", "") for p in k.split("|"))


def expect(q):
    t = q["type"]
    if t == "unanswerable": return "「문서에서 찾을 수 없습니다」라고 답해야 정답"
    if t == "ambiguous": return "어느 것인지 되묻거나, 해당하는 값을 여러 개 함께 알려 주면 정답"
    if t == "figure": return f'아래 그림이 답에 붙어야 정답<br><a href="{API}/figs/{q["evidence"]}.png" target="_blank">정답 그림 열기</a>'
    keys = KEYS.get(q["id"], q.get("keys", []))
    out = "답에 들어가야 할 말: " + " · ".join(f"<b>{E(key_text(k))}</b>" for k in keys) if keys else ""
    if q.get("evidence"): out += f'<div class="ev">원문 근거(띄어쓰기 없음): {E(str(q["evidence"]))}</div>'
    return out


rows = []
for q in Q:
    r = R[q["id"]]; ok = r["ok"]; pg = q.get("page")
    page = f'<a href="{API}/page_img/p{pg:03d}.jpg" target="_blank">{pg}쪽</a>' if pg else "-"
    ans = E(re.sub(r"!\[[^\]]*\]\([^)]*\)", "[그림]", r["answer"]))
    rows.append(f'<tr data-t="{q["type"]}" data-ok="{int(ok)}" data-id="{q["id"]}"><td class="ck"><input type="checkbox" aria-label="{q["id"]}번 물어봄"></td><td>{q["id"]}</td><td>{TYPE[q["type"]]}</td>'
                f'<td><div class="q">{E(q["question"])}</div><button class="cp">복사</button></td><td>{expect(q)}</td><td>{page}</td>'
                f'<td><span class="{"o" if ok else "x"}">{"정답" if ok else "오답"}</span><details><summary>지난 답 보기</summary>{ans}</details></td></tr>')
n_ok = sum(R[q["id"]]["ok"] for q in Q)
btns = "".join(f'<button class="f" data-f="{k}">{v} {sum(q["type"] == k for q in Q)}</button>' for k, v in TYPE.items())

page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>시험 질문 목록 {len(Q)}개</title><style>{CSS}
body{{margin:0;font:14px/1.6 'Malgun Gothic',sans-serif;background:#f8fafc;color:#0f172a}}main{{max-width:1200px;margin:0 auto;padding:20px}}
.bar{{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}}button{{font:inherit;border:1px solid #cbd5e1;background:#fff;border-radius:8px;padding:4px 10px;cursor:pointer}}
button.on{{background:#2563eb;color:#fff;border-color:#2563eb}}input{{font:inherit;padding:4px 10px;border:1px solid #cbd5e1;border-radius:8px;min-width:220px}}
table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #e2e8f0;padding:8px;text-align:left;vertical-align:top}}th{{background:#f1f5f9}}
.ck{{text-align:center;cursor:pointer;width:56px}}.ck input{{width:20px;height:20px;cursor:pointer}}tr.done{{background:#ecfdf5}}
.q{{font-weight:700;margin-bottom:4px}}.cp{{font-size:12px;padding:1px 8px}}.ev{{color:#64748b;font-size:12px;word-break:break-all}}
.o{{color:#15803d;font-weight:700}}.x{{color:#b91c1c;font-weight:700}}details{{font-size:13px;max-width:320px}}summary{{cursor:pointer;color:#475569}}
</style></head><body>{topbar("")}<main>
<h1>시험 질문 목록 {len(Q)}개</h1>
<p>「복사」를 누르고 <a href="{API}/" target="_blank">RAG 대화 화면</a>에 붙여 넣어 물어보세요. 지난 시험에서는 {len(Q)}개 중 <b>{n_ok}개 정답</b>이었습니다(현재 설정, 자동 채점).
자동 채점은 핵심어가 있는지를 보므로, 맞는 답이 오답으로, 틀린 답이 정답으로 표시될 수 있습니다. 쪽 번호는 PDF 쪽 번호입니다.</p>
<p>왼쪽 <b>물어봄</b> 칸에 체크해 두세요(「복사」를 누르면 자동으로 체크됩니다). 체크는 이 브라우저에 저장되어 새로고침해도 남습니다.</p>
<div class="bar"><button class="f on" data-f="all">전체 {len(Q)}</button>{btns}<button class="f" data-f="bad">지난 오답 {len(Q) - n_ok}</button><button class="f" data-f="todo">안 물어본 것 <span id="nt"></span></button><button class="f" data-f="done">물어본 것 <span id="nd"></span></button><input id="s" placeholder="질문 검색"></div>
<table><thead><tr><th>물어봄</th><th>번호</th><th>유형</th><th>질문</th><th>정답 기준</th><th>정답 쪽</th><th>지난 결과</th></tr></thead><tbody>{"".join(rows)}</tbody></table></main>
<script>
let f='all';const s=document.getElementById('s');
function show(){{for(const r of document.querySelectorAll('tbody tr')){{const d=r.classList.contains('done');const m=f==='all'||(f==='bad'?r.dataset.ok==='0':f==='todo'?!d:f==='done'?d:r.dataset.t===f);
r.style.display=m&&r.querySelector('.q').textContent.toLowerCase().includes(s.value.toLowerCase())?'':'none';}}}}
const KEY='hansu-asked',asked=new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));
function paint(){{for(const r of document.querySelectorAll('tbody tr')){{const on=asked.has(r.dataset.id);r.classList.toggle('done',on);r.querySelector('.ck input').checked=on;}}
document.getElementById('nd').textContent=asked.size;document.getElementById('nt').textContent=document.querySelectorAll('tbody tr').length-asked.size;}}
function mark(r,on){{on?asked.add(r.dataset.id):asked.delete(r.dataset.id);localStorage.setItem(KEY,JSON.stringify([...asked]));paint();}}
document.querySelectorAll('.ck').forEach(c=>c.onclick=e=>{{const b=c.querySelector('input');if(e.target!==b)b.checked=!b.checked;mark(c.parentElement,b.checked);}});
paint();
document.querySelectorAll('.f').forEach(b=>b.onclick=()=>{{f=b.dataset.f;document.querySelectorAll('.f').forEach(x=>x.classList.toggle('on',x===b));show();}});
s.oninput=show;
document.querySelectorAll('.cp').forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.previousElementSibling.textContent).then(()=>{{mark(b.closest('tr'),true);b.textContent='복사됨';setTimeout(()=>b.textContent='복사',1200);}}));
</script></body></html>"""
open(ROOT + r"\report\질문목록.html", "w", encoding="utf-8").write(page)
print(len(Q), "questions,", n_ok, "ok, dify:", page.lower().count("dify"))
