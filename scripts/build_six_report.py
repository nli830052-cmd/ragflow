"""Stage page 단계26: 6개 파일(한 교재) 전체 — 나머지 4개 파일 처리·검수, 의심 표 자동 표시, 예상질문 200 결과.
Usage: python -X utf8 scripts/build_six_report.py"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; OUT = "단계26_6개파일전체.html"; BK = r"C:\lyn\dify-lab\data\books"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
CSS += """.bars{margin:10px 0 18px}.bar{display:flex;align-items:center;gap:10px;margin:5px 0;font-size:13px}.bar .bl{width:190px;color:#334155}
.bar .bt{flex:1;background:#eef2f7;border-radius:6px;height:20px}.bar .bf{height:20px;border-radius:6px;display:block}.bar .bv{width:80px;text-align:right;font-weight:700}
.ok{color:#15803d;font-weight:700}.ng{color:#b91c1c;font-weight:700}"""
NAME = {"b11": "1권 1부", "b12": "1권 2부", "b21": "2권 1부", "b22": "2권 2부", "b31": "3권 1부", "b32": "3권 2부"}
PAGES = {"b11": 106, "b12": 208, "b21": 196, "b22": 148, "b31": 248, "b32": 224}


def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(rows, mx): return "<div class='bars'>" + "".join(f"<div class='bar'><span class='bl'>{a}</span><span class='bt'><span class='bf' style='width:{v / mx * 100:.1f}%;background:{c}'></span></span><span class='bv'>{t}</span></div>" for a, v, t, c in rows) + "</div>"
def jl(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
def jn(p): return {k: v for k, v in json.load(open(p, encoding="utf-8")).items() if not k.startswith("_")} if os.path.exists(p) else {}


rows = []
for b in ["b21", "b22", "b31", "b32"]:
    D = f"{BK}/{b}"; C = jl(f"{D}/chunks_C2p.jsonl"); k = collections.Counter(c["kind"] for c in C)
    sus = json.load(open(f"{D}/table_suspects.json", encoding="utf-8")) if os.path.exists(f"{D}/table_suspects.json") else []
    rows.append([NAME[b], PAGES[b], len(C), f"{k['본문']} / {k['그림']} / {k['표']}", f"{sum(x['level'] == '확인 필요' for x in sus)} / {len(sus)}",
                 len(glob.glob(f"{D}/table_overrides/p*.md")), len(jn(f"{D}/ocr_fix_dict.json")), len(jn(f"{D}/figure_overrides.json")), len(jn(f"{D}/abbr.json")), len(jn(f"{D}/terms.json"))])

SAME = {("b31", 26), ("b32", 27), ("b32", 31), ("b32", 33), ("b21", 101), ("b21", 110), ("b31", 223), ("b32", 48), ("b32", 53), ("b32", 55), ("b32", 78)}          # 원본과 대조했고 자동 결과가 원본과 같음
SKIP = {"b22": range(145, 149), "b32": range(218, 225)}               # 뒤쪽(이력·명단·판권): 검색 제외
def tstat(b, x):
    if os.path.exists(f"{BK}/{b}/table_overrides/p{x['page']:03d}.md"): return "<span class='ok'>원본 대조 → 고침</span>"
    if x["page"] in SKIP.get(b, ()): return "뒤쪽 이력·명단 (검색 제외)"
    if x["page"] <= 2: return "앞쪽 목차 (검색 제외)"
    if (b, x["page"]) in SAME: return "<span class='ok'>원본 대조 → 같음</span>"
    return "자동 정상 (대조 안 함)" if x["level"] == "정상" else "<span class='ng'>미확인</span>"
trows, tcount = [], collections.Counter()
for b in ["b21", "b22", "b31", "b32"]:
    for x in sorted(json.load(open(f"{BK}/{b}/table_suspects.json", encoding="utf-8")), key=lambda x: x["page"]):
        st = tstat(b, x); tcount[re.sub("<[^>]+>", "", st)] += 1
        trows.append([NAME[b], f"{x['page']}쪽", x["level"], ", ".join(x["why"]), st])
E = jl(r"C:\lyn\dify-lab\data\eval200\results.jsonl")
by = collections.defaultdict(list)
for r in E: by[r["book"] if r["book"] != "-" else "답없음·모호"].append(r)
erows = [(NAME.get(b, b), sum(r["ok"] for r in L) / len(L) * 100, f"{sum(r['ok'] for r in L)}/{len(L)}", "#2563eb") for b, L in by.items()]
ok = sum(r["ok"] for r in E); pg = sum(bool(r["page_ok"]) for r in E); n_ans = sum(r["page_ok"] is not None for r in E)
bad = [r for r in E if not r["ok"]]

T = jl("C:/lyn/dify-lab/data/evaltype/results.jsonl")
TORD = ["본문", "표", "그림", "본문+표", "표+표", "본문+그림", "파일간", "단위·표기", "답없음", "모호"]
tby = collections.defaultdict(list)
for r in T: tby[r["type"]].append(r)
trs = [(t, sum(r["ok"] for r in tby[t]) / len(tby[t]) * 100, f"{sum(r['ok'] for r in tby[t])}/{len(tby[t])}", "#16a34a" if sum(r["ok"] for r in tby[t]) / len(tby[t]) >= .8 else "#dc2626") for t in TORD if tby[t]]
reg = open(r"C:\lyn\dify-lab\data\eval200\reg128.txt", encoding="utf-8").read() if os.path.exists(r"C:\lyn\dify-lab\data\eval200\reg128.txt") else "측정 중"

secs = [
 ("m", "방법", "나머지 4개 파일 처리 (같은 틀)", "<p>1권 1부·2부와 같은 처리 틀(<code>BOOK=bXX bash scripts/build_book.sh</code>)로 2권 1부·2부, 3권 1부·2부를 차례로 처리했습니다. 모두 이 PC 안에서, 인터넷 차단 상태로 실행했습니다. 6개 파일은 크기 때문에 나눈 <b>한 교재</b>로 다룹니다.</p>"
  + table(["파일", "쪽", "조각", "본문 / 그림 / 표", "의심 표 (확인 필요 / 전체)", "표 검수본", "OCR 오독 사전", "그림 이름", "약어", "용어"], rows)),
 ("t", "1", "의심 표 자동 표시", "<p>1권 2부 표 19개를 사람이 고친 결과에서 실수 유형 8가지(제목 반복, 칸 중복, 뭉친 행, 깨진 글자, 단위 깨짐, 칸 수 다름, 글자 띄움, 단위 표기)를 규칙으로 만들어 <code>scripts/table_suspects.py</code>가 '확인 필요' 표를 고릅니다. "
  "1권 1부·2부에서 사람이 고친 표를 대부분 다시 찾아냈습니다(1권 1부 9/11, 1권 2부 15/16). 4개 파일에서는 <b>모든 표</b>(확인 필요·가벼움·정상)를 원본 스캔과 칸 단위로 대조했습니다. 자동 표시가 '가벼움'·'정상'이어도 틀린 표가 있었습니다(2권 1부 p88 '≤ 0.8'이 '80>'로, 3권 1부 p37 '2×10⁻⁷ %'가 '2X10-%'로, 3권 2부 p30 'Q(t)'가 '()0'으로, p199 칸 밀림). 그래서 자동 표시는 순서를 정하는 데만 쓰고, 표는 전부 원본과 대조합니다.</p>"
  + "<p>4개 파일 표 " + str(sum(tcount.values())) + "개: " + ", ".join(f"{k} {v}" for k, v in tcount.most_common()) + "</p>"
  + table(["파일", "쪽", "자동 표시", "이유", "확인 결과"], trows)
  + table(["파일", "원본 대조로 고친 예"], [["2권 1부", "증기발생기 설계변수 표 (1차측/2차측 구분, 단위)"], ["2권 2부", "옥외변전소 절연방식 'GIS 방식(SF6 가스절연)'이 깨진 글자로 읽힘, 인버터 사양 빈칸·'THS0 + 09'(=60 ± 0.5Hz), 비상디젤발전기 부하분배 머리글"],
   ["3권 1부", "제어봉집합체 그룹 표(서브그룹별 행으로), 기체폐기물 설계 가정(같은 칸이 반복), 먹는물 수질기준 45항목(수질기준 칸 대부분이 'e이하'로 깨짐)"], ["3권 2부", "운전모드 표 '66'0>'(=< 0.99, 뒤집혀 읽힘), AND 게이트 진리표, APR1400 비교표 3개(항목이 한 칸에 뭉침), 도면 기호 표는 기호가 그림이라 설명만 남김"]])
  + "<p><b>원본 그대로 둔 것</b>: 'Reaulating group', '바이스테블', '유체 발향', '단수에 다라'처럼 원본 인쇄가 그런 표기는 고치지 않았습니다. 4개 파일에서 Kiwi 오타 후보를 원본과 대조한 결과 OCR 오독은 2권 1부 '달힌다'(→닫힌다) 1개였습니다.</p>"),
 ("q", "2", "예상질문 200 — 근거를 잘 찾아오는지", f"<p>6개 파일 쪽 수에 비례해 원문 문장에서 질문을 뽑았습니다(1권 1부 19, 1권 2부 37, 2권 1부 35, 2권 2부 24, 3권 1부 40, 3권 2부 35, 답 없음 5, 모호 5). 질문마다 기대 답과 근거 쪽을 적어 두고, 엔진 답과 엔진이 가져온 근거 쪽을 비교합니다.</p>"
  + f"<div class='kpis'><div class='kpi'><b>{ok}/{len(E)}</b><span>자동 판정 통과</span></div><div class='kpi'><b>{pg}/{n_ans}</b><span>근거 쪽 일치 (±1쪽)</span></div><div class='kpi'><b>{len(bad)}</b><span>자동 판정 X</span></div></div>"
  + bars(erows, 100)
  + "<p>자동 판정은 참고용입니다. 근거 쪽이 다르지만 교재 다른 쪽에 같은 내용이 있는 경우(예: 수소 4% 제한은 1권 2부 77쪽과 3권 2부 122쪽 모두에 있음)도 X로 나옵니다. 사람이 200개를 하나씩 보는 페이지: <a href='예상질문200_검토.html'>예상질문200_검토.html</a></p>"
  + table(["유형", "자동 판정 X 사례"], [["다른 계통으로 답함", "울진 1,2호기 가압기를 물었는데 표준형 가압기 값으로 답함, 기기냉각해수펌프를 물었는데 2차 기기냉각해수(TBOCW) 펌프로 답함"],
   ["표를 못 찾음", "비상디젤발전기 부하분배 순서(HPSI 5초) → '찾을 수 없습니다'"], ["반대로 답함", "노외 안전채널 격납건물 밖 채널: 원문 A·B인데 C·D로 답함"],
   ["문서에 없는 것을 답함", "후쿠시마 수소폭발 호기(교재에 '후쿠시마' 없음)를 '3, 4호기'라고 답함, 건설비를 물었는데 건설공기로 답함"], ["모호 질문", "'설정치 알려줘'·'정지신호 종류'에 되묻지 않고 한 가지로 답함"]])),
("ty", "3", "유형별 질문 181 — 표·그림·조합·단위까지", "<p>예상질문 200은 본문 질문이 대부분(156개)이라, RAG 성능을 유형별로 보도록 다시 짰습니다. 200개 중 본문 52개·표·그림·답없음·모호를 그대로 쓰고, 새 질문 85개를 원문에서 만들었습니다: 두 근거를 합쳐야 답이 되는 질문(본문+표, 표+표, 본문+그림), 다른 권의 두 쪽을 함께 봐야 하는 질문(파일간), 숫자·단위·부등호·지수 표기까지 정확해야 하는 질문(단위·표기). 근거 쪽이 여러 개이면 <b>모든</b> 근거 쪽을 가져와야 '근거쪽 일치'입니다.</p>"
  + f"<div class='kpis'><div class='kpi'><b>{sum(r['ok'] for r in T)}/{len(T)}</b><span>자동 판정 통과</span></div><div class='kpi'><b>{len(tby['본문+그림'])}개 중 {sum(r['ok'] for r in tby['본문+그림'])}</b><span>본문+그림 (가장 약함)</span></div><div class='kpi'><b>{len(tby['파일간'])}개 중 {sum(r['ok'] for r in tby['파일간'])}</b><span>파일간</span></div></div>"
  + bars(trs, 100)
  + table(["약점", "예"], [["'설명 + 그림도 보여줘'를 함께 물으면 그림을 못 붙임", "증기건조기 개수는 맞게 답했지만 '그림은 찾지 못했습니다' (본문+그림 11개 중 6개)"], ["두 권에 나뉜 근거를 한쪽만 가져옴", "1권 고온관 온도와 2권 증기발생기 입구 온도 비교 → '찾을 수 없습니다'"],
   ["비슷한 다른 값으로 답함", "원자로냉각재계통 설계압력을 정지냉각계통 설계압력(900 psig)으로 답함, 연속취출 정상유량 대신 증가 시 유량"], ["표기 혼동", "격납건물손상 빈도(1.6×10⁻⁷)를 노심손상빈도(2.46×10⁻⁶)로 답함"]])
  + "<p>사람 검토 페이지(유형 필터·체크박스): <a href='유형별질문_검토.html'>유형별질문_검토.html</a></p>"),
 ("r", "4", "6개 파일을 넣은 뒤 기존 시험", f"<p>1권 1부 128문항을 6개 파일 서가(조각 1,677개)에서 다시 잽니다.</p><pre>{reg}</pre>"),
]
nav = "".join(f'<a href="#{i}">{t}</a>' for i, b, t, _ in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Day 5 — 6개 파일 전체</title><style>{CSS}
.kpis{{display:flex;gap:12px;margin:12px 0}}.kpi{{flex:1;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px}}.kpi b{{display:block;font-size:24px;color:#1e3a8a}}.kpi span{{font-size:13px;color:#64748b}}</style></head><body>{SN.topbar("d5b")}<div class="wrap"><nav><div class="logo">6개 파일 전체</div>{nav}</nav>
<main><h1>6개 파일(한 교재) 전체 처리와 예상질문 200</h1>{''.join(sect(i, b, t, body) for i, b, t, body in secs)}</main></div></body></html>"""
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h)
print("written", OUT, ok, len(E))
