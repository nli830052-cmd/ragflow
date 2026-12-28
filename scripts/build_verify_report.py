"""Stage page Day 2 ⑥ 검증: 사용자가 화면에서 직접 확인한 질문 기록. Items live in data/hansu/verify/verify_log.json (append, then rebuild).
Output report/단계9_검증.html (+ Obsidian vault copy). Usage: python -X utf8 scripts/build_verify_report.py"""
import base64, html, io, json, os, re, shutil, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r"C:\lyn\dify-lab\rag_engine")
import stage_nav as SN
import evidence as EV
ROOT = r"C:\lyn\dify-lab"; R = ROOT + r"\report"; D = ROOT + r"\data\hansu"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
E = html.escape
LOG = json.load(open(D + r"\verify\verify_log.json", encoding="utf-8"))


def shot(page, boxes):
    """upper-middle part of the scanned page with the highlight boxes, as a data URI"""
    P = EV.load()[page]; im = Image.open(f"{D}/page_img/p{page:03d}.jpg").convert("RGBA"); k = im.width / P["w"]
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(ov)
    for b in boxes: g.rectangle([(b[0] - 3) * k, (b[1] - 2) * k, (b[2] + 3) * k, (b[3] + 2) * k], fill=(250, 204, 21, 100), outline=(202, 138, 4, 255), width=2)
    out = Image.alpha_composite(im, ov).convert("RGB").crop((int(50 * k), int((360 if page == 63 else 80) * k), int(540 * k), int({97: 660, 63: 760, 48: 720, 9: 640}.get(page, 430) * k)))
    buf = io.BytesIO(); out.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


items = []
for x in LOG:
    cmp = ""
    if "before" in x:
        after = x["after"]                                      # boxes stored when the item was fixed
        cmp = ("<h4>칠한 위치 비교 (" + str(x["page"]) + "쪽)</h4><div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px'>"
               + "".join(f"<figure style='margin:0'><figcaption><b>{t}</b></figcaption><img src='{shot(x['page'], bx)}' style='width:100%;border:1px solid #cbd5e1;background:#fff'></figure>"
                         for t, bx in (("고치기 전", x["before"]), ("고친 뒤", after))) + "</div>")
    rows = [("답변", E(x["answer"])), ("답 판정", E(x["answer_ok"])), ("근거 표시 판정", E(x["source_ok"])), ("지적한 점", E(x["user_point"])),
            ("원문 대조 결과", E(x["finding"])), ("조치", E(x["action"]))]
    items.append(f'<section id="v{x["no"]}"><div class="sh"><span class="badge">{x["no"]}</span><h2>{E(x["question"])}</h2><span class="st {"ok" if x["status"] == "고침" or x["status"] == "이상 없음" else "mid"}">{E(x["status"])}</span></div>'
                 + f'<p class="subt">{E(x["date"])} 화면에서 확인</p><table class="t">' + "".join(f"<tr><th style='white-space:nowrap'>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table>" + cmp + "</section>")
kp = "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in [
    ("확인한 질문", f"{len(LOG)}개", "화면에서 직접 물어본 것"), ("답이 맞음", f"{sum(x['answer_ok'].startswith('정답') for x in LOG)} / {len(LOG)}", "원문 대조"),
    ("고친 문제", f"{sum(x['status'] == '고침' for x in LOG)}건", "화면·근거 표시"), ("남은 문제", f"{sum(x['status'] not in ('고침', '이상 없음') for x in LOG)}건", "")])
