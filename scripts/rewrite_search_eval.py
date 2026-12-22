"""일상어 질문: 이 PC의 LLM이 질문을 교재 용어로 바꿔 함께 검색하면 정답 쪽을 더 찾는지 (검색만, 답변 없음). 2026-12-07 gemma3n 결과: 효과 없음(바꾼 질문이 엉뚱함). 큰 모델로 바꾸면 다시 돌릴 것.
Usage: .venv-eval/Scripts/python -X utf8 scripts/offline_guard.py scripts/rewrite_search_eval.py data/hansu/holdout/rewrite_search.json"""
import sys,json,re,time; sys.path.insert(0,r'C:\lyn\dify-lab\rag_engine'); import engine as EG
E=EG.Engine(); D=r'C:\lyn\dify-lab\data\hansu'; L=EG.CFG["llm"]
P="""당신은 원자력발전소 교재 검색 도우미입니다. 사용자의 질문을 교재에 쓰였을 법한 전문 용어(계통·기기·부품 이름)로 바꾼 검색 문장 한 줄로 쓰세요.
질문이 가리키는 대상을 교재 용어로 바꾸고, 묻는 내용은 그대로 두세요. 답하지 말고 검색 문장만 쓰세요.
질문: {q}
검색 문장:"""
def rewrite(q):
    r=EG._post(L["url"]+"/api/chat",{"model":L["model"],"messages":[{"role":"user","content":P.format(q=q)}],"stream":False,"options":{"temperature":0,"num_predict":60}},timeout=300)
    return r["message"]["content"].strip().split("\n")[0].strip().strip('"')
def merged(q,rq):
    a=E.search(q); b=E.search(rq); pool={}
    for c in a["candidates"]+b["candidates"]: pool.setdefault(c["id"],c)
    ids=list(pool); sc=EG.rerank(q+" "+rq,[pool[i]["content"] for i in ids])
    order=sorted(range(len(ids)),key=lambda j:-sc.get(j,-1e9)); return [pool[ids[j]]["page"] for j in order[:4]], a
Q=[]
for x in json.load(open(D+r'\qa_all_gemma3n_e4b_F5.json',encoding='utf-8')):
    if x['gold_page'] and x['type'] not in ('unanswerable','ambiguous','figure'): Q.append(('128',x['type'],x['question'],x['gold_page']))
for f,s in (('questions_holdout.json','v1'),('questions_holdout_v2.json','v2')):
    for q in json.load(open(D+rf'\holdout\{f}',encoding='utf-8')):
        if q['page'] and not q.get('turns') and q['type'] not in ('ambiguous','unanswerable'): Q.append((s,q['type'],q['question'],q['page']))
res=[]; t0=time.time()
for s,ty,q,g in Q:
    a=E.search(q); top=a["chunks"][0]["rerank"]; base=g in [c["page"] for c in a["chunks"]]
    t=time.time(); rq=rewrite(q); dt=time.time()-t
    m,_=merged(q,rq); res.append({"set":s,"type":ty,"q":q,"rq":rq,"gold":g,"base":base,"merged":g in m,"top":top,"rw_s":round(dt,2)})
json.dump(res,open(sys.argv[1],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for name,f in (("원래",lambda r:r["base"]),("(가) 점수<0.3일 때만",lambda r:r["merged"] if r["top"]<0.3 else r["base"]),("(가) 점수<0.5일 때만",lambda r:r["merged"] if r["top"]<0.5 else r["base"]),("(나) 항상",lambda r:r["merged"])):
    print(name, {s:f"{sum(f(r) for r in res if r['set']==s)}/{sum(r['set']==s for r in res)}" for s in ('128','v1','v2')}, "| v2 일상어", f"{sum(f(r) for r in res if r['set']=='v2' and r['type']=='paraphrase')}/17")
print("rewrite sec avg",round(sum(r['rw_s'] for r in res)/len(res),2))
