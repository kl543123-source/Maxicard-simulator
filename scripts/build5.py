# usage: build5.py S5DIR OUTDIR [old_catalog.json]
import json,re,io,os,sys,base64,math
from PIL import Image,ImageDraw
import numpy as np
S5,OUT=sys.argv[1],sys.argv[2]; os.makedirs(OUT,exist_ok=True)
old=json.load(open(sys.argv[3])) if len(sys.argv)>3 else []
def b64(im,q=76):
  b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6); return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def pairs(s):
  s=s.replace('×','x').replace('X','x').replace('＊','x')
  out=[(float(a),float(b)) for a,b in re.findall(r'(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)',s)]
  out+=[(float(d),float(d)) for d in re.findall(r'直徑\s*(\d+(?:\.\d+)?)',s)]
  return out
def cutout(path):
  im=Image.open(path).convert('RGB'); w,h=im.size; a=np.array(im).astype(int)
  border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]]); bg=np.median(border,axis=0)
  im2=im.copy()
  if bg.mean()>205:
    g=a.mean(2); nz=np.where(g<235); 
    return im.crop((nz[1].min(),nz[0].min(),nz[1].max()+1,nz[0].max()+1)).convert('RGBA') if len(nz[0]) else im.convert('RGBA')
  for seed in [(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0),(w//2,h-1),(0,h//2),(w-1,h//2)]:
    if np.abs(a[seed[1],seed[0]]-bg).sum()<90: ImageDraw.floodfill(im2,seed,(255,0,255),thresh=60)
  b=np.array(im2); mask=~((b[...,0]==255)&(b[...,1]==0)&(b[...,2]==255))
  if mask.sum()<0.2*w*h: mask[:]=True
  ys,xs=np.where(mask); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
  rgba=np.dstack([a.astype(np.uint8),np.full(mask.shape,255,np.uint8)])
  return Image.fromarray(rgba[y0:y1,x0:x1],'RGBA')
def best(asp,cands):
  bestc=None
  for (p,q) in cands:
    for (W,H) in [(p,q),(q,p)]:
      e=abs(math.log(asp/(W/H)))
      if bestc is None or e<bestc[0]: bestc=(e,W,H)
  return bestc
def fit(o,maxs=420):
  o=o.copy(); o.thumbnail((maxs,maxs),Image.LANCZOS); return o
iss=json.load(open(f'{S5}/stamps.json'))
items=[]; skipped=[]
for r in iss:
  stampC=pairs(r['size'].split('小全張')[0]) or pairs(r['size'])
  allC=pairs(r['size']); sheetC=pairs(r['sheet'])
  nm=re.sub(r'^(特|紀|常|資常|慈|航)\s*\d+\s*','',r['name']).strip()
  for k,i in enumerate(r['imgs']):
    t=i['title'].strip(); f=i['file']
    try: o=cutout(f)
    except Exception as e: skipped.append((r['code'],t,'bad image')); continue
    asp=o.width/o.height
    m=re.search(r'(\d+)\.(\d+)\s*(?:[-~－]\s*(?:\d+\.)?(\d+))?',t)
    n=1; kind='single'
    if '小全張' in t: kind='sheet'
    elif '雙連' in t or re.search(r'\.\d+/\d+',t): n=2; kind='block'
    elif m:
      a=int(m.group(2)); bnum=int(m.group(3)) if m.group(3) else None
      if a>=10 and a%10==0: skipped.append((r['code'],t,'pane')); continue
      if bnum is not None and bnum>a: n=bnum-a+1; kind='block'
    elif t.replace(' ','')==r['code']: kind='single'
    else:
      if sheetC: kind='sheet'
      else: skipped.append((r['code'],t,'untitled')); continue
    base={'type':'stamp','cat':r['code'],'name':nm,'start':r['date'],'src':r['url'],'sizeKnown':True}
    if kind=='single':
      c=best(asp,stampC+allC+sheetC) if (stampC or allC or sheetC) else None
      if not c: skipped.append((r['code'],t,'nosize')); continue
      e,W,H=c
      nums=[int(x) for x in re.findall(r'\.(\d+)',' '.join(j['title'] for j in r['imgs'])) if int(x)<10]
      lastOne = m is not None and nums and int(m.group(2))==max(nums) and len(set(nums))>1
      isSheet = bool(sheetC) and lastOne and best(asp,sheetC)[0]<0.08
      isSheet = isSheet or ('小全張' in r['name']) and bool(sheetC) and len(r['imgs'])<=2 and best(asp,sheetC)[0] < best(asp,stampC or allC)[0]
      if isSheet and best(asp,sheetC)[0]>=best(asp,stampC or allC or sheetC)[0]+0.0 and '小全張' in r['name'] and not (len(r['imgs'])<=2): isSheet=False
      if not isSheet:
        e,W,H=best(asp,stampC or allC or sheetC)
      else:
        e,W,H=best(asp,sheetC)
      lab='小全張' if isSheet else (f'第{int(m.group(2))}枚' if m else '單枚')
      items.append({**base,'id':f'{r["code"]}_{k}','variant':lab,'size':f'{W:g} × {H:g} mm','mmW':W,'mmH':H,'img':b64(fit(o,560 if isSheet else 420))})
    elif kind=='sheet':
      c=best(asp,sheetC or allC)
      if not c: skipped.append((r['code'],t,'nosize')); continue
      e,W,H=c
      items.append({**base,'id':f'{r["code"]}_{k}','variant':'小全張','size':f'{W:g} × {H:g} mm','mmW':W,'mmH':H,'img':b64(fit(o,560))})
    else:
      cands=stampC or allC
      if not cands: skipped.append((r['code'],t,'nosize')); continue
      bestg=None
      for cols in range(1,n+1):
        if n%cols: continue
        rows=n//cols
        for (p,q) in cands:
          for (w,h) in [(p,q),(q,p)]:
            e=abs(math.log(asp/((cols*w)/(rows*h))))
            if bestg is None or e<bestg[0]: bestg=(e,cols,rows,w,h)
      e,cols,rows,w,h=bestg
      if e>0.4: skipped.append((r['code'],t,f'block mismatch {e:.2f}')); continue
      cw,ch=o.width/cols,o.height/rows; idx=0
      for rr in range(rows):
        for cc in range(cols):
          idx+=1; cell=o.crop((round(cc*cw),round(rr*ch),round((cc+1)*cw),round((rr+1)*ch)))
          items.append({**base,'id':f'{r["code"]}_{k}_{idx}','variant':f'聯票第{idx}枚','size':f'{w:g} × {h:g} mm','mmW':w,'mmH':h,'img':b64(fit(cell,360)),'fromBlock':True})
# keep manual sheet splits from old catalog
have={r['code'] for r in iss}
for c in old:
  if c['type']!='stamp': continue
  if c.get('fromSheet') or c['cat'] not in have: items.append(c)
# order: by date desc, then id natural
def nat(s): return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)',s)]
items.sort(key=lambda c:(c['start'],),reverse=True)
by={}
for c in items: by.setdefault(c['start'][:4],[]).append(c)
idx=[]
for y,lst in sorted(by.items(),reverse=True):
  lst.sort(key=lambda c:(c['start'],[-x if isinstance(x,int) else x for x in nat(c['cat'])]),reverse=True)
  # within same issue keep natural order
  lst2=[]; 
  from itertools import groupby
  for key,g in groupby(lst,key=lambda c:(c['start'],c['cat'])):
    lst2+=sorted(g,key=lambda c:nat(c['id'].replace(c['cat'],'').replace('_s','_99_')))
  json.dump(lst2,open(f'{OUT}/stamps-{y}.json','w'),ensure_ascii=False)
  idx.append({'year':y,'file':f'stamps-{y}.json','count':len(lst2),'kb':os.path.getsize(f'{OUT}/stamps-{y}.json')//1024})
json.dump(idx,open(f'{OUT}/stamps-index.json','w'),ensure_ascii=False)
print(idx); print(len(skipped),'skipped'); 
for s in skipped: print(' ',s)
