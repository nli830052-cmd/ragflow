#!/bin/bash
# chunk-size x overlap matrix + parent-child; evaluates vector search only (hybrid==vector in this setup)
cd /c/lyn/dify-lab
export DIFY_EMAIL=dify@mail.com DIFY_PASSWORD=youl1234
FID=$(cat data/river_upload_id | tr -d '\r\n')
mkdir -p eval/kb; : > eval/kb/_index.jsonl
run() { # name mode size ovl [child]
  local name=$1 mode=$2 size=$3 ovl=$4 child=${5:-256}
  if [ "$name" = "general512_ov10" ]; then out='{"dataset":"4bd34995-23db-415f-8cf9-26701d4277cb","segments":1597,"seconds":111}'
  elif [ "$name" = "general256_ov0" ]; then out='{"dataset":"3cc7c26e-50c7-40b3-ac53-e5c364454d2d","segments":2807,"seconds":121}'
  else out=$(python -X utf8 -I scripts/build_kb.py --file-id $FID --mode $mode --size $size --overlap-pct $ovl --child-size $child); fi
  echo "{\"name\":\"$name\",\"build\":$out}" >> eval/kb/_index.jsonl
  ds=$(echo "$out" | python -X utf8 -c "import sys,json;print(json.load(sys.stdin)['dataset'])")
  python -X utf8 -I scripts/run_eval.py --dataset $ds --name ${name}_vector --method vector --k 10 --meta mode=$mode size=$size overlap_pct=$ovl embed=bge-m3-gpu parser=dify_default > /dev/null
  echo "done $name"
}
for s in 256 512 1024; do for o in 0 10 20; do run general${s}_ov${o} general $s $o; done; done
run parent1024_child256 parent_child 1024 0 256
run parent2048_child256 parent_child 2048 0 256
echo ALL_DONE
