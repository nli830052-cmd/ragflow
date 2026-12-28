#!/bin/bash
cd /c/lyn/dify-lab; export PYTHONUTF8=1; D=/c/lyn/RAGFlow/ragflow/data/scan_v
run() { # name questions
  mkdir -p $D/$1; [ "$1" != "R1" ] && cp $D/R1/chunks.jsonl $D/$1/chunks.jsonl; cp $2 $D/$1/questions.json
  echo "=== $1 $(date +%T)"
  SCAN_OUT=$D/$1 SCAN_COL=scan_v_$1 .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py --reindex > $D/$1/run.log 2>&1; tail -1 $D/$1/run.log
  SCAN_OUT=$D/$1 python -X utf8 scripts/scan_eval_judge.py
}
run R1 /c/lyn/RAGFlow/ragflow/data/scan_q/questions.json
run H_R1 /c/lyn/RAGFlow/ragflow/data/scan_q2/questions.json
echo "=== ALL DONE $(date +%T)"
