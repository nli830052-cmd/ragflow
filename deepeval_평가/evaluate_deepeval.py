"""Stage 2: score answers.json with DeepEval. The judge is a local Ollama model; nothing leaves this PC.
Usage: python -X utf8 offline_guard.py evaluate_deepeval.py [limit]"""
import json, os, sys, time, urllib.request

os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "1"
os.environ["DEEPEVAL_DISABLE_DOTENV"] = "1"

from deepeval.metrics import (AnswerRelevancyMetric, ContextualPrecisionMetric, ContextualRecallMetric,
                              FaithfulnessMetric, GEval)
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase, SingleTurnParams

JUDGE = "qwen3.8:27b"
HERE = os.path.dirname(os.path.abspath(__file__))


class LocalJudge(DeepEvalBaseLLM):
    def __init__(self):
        super().__init__(JUDGE)

    def load_model(self):
        return self

    def get_model_name(self):
        return JUDGE

    def generate(self, prompt, schema=None):
        body = {"model": JUDGE, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": False,
                "options": {"temperature": 0, "num_ctx": 16384, "num_predict": 4096}}
        if schema is not None:
            body["format"] = schema.model_json_schema()
        req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        text = json.load(urllib.request.urlopen(req, timeout=900))["message"]["content"]
        return schema.model_validate_json(text) if schema is not None else text

    async def a_generate(self, prompt, schema=None):
        return self.generate(prompt, schema)


judge = LocalJudge()
common = dict(model=judge, threshold=0.5, async_mode=False)
METRICS = {
    "correctness": lambda: GEval(name="Correctness", evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
                                 evaluation_steps=["Check whether the actual output gives the same facts, numbers, units and names that the expected output gives as the answer to the input.",
                                                   "A wrong, contradicting or missing key fact must be heavily penalized.",
                                                   "Extra correct detail, different wording and source page citations are acceptable."], **common),
    "answer_relevancy": lambda: AnswerRelevancyMetric(include_reason=True, **common),
    "faithfulness": lambda: FaithfulnessMetric(include_reason=True, **common),
    "contextual_precision": lambda: ContextualPrecisionMetric(include_reason=True, **common),
    "contextual_recall": lambda: ContextualRecallMetric(include_reason=True, **common),
}

rows = json.load(open(os.path.join(HERE, "answers.json"), encoding="utf-8"))
if len(sys.argv) > 1:
    rows = rows[:int(sys.argv[1])]
out_path = os.path.join(HERE, "scores.json")
for row in rows:
    t = time.time()
    case = LLMTestCase(input=row["question"], actual_output=row["answer"], expected_output=row["reference"], retrieval_context=row["contexts"])
    row["scores"] = {}
    for name, make in METRICS.items():
        try:
            m = make()
            m.measure(case, _show_indicator=False)
            row["scores"][name] = {"score": round(m.score, 3), "reason": m.reason}
        except Exception as e:
            row["scores"][name] = {"score": None, "reason": f"{type(e).__name__}: {e}"}
    json.dump(rows, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(row["no"], round(time.time() - t), "s", {k: v["score"] for k, v in row["scores"].items()}, flush=True)
