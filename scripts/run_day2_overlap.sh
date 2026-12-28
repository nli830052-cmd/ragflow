#!/bin/sh
# Day 2 ② 오버랩 시험: one job at a time — index, 1~20 diagnosis, 128-question answers, grading for overlap 100 then 200.
cd /c/lyn/dify-lab; P=.venv-eval/Scripts/python; E=data/hansu/engine
for s in C2o100 C2o200; do
  echo "== $s index $(date +%H:%M)"; $P -X utf8 -c "import sys; sys.path.insert(0, r'C:\lyn\dify-lab\rag_engine'); from engine import Engine; print(Engine('hansu_$s').index(r'C:\lyn\dify-lab\data\hansu\engine\chunks_$s.jsonl'))"
  echo "== $s diag $(date +%H:%M)"; $P -X utf8 scripts/offline_guard.py scripts/engine_diag20.py --tag $s --collection hansu_$s --chunks $E/chunks_$s.jsonl > $E/diag20_$s.log 2>&1; tail -n 1 $E/diag20_$s.log
  echo "== $s qa $(date +%H:%M)"; $P -X utf8 scripts/offline_guard.py scripts/engine_qa_run.py --tag $s --collection hansu_$s > $E/qa_$s.log 2>&1; tail -n 1 $E/qa_$s.log
  (cd data/hansu && python -X utf8 ../../scripts/grade_answers.py --in qa_all_gemma3n_e4b_$s.json --out qa_graded_gemma3n_e4b_$s.json > /dev/null 2>&1)
done
$P -X utf8 scripts/engine_diag_metrics.py E1 R1 C2p C2t C2c C2o100 C2o200 > /dev/null
echo "== all done $(date +%H:%M)"
