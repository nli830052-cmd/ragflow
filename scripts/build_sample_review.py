"""LTR용 생성 질문 표본 30개를 사람이 확인하는 페이지(report/생성질문표본.html). 판정은 브라우저에 저장되고 '결과 복사'로 넘긴다.
Usage: python -X utf8 scripts/build_sample_review.py"""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage_nav import CSS, topbar
ROOT = r"C:\lyn\dify-lab"; D = ROOT + r"\data\hansu"; API = "http://127.0.0.1:8100"
S = json.load(open(D + r"\gen\sample30.json", encoding="utf-8"))
CH = {r["id"]: r for r in map(json.loads, open(D + r"\engine\chunks_C2p.jsonl", encoding="utf-8"))}
E = html.escape


def excerpt(text, answers):
    """the part of the source chunk around the answers, answers marked"""
    spans = []
    for a in answers:
        pat = r"\s*".join(map(re.escape, re.sub(r"\s", "", a)))
        m = re.search(pat, text)
        if m: spans.append(m.span())
    if not spans: return E(text[:600]), False
    out, end = "", 0
    for a, b in sorted(spans):
        lo = max(a - 220, end)
        if lo > end: out += " … "
        out += E(text[lo:a]) + "<mark>" + E(text[a:b]) + "</mark>"; end = b
        nxt = min([s[0] for s in spans if s[0] >= b] + [b + 180]); out += E(text[b:min(nxt, b + 180)]); end = min(nxt, b + 180)
    return out, len(spans) == len(answers)


cards, missing = [], 0
for n, q in enumerate(S, 1):
    parts = []
    for i, cid in enumerate(q["chunk_ids"]):
        ans = [q["answers"][i]] if len(q["chunk_ids"]) > 1 else q["answers"]
        body, ok = excerpt(CH[cid]["content"], ans); missing += not ok
        pg = q["pages"][i]
        parts.append(f'<div class="ex"><a href="{API}/page_img/p{pg:03d}.jpg" target="orig">{pg}쪽 원본 보기</a><pre>{body}</pre></div>')
    cards.append(f'<section class="c" data-n="{n}" data-id="{q["id"]}"><div class="h"><b>{n}.</b> <span class="t">{"두 곳을 합치는 질문" if q["type"] == "multi" else "값 하나 질문"}</span></div>'
                 f'<div class="q">{E(q["question"])}</div><div class="a">생성된 정답: <b>{E(" / ".join(q["answers"]))}</b></div>{"".join(parts)}'
                 '<div class="j"><button data-v="ok">쓸 만함</button><button data-v="q">질문이 이상함</button><button data-v="a">정답이 틀림·부족</button><button data-v="x">모르겠음</button></div></section>')

page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>생성 질문 표본 {len(S)}개 확인</title><style>{CSS}
body{{margin:0;font:15px/1.6 'Malgun Gothic',sans-serif;background:#f8fafc;color:#0f172a}}main{{max-width:900px;margin:0 auto;padding:20px}}
.sum{{position:sticky;top:44px;background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:10px 14px;z-index:5;display:flex;gap:12px;align-items:center;flex-wrap:wrap}}
.c{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:14px;margin:14px 0}}.c.done{{border-color:#93c5fd;background:#f0f9ff}}
.t{{font-size:12px;color:#64748b}}.q{{font-size:17px;font-weight:700;margin:4px 0}}.a{{margin-bottom:8px}}
pre{{white-space:pre-wrap;word-break:break-all;background:#f1f5f9;border-radius:8px;padding:8px;font:13px/1.55 'Malgun Gothic',sans-serif;margin:4px 0 8px}}mark{{background:#fde047}}
button{{font:inherit;border:1px solid #cbd5e1;background:#fff;border-radius:8px;padding:6px 12px;cursor:pointer}}.j{{display:flex;gap:6px;flex-wrap:wrap}}.j button.on{{background:#2563eb;color:#fff;border-color:#2563eb}}
</style></head><body>{topbar("")}<main><h1>생성 질문 표본 {len(S)}개 확인</h1>
<p>검색 순위를 학습시키는 데(LTR) 쓸 질문입니다. 시험 점수를 매기는 128문항과는 다른 것입니다. 각 질문마다 아래를 보고 단추를 하나 누르세요.</p>
<ul><li><b>쓸 만함</b>: 사람이 물을 만하고, 생성된 정답이 원문(노란 표시)과 맞음</li><li><b>질문이 이상함</b>: 무엇을 묻는지 모르겠거나, 답이 여러 개일 수 있음</li><li><b>정답이 틀림·부족</b>: 질문에 맞는 답이 아님</li></ul>
<p>질문이 이상하거나 정답이 틀린 것이 <b>3개를 넘으면(10% 초과)</b> 생성 기준을 고쳐 다시 만듭니다.</p>
<div class="sum"><span id="s"></span><button id="cp">결과 복사</button><span id="m" class="t">다 누른 뒤 '결과 복사' → 대화창에 붙여 넣어 주세요.</span></div>{"".join(cards)}</main>
<script>
const KEY='hansu-sample30',v=JSON.parse(localStorage.getItem(KEY)||'{{}}'),cs=[...document.querySelectorAll('.c')];
function paint(){{const c={{ok:0,q:0,a:0,x:0}};for(const s of cs){{const x=v[s.dataset.id];s.classList.toggle('done',!!x);if(x)c[x]++;s.querySelectorAll('.j button').forEach(b=>b.classList.toggle('on',b.dataset.v===x));}}
document.getElementById('s').textContent=`확인 ${{Object.keys(v).length}} / ${{cs.length}} · 쓸 만함 ${{c.ok}} · 질문 이상 ${{c.q}} · 정답 틀림 ${{c.a}} · 모름 ${{c.x}}`;}}
document.querySelectorAll('.j button').forEach(b=>b.onclick=()=>{{const s=b.closest('.c');v[s.dataset.id]=b.dataset.v;localStorage.setItem(KEY,JSON.stringify(v));paint();}});
document.getElementById('cp').onclick=()=>{{const name={{ok:'쓸만함',q:'질문이상',a:'정답틀림',x:'모름'}};const t='표본 확인 결과 '+Object.keys(v).length+'/'+cs.length+'\\n'+cs.filter(s=>v[s.dataset.id]&&v[s.dataset.id]!=='ok').map(s=>`${{s.dataset.n}}번(id ${{s.dataset.id}}) ${{name[v[s.dataset.id]]}}: ${{s.querySelector('.q').textContent}}`).join('\\n');
navigator.clipboard.writeText(t).then(()=>document.getElementById('m').textContent='복사했습니다. 대화창에 붙여 넣어 주세요.');}};
paint();
</script></body></html>"""
open(ROOT + r"\report\생성질문표본.html", "w", encoding="utf-8").write(page)
print("cards", len(cards), "excerpts without the answer found", missing, "dify:", page.lower().count("dify"))
