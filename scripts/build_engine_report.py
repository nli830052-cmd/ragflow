"""Stage pages ② 자체 엔진 구축 and ③ 재현 시험 (same look as 문서특성진단.html, shared top stage menu from stage_nav.py).
Inputs: data/hansu/engine/* (retrieval runs, kiwi_why.json), graded answer runs (Dify H5v6fix_hyb, engine E1, R1).
Output: report/단계2_자체엔진.html, report/단계3_재현시험.html (+ copies into the Obsidian vault folder of the stage)."""
import html, json, os, re, shutil, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
D = r"C:\lyn\dify-lab\data\hansu"; R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
E = html.escape
J = lambda p: json.load(open(p, encoding="utf-8"))
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/문서특성진단.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = """.flow{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;margin:10px 0 16px}.fb{border:1px solid var(--line);border-radius:10px;padding:8px 12px;background:#fff;min-width:120px}
.fb b{display:block;font-size:13.5px}.fb small{color:var(--sub);font-size:12px}.fa{align-self:center;color:#94a3b8;font-size:18px}.fpair{display:flex;flex-direction:column;gap:6px}
.fb.k{border-color:#2563eb;background:#eff6ff}table.t td.c,table.t th.c{text-align:center}.tok{display:inline-block;border-radius:6px;padding:0 6px;margin:1px;font-size:12.5px;background:#f1f5f9}
.tok.hit{background:#dcfce7;color:#166534;font-weight:600}.tok.miss{background:#fee2e2;color:#991b1b;text-decoration:line-through}.win{color:#16a34a;font-weight:700}
.walk{display:flex;flex-direction:column;gap:10px;margin:8px 0 18px}.ws{display:flex;gap:12px;border:1px solid var(--line);border-radius:12px;padding:12px 16px;background:#fff}
.ws h5{margin:2px 0 8px;font-size:14.5px}.ws p{margin:8px 0 0;font-size:14px}.wn{min-width:28px;height:28px;border-radius:50%;background:var(--acc);color:#fff;display:grid;place-items:center;font-weight:700}.wn.bad{background:#dc2626}
.pair{display:flex;gap:10px;align-items:center;margin:4px 0}.pair>span{min-width:34px;font-size:12px;color:var(--sub)}.ws table.t th{width:130px;background:#f8fafc}"""


def page(key, title, sub, side, body, out):
    nav = "".join(f"<a href='#{a}'><b>{b}</b> {E(c)}</a>" for a, b, c in side)
    h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>
