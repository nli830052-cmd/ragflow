#!/bin/bash
# B0(현재) / B1(읽기 순서 복원) / B2(B1+주제 한 줄) 를 같은 질문 96개로 비교
cd /c/lyn/dify-lab; export PYTHONUTF8=1; D=/c/lyn/RAGFlow/ragflow/data/scan_v
for V in B0 B1 B2; do
  echo "=== $V build $(date +%T)"
  [ "$V" != "B0" ] && python -X utf8 scripts/scan_variants.py $V
  cp /c/lyn/RAGFlow/ragflow/data/scan_q/questions.json $D/$V/questions.json
  echo "=== $V eval $(date +%T)"
  SCAN_OUT=$D/$V SCAN_COL=scan_v_$V .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py --reindex > $D/$V/run.log 2>&1; tail -1 $D/$V/run.log
  SCAN_OUT=$D/$V python -X utf8 scripts/scan_eval_judge.py
done
echo "=== ALL DONE $(date +%T)"
