"""Blind scoring with DeepEval GEval; judge = gpt-oss:120b (not one of the candidates). Console shows numbers only.
Run with .venv-deepeval. Resumable: finished items are kept in scores.json.  Usage: judge.py [limit]"""
import json, os, random, sys, time, urllib.request

os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "1"
os.environ["DEEPEVAL_DISABLE_DOTENV"] = "1"
from deepeval.metrics import GEval
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase, SingleTurnParams as P

JUDGE = "gpt-oss:120b"
HERE = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(HERE, n), encoding="utf-8"))


class Local(DeepEvalBaseLLM):
    def __init__(self):
        super().__init__(JUDGE)

    def load_model(self):
        return self

    def get_model_name(self):
        return JUDGE

    def generate(self, prompt, schema=None):
        body = {"model": JUDGE, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": "low",
                "keep_alive": "30m", "options": {"temperature": 0, "seed": 30, "num_ctx": 16384, "num_predict": 2048}}
        if schema is not None:
            body["format"] = schema.model_json_schema()
        req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        text = json.load(urllib.request.urlopen(req, timeout=1800))["message"]["content"]
        return schema.model_validate_json(text) if schema is not None else text

    async def a_generate(self, prompt, schema=None):
        return self.generate(prompt, schema)


judge = Local()
common = dict(model=judge, threshold=0.5, async_mode=False)
correct = lambda: GEval(name="Correctness", evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT, P.EXPECTED_OUTPUT], evaluation_steps=[
    "Check that the actual output states the same values, units, part names and relations that the expected output gives.",
    "A wrong, contradicting or missing key fact, including a wrong extra claim, must be heavily penalized.",
    "If the expected output says the answer cannot be found, the actual output is correct only if it also says so and invents nothing.",
    "Different wording and source page citations are acceptable."], **common)
faithful = lambda: GEval(name="Faithfulness", evaluation_params=[P.ACTUAL_OUTPUT, P.RETRIEVAL_CONTEXT], evaluation_steps=[
    "Check every factual claim of the actual output against the retrieval context.",
    "Penalize claims, numbers or names that the retrieval context does not support.",
    "Saying that the answer is not in the document is faithful. Page citations are acceptable."], **common)

rows = {r["no"]: r for r in load("inputs.json")}
items = [(key, a) for key in ("gemma4", "qwen38", "qwen36") for a in load(f"answers_{key}.json")["rows"] if "error" not in a]
random.Random(30).shuffle(items)
out_path = os.path.join(HERE, "scores.json")
scores = load("scores.json") if os.path.exists(out_path) else {}
done = 0
for key, a in items:
    k = f"{key}|{a['mode']}|{a['no']}"
    if k in scores:
        continue
    r, t = rows[a["no"]], time.time()
    case = LLMTestCase(input=r["question"], actual_output=a["answer"] or "(no answer)", expected_output=r["reference"],
                       retrieval_context=r["rag_contexts" if a["mode"] == "rag" else "gold_contexts"])
    metrics = {"correct": correct}
    if a["mode"] == "rag":
        metrics["faithful"] = faithful
    res = {}
    for name, make in metrics.items():
        try:
            m = make()
            m.measure(case, _show_indicator=False)
            res[name] = {"score": round(m.score, 3), "reason": m.reason}
        except Exception as e:
            res[name] = {"score": None, "reason": type(e).__name__}
    scores[k] = res
    json.dump(scores, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    done += 1
    print(f"{len(scores)}/{len(items)} {time.time() - t:.0f}s {[v['score'] for v in res.values()]}", flush=True)
    if len(sys.argv) > 1 and done >= int(sys.argv[1]):
        break
