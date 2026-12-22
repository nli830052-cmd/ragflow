"""저장된 답을 엄격 기준(qa_judge)으로 다시 채점한다(LLM 호출 없음). 원본 결과 파일은 바꾸지 않고 비교만 data/hansu/engine/rescore_strict.json에 저장.
Usage: python -X utf8 scripts/rescore_strict.py"""
import json, sys
sys.path.insert(0, r"C:\lyn\dify-lab\scripts")
import qa_judge as J
D = r"C:\lyn\dify-lab\data\hansu"


def judge(x, answer=None):
    a = x["answer"] if answer is None else answer
    if x["type"] == "unanswerable": return J.refusal_only(a)
    if x["type"] == "ambiguous": return J.ambiguous_kind(a) != "단정"
    return x["ok"]


out = {}
for tag in sys.argv[1:] or ["H5v6fix_hyb_r2", "E1", "C2pW"]:
    R = json.load(open(f"{D}/qa_all_gemma3n_e4b_{tag}.json", encoding="utf-8"))
    out[tag] = {"n": len(R), "loose": sum(bool(x["ok"]) for x in R), "strict": sum(judge(x) for x in R),
                "strict_refuse_fix": sum(judge(x, "문서에서 찾을 수 없습니다." if J.REFUSE.search(x["answer"]) else None) for x in R),
                "changed": [[x["id"], x["type"]] for x in R if bool(x["ok"]) != judge(x)],
                "by_type": {t: [sum(bool(x["ok"]) for x in R if x["type"] == t), sum(judge(x) for x in R if x["type"] == t), sum(x["type"] == t for x in R)] for t in dict.fromkeys(x["type"] for x in R)}}
    print(tag, {k: v for k, v in out[tag].items() if k != "changed"}); print("  changed", out[tag]["changed"])
json.dump(out, open(D + r"\engine\rescore_strict.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
