#!/bin/bash
cd /c/lyn/dify-lab; export PYTHONUTF8=1; D=/c/lyn/RAGFlow/ragflow/data/scan_v
for v in PUMP B0 H_B0; do
  col=scan_v_$v; [ "$v" = "PUMP" ] && col=pump_ours
  echo "=== $v $(date +%T)"
  SCAN_OUT=$D/$v SCAN_COL=$col .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py > $D/$v/run_gatefix.log 2>&1; tail -1 $D/$v/run_gatefix.log
  SCAN_OUT=$D/$v python -X utf8 scripts/scan_eval_judge.py | tail -1 | cut -c1-200
done
echo "=== ALL DONE $(date +%T)"