method = """<section id="m"><div class="sh"><span class="badge">방법</span><h2>검증 방법</h2></div>
<p>RAG 화면에서 질문 → 답과 근거 쪽 원본을 나란히 비교 → 이상한 점을 기록 → 원문과 대조해 원인을 확인 → 고친 뒤 같은 질문으로 다시 확인합니다. 답이 맞는지와 <b>근거 표시가 맞는지</b>를 따로 판정합니다.</p>
<p class="subt">형광펜 수정 후 시험 질문 재확인(저장된 답 사용), 정답 쪽을 인용한 65문항 중 칠한 줄에 정답 문구가 든 문항: 처음 49 → 표 행 수정(2번) 52 → 빠진 줄 채움(3번) <b>61</b> (본문 41 / 42, 표 20 / 23). 나빠진 문항 없음.<br>5번 수정 후: 정답 쪽이 근거 쪽에 포함된 문항 65 → <b>77</b> / 89, 그중 칠한 줄에 정답 문구가 든 문항 <b>73</b>. 근거 쪽이 늘어난 문항은 16개(추가 26쪽)이며 이 중 12개는 정답 쪽이 추가됐고, 4개(#10·14·32·70)는 정답 쪽이 아닌 쪽만 추가됨.<br>7·8번 수정 후(근거 쪽 최대 2개, 점수 순): 맨 앞 쪽이 정답인 문항 65 → <b>74</b> / 89, 정답 쪽 포함 79, 문항당 근거 쪽 평균 1.13개. 답의 출처 번호를 바로잡은 17문항 중 12개는 틀림→맞음, 2개(#20·32)는 맞음→틀림.<br>6번 수정(106쪽 전체 다시 읽기) 후: 위치 없는 본문 줄 53 → <b>6</b> / 1,237. 칠한 줄에 정답 문구가 든 문항 74 → 75, 이어서 동떨어진 줄을 덜 칠하도록 문턱을 올려 <b>74</b>(#48 하나가 빠짐).<br>12번 수정(두 쪽을 합친 답) 후: 정답 쪽이 근거 쪽에 포함 79 → <b>80</b>, 칠한 줄에 정답 문구 74 → <b>75</b> / 89.</p><h4>자동 채점 기준 변경 (2026-12-04)</h4><p>준비한 질문 128개를 프로그램이 자동으로 물어보고, 사람이 아닌 프로그램이 정답 여부를 매깁니다. 답 없음·모호 질문의 기준이 느슨했습니다.</p><table class='t'><tr><th>유형</th><th>전 기준</th><th>새 기준</th></tr><tr><td>답 없음 10개</td><td>답에 '찾을 수 없' 글자가 있으면 정답</td><td>'문서에서 찾을 수 없습니다'만 답해야 정답</td></tr><tr><td>모호 10개</td><td>되묻는 말이 있거나 답에 서로 다른 숫자가 3개 이상이면 정답(쪽 번호·단위 환산값도 셈)</td><td>되묻거나, 값이 든 항목을 두 줄 이상 나열해야 정답</td></tr></table><p>저장된 답을 다시 채점한 결과(LLM 재실행 없음), 128문항 중 정답 수:</p><table class='t'><tr><th>구성</th><th>전 기준</th><th>새 기준</th><th>새 기준 + 거절 답 정리(저장된 답에 적용한 계산)</th></tr><tr><td>기존 구성</td><td>116</td><td><b>106</b></td><td>108</td></tr><tr><td>자체 엔진 재현</td><td>118</td><td><b>109</b></td><td>110</td></tr><tr><td>현재 설정</td><td>120</td><td><b>110</b></td><td>111</td></tr></table><p class='subt'>앞 단계 페이지의 점수는 전 기준입니다. 본문·표 질문은 '정답에 들어가야 할 말이 답에 있는가'로 보는 기준 그대로입니다.</p></section>"""
title = "Day 2 ⑥ 검증 — 화면에서 직접 확인한 질문"
nav = "<a href='#m'><b>방법</b> 검증 방법</a>" + "".join(f"<a href='#v{x['no']}'><b>{x['no']}</b> {E(x['question'])}</a>" for x in LOG)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><style>{CSS}</style></head><body>{SN.topbar("d2e")}<div class="wrap"><nav><div class="logo">{E(title)}</div>{nav}</nav>
<main id="top"><h1>{E(title)}</h1><p class="subt">쪽 번호는 PDF 쪽 번호입니다.</p><div class="kgrid">{kp}</div>{method}{"".join(items)}</main></div></body></html>"""
OUT = "단계9_검증.html"
open(f"{R}/{OUT}", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/{OUT}", VAULT)
# the menu is baked into every page: refresh it in the pages built earlier
page_key = {f: k for k, d, l, f, s in SN.STAGES if f}; page_key["질문목록.html"] = ""
for folder in (R, VAULT):
    for f, k in page_key.items():
        p = os.path.join(folder, f)
        if not os.path.exists(p): continue
        t = open(p, encoding="utf-8").read()
        new = re.sub(r'<div class="topbar">.*?</div>', lambda m: SN.topbar(k), t, count=1, flags=re.S)
        if new != t: open(p, "w", encoding="utf-8").write(new)
print("saved", OUT, round(len(h) / 1e3), "KB,", len(LOG), "items, dify:", h.lower().count("dify"))
