"""단계32: OCR 속도 개선(CPU → GPU) 보고서. Usage: python -X utf8 scripts/build_ocrspeed_report.py"""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_nav as SN
R = r"C:\lyn\dify-lab\report"; VAULT = r"C:\lyn\2026_RAG\2026_RAG\2026-12-01 자체 엔진 구축"; DD = r"C:\lyn\RAGFlow\ragflow\data"
CSS = re.search(r"<style>(.*?)</style>", open(f"{R}/단계8_기본UI.html", encoding="utf-8").read(), re.S).group(1)
EXTRA = re.search(r"EXTRA = \"\"\"(.*?)\"\"\"", open(r"C:\lyn\dify-lab\scripts\build_autorag_report.py", encoding="utf-8").read(), re.S).group(1)
def table(head, rows): return "<table class='t'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
def sect(i, b, t, body): return f'<section id="{i}"><div class="sh"><span class="badge">{b}</span><h2>{t}</h2></div>{body}</section>'
def bars(items, mx): return "".join(f"<div class='bar'><span class='n'>{n}</span><span class='b {c}' style='width:{int(300*v/mx)}px'></span><span class='v'>{v}{u}</span></div>" for n, v, c, u in items)
B = {t: json.load(open(f"{DD}/ocr_bench/{t}.json", encoding="utf-8")) for t in ["cpu_dpi200_bin", "gpu_dpi200_bin", "gpu_dpi150_bin", "gpu_dpi150_none", "gpu_dpi200_none", "gpu_dpi300_bin"]}
SIM = {r[0]: r[3] for r in json.load(open(f"{DD}/ocr_bench/summary.json"))}
T = json.load(open(f"{DD}/scan_ocr_gpu/_timing.json")); V = json.load(open(f"{DD}/ocr_bench/gpu_vs_cpu_164.json"))
def st(p):
    r = json.load(open(f"{p}/results.json", encoding="utf-8")); n = len(r)
    return {"n": n, "ret": sum(1 for x in r if x.get("rank")), "cor": sum(1 for x in r if x["judge"] == "correct"), "par": sum(1 for x in r if x["judge"] == "partial"), "key": sum(1 for x in r if x.get("ok"))}
Sc, Sg = st(f"{DD}/scan_eval"), st(f"{DD}/scan_eval_gpu")
cpu_min = 73; gpu_min = T["wall_sec"] / 60; x = cpu_min / gpu_min; spp = T["wall_sec"] / T["pages"]
tot = T["render"] + T["prep"] + T["ocr"]
kp = [("164쪽 처리 시간", f"{gpu_min:.1f}분", f"CPU 약 {cpu_min}분 → {x:.1f}배 빠름"), ("쪽당", f"{spp:.1f}초", "CPU 쪽당 약 27초(실제 경과, 3개 동시)"),
      ("20쪽 문서 한 개", f"약 {20*spp:.0f}초", "문서를 넣고 쓰기까지의 OCR 시간"), ("같은 쪽 CPU·GPU 글자 일치", f"{SIM['gpu_dpi200_bin']}%", "같은 환경 12쪽 비교")]
k = "<div class='kgrid'>" + "".join(f"<div class='k'><div class='kl'>{a}</div><div class='kv'><div class='kv2'>{b}</div></div><div class='ks'>{c}</div></div>" for a, b, c in kp) + "</div>"
why = ("<p><b>문제</b> 단계31에서 가장 큰 병목이 OCR이었습니다. 164쪽에 약 73분이 걸렸고 GPU는 쓰지 않았습니다(사용률 4%). '문서가 들어오면 바로 쓴다'는 목표에 맞지 않았습니다.</p>"
       "<p><b>원인</b> 사용 중이던 OCR 실행 환경이 CPU 전용 onnxruntime이었습니다. 모델 자체는 GPU로 돌릴 수 있습니다.</p>"
       "<p><b>적용한 것</b></p><ul><li>GPU용 실행 환경을 <b>별도로 새로 구성</b>(<code>.venv-ocr</code>): onnxruntime-gpu 1.23.2 + CUDA 12 런타임 + RapidOCR. 기존 환경은 건드리지 않았습니다.</li>"
       "<li>모델 파일은 기존 환경에서 복사해 <b>오프라인</b>으로 사용합니다(실행 중 내려받기 없음).</li><li>OCR 설정(모델, 200dpi, 배경 보정 전처리)은 그대로 두고 연산 장치만 GPU로 바꿨습니다.</li></ul>")
