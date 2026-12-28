"""Final-answer-based summary of the figure-output evaluation (text after </think> only)."""
import json, re

REF = re.compile(r"찾을\s*수\s*없")
IMG = re.compile(r"!\[[^\]]*\]\((http[^)]+)\)")


def fin(a):
    return a.split("</think>")[-1].strip() if "</think>" in a else a


for label, f in (("gemma3n:e4b (600토큰)", "gemma3n_e4b"), ("qwen3:4b (2048토큰)", "qwen3_4b")):
    r = json.load(open(rf"C:\lyn\dify-lab\data\hansu\figure_eval_{f}.json", encoding="utf-8"))
    figs = [x for x in r if x["type"] == "figure"]; par = [x for x in r if x["type"] == "figure_paraphrase"]; neg = [x for x in r if x["type"] == "negative"]
    imgs = lambda x: IMG.findall(fin(x["answer"]))
    hit = lambda x: x["expect"] in imgs(x)
    empty = [x for x in r if not fin(x["answer"])]
    pos = [x for x in r if x["type"] != "negative"]
    done_pos = [x for x in pos if fin(x["answer"])]
    n_ref = sum(1 for x in neg if REF.search(fin(x["answer"])))
    print(f"== {label}")
    print(f"  그림 질문 정답 {sum(hit(x) for x in figs)}/{len(figs)} · 바꿔 말한 {sum(hit(x) for x in par)}/{len(par)}")
    print(f"  최종 답변이 빈 응답 {len(empty)}/{len(r)} · 최종 답이 있는 그림 질문 중 정답 {sum(hit(x) for x in done_pos)}/{len(done_pos)}")
    print(f"  그림 필요 없는 질문: 그림 붙음 {sum(1 for x in neg if imgs(x))}/8 · 거절 {n_ref}/8 · 빈 응답 {sum(1 for x in neg if not fin(x['answer']))}/8")
    print(f"  평균 응답 {sum(x['sec'] for x in r) / len(r):.1f}초")
    if "qwen3" in f:
        for x in neg:
            print("   -", x["q"], "->", (fin(x["answer"])[:110].replace(chr(10), " ") or "(빈 응답)"))
        e = empty[0]
        print("  빈 응답 예: 전체", len(e["answer"]), "자, 끝부분:", e["answer"][-130:].replace(chr(10), " "))
