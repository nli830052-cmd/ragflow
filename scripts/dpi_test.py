import fitz, numpy as np, re, sys, time, json
from rapidocr import RapidOCR, LangRec, OCRVersion, ModelType
D=r"C:\lyn\dify-lab\data\hansu"
eng=RapidOCR(params={"Det.ocr_version":OCRVersion.PPOCRV5,"Det.model_type":ModelType.MOBILE,"Rec.model_type":ModelType.MOBILE,"Rec.lang_type":LangRec.KOREAN,"Rec.ocr_version":OCRVersion.PPOCRV5})
doc=fitz.open(r"C:\lyn\RAGFlow\ragflow\docs\한수원계통기초자료\한수원_신입계통기초1(표준형)1.pdf")
strip=lambda s: re.sub(r"\s+","",s)
def lev(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]
        for j,cb in enumerate(b,1): cur.append(min(prev[j]+1,cur[-1]+1,prev[j-1]+(ca!=cb)))
        prev=cur
    return prev[-1]
for n in (26,30):
    gt=strip(open(f"{D}/gt/p{n:03d}.txt",encoding="utf-8").read())
    for dpi in (200,300,400):
        t0=time.perf_counter(); p=doc[n-1].get_pixmap(dpi=dpi,colorspace=fitz.csGRAY); g=np.frombuffer(p.samples,dtype=np.uint8).reshape(p.h,p.w)
        r=eng(np.stack([g]*3,axis=-1)); items=sorted([(float(np.array(b).mean(axis=0)[1]),t) for b,t in zip(r.boxes,r.txts)]) if r.boxes is not None else []
        s=strip("".join(t for _,t in items)); print(f"p{n} dpi{dpi}: lines {len(items)} CER {lev(gt,s)/len(gt):.3f} ({time.perf_counter()-t0:.1f}s)",flush=True)
