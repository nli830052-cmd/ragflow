"""Question -> answer viewer with element-wise grading and human grading boxes: viewer/hansu_qa.html
Reads data/hansu/qa_graded_C8v4.json (made by grade_answers.py). Images come from local files. Human grades are kept in the browser (localStorage) and can be downloaded as JSON."""
import html, json, re, collections
D = r"C:\lyn\dify-lab"; H = f"{D}/data/hansu"
esc = html.escape
R = json.load(open(f"{H}/qa_graded_C8v4.json", encoding="utf-8"))
TYPE = {"body": "본문", "table": "표", "figure": "그림", "unanswerable": "답 없음", "ambiguous": "대상 불명확"}
EL = [("value", "값/판정"), ("subject", "대상 명시"), ("unit", "단위"), ("source", "출처 쪽"), ("grounding", "근거(숫자)"), ("figure", "그림"), ("refusal", "거절"), ("format", "형식")]
IMG = re.compile(r"!\[[^\]]*\]\(http://127\.0\.0\.1:8099/([^)]+)\)")


def render(ans):
    parts, last = [], 0
    for m in IMG.finditer(ans):
        parts.append(esc(ans[last:m.start()]).replace("\n", "<br>"))
        parts.append(f'<div><img class="pic" src="../data/hansu/figure_img/{esc(m.group(1))}" alt="{esc(m.group(1))}"></div>')
        last = m.end()
    parts.append(esc(ans[last:]).replace("\n", "<br>"))
    return "".join(parts) or '<span class="na">(빈 응답)</span>'


def card(x):
    g = x["grade"]; gp = x["gold_page"]; pages = [s["page"] for s in x["sources"] if s["page"]]
    SYM = {"ok": "○", "bad": "✕", "na": "–"}
    chips = "".join(f'<span class="chip {g[k]["v"]}" title="{esc(g[k]["d"])}">{lab} {SYM[g[k]["v"]]}</span>' for k, lab in EL if g[k]["v"] != "na")
    det = "".join(f'<li><b>{lab}</b> {"○" if g[k]["v"]=="ok" else "✕"} — {esc(g[k]["d"])}</li>' for k, lab in EL if g[k]["v"] != "na")
    errs = "".join(f'<span class="tag bad">{esc(e)}</span>' for e in g["errors"])
    src = " · ".join(f'{s["page"] if s["page"] else "?"}쪽({s["score"]})' for s in x["sources"]) or "-"
    hit = "" if not gp else (' <span class="tag ok">정답 쪽 검색됨</span>' if gp in pages else ' <span class="tag bad">정답 쪽 검색 안 됨</span>')
    sty = f' <span class="tag st">{esc(x["style"])}</span>' if x["style"] else ""
    main = "ok" if g["value"]["v"] == "ok" and not g["errors"] else ("mid" if g["value"]["v"] == "ok" else "bad")
    return (f'<div class="card" id="q{x["id"]}" data-id="{x["id"]}" data-type="{x["type"]}" data-res="{main}" data-err="{esc("|".join(g["errors"]))}">'
            f'<div class="hd"><span class="id">#{x["id"]}</span><span class="tag ty">{TYPE[x["type"]]}</span>{sty}{hit}<span class="sec">{x["sec"]}초</span></div>'
            f'<div class="q">Q. {esc(x["question"])}</div><div class="a">{render(x["answer"])}</div>'
            f'<div class="chips">{chips}{errs}</div>'
            f'<details><summary>채점 근거 보기</summary><ul>{det}</ul><div class="src">검색된 쪽(점수): {src}' + (f' · 정답 기준 쪽: {gp}쪽' if gp else '') + '</div></details>'
            f'<div class="hum">사람 채점: '
            f'<label><input type="radio" name="h{x["id"]}" value="정답" onchange="sv({x["id"]})"> 정답</label>'
            f'<label><input type="radio" name="h{x["id"]}" value="부분" onchange="sv({x["id"]})"> 부분 정답</label>'
            f'<label><input type="radio" name="h{x["id"]}" value="오답" onchange="sv({x["id"]})"> 오답</label>'
            f'<label><input type="radio" name="h{x["id"]}" value="환각" onchange="sv({x["id"]})"> 환각</label>'
            f' <input class="memo" id="m{x["id"]}" placeholder="메모(대상 누락, 출처 틀림 등)" oninput="sv({x["id"]})"></div></div>')


def count(pred, xs): return sum(1 for x in xs if pred(x))


