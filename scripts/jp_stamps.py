import json,re,glob,subprocess,sys,os
import numpy as np,cv2
from PIL import Image
B='/tmp/claude-0/-home-user/297297f6-64df-57e0-b021-c41d53627653/scratchpad/'
L=json.load(open(B+'jpst/list.json'))
res=[]
for x in L:
    k=x['key']
    t=subprocess.run(['pdftotext','-layout',B+'jpst/pdf/%s.pdf'%k,'-'],capture_output=True,text=True,errors='replace').stdout
    t=re.sub(r'[ 　]','',t)
    pairs=[(float(a),float(b)) for a,b in re.findall(r'縦(\d+(?:\.\d)?)\S{0,3}×横(\d+(?:\.\d)?)',t)]
    dia=[float(a) for a in re.findall(r'直径(\d+(?:\.\d)?)',t)]
    small=[p for p in pairs if max(p)<60]
    big=[p for p in pairs if max(p)>=60]
    sheets=[]
    for f in sorted(glob.glob(B+'jpsheet/%s__*'%k)):
        im=Image.open(f); w,h=im.size; ar=h/w
        best=None
        for (H,W) in big+[(W,H) for (H,W) in big]:
            e=abs((H/W)/ar-1)
            if best is None or e<best[0]: best=(e,H,W)
        sheets.append(dict(f=os.path.basename(f),w=w,h=h,fit=best))
    res.append(dict(key=k,title=x['title'],date=x['date'][:10],type=x['type'],small=small,dia=dia,big=big,sheets=sheets))
    print(k,x['title'][:20],'small',small[:4],'dia',dia,'| ',[(s['f'][14:],None if not s['fit'] else (round(s['fit'][0],3),s['fit'][1],s['fit'][2])) for s in sheets])
json.dump(res,open(B+'jpst/sizes.json','w'),ensure_ascii=False,indent=1)