<style>{CSS}{EXTRA}</style></head><body>{SN.topbar(key)}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">{sub}</p>{body}
<p class="subt">모든 시험은 127.0.0.1 밖으로 나가는 연결을 막은 상태(offline_guard)에서 실행했습니다.</p></main></div></body></html>"""
    open(f"{R}/{out}", "w", encoding="utf-8").write(h); os.makedirs(VAULT, exist_ok=True); shutil.copy(f"{R}/{out}", VAULT)
    print("saved", out, round(len(h) / 1e3), "KB")


def sec(id_, badge, t, st, inner):
    cls = {"완료": "ok", "적용": "ok", "남은 과제": "mid"}.get(st, "na")
    return f'<section id="{id_}"><div class="sh"><span class="badge">{badge}</span><h2>{E(t)}</h2><span class="st {cls}">{st}</span></div>{inner}</section>'


def steps(items):
    return '<div class="steps">' + "".join(f'<div class="step"><div class="sn">{i}</div><div><div class="stt">{E(a)}<span class="tool">{E(b)}</span></div><div class="sd">{c}</div></div></div>' for i, (a, b, c) in enumerate(items, 1)) + "</div>"


def kp(items): return '<div class="kgrid">' + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'>{b}</div><div class='ks'>{c}</div></div>" for a, b, c in items) + "</div>"


# ---------------- data ----------------
QDIR = "C:/lyn/dify-lab/bin/qdrant"
cfg = open(r"C:\lyn\dify-lab\rag_engine\config.yaml", encoding="utf-8").read().replace("C:/lyn/dify-lab/", "")
kw = J(f"{D}/engine/kiwi_why.json")
dify_r = {x["id"]: x["rank"] for x in J(f"{D}/engine/retrieval_dify_H5_now.json")["H5_하이브리드v5_오독교정_1024|하이브리드+리랭커"]}
e1_r = {x["id"]: x["retrieval_rank"] for x in J(f"{D}/engine/retrieval_E1r.json") if x["retrieval_rank"] != "na"}
r1_r = {x["id"]: x["retrieval_rank"] for x in J(f"{D}/engine/retrieval_R1r.json") if x["retrieval_rank"] != "na"}
typ = {x["id"]: ("gap" if x["set"] == "gap" else x["type"]) for x in J(f"{D}/engine/retrieval_E1r.json")}
GD = {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_H5v6fix_hyb.json")}
GE = {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_E1.json")}
GR = {x["id"]: x for x in J(f"{D}/qa_graded_gemma3n_e4b_R1.json")}
TN = {"body": "본문", "table": "표", "figure": "그림", "gap": "누락 보완", "ambiguous": "모호한 질문", "unanswerable": "답 없는 질문"}
ty = lambda x: "gap" if x["set"] == "gap" else x["type"]
hit = lambda d, t=None: sum(1 for i, v in d.items() if v and (t is None or typ[i] == t))
tot = lambda d, t=None: sum(1 for i in d if t is None or typ[i] == t)
ok = lambda G, t=None: sum(1 for x in G.values() if x["ok"] and (t is None or ty(x) == t))
n_t = lambda G, t: sum(1 for x in G.values() if ty(x) == t)
elem = lambda G, k: sum(1 for x in G.values() if x["grade"][k]["v"] == "ok")
secs = [x["sec"] for x in GE.values()]; secs_d = [x["sec"] for x in GD.values()]
srch = [x["search_ms"] for x in J(f"{D}/engine/retrieval_E1r.json")]

# ================= ② 자체 엔진 구축 =================
flow = """<div class="flow"><div class="fb"><b>질문</b><small>사용자 입력</small></div><div class="fa">→</div>
<div class="fb"><b>질문 넓히기</b><small>약어·용어 사전 (RCP → 원자로냉각재펌프)</small></div><div class="fa">→</div>
<div class="fpair"><div class="fb"><b>벡터 검색 4개</b><small>bge-m3 · 뜻이 비슷한 청크</small></div><div class="fb k"><b>키워드 검색 4개</b><small>Kiwi 형태소 → BM25 · Qdrant 희소 벡터</small></div></div><div class="fa">→</div>
<div class="fb"><b>리랭커</b><small>bge-reranker-v2-m3로 다시 순위 → 상위 4개</small></div><div class="fa">→</div>
<div class="fb"><b>답변</b><small>gemma3n:e4b · 프롬프트 v6</small></div><div class="fa">→</div>
<div class="fb"><b>그림 보정</b><small>그림 질문만 이미지 1장</small></div></div>"""
svc = [("벡터DB", "Qdrant 1.20.2", "Windows 실행 파일 (Docker 없음)", "127.0.0.1:6333", "Apache-2.0", "익명 통계 전송 끔 (설정 + 실행 옵션 두 곳)"),
       ("벡터 검색", "TEI + bge-m3", "기존 설치 서버 그대로", "127.0.0.1:6381", "Apache-2.0 / MIT", "모델 파일 로컬"),
       ("키워드 검색", "Kiwi (kiwipiepy) + BM25", "엔진 안 (Qdrant 희소 벡터, IDF는 Qdrant가 계산)", "—", "LGPL-3.0", "형태소 사전 내장"),
       ("리랭커", "TEI + bge-reranker-v2-m3", "기존 설치 서버 그대로", "127.0.0.1:6382", "Apache-2.0", "모델 파일 로컬"),
       ("LLM", "Ollama + gemma3n:e4b", "기존 설치", "127.0.0.1:11434", "MIT / Gemma 약관", "모델 파일 로컬"),
       ("엔진 API", "FastAPI + uvicorn", "rag_engine/api.py", "127.0.0.1:8100", "MIT / BSD", "/health · /search · /ask")]
svc_t = "<table class='t'><tr><th>역할</th><th>도구</th><th>설치 방식</th><th>주소</th><th>라이선스</th><th>오프라인</th></tr>" + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td><code>{d}</code></td><td>{e}</td><td>{f}</td></tr>" for a, b, c, d, e, f in svc) + "</table>"

s2a = sec("a", "1", "엔진 구성 — 적용한 방법", "완료", f"""<p class="lead">검색·리랭킹·프롬프트·LLM 호출을 모두 우리 코드로 구현했습니다. 벡터 검색(뜻이 비슷한 청크)과 키워드 검색(낱말이 같은 청크)을 따로 돌려 후보를 모은 뒤, 리랭커가 질문과 하나씩 비교해 최종 4개를 고릅니다.</p>
{flow}{steps([("Qdrant 설치", "qdrant.exe 1.20.2", "GitHub 배포 파일(32MB)을 받아 설치 폴더(bin/qdrant)에 풀고, 127.0.0.1에서만 열리게 설정"),
              ("청크 옮기기", "engine_export_chunks.py", "기존 시험에서 쓰던 H5 청크 178개를 그대로 JSONL로 저장 (재현 시험용 기준 청크)"),
              ("색인", "engine.py index", "청크마다 bge-m3 벡터 1개 + Kiwi 낱말의 BM25 희소 벡터 1개를 Qdrant에 저장 (178개, 약 10초)"),
              ("검색", "engine.search", "질문 넓히기 → 벡터 4개 + 키워드 4개 → 합쳐서 리랭커 → 상위 4개"),
              ("답변", "engine.ask", "기존 시험과 같은 프롬프트(v6)·문맥 틀로 gemma3n 호출, 그림 보정 적용"),
              ("API", "api.py (FastAPI)", "<code>/health</code> 서비스 상태 · <code>/search</code> 검색만 · <code>/ask</code> 답변. UI와 시험 스크립트가 이 API를 씀")])}
