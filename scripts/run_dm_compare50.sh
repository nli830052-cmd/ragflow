#!/bin/bash
# 50문항: D1b(gemma3n 판정, 모자란 11문항), D2 Laya, D3 Kev  (D0·D1의 나머지는 이전 실행 결과 재사용)
cd /c/lyn/dify-lab; export PYTHONUTF8=1
PY=".venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_qa_run.py"
killport() { for p in $(netstat -ano | grep LISTENING | grep ":$1 " | awk '{print $5}' | sort -u); do taskkill //PID $p //F >/dev/null 2>&1; done; }
waitup() { for i in $(seq 1 80); do sleep 6; c=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "$1"); [ "$c" = "200" ] && return 0; done; return 1; }
killport 8201; killport 8202
echo "=== D1b gemma judge (11) $(date +%T)"; $PY --tag D1b --jev --ids data/manual/ids_missing.json > data/manual/run_D1b.log 2>&1
echo "=== D2 laya $(date +%T)"
LAYA_DEVICE=cuda .venv-dm/Scripts/python -m uvicorn laya.serve:create_app --factory --host 127.0.0.1 --port 8201 > data/manual/laya_serve.log 2>&1 &
waitup http://127.0.0.1:8201/health && RAG_JUDGE=laya $PY --tag D2 --jev --ids data/manual/ids50.json > data/manual/run_D2.log 2>&1
killport 8201; sleep 5
echo "=== D3 kev $(date +%T)"
(cd /c/lyn/ref/kev && .venv/Scripts/python -m kev.serve --run jaredpalmer/kev-0.8b --host 127.0.0.1 --port 8202 --device cuda > /c/lyn/dify-lab/data/manual/kev_serve.log 2>&1 &)
waitup http://127.0.0.1:8202/v1/models && RAG_JUDGE=kev $PY --tag D3 --jev --ids data/manual/ids50.json > data/manual/run_D3.log 2>&1
killport 8202
echo "=== ALL DONE $(date +%T)"
