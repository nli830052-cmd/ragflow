#!/bin/bash
cd /c/lyn/dify-lab; export PYTHONUTF8=1; D=/c/lyn/RAGFlow/ragflow/data/scan_v
for v in D_B0 D_C0 C0; do echo "=== $v $(date +%T)"
  SCAN_OUT=$D/$v SCAN_COL=scan_v_$v .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py --reindex > $D/$v/run.log 2>&1; tail -1 $D/$v/run.log
done
SCAN_OUT=$D/C0 python -X utf8 scripts/scan_eval_judge.py
echo "=== ALL DONE $(date +%T)"