<h4>사용한 도구 (모두 이 PC 안)</h4>{svc_t}
<details><summary>설정 파일 config.yaml (서버로 옮길 때는 주소만 바꿈)</summary><pre class="code">{E(cfg)}</pre></details>""")

# ----- Kiwi explanation -----
def toks(words, hits):
    return "".join(f"<span class='tok {'hit' if w in hits else 'miss'}'>{E(w)}</span>" for w in dict.fromkeys(words))
rows = ""
for r in kw:
    if not r.get("gold") or r["gold"]["dense_rank"]: continue
    rows += (f"<tr><td class='c'>#{r['id']}</td><td>{E(r['q'])}</td><td>{toks(r['ws_q'], r['ws_hit'])}<br><small>일치 {len(r['ws_hit'])}개</small></td>"
             f"<td>{toks(r['kiwi_q'], r['kiwi_hit'])}<br><small>일치 {len(r['kiwi_hit'])}개</small></td><td class='c'>{r['page']}쪽</td>"
             f"<td class='c'>기존: {'4위 밖' if not dify_r.get(r['id']) else str(dify_r[r['id']]) + '위'}<br><span class='win'>엔진: {r['gold']['rank']}위</span></td></tr>")
ex = next(r for r in kw if r["id"] == 120)
chip = lambda w, c: f"<span class='tok {c}'>{E(w)}</span>"
DOC_WS = ["확산판은", "임펠러가", "11개의", "날개로", "되어있으며"]          # 48쪽 정답 문장, 띄어쓰기 단위
DOC_KW = ["확산", "판", "임펠러", "11", "개", "날개"]                 # 같은 문장, Kiwi (조사·어미 제거)
q_ws = "".join(chip(w, "hit" if w in ex["ws_hit"] else "miss") for w in dict.fromkeys(ex["ws_q"]))
q_kw = "".join(chip(w, "hit" if w in ex["kiwi_hit"] else "miss") for w in dict.fromkeys(ex["kiwi_q"]))
d_ws = "".join(chip(w, "") for w in DOC_WS)
d_kw = "".join(chip(w, "hit" if w in ex["kiwi_hit"] else "") for w in DOC_KW)
walk = f"""<div class="walk">
<div class="ws"><div class="wn">1</div><div><h5>질문과 정답 문서</h5>
<table class="t"><tr><th>질문 #120</th><td>원자로냉각재펌프 <b>확산판<u>의</u></b> <b>날개<u>는</u></b> 몇 개야?</td></tr>
<tr><th>정답 문서 (48쪽)</th><td>(3) <b>확산판</b>(Diffuser Adapter)과 흡입배관 — <b>확산판<u>은</u></b> … 2부분으로 분리가 가능한 11개의 <b>날개<u>로</u></b> 되어있으며 …</td></tr></table>
<p>사람이 보면 둘 다 '확산판'과 '날개' 이야기입니다. 그런데 키워드 검색은 <b>낱말 글자가 완전히 같은지</b>만 봅니다. 밑줄 친 조사(의·는·은·로)가 다르면 다른 낱말이 됩니다.</p></div></div>
<div class="ws"><div class="wn bad">2</div><div><h5>기존 방식 — 띄어쓰기로 자르기</h5>
<div class="pair"><span>질문</span><div>{q_ws}</div></div><div class="pair"><span>문서</span><div>{d_ws}</div></div>
<p>'확산판<b>의</b>' ≠ '확산판<b>은</b>', '날개<b>는</b>' ≠ '날개<b>로</b>' → 같은 낱말 <b class="r">{len(ex['ws_hit'])}개</b> → 키워드 검색이 이 쪽을 <b class="r">찾지 못함 (4위 밖)</b></p></div></div>
<div class="ws"><div class="wn">3</div><div><h5>바꾼 방식 — Kiwi로 조사 떼고 낱말만 남기기</h5>
<div class="pair"><span>질문</span><div>{q_kw}</div></div><div class="pair"><span>문서</span><div>{d_kw}</div></div>
<p>Kiwi는 한국어 문법을 아는 분석기라서 '확산판의'를 '확산 + 판 + <s>의</s>'로 나누고 조사를 버립니다. ('원자로·냉각·펌프'는 같은 청크의 앞 문장에 있음) → 같은 낱말 <b class="g">{len(ex['kiwi_hit'])}개</b> → 이 쪽이 검색 <b class="g">{ex['gold']['rank']}위</b></p></div></div>
<div class="ws"><div class="wn">4</div><div><h5>결과</h5><p>아래 5문항이 모두 같은 경우입니다. 기존 방식으로는 맞는 낱말이 0~1개라 정답 쪽을 못 찾았고, Kiwi로는 2~6개가 맞아 찾았습니다. 그래서 <b>검색 99 → 103/108</b>이 되었습니다(③ 재현 시험). 조사가 많은 한국어 문서에서는 이 처리가 특히 중요합니다.</p></div></div>
</div>"""
s2b = sec("b", "2", "키워드 검색을 Kiwi 형태소 분석으로 바꾼 것", "적용", f"""
<p class="lead"><b>키워드 검색</b>은 질문의 낱말이 문서에 <b>글자 그대로</b> 들어 있는지 세어서 찾는 방식입니다(벡터 검색은 뜻이 비슷한 문장을 찾음). 부품 이름·숫자처럼 정확히 맞아야 하는 질문에 강합니다. 이 낱말을 어떻게 자르느냐를 바꿨습니다.</p>
<h4>한 문제로 따라가 보기</h4>{walk}
<h4>다른 문항도 같은 결과 — 벡터 검색은 못 찾고 키워드 검색으로만 찾은 5문항</h4>
<p class="legend">질문을 자른 낱말입니다. <span class='tok hit'>초록</span> = 정답 문서에도 같은 낱말이 있음 · <span class='tok miss'>빨강</span> = 정답 문서에 같은 글자가 없음. <b>초록이 많을수록 키워드 검색이 정답 쪽을 잘 찾습니다.</b></p>
<table class="t"><tr><th class='c'>번호</th><th>질문</th><th>기존 방식 (띄어쓰기로 자름)</th><th>바꾼 방식 (Kiwi)</th><th class='c'>정답 쪽</th><th class='c'>검색 순위</th></tr>{rows}</table>
<div class="note">반대로 #65 한 문항은 엔진이 놓쳤습니다. 벡터 검색 4위로 들어왔다가 리랭커가 5위로 밀어낸 경우로, Day 2 가중치 탐색에서 후보 수를 늘려 다시 봅니다.</div>""")