rows = ""
for t, lab in TYPE.items():
    xs = [x for x in R if x["type"] == t]
    ok = count(lambda x: x["grade"]["value"]["v"] == "ok", xs); clean = count(lambda x: x["grade"]["value"]["v"] == "ok" and not x["grade"]["errors"], xs)
    rows += f"<tr><td>{lab}</td><td>{len(xs)}</td><td>{ok}/{len(xs)}</td><td>{clean}/{len(xs)}</td></tr>"
etab = collections.Counter(e for x in R for e in x["grade"]["errors"])
erows = "".join(f"<tr><td>{esc(k)}</td><td>{v}</td></tr>" for k, v in sorted(etab.items(), key=lambda z: -z[1]))
elrows = ""
for k, lab in EL:
    c = collections.Counter(x["grade"][k]["v"] for x in R)
    if c["ok"] + c["bad"]: elrows += f"<tr><td>{lab}</td><td>{c['ok']}</td><td>{c['bad']}</td><td>{c['na']}</td></tr>"
css = """body{font-family:'맑은 고딕',sans-serif;background:#f4f6fa;margin:0;color:#222}.w{max-width:1150px;margin:0 auto;padding:18px}h1{margin:0 0 4px}h2{margin:18px 0 6px;color:#1f3864}
.note{background:#fff8e1;border:1px solid #f0d98c;padding:8px 12px;border-radius:6px;font-size:13px;margin:8px 0}table{border-collapse:collapse;background:#fff;font-size:13px;margin:6px 12px 6px 0}th{background:#1f3864;color:#fff;padding:4px 10px}td{border:1px solid #ddd;padding:3px 10px}
.bar{position:sticky;top:0;background:#f4f6fa;padding:8px 0;z-index:5;border-bottom:1px solid #ccc}.bar button{margin:2px;padding:4px 10px;border:1px solid #888;background:#fff;border-radius:14px;cursor:pointer}.bar button.on{background:#1f3864;color:#fff}.bar input{padding:4px 8px;width:200px}
.card{background:#fff;border:1px solid #d5d9e2;border-radius:8px;padding:10px 14px;margin:10px 0}.card[data-res=ok]{border-left:5px solid #5aa95a}.card[data-res=mid]{border-left:5px solid #e0b030}.card[data-res=bad]{border-left:5px solid #d05050}
.hd{font-size:12px;margin-bottom:4px}.id{font-weight:bold;margin-right:6px}.tag{display:inline-block;padding:1px 7px;border-radius:10px;margin-right:4px;background:#e8eaf0;font-size:12px}
.tag.ok{background:#d9f2d9}.tag.bad{background:#fbd0d0}.tag.ty{background:#dbe5f7}.tag.st{background:#efe3f7}.sec{float:right;color:#888}.q{font-weight:bold;margin:4px 0}.a{background:#f8f9fc;border-left:3px solid #1f3864;padding:6px 10px}
.chips{margin:6px 0}.chip{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;margin:0 4px 3px 0;border:1px solid #ccc;cursor:help}.chip.ok{background:#e4f5e4}.chip.bad{background:#fde0e0}
details{font-size:12px;color:#555}.src{margin-top:4px;color:#666}.hum{margin-top:6px;font-size:13px;background:#f0f3fa;padding:5px 8px;border-radius:6px}.hum label{margin-right:10px}.memo{width:300px;padding:2px 6px}
.pic{max-width:520px;max-height:380px;border:1px solid #ccc;margin:6px 0}.na{color:#aaa}.small{font-size:12px;color:#666}.dl{margin-left:10px;padding:4px 10px;border:1px solid #1f3864;background:#1f3864;color:#fff;border-radius:6px;cursor:pointer}"""
js = """<script>
const KEY='hansu_qa_human_v1';let H={};try{H=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){H={}}
let ty='all',rs='all';
function sv(id){const r=document.querySelector('input[name=h'+id+']:checked');H[id]={g:r?r.value:'',m:document.getElementById('m'+id).value};try{localStorage.setItem(KEY,JSON.stringify(H))}catch(e){}cnt()}
function cnt(){const n=Object.values(H).filter(v=>v.g).length;document.getElementById('hn').textContent='사람 채점 '+n+'개 입력됨'}
function ld(){for(const id in H){const v=H[id];if(v.g){const r=document.querySelector('input[name=h'+id+'][value="'+v.g+'"]');if(r)r.checked=true}const m=document.getElementById('m'+id);if(m)m.value=v.m||''}cnt()}
function dl(){const out=[];document.querySelectorAll('.card').forEach(c=>{const id=c.dataset.id;const h=H[id]||{g:'',m:''};out.push({id:+id,question:c.querySelector('.q').textContent.slice(3),human:h.g,memo:h.m,errors:c.dataset.err})});
const b=new Blob([JSON.stringify(out,null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='hansu_qa_human_grades.json';a.click()}
function ap(){const s=document.getElementById('s').value.trim();let n=0;document.querySelectorAll('.card').forEach(c=>{const ok=(ty==='all'||c.dataset.type===ty)&&(rs==='all'||c.dataset.res===rs||(rs==='err'&&c.dataset.err))&&(!s||c.textContent.includes(s));c.style.display=ok?'':'none';if(ok)n++});document.getElementById('n').textContent=n+'개 표시'}
function setf(k,v,b){if(k==='t')ty=v;else rs=v;b.parentNode.querySelectorAll('button[data-k="'+k+'"]').forEach(x=>x.classList.remove('on'));b.classList.add('on');ap()}
</script>"""
btn = lambda k, v, t, on=False: f'<button data-k="{k}" class="{"on" if on else ""}" onclick="setf(\'{k}\',\'{v}\',this)">{t}</button>'
page = f"""<!doctype html><meta charset="utf-8"><title>질문과 답변 모음</title><style>{css}</style><div class="w">
<h1>질문과 답변 모음 (요소별 채점)</h1><div class="small">원자력계통기초 I (스캔 PDF 106쪽) · 질문 {len(R)}개 · 답변 모델 gemma3n:e4b(Ollama, 로컬) · 임베딩 bge-m3 + 리랭커 bge-reranker-v2-m3 · 상위 4개 조각 · 구조분리 1024 합본(표는 개선된 파싱: '-' 복원, 놓친 글자 복원 반영) · 프롬프트 v4(첫 줄에 대상, 마지막 줄에 출처 표기) · 조각마다 쪽 표시</div>
<div class="note"><b>이 화면 보는 법</b> — 카드 하나가 질문 하나입니다. 챗봇의 <b>실제 답변</b>과 그림이 나오고, 아래 칩이 항목별 <b>자동 채점</b>입니다(○ 통과, ✕ 문제, 칩에 마우스를 올리면 이유). 왼쪽 띠 색: 초록=값도 맞고 지적사항 없음, 노랑=값은 맞지만 지적사항 있음, 빨강=값/판정 실패. <b>자동 채점은 규칙으로만 본 것이라 틀릴 수 있습니다.</b> 답을 읽고 맨 아래 <b>사람 채점</b>을 체크해 주시면 자동 채점이 사람과 얼마나 맞는지 계산할 수 있습니다(입력은 이 브라우저에 저장되고, 위의 [채점 내려받기]로 파일로 받을 수 있습니다).</div>
<h2>요약</h2><div style="display:flex;flex-wrap:wrap">
<table><tr><th>질문 종류</th><th>개수</th><th>값/판정 통과</th><th>지적사항까지 없음</th></tr>{rows}</table>
<table><tr><th>채점 항목</th><th>통과</th><th>문제</th><th>해당 없음</th></tr>{elrows}</table>
<table><tr><th>오류·지적 유형</th><th>건수</th></tr>{erows}</table></div>
<div class="note small"><b>항목 설명</b> 값/판정: 정해 둔 핵심어·기대한 그림 링크·거절 문구가 있는가. 대상 명시: 답이 "무엇의 값인지" 말하는가(질문에 부품 이름이 있는 값 질문만). 단위: 질문이 요구한 단위로 표기했는가. 출처 쪽: 답에 쓴 쪽이 정답 근거 쪽이거나 그 쪽에 정답 근거 문구가 있는가(못 찾으면 "사람 확인 필요", 틀렸다는 뜻이 아님). 근거(숫자): 답의 숫자가 검색된 쪽에 있는가(없으면 환각 의심). 그림: 불필요한 그림, 엉뚱한 그림, 거절과 동시에 그림이 나왔는가. 거절: 답이 없을 때만 깔끔하게 거절했는가. 형식: 이미지 링크 앞 "!" 누락 등.</div>
<div class="bar">종류: {btn('t','all','전체',True)}{btn('t','body','본문')}{btn('t','table','표')}{btn('t','figure','그림')}{btn('t','unanswerable','답 없음')}{btn('t','ambiguous','대상 불명확')} · 결과: {btn('r','all','전체',True)}{btn('r','ok','깨끗')}{btn('r','mid','값 맞음·지적')}{btn('r','bad','실패')}{btn('r','err','지적/오류 있음')} · <input id="s" placeholder="질문·답변 검색" oninput="ap()"> <span id="n" class="small"></span> <span id="hn" class="small"></span><button class="dl" onclick="dl()">채점 내려받기</button></div>
{"".join(card(x) for x in R)}</div>{js}<script>ld();ap()</script>"""
open(f"{D}/viewer/hansu_qa.html", "w", encoding="utf-8").write(page)
print("written", len(R), "cards")
