"""일상어 사전 검토 페이지 (report/일상어사전_검토.html): 용어마다 카드 한 장, 원문 문장 옆에서 LLM 후보를 맞음으로 체크하거나 직접 추가한다.
Usage: python -X utf8 scripts/build_colloq_review.py"""
import html, json, re, shutil
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = html.escape
T = json.load(open(r"C:\lyn\dify-lab\data\hansu\colloq\candidates.json", encoding="utf-8"))
cards = []
for i, t in enumerate(T, 1):
    src = "".join(f"<div class='src'><a href='http://127.0.0.1:8100/page_img/p{s['page']:03d}.jpg' target='_blank'>{s['page']}쪽</a> {E(s['text'])}</div>" for s in t["sources"])
    cand = "".join(f"<label class='c'><input type='checkbox' value='{j}'> {E(c)}</label>" for j, c in enumerate(t["candidates"], 1))
    cards.append(f"""<div class="card" data-i="{i}"><div class="head"><b>{i}</b><span class="term">{E(t['term'])}</span><span class="n">교재에 {t['count']}번</span></div>
 <div class="lbl">원문</div>{src}
 <div class="lbl">일상 표현 후보 — 원문과 같은 대상을 가리키면 체크</div><div class="cs">{cand}</div>
 <input type="text" class="add" placeholder="직접 추가 (여러 개는 / 로 구분, 예: 뚜껑 고리 / 밀봉 고리)"></div>""")
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>일상어 사전 검토</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f7f9;color:#1f2937;font:15px/1.6 system-ui,"Malgun Gothic",sans-serif}}
.top{{position:sticky;top:0;z-index:5;background:#0f172a;color:#e2e8f0;padding:12px 24px;display:flex;gap:12px;align-items:center}}.top h1{{font-size:17px;margin:0}}.sp{{flex:1}}#prog{{font-size:13px;color:#cbd5e1}}
.btn{{border:0;background:#2563eb;color:#fff;border-radius:8px;padding:7px 16px;font-size:14px;cursor:pointer}}
.wrap{{max-width:980px;margin:0 auto;padding:18px 20px 60px}}.intro{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin-bottom:14px}}
.card{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:14px 18px;margin:10px 0}}.card.done{{border-color:#10b981}}
.head{{display:flex;gap:10px;align-items:baseline}}.head b{{font-size:13px;color:#6b7280}}.term{{font-size:18px;font-weight:700}}.n{{font-size:12.5px;color:#6b7280}}
.lbl{{font-size:12px;color:#6b7280;margin-top:8px}}.src{{font-size:13.5px;background:#f9fafb;border-radius:8px;padding:5px 10px;margin:3px 0}}.src a{{color:#2563eb;margin-right:6px}}
.cs{{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 8px}}.c{{border:1px solid #d1d5db;border-radius:999px;padding:3px 12px;cursor:pointer}}.c:has(input:checked){{background:#ecfdf5;border-color:#10b981;color:#065f46;font-weight:600}}
.add{{width:100%;padding:7px 10px;border:1px solid #d1d5db;border-radius:8px;font-size:14px}}#out{{width:100%;height:110px;margin-top:10px;border:1px solid #d1d5db;border-radius:8px;padding:8px}}
</style></head><body>
<div class="top"><h1>일상어 사전 검토 ({len(T)}개 용어)</h1><span id="prog"></span><span class="sp"></span><button class="btn" id="cp">결과 복사</button></div>
<div class="wrap"><div class="intro">교재 용어마다 이 PC의 LLM이 일상 표현 후보 3개를 냈습니다. <b>원문 문장을 보고, 같은 대상을 가리키는 표현만 체크</b>해 주세요. 체크하지 않은 후보는 버립니다.
<br>예: '오-링' 후보 '고무 링'은 원문에 '은도금한 인코넬 재질'이라 틀림 → 체크하지 않음. 너무 넓은 표현(예: '물 저장 탱크'처럼 다른 탱크에도 맞는 말)도 체크하지 않는 것이 좋습니다.
<br>빠진 표현은 '직접 추가'에 적어 주세요. 체크된 짝만 검색할 때 질문에 전문 용어를 <b>덧붙이는</b> 데 씁니다(원래 질문은 그대로 둠). 다 끝나면 위의 <b>[결과 복사]</b>를 눌러 붙여 넣어 주세요.</div>
{"".join(cards)}<textarea id="out" readonly></textarea></div><script>
const C=[...document.querySelectorAll('.card')];
function prog(){{let n=0,k=0;C.forEach(c=>{{const m=c.querySelectorAll('input:checked').length+(c.querySelector('.add').value.trim()?1:0);c.classList.toggle('done',m>0);n+=m>0;k+=c.querySelectorAll('input:checked').length}});document.getElementById('prog').textContent=`체크한 용어 ${{n}}/${{C.length}} · 체크한 표현 ${{k}}`}}
C.forEach(c=>{{c.querySelectorAll('input').forEach(x=>x.addEventListener('input',prog))}});prog();
document.getElementById('cp').onclick=()=>{{const p=C.map(c=>{{const s=[...c.querySelectorAll('input:checked')].map(x=>x.value).join(','),a=c.querySelector('.add').value.trim();return s||a?c.dataset.i+':'+s+(a?'+'+a:''):''}}).filter(Boolean);
  const txt='일상어 사전 검토 '+p.join(' ; ');const o=document.getElementById('out');o.value=txt;o.select();if(navigator.clipboard)navigator.clipboard.writeText(txt);
  document.getElementById('cp').textContent='복사했습니다';setTimeout(()=>document.getElementById('cp').textContent='결과 복사',1500)}};
</script></body></html>"""
open(f"{R}/일상어사전_검토.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/일상어사전_검토.html", VAULT)
print("saved", len(T), "dify:", len(re.findall("dify", h, re.I)))