s2c = sec("c", "3", "청크 만들기 — 기존 시험과 같은 규칙", "완료", f"""<p class="lead">앞으로 청크를 우리 엔진에서 직접 만들기 위해, 기존 시험의 청크 규칙(빈 줄 단위, 최대 1024자, 10% 겹침, 연속 공백 정리)과 같은 방식의 <code>engine_chunk.py</code>를 만들었습니다.</p>
{kp([("기존 H5 청크", "178개", "기준"), ("엔진이 만든 청크", "177개", "같은 원문 파일"), ("글자까지 같은 청크", "163개", "92%"), ("다른 청크", "15개", "긴 문단의 자르는 위치만 다름")])}
<p>표·용어 검수본으로 다시 만든 청크 세트는 <b>R1</b>(177개)입니다. 검수한 표 12개가 들어갔습니다(예: 표2-9 '수량 그룹 합계(병합 칸 …)' 열).</p>""")

import collections as _C
_r1 = [json.loads(l) for l in open(f"{D}/engine/chunks_R1.jsonl", encoding="utf-8")]
_nopage = sum(1 for x in _r1 if not re.search(r"\[문서 \d+쪽", x["content"]))
_ex = json.dumps(_r1[1], ensure_ascii=False)
store = [("① 파싱 결과", "data/hansu/hybrid_kordoc/p001.txt ~ p106.txt", "텍스트 (.txt), 쪽마다 1개 · 106개", "OCR 본문 + 표(마크다운 표) + 그림 설명. 교정 사전·사람 검수 표가 반영된 최종본"),
         ("① 사람 확인용", "md_export/원자력계통기초I_파싱결과.md · hansu_1권_제목구조.md", "마크다운 (.md)", "Obsidian에서 읽고 검수하는 용도 (표는 표로, 그림은 이미지로 보임)"),
         ("② 청크 원문", "data/hansu/engine/kb_R1_검수반영.txt", "텍스트 (.txt), 1개", "106쪽을 이어 붙이고 표·그림을 각각 독립 문단으로 분리 (build_hybrid_struct.py)"),
         ("③ 청크", "data/hansu/engine/chunks_R1.jsonl", "JSONL (한 줄 = 청크 1개)", f"청크 {len(_r1)}개. 번호·순서·본문 (engine_chunk.py)"),
         ("④ 색인", "Qdrant 컬렉션 hansu_R1 (bin/qdrant/storage)", "Qdrant 점(point) 1개 = 청크 1개", "벡터 2종 + 속성(payload). 검색은 이 색인만 읽음")]
