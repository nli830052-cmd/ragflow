"""Stage page 단계24: 그림 요청 안내 (fix_figure). Usage: python -X utf8 scripts/build_figure_guide_report.py"""
import os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
secs = [("m", "방법", "적용 방법", table(["경우", "전", "후"], [["맞는 그림이 여러 개", "하나만 골라 실행마다 바뀜 (84번: 18쪽 ↔ 46쪽)", "비슷하게 맞는 그림을 함께 보여 줌(최대 3개, 그림 이름·쪽 목록)"],
          ["그림이 있는데 모델이 '찾을 수 없습니다'", "그림까지 지움 (86번)", "질문 낱말과 맞는 그림이 있으면 보여 줌"], ["맞는 그림이 없음", "말없이 글만", "'요청하신 내용의 그림은 문서에서 찾지 못했습니다'"]])
         + "<p>그림 고르기는 예전 방식(질문 낱말과 그림 이름·그림 안 글자가 겹치는 정도, 동점이면 모델이 고른 그림·답에 적힌 쪽)을 유지했습니다.</p>"),
        ("p", "1", "시행착오", "<p>처음에는 '낱말이 3점 이상 겹치는 그림만 맞음'으로 엄격하게 했다가 그림 3개를 놓쳤습니다('상부안내구조물' ↔ '상부안내구조물 집합체', 영어 질문 'pressurizer' ↔ 한글 그림 이름). 이어 답에 적힌 쪽에 가산점을 크게 줬더니 모델이 잘못 적은 쪽(13쪽)의 그림을 골랐습니다. 그래서 고르기는 예전대로, 쪽 가산점은 동점 깨기 정도로만 두었습니다.</p>"),
        ("r", "2", "결과", table(["시험", "전", "후"], [["그림 질문 19개", "18/19 (86번 거절, 84번 실행마다 흔들림)", "<b>19/19</b> (두 실행의 답에 다시 적용해 모두 19/19, 84번은 두 그림 함께)"], ["128문항", "122", "122~123 (실행 흔들림 범위)"]]))]
nav = "".join(f"<a href='#{i}'><b>{n}</b> {t}</a>" for i, n, t, _ in secs)
kp = [("그림 질문", "18 → 19", "/19"), ("84번 흔들림", "해결", "두 그림 함께"), ("없는 그림", "안내", "찾지 못했다고 알림")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 4 — 그림 안내</title><style>{CSS}</style></head><body>{SN.topbar("d4j")}<div class="wrap"><nav><div class="logo">그림 안내</div>{nav}</nav>
<main id="top"><h1>Day 4 — 그림 요청 안내</h1><p class="subt">그림이 여러 개일 때·모델이 거절했을 때·그림이 없을 때의 응답을 정리했습니다.</p>{k}{"".join(sect(*s) for s in secs)}</main></div></body></html>"""
open(f"{R}/단계24_그림안내.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계24_그림안내.html", VAULT)
print("dify:", len(re.findall("dify", h, re.I)))
