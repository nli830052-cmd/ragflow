#!/bin/bash
# Re-evaluate the existing chunking-matrix knowledge bases on the 82-question golden set (vector and vector+rerank).
cd /c/lyn/dify-lab
export DIFY_EMAIL=dify@mail.com DIFY_PASSWORD=youl1234
python -X utf8 -I - <<'PY' > eval/kb/_matrix_ids.tsv
import json
for l in open("eval/kb/_index.jsonl", encoding="utf-8"):
    try: d = json.loads(l)
    except Exception: continue
    n = d["name"]
    if (n.startswith("general") and "sizeSplit" not in n) or n.startswith("parent"):
        print(n + "\t" + d["build"]["dataset"] + "\t" + str(d["build"].get("segments")))
PY
while IFS=$'\t' read -r name ds seg; do
  for m in vector vector_rerank; do
    k=10; [[ $m == *rerank ]] && k=30
    python -X utf8 -I scripts/run_eval.py --dataset "$ds" --name "dify-default__chunk-${name}__bge-m3__${m}__all82" --method $m --k $k --golden eval/golden_all.json --meta parser=dify-default chunkcfg=$name chunks=$seg embed=bge-m3-gpu set=all82 > /dev/null || echo "FAILED $name $m"
  done
  echo "done $name ($seg chunks)"
done < eval/kb/_matrix_ids.tsv
echo ALL_DONE
