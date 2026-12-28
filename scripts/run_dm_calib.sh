#!/bin/bash
# 기준 확률 보정 후 재시험: D2c Laya, D3c Kev (보정은 시험 50문항 밖 개발 문항으로)
cd /c/lyn/dify-lab; export PYTHONUTF8=1
PYB=".venv-eval/Scripts/python -X utf8 scripts/offline_guard.py"
killport() { for p in $(netstat -ano | grep LISTENING | grep ":$1 " | awk '{print $5}' | sort -u); do taskkill //PID $p //F >/dev/null 2>&1; done; }
waitup() { for i in $(seq 1 80); do sleep 6; c=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "$1"); [ "$c" = "200" ] && return 0; done; return 1; }
run() { # backend tag
  B=$1; T=$2
  RAG_JUDGE=$B $PYB scripts/dm_calibrate.py > data/manual/calib_$B.log 2>&1
  eval $(python -c "import json;c=json.load(open('data/manual/calib_$B.json'));print('export RAG_J1=%s RAG_J2=%s RAG_J3=%s'%(c['t1'],c['t2'],c['t3']))")
  echo "$B thresholds $RAG_J1 $RAG_J2 $RAG_J3"
  RAG_JUDGE=$B $PYB scripts/engine_qa_run.py --tag $T --jev --ids data/manual/ids50.json > data/manual/run_$T.log 2>&1
}
killport 8201; killport 8202
echo "=== D2c laya calibrate+run $(date +%T)"
LAYA_DEVICE=cuda .venv-dm/Scripts/python -m uvicorn laya.serve:create_app --factory --host 127.0.0.1 --port 8201 > data/manual/laya_serve.log 2>&1 &
waitup http://127.0.0.1:8201/health && run laya D2c
killport 8201; sleep 5
echo "=== D3c kev calibrate+run $(date +%T)"
(cd /c/lyn/ref/kev && .venv/Scripts/python -m kev.serve --run jaredpalmer/kev-0.8b --host 127.0.0.1 --port 8202 --device cuda > /c/lyn/dify-lab/data/manual/kev_serve.log 2>&1 &)
waitup http://127.0.0.1:8202/v1/models && run kev D3c
killport 8202
echo "=== ALL DONE $(date +%T)"
