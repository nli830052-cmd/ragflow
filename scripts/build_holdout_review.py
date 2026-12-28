"""확인용 질문 초안 검토 페이지 (report/확인용질문_검토.html). 질문마다 카드 한 장: 좋음/고침/빼기와 메모를 고르고 [결과 복사]로 넘겨받는다.
Usage: python -X utf8 scripts/build_holdout_review.py"""
import html, json, re, shutil
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
Q = json.load(open(r"C:\lyn\dify-lab\data\hansu\holdout\questions_holdout_draft.json", encoding="utf-8"))
TYPE = {"body": "본문", "table": "표", "paraphrase": "다른 표현", "short": "짧은 질문", "unanswerable": "답 없음", "ambiguous": "모호", "multiturn": "멀티턴"}
HINT = {"body": "교재 문장 그대로에 가까운 질문", "table": "표의 값을 묻는 질문", "paraphrase": "교재와 다른 일상 표현으로 물음", "short": "검색창에 치듯 짧게 물음",
        "unanswerable": "문서에 답이 없어야 함", "ambiguous": "대상이 여러 개라 되묻거나 나열해야 함", "multiturn": "앞 질문에 이어서 물음"}
GOOD = {"unanswerable": "'문서에서 찾을 수 없습니다'만 답해야 정답", "ambiguous": "되묻거나 두 가지 이상을 나열해야 정답"}


def answer(q):
    if q["type"] in GOOD: return GOOD[q["type"]]
    return " 그리고 ".join(k.replace("\\", "").replace("|", " 또는 ").replace(",?", ",") for k in q["keys"])


def ask(q):
    if q.get("turns"): return "".join(f"<div class='turn'><span>{i}턴</span>{E(t)}</div>" for i, t in enumerate(q["turns"], 1))
    return f"<div class='q'>{E(q['question'])}</div>"


cards = []
for q in Q:
    pg = f"<a href='http://127.0.0.1:8100/page_img/p{q['page']:03d}.jpg' target='_blank'>원본 {q['page']}쪽 열기</a>" if q["page"] else ""
    cards.append(f"""<div class="card" data-id="{q['id']}" data-t="{q['type']}">
 <div class="head"><b>{q['id']}</b><span class="tag {q['type']}">{TYPE[q['type']]}</span><span class="hint">{HINT[q['type']]}</span></div>
 {ask(q)}
 <div class="grid"><div><div class="lbl">제안 정답</div><div class="ans">{E(answer(q))}</div></div>
  <div><div class="lbl">근거 {pg}</div><div class="ev">{E(q['evidence'])}</div></div></div>
 <div class="rv"><label><input type="radio" name="{q['id']}" value="좋음" checked> 좋음</label><label><input type="radio" name="{q['id']}" value="고침"> 고침</label><label><input type="radio" name="{q['id']}" value="빼기"> 빼기</label>
  <input type="text" class="memo" placeholder="고칠 내용 (예: 질문을 '…'로, 정답은 …)"></div></div>""")