store_t = "<table class='t'><tr><th>단계</th><th>저장 위치</th><th>형식</th><th>내용</th></tr>" + "".join(f"<tr><td><b>{a}</b></td><td><code>{b}</code></td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in store) + "</table>"
point_t = "<table class='t'><tr><th>칸</th><th>무엇</th><th>예 / 크기</th></tr>" + "".join(f"<tr><td><code>{a}</code></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in [
    ("vector: dense", "bge-m3 벡터 (벡터 검색용)", "숫자 1024개, 코사인 거리"),
    ("vector: bm25", "Kiwi 낱말의 BM25 점수 (키워드 검색용, 희소 벡터)", "청크에 나온 낱말 수만큼(예: 33개)만 저장. 낱말 흔한 정도(IDF)는 Qdrant가 계산"),
    ("payload: content", "청크 본문", "LLM에 그대로 넘기는 글"),
    ("payload: page", "원문 쪽 번호", "[문서 N쪽]에서 읽음. 출처 표시·쪽 이미지 연결에 사용"),
    ("payload: chunk_id · position · doc", "청크 번호·순서·원문 파일", "c0121 · 121 · kb_R1_검수반영.txt"),
    ("payload: user_id · grade", "사용자·보안 등급 (자리만 마련)", "지금은 비어 있음. 서버 전환·권한 필터 때 사용")]) + "</table>"
