#!/bin/sh
# Day 2 ②: one job at a time (memory) — reindex, 1~20 diagnosis, 128-question answers, grading for C2p then C2t; then question generation.
cd /c/lyn/dify-lab; P=.venv-eval/Scripts/python; E=data/hansu/engine
for s in C2p C2t; do
  echo "== $s index $(date +%H:%M)"
  $P -X utf8 -c "import sys; sys.path.insert(0, r'C:\lyn\dify-lab\rag_engine'); from engine import Engine; print(Engine('hansu_$s').index(r'C:\lyn\dify-lab\data\hansu\engine\chunks_$s.jsonl'))"
  echo "== $s diag $(date +%H:%M)"; $P -X utf8 scripts/offline_guard.py scripts/engine_diag20.py --tag $s --collection hansu_$s --chunks $E/chunks_$s.jsonl > $E/diag20_$s.log 2>&1; tail -n 1 $E/diag20_$s.log
  echo "== $s qa $(date +%H:%M)"; $P -X utf8 scripts/offline_guard.py scripts/engine_qa_run.py --tag $s --collection hansu_$s > $E/qa_$s.log 2>&1; tail -n 1 $E/qa_$s.log
  (cd data/hansu && python -X utf8 ../../scripts/grade_answers.py --in qa_all_gemma3n_e4b_$s.json --out qa_graded_gemma3n_e4b_$s.json > /dev/null 2>&1)
done
$P -X utf8 scripts/engine_diag_metrics.py E1 R1 C2p C2t > /dev/null
echo "== gen $(date +%H:%M)"; $P -X utf8 scripts/offline_guard.py scripts/gen_questions.py > data/hansu/gen_questions.log 2>&1; tail -n 1 data/hansu/gen_questions.log
echo "== all done $(date +%H:%M)"