bench = ("<p>같은 12쪽(글자가 빽빽한 문서 4종 × 3쪽)을 조건만 바꿔 순차 실행했습니다. 일치율은 기준(CPU, 200dpi, 전처리)과의 글자 일치율입니다. 정답과 비교한 정확도가 아니라, 기준과 얼마나 다른지입니다.</p>" +
         bars([("CPU 200dpi(기준)", round(B["cpu_dpi200_bin"]["sec_per_page"], 1), "", "초/쪽"), ("GPU 200dpi", round(B["gpu_dpi200_bin"]["sec_per_page"], 1), "g", "초/쪽")], 34) +
         table(["조건", "쪽당 초", "글자 수", "기준과 일치율"], [[n, f"{B[t]['sec_per_page']:.2f}", f"{B[t]['chars']:,}", f"{SIM[t]}%"] for n, t in [
             ("CPU · 200dpi · 전처리(기준)", "cpu_dpi200_bin"), ("GPU · 200dpi · 전처리", "gpu_dpi200_bin"), ("GPU · 150dpi · 전처리", "gpu_dpi150_bin"), ("GPU · 150dpi · 전처리 없음", "gpu_dpi150_none"),
             ("GPU · 200dpi · 전처리 없음", "gpu_dpi200_none"), ("GPU · 300dpi · 전처리", "gpu_dpi300_bin")]]) +
         "<p><b>해석</b> 장치를 GPU로 바꾸는 것만으로 12배 빨라지고 결과는 같습니다(99.8%). 해상도를 150dpi로 낮추면 속도는 약 12%만 더 빨라지는데 결과가 달라집니다(80.6%). 속도 이득이 작아서 해상도는 200dpi를 유지합니다. "
         "전처리를 빼면 글자 수가 늘지만, 늘어난 글자가 정확한지는 정답이 없어 판단하지 않았습니다.</p>")
full = ("<p>단계31에서 CPU로 73분 걸렸던 같은 164쪽을 GPU로 다시 돌린 <b>실측</b>입니다(추정 아님).</p>" +
        bars([("CPU (3개 동시)", cpu_min, "", "분"), ("GPU", round(gpu_min, 1), "g", "분")], 75) +
        table(["항목", "값"], [["전체 경과 시간", f"{T['wall_sec']:.0f}초 ({gpu_min:.1f}분)"], ["쪽당 평균", f"{spp:.2f}초"], ["시간 구성: OCR 모델 연산", f"{100*T['ocr']/tot:.0f}% ({T['ocr']:.0f}초)"],
              ["시간 구성: 쪽 이미지 변환", f"{100*T['render']/tot:.0f}% ({T['render']:.0f}초)"], ["시간 구성: 전처리", f"{100*T['prep']/tot:.0f}% ({T['prep']:.0f}초)"]] +
             [[f"문서 {k} ({v['pages']}쪽)", f"{v['sec']:.0f}초"] for k, v in T["per_doc"].items()]) +
        "<p>글자가 가장 빽빽한 SCAN_ 파일이 쪽당 약 5초로 가장 오래 걸리고 나머지는 쪽당 2~2.5초입니다. 병렬 실행은 필요 없었습니다(GPU 한 개로 순차 실행).</p>")
