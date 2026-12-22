"""Top stage menu shared by every development-stage report page (report/단계*.html). One page per stage of the schedule
(기획서 10장); stages not done yet are shown greyed out. Add a page: set its file in STAGES and build it with topbar(key)."""
STAGES = [  # (key, day, label, file or None, status)
    ("s1", "Day 1", "① 문서 특성 진단", "문서특성진단.html", "완료"),
    ("s2", "Day 1", "② 자체 엔진 구축", "단계2_자체엔진.html", "완료"),
    ("s3", "Day 1", "③ 재현 시험", "단계3_재현시험.html", "완료"),
    ("s4", "Day 1", "④ 1~20위 진단", "단계4_검색진단.html", "완료"),
    ("d2a", "Day 2", "② 청크 정비", "단계5_청크정비.html", "완료"),
    ("d2b", "Day 2", "③ 가중치 탐색", "단계6_가중치탐색.html", "완료"),
    ("d2c", "Day 2", "④ 맥락 붙이기", "단계7_맥락붙이기.html", "완료"),
    ("d2d", "Day 2", "⑤ 기본 UI", "단계8_기본UI.html", "완료"),
    ("d2e", "Day 2", "⑥ 검증", "단계9_검증.html", "완료"),
    ("d2f", "Day 2", "⑦ 기준 점수", "단계10_기준점수.html", "완료"),
    ("d3a", "Day 3", "Jev 있는 버전", "단계11_Jev버전.html", "완료"),
    ("d3b", "Day 3", "Jev 비교", "단계12_Jev비교.html", "완료"),
    ("d3c", "Day 3", "LTR 시험", "단계13_LTR시험.html", "완료"),
    ("d3d", "Day 3", "최종 검수", "단계14_최종검수.html", "완료"),
    ("d4a", "Day 4", "되묻기", "단계15_되묻기.html", "완료"),
    ("d4b", "Day 4", "멀티턴", "단계16_멀티턴.html", "완료"),
    ("d4c", "Day 4", "점수판", "단계17_점수판.html", "완료"),
    ("d4d", "Day 4", "검증 대시보드", "단계18_검증대시보드.html", "완료"),
    ("d4e", "Day 4", "확인용 시험", "단계19_확인용시험.html", "완료"),
    ("d4f", "Day 4", "일상어 사전", "단계20_일상어사전.html", "완료"),
    ("d4g", "Day 4", "확인용 2차", "단계21_확인용2차.html", "완료"),
    ("d4h", "Day 4", "답 없는 질문", "단계22_답없는질문.html", "완료"),
    ("d4i", "Day 4", "설명형 답", "단계23_설명형답.html", "완료"),
    ("d4j", "Day 4", "그림 안내", "단계24_그림안내.html", "완료"),
    ("d5a", "Day 5", "1권 2부 추가", "단계25_1권2부추가.html", "완료"),
    ("d5b", "Day 5", "6개 파일 전체", "단계26_6개파일전체.html", "진행"),
    ("d5c", "Day 5", "진행 현황 공유", "단계27_진행현황.html", "진행"),
    ("d5d", "Day 5", "AutoRAG 비교", "단계28_AutoRAG비교.html", "완료"),
    ("d5e", "Day 5", "우리RAG vs Dazzi", "단계29_범용성비교.html", "완료"),
    ("d5f", "Day 5", "판정 모델 비교", "단계30_판정모델비교.html", "완료"),
    ("d5g", "Day 5", "처음 보는 문서", "단계31_처음보는문서.html", "완료"),
    ("d5h", "Day 5", "OCR 속도", "단계32_OCR속도.html", "완료"),
    ("d5i", "Day 5", "쪽 종류 판별", "단계33_쪽종류판별.html", "완료"),
    ("d5j", "Day 5", "영역 분리", "단계34_영역분리.html", "완료"),
    ("d5k", "Day 5", "이미지 읽기", "단계35_이미지읽기.html", "완료"),
    ("d5l", "Day 5", "샘플 문서 비교", "단계36_샘플문서비교.html", "완료"),
    ("d5m", "Day 5", "입력 파이프라인", "단계37_입력파이프라인.html", "완료"),
    ("d5n", "Day 5", "차용·적용 정리", "단계38_차용적용정리.html", "완료"),
    ("d5o", "Day 5", "내시경", "단계39_내시경.html", "완료"),
    ("d5p", "Day 5", "질문·답·근거", "단계40_질문답근거.html", "완료"),
]

CSS = """.topbar{position:sticky;top:0;z-index:20;background:#0f172a;color:#e2e8f0;display:flex;align-items:center;gap:6px;padding:8px 16px;overflow-x:auto;white-space:nowrap}
.topbar .brand{font-weight:700;font-size:14px;margin-right:10px;color:#fff}
.topbar .day{font-size:11px;color:#94a3b8;margin:0 2px 0 10px;border-left:1px solid #334155;padding-left:10px}
.topbar a,.topbar span.off{font-size:13px;border-radius:8px;padding:5px 10px;text-decoration:none}
.topbar a{color:#e2e8f0}.topbar a:hover{background:#1e293b}.topbar a.on{background:#2563eb;color:#fff;font-weight:700}
.topbar span.off{color:#64748b}
.topbar .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#22c55e;margin-right:5px;vertical-align:1px}"""


def topbar(current):
    out, day = ['<div class="topbar"><span class="brand">RAG 개발 단계</span>'], None
    for key, d, label, f, st in STAGES:
        if d != day: out.append(f'<span class="day">{d}</span>'); day = d
        if f: out.append(f'<a href="{f}" class="{"on" if key == current else ""}"><span class="dot"></span>{label}</a>')
        else: out.append(f'<span class="off" title="{st}">{label}</span>')
    return "".join(out) + "</div>" + KEEP


# keep the menu's horizontal position across pages (otherwise every click jumps back to the first stage)
KEEP = ("<script data-nav>(function(){var b=document.querySelector('.topbar');if(!b)return;"
        "var v=sessionStorage.getItem('navx');if(v!==null){b.scrollLeft=+v;}else{var a=b.querySelector('a.on');if(a)b.scrollLeft=a.offsetLeft-b.clientWidth/2+a.offsetWidth/2;}"
        "b.addEventListener('scroll',function(){sessionStorage.setItem('navx',b.scrollLeft);});"
        "b.querySelectorAll('a').forEach(function(a){a.addEventListener('click',function(){sessionStorage.setItem('navx',b.scrollLeft);});});})();</script>")


def refresh_all(folder="C:/lyn/dify-lab/report"):
    """rewrite the menu of every stage page already built (menu labels and the position script), without rebuilding the pages"""
    import os, re
    n = 0
    for key, d, label, f, st in STAGES:
        p = os.path.join(folder, f or "")
        if not f or not os.path.exists(p): continue
        h = open(p, encoding="utf-8").read()
        h2 = re.sub(r'<div class="topbar">.*?</div>(<script data-nav>.*?</script>)?', lambda m: topbar(key), h, count=1, flags=re.S)
        if h2 != h: open(p, "w", encoding="utf-8").write(h2); n += 1
    return n


if __name__ == "__main__":
    print("pages updated", refresh_all())
