"""Create a Dify knowledge base from an uploaded file id with given chunking, wait for indexing, print dataset id + timing.
Usage: python -X utf8 scripts/build_kb.py --file-id ID --mode general|parent_child --size 512 --overlap-pct 10 [--child-size 256]
env: DIFY_EMAIL, DIFY_PASSWORD
"""
import argparse, base64, http.cookiejar, json, os, time, urllib.request
BASE="http://localhost:8080/console/api"; PROV="langgenius/huggingface_tei/huggingface_tei"
jar=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
def call(m,p,b=None):
    csrf=next((c.value for c in jar if "csrf" in c.name),"")
    r=urllib.request.Request(BASE+p,method=m,data=None if b is None else json.dumps(b).encode(),headers={"Content-Type":"application/json","X-CSRF-Token":csrf})
    return json.load(op.open(r,timeout=300))
ap=argparse.ArgumentParser(); ap.add_argument("--file-id",required=True); ap.add_argument("--mode",default="general")
ap.add_argument("--size",type=int,default=512); ap.add_argument("--overlap-pct",type=int,default=10); ap.add_argument("--child-size",type=int,default=256); ap.add_argument("--remove-urls",action="store_true"); ap.add_argument("--separator",default="\n\n")
a=ap.parse_args()
call("POST","/login",{"email":os.environ["DIFY_EMAIL"],"password":base64.b64encode(os.environ["DIFY_PASSWORD"].encode()).decode(),"language":"ko-KR","remember_me":True})
pre=[{"id":"remove_extra_spaces","enabled":True},{"id":"remove_urls_emails","enabled":a.remove_urls}]
if a.mode=="general":
    rule={"mode":"custom","rules":{"pre_processing_rules":pre,"segmentation":{"separator":a.separator,"max_tokens":a.size,"chunk_overlap":a.size*a.overlap_pct//100}}}; form="text_model"
else:
    rule={"mode":"hierarchical","rules":{"pre_processing_rules":pre,"segmentation":{"separator":a.separator,"max_tokens":a.size},"parent_mode":"paragraph","subchunk_segmentation":{"separator":"\n","max_tokens":a.child_size}}}; form="hierarchical_model"
body={"data_source":{"type":"upload_file","info_list":{"data_source_type":"upload_file","file_info_list":{"file_ids":[a.file_id]}}},
 "indexing_technique":"high_quality","process_rule":rule,"doc_form":form,"doc_language":"Korean",
 "retrieval_model":{"search_method":"semantic_search","reranking_enable":False,"top_k":5,"score_threshold_enabled":False,"score_threshold":0},
 "embedding_model":"bge-m3","embedding_model_provider":PROV}
t0=time.time(); r=call("POST","/datasets/init",body); ds,b=r["dataset"]["id"],r["batch"]
while True:
    x=call("GET",f"/datasets/{ds}/batch/{b}/indexing-status")["data"][0]
    if x["indexing_status"] in("completed","error"): break
    time.sleep(5)
print(json.dumps({"dataset":ds,"status":x["indexing_status"],"segments":x["total_segments"],"seconds":round(time.time()-t0),"error":x.get("error")}))
