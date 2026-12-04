import json,re,html,os,sys,io,base64
from PIL import Image,ImageDraw
import numpy as np
D=sys.argv[1]; os.chdir(D)
def txt(s):
  t=re.sub(r'<script.*?</script>','',s,flags=re.S);t=re.sub(r'<[^>]+>',' ',t);return re.sub(r'\s+',' ',html.unescape(t))
SIZES={'13328':'3.6','13331':'3.6x3.8','13332':'3.6','13333':'3.6','13336':'3.6','13337':'3.6','13338':'3.6','13339':'3.6','13340':'3.6','13341':'3.6','13343':'3.6','13344':'3.6','13345':'3x4','13346':'3.8','13347':'3.6','13348':'3.8','13349':'3.8','13351':'3.6x3.6','13354':'3.9x4','13355':'3.2x4.1','13357':'3.6','13358':'3.6','13359':'3x3.7','13360':'3.6','13361':'3.6','13362':'3.6'}
def b64(im,fmt='PNG',q=80):
  b=io.BytesIO()
  if fmt=='JPEG': im.convert('RGB').save(b,'JPEG',quality=q)
  else: im.save(b,'WEBP',quality=82,method=6)
  return f'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def proc_mark(f,has_text):
  im=Image.open(f).convert('RGBA'); a=np.array(im).astype(float)
  rgb=a[...,:3]; al=a[...,3]/255
  L=(rgb.min(axis=2))*al+255*(1-al)
  ink=L<200
  if has_text:
    cols=ink.sum(axis=0)>0; w=len(cols); x=w-1
    while x>0 and not cols[x]: x-=1
    R=x; gap=0
    while x>0 and R-x<60:
      if cols[x]: gap=0
      else:
        gap+=1
        if gap>=5: break
      x-=1
    x=x+gap if gap>=5 else x
    ink[:,x:]=False
    L[:,x:]=255
  ys,xs=np.where(ink)
  y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
  alpha=np.clip((235-L)*255/170,0,255)
  # ink color: darken toward pure ink
  out=np.dstack([rgb,alpha]).astype(np.uint8)[y0:y1,x0:x1]
  # recolor: estimate ink color from darkest pixels
  o=Image.fromarray(out,'RGBA'); o.thumbnail((480,480),Image.LANCZOS)
  arr=np.array(o).astype(float); m=arr[...,3]>128
  ink_rgb=np.median(arr[...,:3][m],axis=0) if m.any() else np.array([0,0,0])
  arr[...,:3]=ink_rgb
  return Image.fromarray(arr.astype(np.uint8),'RGBA')
