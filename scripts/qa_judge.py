"""자동 채점 중 '답 없음'과 '모호' 질문의 판정 (엄격 기준). engine_qa_run.py, grade_answers.py, rescore_strict.py가 함께 쓴다.
  답 없음: '문서에서 찾을 수 없습니다'만 답해야 정답. 다른 설명, 쪽 번호, 그림이 붙으면 오답
  모호  : 되묻거나, 값이 든 항목을 두 줄 이상 나열해야 정답. 하나를 골라 단정하면 오답"""
import re

IMG = re.compile(r"!\[[^\]]*\]\([^)]*\)")
REFUSE = re.compile(r"찾을\s*수\s*없")
ASKBACK = re.compile(r"(어떤|어느|무엇의)[^.?!]{0,40}(\?|까요|인가요|말씀해|알려\s?주)|(대상|항목)[을를]?\s?(구체적으로\s?)?(말씀해|알려)\s?주")


def refusal_only(answer):
    if IMG.search(answer) or not REFUSE.search(answer): return False
    return re.sub(r"문서에서\s*찾을\s*수\s*없습니다|출처\s*:|[.\s]", "", answer) == ""


def ambiguous_kind(answer):
    body = re.split(r"출처\s*:", IMG.sub("", answer))[0]
    if ASKBACK.search(body): return "되물음"
    items = [l for l in body.split("\n") if re.search(r"\d|재질", l)]
    return "나열" if len(items) >= 2 else "단정"
