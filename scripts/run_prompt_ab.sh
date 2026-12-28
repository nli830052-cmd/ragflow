cd /c/lyn/dify-lab; export PYTHONUTF8=1 RAG_EXACT=1 SCAN_COL=scan_eval
for a in old new; do SCAN_PROMPT=$a SCAN_OUT="C:\lyn\RAGFlow\ragflow\data\scan_pa_$a" .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/scan_eval_run.py > data/pa_$a.log 2>&1; done
echo ALLDONE > data/pa_done.log