s2d = sec("d", "4", "데이터 저장 방식", "완료", f"""<p class="lead">파싱 결과는 <b>사람이 읽는 파일(.txt·.md)</b>로, 검색용 청크는 <b>JSONL</b>로, 검색 색인은 <b>Qdrant</b>에 저장합니다. 단계마다 파일이 남아 있어서 어느 단계든 다시 만들 수 있습니다.</p>
<div class="flow"><div class="fb"><b>파싱 결과</b><small>쪽별 .txt 106개 (+ .md)</small></div><div class="fa">→</div><div class="fb"><b>청크 원문</b><small>.txt 1개 (표·그림 분리)</small></div><div class="fa">→</div>
<div class="fb"><b>청크</b><small>.jsonl {len(_r1)}줄</small></div><div class="fa">→</div><div class="fb k"><b>Qdrant 색인</b><small>점 {len(_r1)}개 = 벡터 2종 + 속성</small></div></div>
{store_t}
<h4>청크 파일 (JSONL) 한 줄</h4><pre class="code">{E(_ex)}</pre>
<h4>Qdrant에 저장한 내용 (청크 1개 = 점 1개)</h4>{point_t}
<div class="note">모든 파일과 색인은 이 PC 디스크에만 있습니다. Qdrant 폴더는 미리 잡아 두는 파일 공간 때문에 컬렉션당 약 800MB로 보이지만, 실제 데이터(벡터 + 본문)는 1MB 남짓입니다.<br>
남은 과제: 쪽 중간에서 잘린 청크 {_nopage}개는 앞에 [문서 N쪽]이 없어 <code>page</code>가 비어 있습니다. 또 지금 파싱 결과는 쪽별 텍스트라서 '표/그림/본문', '장·절 경로'가 글자로만 들어 있습니다. Day 2 청크 정비에서 블록 단위 JSON(쪽·종류·장절 경로·본문)으로 저장하고, 이 값을 payload 속성으로 넣어 검색 필터에 씁니다.</div>""")

page("s2", "② 자체 엔진 구축 (Jev 없음)", "Qdrant + bge-m3 + Kiwi BM25 + 리랭커 + gemma3n으로 엔진을 만들었습니다 · 2026-12-01",
     [("a", "1", "엔진 구성"), ("b", "2", "Kiwi 키워드 검색"), ("c", "3", "청크 만들기"), ("d", "4", "데이터 저장 방식")],
     kp([("벡터DB", "Qdrant", "1.20.2 · 127.0.0.1"), ("청크", "178개", "기존 H5 그대로 (E1)"), ("검색 속도", f"{statistics.median(srch):.0f}ms", "중앙값 (리랭커 포함)"),
         ("외부 연결", "0건", "offline_guard로 차단"), ("API", "3개", "/health /search /ask")]) + s2a + s2b + s2c + s2d, "단계2_자체엔진.html")

# ================= ③ 재현 시험 =================
def bar(label, a, b, n, la="기존", lb="엔진"):
    w = lambda v: f"{100 * v / n:.0f}%"
    return (f"<div class='bar2'><div>{label}</div><div class='bt'><span class='b0' style='width:{w(a)}'></span></div><div class='bt'><span style='width:{w(b)}'></span></div>"
            f"<div class='bv'>{a} → <span class='{'win' if b > a else ''}'>{b}</span> / {n}</div></div>")