counts = "".join(f"<button class='f' data-t='{t}'>{TYPE[t]} {sum(q['type'] == t for q in Q)}</button>" for t in TYPE)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>확인용 질문 초안 검토</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f7f9;color:#1f2937;font:15px/1.6 system-ui,"Malgun Gothic",sans-serif}}
.top{{position:sticky;top:0;z-index:5;background:#0f172a;color:#e2e8f0;padding:12px 24px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}}
.top h1{{font-size:17px;margin:0 12px 0 0}}.top .sp{{flex:1}}#prog{{font-size:13px;color:#cbd5e1}}
.btn{{border:0;background:#2563eb;color:#fff;border-radius:8px;padding:7px 16px;font-size:14px;cursor:pointer}}
.wrap{{max-width:980px;margin:0 auto;padding:18px 20px 60px}}
.intro{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin-bottom:14px}}.intro ol{{margin:6px 0 0;padding-left:20px}}
.fs{{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}}.f{{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:3px 12px;cursor:pointer;font-size:13px}}.f.on{{background:#1f2937;color:#fff;border-color:#1f2937}}
.card{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin:10px 0}}.card.fix{{border-color:#f59e0b;background:#fffbeb}}.card.drop{{opacity:.55;border-style:dashed}}
.head{{display:flex;gap:10px;align-items:center;margin-bottom:6px}}.head b{{font-size:13px;color:#6b7280}}.hint{{font-size:12.5px;color:#6b7280}}
.tag{{font-size:12px;border-radius:6px;padding:1px 8px;background:#e0e7ff;color:#3730a3}}.tag.unanswerable{{background:#fee2e2;color:#991b1b}}.tag.ambiguous{{background:#fef3c7;color:#92400e}}.tag.multiturn{{background:#dcfce7;color:#166534}}.tag.paraphrase,.tag.short{{background:#f3e8ff;color:#6b21a8}}
.q{{font-size:17px;font-weight:600;margin:2px 0 10px}}.turn{{font-size:16px;font-weight:600;margin:2px 0}}.turn span{{display:inline-block;font-size:12px;font-weight:400;color:#6b7280;width:38px}}
.grid{{display:grid;grid-template-columns:1fr 1.3fr;gap:12px;margin-top:8px}}@media (max-width:720px){{.grid{{grid-template-columns:1fr}}}}
.lbl{{font-size:12px;color:#6b7280}}.lbl a{{margin-left:6px;color:#2563eb}}.ans{{font-weight:600;color:#065f46}}.ev{{font-size:13.5px;color:#374151;background:#f9fafb;border-radius:8px;padding:6px 10px}}
.rv{{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:12px;padding-top:10px;border-top:1px solid #f1f5f9}}.rv label{{cursor:pointer}}
.memo{{flex:1;min-width:260px;padding:7px 10px;border:1px solid #d1d5db;border-radius:8px;font-size:14px}}
#out{{width:100%;height:110px;margin-top:10px;border:1px solid #d1d5db;border-radius:8px;padding:8px}}
</style></head><body>
<div class="top"><h1>확인용 질문 초안 검토 ({len(Q)}개)</h1><span id="prog"></span><span class="sp"></span><button class="btn" id="cp">결과 복사</button></div>
<div class="wrap">
<div class="intro">엔진을 고칠 때 쓰지 않은 쪽에서 만든 질문입니다. 검토가 끝나면 엔진을 고치지 않고 <b>한 번만</b> 채점합니다. 질문마다 확인해 주세요.
<ol><li>사용자가 실제로 할 법한 질문인가</li><li>제안 정답이 맞는가 ('원본 쪽 열기'로 확인, 엔진 서버가 켜져 있어야 함)</li><li>답 없음 질문에 정말 답이 없는가 / 모호 질문이 정말 대상이 여러 개인가</li></ol>
고칠 것만 '고침'이나 '빼기'로 바꾸고 메모를 적은 뒤, 위의 <b>[결과 복사]</b>를 눌러 붙여 넣어 주세요.</div>
<div class="fs"><button class="f on" data-t="">전체 {len(Q)}</button>{counts}</div>
{"".join(cards)}
<textarea id="out" readonly placeholder="[결과 복사]를 누르면 여기에도 결과가 나옵니다"></textarea>
</div><script>
const C=[...document.querySelectorAll('.card')];
function prog(){{const v=C.map(c=>c.querySelector('input[type=radio]:checked').value);document.getElementById('prog').textContent=`좋음 ${{v.filter(x=>x==='좋음').length}} · 고침 ${{v.filter(x=>x==='고침').length}} · 빼기 ${{v.filter(x=>x==='빼기').length}}`;
  C.forEach((c,i)=>{{c.classList.toggle('fix',v[i]==='고침');c.classList.toggle('drop',v[i]==='빼기')}})}}
C.forEach(c=>c.querySelectorAll('input[type=radio]').forEach(r=>r.onchange=prog));prog();
document.querySelectorAll('.f').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.f').forEach(x=>x.classList.toggle('on',x===b));C.forEach(c=>c.style.display=!b.dataset.t||c.dataset.t===b.dataset.t?'':'none')}});
document.getElementById('cp').onclick=()=>{{const bad=C.map(c=>({{id:c.dataset.id,v:c.querySelector('input[type=radio]:checked').value,m:c.querySelector('.memo').value.trim(),q:(c.querySelector('.q')||c).innerText.split('\\n')[0]}})).filter(x=>x.v!=='좋음'||x.m);
  const txt='확인용 질문 검토 결과 '+(C.length-bad.length)+'/'+C.length+' 좋음'+bad.map(x=>' / '+x.id+' '+x.v+(x.m?': '+x.m:'')).join('');
  const o=document.getElementById('out');o.value=txt;o.select();if(navigator.clipboard)navigator.clipboard.writeText(txt);document.getElementById('cp').textContent='복사했습니다';setTimeout(()=>document.getElementById('cp').textContent='결과 복사',1500)}};
</script></body></html>"""
open(f"{R}/확인용질문_검토.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/확인용질문_검토.html", VAULT)
print("saved", len(Q), "dify:", len(re.findall("dify", h, re.I)))
