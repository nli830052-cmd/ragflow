"""단계40: 질문 + 답 + 근거 줄 표시(원본 쪽 캡처) 한 세트. 반출 허용 두 매뉴얼 16문항, 프롬프트 전·후 비교."""
import html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; E = r"C:\lyn\dify-lab\rag_engine"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
S = json.load(open(r"C:\lyn\RAGFlow\ragflow\data\scan_v\PUMP_HL\set.json", encoding="utf-8")); e = html.escape
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
pre = lambda s: f"<pre style='background:#f6f8fa;border:1px solid #d0d7de;padding:10px;white-space:pre-wrap;font-size:12.5px'>{e(s)}</pre>"
ok = lambda r, t: r[t]["hit"] == len(r["keys"]) and not r[t]["refused"]
n_old, n_new = sum(ok(r, "old") for r in S), sum(ok(r, "new") for r in S); N = len(S)
kp = [("핵심어 일치(이전 프롬프트)", f"{n_old} / {N}", "교재용 프롬프트"), ("핵심어 일치(새 프롬프트)", f"{n_new} / {N}", "일반 문서용 프롬프트"), ("근거 줄 표시가 있는 답", f"{sum(1 for r in S if any(i['lines'] for i in r['imgs']))} / {N}", "인용 쪽마다 노란 표시"), ("새로 받은 모델", "0개", "프롬프트·코드 변경만")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
old = open(f"{E}/prompt_v6.txt", encoding="utf-8").read(); new = open(f"{E}/prompt_doc.txt", encoding="utf-8").read()
chg = table(["항목", "이전(교재용)", "새(일반 문서용)", "이유"], [
    ["첫 줄 역할", "원자력 계통 기초 교재에 대해 답하는 도우미", "사용자가 올린 문서에 대해 답하는 도우미", "다른 문서 질문에도 원자력 교재로 답하던 문제"],
    ["그림 줄 규칙", "그림을 요청하면 ![그림 p.숫자](http…png) 줄을 그대로 붙임", "삭제", "교재의 그림 조각 전용. 새 문서에는 그림 조각이 없음"],
    ["단위 괄호 규칙", "645(358.3)는 BTU/lb(kcal/kg) 등 교재 단위 설명", "삭제", "교재 표 전용"],
    ["[위치: …] 규칙", "조각 앞 위치 표시를 보고 장·절을 맞추라고 함", "삭제", "새 문서 조각에는 이 표시가 없음"],
    ["절차 질문", "(없음)", "문서의 번호 순서대로 빠짐없이 나열하고, 없는 단계를 덧붙이지 말 것", "샘플 비교에서 단계 하나가 빠진 답이 있었음"],
    ["번호·문서 혼동", "(없음)", "질문의 항 번호와 같은 항만 쓰고, 다른 문서 내용을 섞지 말 것", "펌프와 밸브 매뉴얼이 같은 컬렉션에 섞여 있음"],
    ["유지", "문서 내용만 근거, 없으면 '문서에서 찾을 수 없습니다', 표 값 규칙, 한 문장 첫 줄, 출처 줄", "그대로", "-"]]) + "<p>적용 범위: 컬렉션 이름이 hansu로 시작하는 교재 컬렉션은 이전 프롬프트를 그대로 씁니다. 그 밖의 모든 컬렉션(업로드·두 매뉴얼·시험용)이 새 프롬프트를 씁니다. 후처리(단위·그림·출처 쪽 고침)는 바꾸지 않았습니다.</p>"
cards = []
for r in S:
    imgs = "".join(f"<div style='display:inline-block;vertical-align:top;margin:6px;max-width:48%'><div><b>{e(i['file'])}</b> {i['unit']}쪽 (엔진 쪽 번호 {i['page']})</div><img style='width:100%;border:1px solid #ccc' src='data:image/png;base64,{i['png']}'><div style='font-size:12px;color:#555'>표시한 줄: {e(' / '.join(i['lines']))}</div></div>" for i in r["imgs"]) or "<p>인용 쪽 없음(거절 답)</p>"
    v = lambda t: ("✔ 핵심어 일치" if ok(r, t) else ("거절" if r[t]["refused"] else f"✘ 핵심어 {r[t]['hit']}/{len(r['keys'])}"))
    cards.append(f"<div style='border:1px solid #d0d7de;border-radius:8px;padding:12px;margin:14px 0'><h3>#{r['id']} {e(r['question'])}</h3>"
                 f"<p>정답 위치: {e(r['doc'])} {r['page'] % 1000}쪽 · 정답 핵심어: {e(' · '.join(r['keys']))}</p>"
                 f"<table class='t'><tr><th>이전 프롬프트 ({v('old')})</th><th>새 프롬프트 ({v('new')})</th></tr><tr><td>{e(r['old']['answer']).replace(chr(10), '<br>')}</td><td>{e(r['new']['answer']).replace(chr(10), '<br>')}</td></tr></table>"
                 f"<p><b>근거 표시(새 프롬프트 답의 인용 쪽):</b> 인용 {r['new']['cited']}, 검색 상위 {r['new']['top']}</p>{imgs}</div>")
conc = (k + "<p><b>읽는 법</b> '핵심어 일치'는 정답 핵심어가 답에 들어 있는지만 본 자동 표시이고 답이 맞다는 보증이 아닙니다. 각 카드의 두 답과 노란 표시를 직접 보고 판단해 주세요.</p>"
        "<p><b>한계</b> 이 두 매뉴얼은 이전에도 거의 다 맞던 문서라 프롬프트 효과가 작게 보일 수 있습니다. 프롬프트의 진짜 효과는 단계31의 처음 보는 문서 50문항으로 다시 재야 합니다.</p>")
how = ("<p>노란 표시는 인용한 쪽 PDF의 줄 위치(글자 PDF) 중에서 답·질문과 글자 두 개 묶음이 가장 많이 겹치는 줄과 그 이웃 줄을 골라 칠한 것입니다. 교재에서 쓰던 방식과 같은 계산이고, 줄 위치 파일 없이 PDF에서 바로 읽습니다. 스캔 문서는 OCR 상자를 같은 방식으로 쓰도록 만들 수 있지만 이번에는 글자 PDF에서만 시험했습니다.</p>")
secs = [("a", "1", "결과 요약", conc), ("b", "2", "프롬프트를 어떻게 바꿨나", chg + "<details><summary>새 프롬프트 전문</summary>" + pre(new) + "</details>"), ("c", "3", "근거 줄 표시 방식", how), ("d", "4", "질문 + 답 + 근거 표시 (16문항)", "".join(cards))]
nav = "".join(f"<a href='#{i}'><b>{b}</b> {t}</a>" for i, b, t, _ in secs); body = "".join(sect(i, b, t, bd) for i, b, t, bd in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — 질문·답·근거 표시</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5p")}<div class="wrap"><nav><div class="logo">질문·답·근거</div>{nav}</nav>
<main id="top"><h1>Day 5 — 질문 + 답 + 근거 표시 한 세트</h1><p class="subt">프롬프트를 일반 문서용으로 바꾸고, 새 문서에서도 답의 근거 줄을 원본 쪽에 노랗게 표시했습니다. 두 매뉴얼 16문항 전체를 담았습니다.</p>{body}</main></div></body></html>"""
out = f"{R}/단계40_질문답근거.html"; open(out, "w", encoding="utf-8").write(h); print("ok | dify:", len(re.findall("dify", h, re.I)), "| KB", os.path.getsize(out) // 1024)