rbars = "".join(bar(TN[t], hit(dify_r, t), hit(e1_r, t), tot(e1_r, t)) for t in ("body", "table", "figure", "gap"))
abars = "".join(bar(TN[t], ok(GD, t), ok(GE, t), n_t(GE, t)) for t in ("body", "table", "figure", "gap", "ambiguous", "unanswerable"))
cmp_t = ("<table class='t'><tr><th>항목</th><th class='c'>기존 구성 (H5)</th><th class='c'>엔진 E1<br><small>H5 청크 그대로</small></th><th class='c'>엔진 R1<br><small>표·용어 검수본</small></th></tr>"
         + "".join(f"<tr><td>{a}</td><td class='c'>{b}</td><td class='c'><b>{c}</b></td><td class='c'>{d}</td></tr>" for a, b, c, d in [
             ("검색: 정답 쪽이 상위 4개 안", f"{hit(dify_r)}/108", f"{hit(e1_r)}/108", f"{hit(r1_r)}/108"),
             ("검색: 1위 적중", sum(1 for v in dify_r.values() if v == 1), sum(1 for v in e1_r.values() if v == 1), sum(1 for v in r1_r.values() if v == 1)),
             ("답변 정답 (자동 채점)", f"{ok(GD)}/128", f"{ok(GE)}/128", f"{ok(GR)}/128"),
             ("출처 쪽 맞음", elem(GD, "source"), elem(GE, "source"), elem(GR, "source")),
             ("그림 맞게 고름", f"{elem(GD, 'figure')}/19", f"{elem(GE, 'figure')}/19", f"{elem(GR, 'figure')}/19"),
             ("답변 시간 중앙값", f"{statistics.median(secs_d):.1f}초", f"{statistics.median(secs):.1f}초", f"{statistics.median(x['sec'] for x in GR.values()):.1f}초")]) + "</table>")
diff_r = "".join(f"<tr><td class='c'>#{i}</td><td>{TN[typ[i]]}</td><td class='c'>{dify_r[i] or '4위 밖'}</td><td class='c {'win' if e1_r.get(i) else 'r'}'>{e1_r.get(i) or '4위 밖'}</td><td>{'Kiwi 키워드 검색으로 새로 찾음 (② 2절)' if e1_r.get(i) else '벡터 검색 4위 → 리랭커가 5위로 밀어냄'}</td></tr>"
                 for i in sorted(dify_r) if bool(dify_r[i]) != bool(e1_r.get(i)))
diff_a = "".join(f"<tr><td class='c'>#{i}</td><td>{TN[ty(GE[i])]}</td><td>{E(GE[i]['question'])}</td><td class='c'>{'○' if GD[i]['ok'] else '✕'}</td><td class='c'>{'<span class=win>○</span>' if GE[i]['ok'] else '<span class=r>✕</span>'}</td><td><small>{E(GE[i]['answer'][:110])}</small></td></tr>"
                 for i in sorted(GE) if GE[i]["ok"] != GD[i]["ok"])
hist = [("5초 이하", sum(1 for s in secs if s <= 5)), ("5~10초", sum(1 for s in secs if 5 < s <= 10)), ("10~20초", sum(1 for s in secs if 10 < s <= 20)), ("20초 초과", sum(1 for s in secs if s > 20))]
hbars = "".join(f"<div class='bar'><div>{a}</div><div class='bt'><span style='width:{100 * b / len(secs):.0f}%'></span></div><div class='bv'>{b}</div></div>" for a, b in hist)
q41 = GR[41]
s3a = sec("a", "1", "시험 방법", "완료", steps([
    ("같은 질문 128개", "questions*.json", "본문 44 · 표 25 · 그림 19 · 누락 보완 20 · 모호 10 · 답 없음 10"),
    ("같은 조건", "질문 넓히기·프롬프트 v6·상위 4개", "기존 구성도 오늘 같은 질문 넓히기로 다시 검색해 비교 (99/108)"),
    ("인터넷 차단", "offline_guard.py", "127.0.0.1 밖으로 나가는 연결·DNS를 막고 실행"),
    ("같은 채점", "qa_run 규칙 + grade_answers.py", "정답 낱말·그림 주소·거절 문구 자동 확인, 요소별 채점(출처·그림 등)")]))
