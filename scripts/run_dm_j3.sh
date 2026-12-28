#!/bin/bash
# D4: J1·J2는 판정 없이, J3(답변 뒷받침)만 Kev (기준 보정값 사용)
cd /c/lyn/dify-lab; export PYTHONUTF8=1
killport() { for p in $(netstat -ano | grep LISTENING | grep ":$1 " | awk '{print $5}' | sort -u); do taskkill //PID $p //F >/dev/null 2>&1; done; }
waitup() { for i in $(seq 1 80); do sleep 6; c=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "$1"); [ "$c" = "200" ] && return 0; done; return 1; }
killport 8202
echo "=== D4 kev J3 only $(date +%T)"
(cd /c/lyn/ref/kev && .venv/Scripts/python -m kev.serve --run jaredpalmer/kev-0.8b --host 127.0.0.1 --port 8202 --device cuda > /c/lyn/dify-lab/data/manual/kev_serve.log 2>&1 &)
eval $(python -c "import json;c=json.load(open('data/manual/calib_kev.json'));print('export RAG_J3=%s'%c['t3'])")
waitup http://127.0.0.1:8202/v1/models && RAG_JUDGE=kev RAG_JUDGE_USE=j3 .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/engine_qa_run.py --tag D4 --jev --ids data/manual/ids50.json > data/manual/run_D4.log 2>&1
killport 8202
echo "=== ALL DONE $(date +%T)"