q = ("<p>속도가 빨라진 대신 결과가 나빠지지 않았는지 두 가지로 확인했습니다.</p>" + table(["확인", "결과"], [
    ["같은 환경 12쪽 CPU vs GPU 글자 일치", f"{SIM['gpu_dpi200_bin']}%"], ["164쪽 GPU vs 단계31 CPU 결과 글자 일치(평균)", f"{100*V['mean']:.1f}% (완전 동일 {V['identical']}쪽, 최저 {100*V['min']:.0f}%)"],
    ["같은 질문 50개 재시험: 검색(상위 4개 안)", f"{Sg['ret']}/{Sg['n']} (기존 {Sc['ret']}/{Sc['n']})"], ["같은 질문 50개 재시험: 의미 정답", f"{Sg['cor']}/{Sg['n']} (기존 {Sc['cor']}/{Sc['n']})"], ["부분 정답", f"{Sg['par']} (기존 {Sc['par']})"]]) +
    "<p><b>읽는 법</b> 164쪽 비교의 89.7%는 GPU 때문이 아니라 두 OCR이 다른 환경(라이브러리 버전)에서 돌아서 생긴 차이로 봅니다. 같은 환경에서는 99.8% 일치했기 때문입니다. "
    "재시험 점수가 2~3문항 낮아진 것은 질문과 정답 핵심어가 기존 OCR 텍스트에서 만들어졌기 때문에 글자가 조금 달라진 GPU 텍스트가 불리하게 채점된 영향이 큽니다. 다만 이 영향을 분리해 측정하지는 않았고, 50문항이라 차이가 우연인지 구분할 수 없습니다.</p>")
lim = ("<ul><li>GPU 메모리는 약 8GB 중 OCR이 일부만 씁니다. 답변 모델(gemma3n)과 동시에 쓰면 메모리가 빠듯할 수 있어, 동시 실행 시 영향은 측정하지 않았습니다.</li>"
       "<li>이번 속도는 RTX 4060 한 대 기준입니다. 서버 장비(L40 48GB)에서는 더 빠를 것으로 예상하지만 측정하지 않았습니다.</li>"
       "<li>글자 정확도를 정답과 직접 비교하지 않았습니다. 사람이 옮겨 적은 정답 쪽이 아직 없어서 '기준과의 일치율'로만 봤습니다.</li>"
       "<li>OCR 연산이 아직 시간의 84%입니다. 쪽 이미지 변환(13%)은 병렬화 여지가 있습니다.</li></ul>")
nxt = ("<ol><li><b>쪽 단위 순차 사용</b>: OCR이 끝난 쪽부터 검색에 쓰이게 해서, 문서 전체를 기다리지 않고 앞쪽부터 질문할 수 있게 합니다. 20쪽 문서 약 50초라 체감 속도는 이미 '바로'에 가깝습니다.</li>"
       "<li><b>쪽 내용 종류 판별</b>: 단계31에서 새 문서 정답이 교재보다 26%p 낮은 원인이 이쪽에 있습니다. 문장·표·슬라이드·도면 구분이 다음 과제입니다(이제 속도가 아니라 품질이 병목).</li>"
       "<li>이번 GPU 환경을 접수 모듈에 정식 연결해 문서가 들어오면 자동으로 OCR → 청크 → 색인까지 가게 합니다.</li></ol>")
secs = [("a", "1", "문제와 적용", why), ("b", "2", "조건별 속도 비교", bench), ("c", "3", "164쪽 실측", full), ("d", "4", "품질은 유지되나", q), ("e", "5", "한계", lim), ("f", "6", "다음 단계", nxt)]
nav = "".join(f"<a href='#{i}'><b>{nm}</b> {t}</a>" for i, nm, t, _ in secs); body = "".join(sect(i, nm, t, b) for i, nm, t, b in secs)
h = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Day 5 — OCR 속도 개선</title><style>{CSS}{EXTRA}</style></head><body>{SN.topbar("d5h")}<div class="wrap"><nav><div class="logo">OCR 속도</div>{nav}</nav>
<main id="top"><h1>Day 5 — OCR을 GPU로: 164쪽 73분 → {gpu_min:.0f}분</h1><p class="subt">단계31에서 가장 큰 병목이던 스캔 OCR을 GPU로 바꿔 같은 164쪽으로 다시 측정했습니다. 문서 내용은 싣지 않고 수치만 정리했습니다.</p>{k}{body}</main></div></body></html>"""
open(f"{R}/단계32_OCR속도.html", "w", encoding="utf-8").write(h); shutil.copy(f"{R}/단계32_OCR속도.html", VAULT)
print("ok", f"{gpu_min:.1f}min x{x:.1f}", "| dify:", len(re.findall("dify", h, re.I)))
