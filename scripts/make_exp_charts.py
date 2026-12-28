"""Charts for the experiment notes (chunking, LLM comparison, prompt v4 effect) -> <vault>/2026-11-26 스캔PDF RAG 실험 정리/첨부"""
import os
from PIL import Image, ImageDraw, ImageFont
OUT = r"C:\lyn\2026_RAG\2026_RAG\2026-11-26 스캔PDF RAG 실험 정리\첨부"; os.makedirs(OUT, exist_ok=True)
FN = r"C:\Windows\Fonts\malgun.ttf"; FB = r"C:\Windows\Fonts\malgunbd.ttf"
f13 = ImageFont.truetype(FN, 13); f14 = ImageFont.truetype(FN, 14); f18b = ImageFont.truetype(FB, 18)
PAL = ["#2b6cd9", "#d9822b", "#4aa66a", "#8a5cc8", "#c0504d"]
def tl(d, t, f): return int(d.textlength(t, font=f))
def bar_chart(title, groups, series, fname, maxv=None, fmt=lambda v: str(v), note=""):
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    W = max(120 + len(groups) * (len(series) * 46 + 30) + 40, tl(probe, title, f18b) + 40, tl(probe, note, f13) + 40, 60 + sum(tl(probe, s[0], f14) + 50 for s in series)); H = 350
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); d.text((14, 10), title, font=f18b, fill="#111")
    maxv = maxv or max(max(s[2]) for s in series) * 1.15; x0, y0, y1 = 70, 70, 255
    d.line([x0, y0, x0, y1], fill="#888"); d.line([x0, y1, W - 20, y1], fill="#888")
    for k in range(5):
        yy = y1 - (y1 - y0) * k / 4; d.line([x0 - 4, yy, W - 20, yy], fill="#e4e4e4"); d.text((6, yy - 8), fmt(maxv * k / 4), font=f13, fill="#555")
    x = x0 + 20
    for gi, g in enumerate(groups):
        for si, (nm, col, vals) in enumerate(series):
            h = (y1 - y0) * vals[gi] / maxv; bx = x + si * 46
            d.rectangle([bx, y1 - h, bx + 38, y1], fill=col); t = fmt(vals[gi]); d.text((bx + 19 - tl(d, t, f13) / 2, y1 - h - 18), t, font=f13, fill="#111")
        d.text((x + (len(series) * 46) / 2 - tl(d, g, f14) / 2 - 3, y1 + 8), g, font=f14, fill="#111"); x += len(series) * 46 + 30
    lx = x0
    for nm, col, _ in series:
        d.rectangle([lx, 298, lx + 14, 312], fill=col); d.text((lx + 20, 295), nm, font=f14, fill="#111"); lx += 30 + tl(d, nm, f14) + 20
    if note: d.text((14, 322), note, font=f13, fill="#666")
    im.save(f"{OUT}/{fname}"); print("saved", fname)
# 4 chunking
bar_chart("청킹 방식별 검색 성공 (정답 조각이 상위 5개 안에 있는 질문 수)", ["전체 41문항", "어려운 16문항"],
          [("합본 512", PAL[0], [35, 12]), ("합본 1024", PAL[1], [38, 14]), ("부모-자식", PAL[2], [37, 12]), ("구조분리 1024", PAL[3], [41, 16])], "c1_청킹_비교.png", maxv=44, fmt=lambda v: f"{v:.0f}", note="Dify 검색 테스트, 상위 5개. 구조분리 = 표·그림을 본문과 따로 떼어 별도 문단으로 만든 합본")
bar_chart("LLM 비교 (같은 조건, 46문항): 정답 수와 응답 시간", ["정답 수(46)", "빈 응답 수", "평균 응답(초)"],
          [("gemma3n:e4b", PAL[0], [43, 0, 3]), ("qwen3:4b", PAL[1], [36, 10, 14])], "c2_LLM_비교.png", maxv=50, fmt=lambda v: f"{v:.0f}", note="qwen3는 그림 질문 대부분이 빈 응답(생각이 길어 답변 길이 한도 초과로 추정)")
bar_chart("프롬프트 v4 효과 (같은 108문항, gemma3n)", ["지적 없는 답(69)", "대상 누락", "출처 쪽 문제", "불필요 그림"],
          [("기존 프롬프트 v2", PAL[0], [16, 6, 51, 5]), ("v4", PAL[1], [48, 1, 18, 1]), ("v4 + 쪽 표시", PAL[2], [52, 1, 15, 0])], "c3_프롬프트v4_효과.png", maxv=58, fmt=lambda v: f"{v:.0f}", note="본문·표 69개 기준. '지적 없는 답'은 값이 맞고 대상·출처·그림 지적이 없는 답. 값 정확도 자체는 94~97/108로 비슷")
bar_chart("하이브리드 검색 (검색만, 88문항 hit@5)", ["hit@5", "hit@1"],
          [("벡터+리랭커", PAL[0], [84, 70]), ("하이브리드+리랭커", PAL[1], [85, 71]), ("키워드만", PAL[2], [54, 13])], "c4_하이브리드.png", maxv=95, fmt=lambda v: f"{v:.0f}", note="개선된 표 지식베이스(C7). 하이브리드의 이점은 확인되지 않음")
