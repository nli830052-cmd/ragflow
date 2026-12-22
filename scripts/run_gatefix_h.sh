#!/bin/bash
cd /c/lyn/dify-lab; export PYTHONUTF8=1; D=/c/lyn/RAGFlow/ragflow/data/scan_v
echo "=== H_B0 reindex $(date +%T)"
SCAN_OUT=$D/H_B0 SCAN_COL=scan_v_H_B0 .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py --reindex > $D/H_B0/run_gatefix.log 2>&1; tail -1 $D/H_B0/run_gatefix.log
SCAN_OUT=$D/H_B0 python -X utf8 scripts/scan_eval_judge.py | tail -1 | cut -c1-200
echo "=== ALL DONE $(date +%T)"