def proc_stamp(f):
  im=Image.open(f).convert('RGB'); w,h=im.size
  a=np.array(im).astype(int)
  # backdrop = median of border pixels
  border=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]]); bg=np.median(border,axis=0)
  im2=im.copy()
  for seed in [(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0),(w//2,h-1),(0,h//2),(w-1,h//2)]:
    if np.abs(a[seed[1],seed[0]]-bg).sum()<90:
      ImageDraw.floodfill(im2,seed,(255,0,255),thresh=60)
  b=np.array(im2); mask=~((b[...,0]==255)&(b[...,1]==0)&(b[...,2]==255))
  rgba=np.dstack([a.astype(np.uint8),(mask*255).astype(np.uint8)])
  ys,xs=np.where(mask); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
  o=Image.fromarray(rgba[y0:y1,x0:x1],'RGBA'); o.thumbnail((520,520),Image.LANCZOS)
  return o
cat=[]
mk=json.load(open('marks.json'))['marks']
lst=txt(open('l507.html',encoding='utf-8',errors='replace').read())
LISTNAMES=sorted(set(re.findall(r'名稱： (.*?) 設置地點及時間：',lst)),key=len,reverse=True)
for r in mk:
  s=open(f'pm_{r["sn"]}.html',encoding='utf-8',errors='replace').read(); t=txt(s)
  m=re.search(r'(?:臨時郵局查詢|紀念郵戳查詢)\s+(.*?)\s+(?:「版權|設置地點)',t)
  name=m.group(1) if m else '?'
  if r['cat']=='臨時郵局':
    name=re.split(r' (?=\S*（|\S*\()',name)[0] if False else name
  loc=re.search(r'設置地點\s+(.*?)\s+(?:開始日期|列印)',t); loc=loc.group(1) if loc else ''
  sd=re.search(r'開始日期\s+(\d+/\d+/\d+)',t); ed=re.search(r'結束日期\s+(\d+/\d+/\d+)',t)
  color=re.search(r'蓋用顏色\s+(\S+?)\s+設',t)
  def conv(x):
    y,mo,d=map(int,x.split('/')); return f'{y+1911}-{mo:02d}-{d:02d}'
  start=conv(sd.group(1)) if sd else ''; end=conv(ed.group(1)) if ed else start
  imgf=[i for i in r['imgs'] if not i.endswith('.pdf')][0]
  sz=SIZES.get(r['sn'])
  o=proc_mark(imgf,sz is not None)
  if sz:
    p=[float(v)*10 for v in sz.split('x')]
    if len(p)==1: p=[p[0],p[0]]; shape='圓形 直徑'
    else: shape=''
    lo,hi=sorted(p); w_,h_=o.size
    mmw,mmh=(hi,lo) if w_>=h_ else (lo,hi)
    if p[0]==p[1]: mmw=mmh=p[0]
    sztxt=('直徑 %g cm'%(p[0]/10)) if len(sz.split('x'))==1 else sz.replace('x',' × ')+' cm'
    known=True
  else:
    mmw=mmh=36.0; sztxt='網頁未標示，預設約 3.6 cm'; known=False
  # keep aspect: width from mm, height derived from image aspect for display; store mm of long side
  w_,h_=o.size
  if w_>=h_: mw=max(mmw,mmh); mh=mw*h_/w_
  else: mh=max(mmw,mmh); mw=mh*w_/h_
  for nm in LISTNAMES:
    if name.startswith(nm+' ') or name==nm: name=nm;break
  name=name.replace('（','(').replace('）',')')
  cat.append({'id':'m'+r['sn'],'type':'mark','cat':r['cat'],'name':name,'start':start,'end':end,'loc':loc,'color':color.group(1) if color else '','size':sztxt,'sizeKnown':known,'mmW':round(mw,1),'mmH':round(mh,1),'src':r['url'],'img':b64(o)})
# stamps
SEL={'st_D778_0':'26x34','st_D778_1':'26x34','st_D778_2':'110x76','st_D777_0':'185x100','st_D776_0':'81x130','st_D775_0':'30x50','st_D775_1':'30x50','st_D775_2':'30x50','st_D775_3':'30x50','st_B362_0':'38x52','st_B362_1':'38x52','st_B362_2':'120x90','st_LD026_0':'43x25.5'}
LAB={'st_D778_2':'小全張','st_D777_0':'小全張','st_D776_0':'小全張','st_B362_2':'小全張'}
st=json.load(open('stamps.json'))
for s in st:
  for i in s['imgs']:
    k=os.path.splitext(os.path.basename(i['file']))[0]
    if k not in SEL: continue
    o=proc_stamp(i['file'])
    a,b=[float(v) for v in SEL[k].split('x')]
    w_,h_=o.size
    lo,hi=sorted([a,b]); mw,mh=(hi,lo) if w_>=h_ else (lo,hi)
    nm=re.sub(r'^(特|紀|常|資常)\s*\d+\s*','',s['name']).strip()
    idx=int(k.split('_')[-1])+1
    cat.append({'id':k,'type':'stamp','cat':s['code'],'name':nm,'variant':LAB.get(k,'第%d枚'%idx if k not in LAB else ''),'start':s['date'],'size':f'{lo:g} × {hi:g} mm' if w_<h_ else f'{hi:g} × {lo:g} mm','sizeKnown':True,'mmW':mw,'mmH':mh,'src':s['url'],'img':b64(o)})
json.dump(cat,open('catalog.json','w'),ensure_ascii=False)
for c in cat: print(c['id'],c['name'][:30],c.get('variant',''),c['start'],c.get('end',''),c['size'],c['mmW'],c['mmH'],len(c['img'])//1024,'KB')
print(os.path.getsize('catalog.json')//1024,'KB total')