s3b = sec("b", "2", "결과 — 기존 구성과 비교", "완료", f"""{cmp_t}
<h4>검색: 질문 종류별 (정답 쪽이 상위 4개 안)</h4><div class="legend"><span class="sw b0"></span>기존 구성 <span class="sw"></span>자체 엔진 E1</div>{rbars}
<h4>답변: 질문 종류별</h4>{abars}
<h4>검색 결과가 달라진 질문</h4><table class="t"><tr><th class='c'>번호</th><th>종류</th><th class='c'>기존 순위</th><th class='c'>엔진 순위</th><th>이유</th></tr>{diff_r}</table>
<h4>답변 결과가 달라진 질문</h4><table class="t"><tr><th class='c'>번호</th><th>종류</th><th>질문</th><th class='c'>기존</th><th class='c'>엔진</th><th>엔진 답변</th></tr>{diff_a}</table>""")
s3c = sec("c", "3", "응답 시간 — 20초 기준", "완료", f"""{kp([("중앙값", f"{statistics.median(secs):.1f}초", "답변까지"), ("최대", f"{max(secs):.1f}초", "첫 질문(모델 올리기)"), ("20초 초과", f"{sum(1 for s in secs if s > 20)}건", "128문항 중"), ("검색만", f"{statistics.median(srch) / 1000:.2f}초", "중앙값")])}{hbars}""")
s3d = sec("d", "4", "표·용어 검수본(R1)으로 다시 시험", "남은 과제", f"""<p class="lead">사람이 검수한 표 12개와 용어 사전을 반영한 청크(R1)로 같은 시험을 했습니다. <b>검색 {hit(r1_r)}/108, 답변 {ok(GR)}/128</b>로 기준(±3) 안입니다.</p>
<p>E1보다 2개 적은 답변(#45 그림, #73 RCP)은 표와 관계없는 질문입니다. 청크 경계가 조금 바뀐 영향과 답변 편차입니다.</p>
<table class="t"><tr><th>#41 질문</th><td>{E(q41['question'])} (정답 32개)</td></tr><tr><th>검수한 표 (R1 청크)</th><td><code>| C1 | 32 | 44 | 2.90 /2.35 | …</code> — 수량 32, 그룹 합계 44가 맞게 들어감</td></tr>
<tr><th>엔진 답변</th><td>{E(q41['answer'][:120])}</td></tr><tr><th>다음 단계 (Day 2 청크 정비)</th><td>표의 각 줄을 '초기노심 C1형 연료집합체 수량은 32개(그룹 합계 44개)' 같은 문장으로도 넣어, LLM이 열을 헷갈리지 않게 함</td></tr></table>""")
page("s3", "③ 재현 시험 — 기존 구성 vs 자체 엔진", "128문항 · 인터넷 차단 · 같은 질문 넓히기·프롬프트·채점 · 기준: 기존 구성 대비 ±3 · 2026-12-01",
     [("a", "1", "시험 방법"), ("b", "2", "결과 비교"), ("c", "3", "응답 시간"), ("d", "4", "검수본 R1")],
     kp([("검색 @4", f"{hit(e1_r)}/108", f"기존 {hit(dify_r)}/108"), ("답변 정답", f"{ok(GE)}/128", f"기존 {ok(GD)}/128"), ("응답 중앙값", f"{statistics.median(secs):.1f}초", f"기존 {statistics.median(secs_d):.1f}초"),
         ("20초 초과", f"{sum(1 for s in secs if s > 20)}건", "기준 20초"), ("판정", "통과", "±3 안, 오히려 높음")]) + s3a + s3b + s3c + s3d, "단계3_재현시험.html")
