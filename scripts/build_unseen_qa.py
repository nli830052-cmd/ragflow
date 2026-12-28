"""단계31 처음 보는 문서 시험의 질문·답 전체를 이 PC 로컬 HTML로 만든다(문서 내용이 들어 있으므로 외부 전송·옵시디언 복사 금지)."""
import json, html
D = r"C:\lyn\RAGFlow\ragflow\data\scan_eval"; R = json.load(open(D + "/results.json", encoding="utf-8"))
e = html.escape; JL = {"correct": "정답", "partial": "부분", "wrong": "오답"}
rows = []
for x in R:
    st = "refuse" if x["refused"] else ("ok" if x.get("judge") in ("correct", "정답") else "part" if x.get("judge") in ("partial", "부분") else "bad")
    rows.append(f"<tr class='{st}'><td>{x['id']}</td><td>{e(x['doc'])}<br>쪽 {x['page']}</td><td>{e(x['question'])}</td><td>{e(' · '.join(x['keys']))}</td>"
                f"<td>{e(x['answer']).replace(chr(10), '<br>')}</td><td>정답 쪽 순위 {x['rank'] if x['rank'] else '4위 밖'}<br>핵심어 {x['keyhit']}/{len(x['keys'])}<br>판정 {e(str(x.get('judge')))}{'<br><b>거절</b>' if x['refused'] else ''}</td></tr>")
h = ("<!doctype html><meta charset='utf-8'><title>처음 보는 문서 질문·답 (로컬 전용)</title><style>body{font:14px/1.5 sans-serif;margin:20px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px;vertical-align:top}"
     "th{background:#eee}.ok td{background:#eefaee}.part td{background:#fffbe6}.bad td{background:#fdeeee}.refuse td{background:#f0eef8}</style>"
     "<h2>처음 보는 문서 시험 — 질문과 답 전체 (50문항)</h2><p>이 파일에는 회사 문서 내용이 들어 있습니다. 이 PC에서만 보시고 외부로 보내지 마세요. 색: 초록=정답, 노랑=부분, 빨강=오답, 보라=찾고도 거절.</p>"
     "<table><tr><th>#</th><th>문서·쪽</th><th>질문(자동 생성)</th><th>정답 핵심어</th><th>엔진 답</th><th>검색·판정</th></tr>" + "".join(rows) + "</table>")
open(r"C:\lyn\dify-lab\report\_로컬전용_단계31_질문답.html", "w", encoding="utf-8").write(h)
from collections import Counter; print(Counter(x.get("judge") for x in R), "refused", sum(x["refused"] for x in R))
