#!/bin/bash
cd /c/lyn/dify-lab
export DIFY_EMAIL=dify@mail.com DIFY_PASSWORD=youl1234
DS=acf13595-5320-4556-86ce-5aefa7e09c60   # Dify default parser, General 512 / overlap 20%
python -X utf8 -I scripts/rag_answer.py --dataset $DS --name "gen__phi4-mini__d512ov20__rerank-top4" --model phi4-mini --topn 4 --rerank --golden eval/golden_gen.json | tail -1
python -X utf8 -I scripts/rag_answer.py --dataset $DS --name "gen__gemma3n-e4b__d512ov20__rerank-top4" --model gemma3n:e4b --topn 4 --rerank --golden eval/golden_gen.json | tail -1
python -X utf8 -I scripts/rag_answer.py --dataset $DS --name "gen__qwen3-4b-think__d512ov20__rerank-top4" --model qwen3:4b --think --num-predict 1800 --topn 4 --rerank --golden eval/golden_gen.json | tail -1
echo ALL_GEN_DONE
