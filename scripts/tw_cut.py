import json,glob,sys,re,io,base64
import numpy as np
from PIL import Image,ImageDraw
g=open('scr/tw_grid.py').read()
exec(g.split("S={r['code']")[0])  # cutout, trim
S={r['code']:r for r in json.load(open('s5/stamps.json'))}
R=lambda *a:a
# boxes in grid mm: (x0,y0,x1,y1) ; 'c' = circle (cx,cy,d)
B={
'B344_0':[(15.5,26.2,55,55)],
'B346_0':[(50.5,18.8,110.5,48.5)],
'B347_0':[(11,23,50.5,86.7)],
'B350_0':[(10.3,39.6,90.1,69.4),(90.2,39.6,130.4,69.4)],
'B353_0':[(16.2,17.5,46,56.5),(46,17.5,135.4,56.5)],
'B360_0':[(5,30.2,55.4,60.2),(55.4,30.2,105.4,60.2),(5,60.2,55.4,90.2),(55.4,60.2,105.4,90.2)],
'B361_0':[(23.25,18.1,86.75,58)],
'D720_0':[(25.6,20,75,49.1),(83.8,20,133.4,49.1)],
'D739_0':[(17.5,14.5,58.2,44.6),(64,22.9,94.6,72.5),(100.5,12,140.6,41.6),(6,49.5,36.6,89),(120,46.6,150.6,86.6)],
'D739_1':[(18.7,21.5,48.7,61.2),(61.6,21.9,101.9,51.5),(111.9,12.5,142.1,52),(54.6,59,94.6,88.5),(102.5,58.4,142.7,87.9)],
'D758_0':[(10,35,69.6,64.6),(69.6,35,129.1,64.6),(10,64.6,69.6,94.6),(69.6,64.6,129.1,94.6)],
'D774_0':[(39.5,21.5,69.6,51.3),(69.6,21.5,99.6,51.3),(99.6,21.5,129.6,51.3),(129.6,21.5,159.7,51.3),
          (39.5,51.3,69.6,81.5),(69.6,51.3,99.6,81.5),(99.6,51.3,129.6,81.5),(129.6,51.3,159.7,81.5)],
'D769_1':[(11.6,17.5,75.6,49.4),(92.1,17.5,142.5,47.9),(39.6,57.6,103.5,89.7)],
'D716_2':[(22.75,17.9,87.1,58.1)],'D731_2':[(22.5,18.1,87.1,58.1)],'D744_2':[(22.75,17.9,87.1,58.1)],
'D755_2':[(22.75,17.9,87.1,58.25)],'D767_2':[(22.75,17.9,87.1,58.25)],
'B348_4':[(37.1,25.4,88,62.5),(88,25.4,139.4,62.5),(37.1,62.5,88,100),(88,62.5,139.4,100)],
'B358_4':[(40.4,65.1,70.6,115.6)],
'B351_1':[(12.1,7.75,76.5,47.75)],
'D773_0':[('c',18.6,29.4),('c',47.5,20.4),('c',76.2,29.1),('c',105,20.4),('c',133.7,29.1),
          ('c',18.6,60),('c',47.5,52.9),('c',76.2,61.6),('c',105,52.9),('c',133.7,61.6)],
}
PRE={'B344_0','B346_0','B347_0','B350_0','B353_0','D720_0','D739_0','D739_1','D758_0'}
DARK={'D758_0','D774_0'}
DROP={'B362_2','A151_1','A151I_1','B351_2','D776_0','D777_0','st_D778_2'}
def b64(im,q=80):
  b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=4); return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def refine(L,x0,y0,x1,y1,sx,sy,dark):
  return x0,y0,x1,y1
  H,W=L.shape
  def col(x,ya,yb): x=int(round(x*sx)); return (L[int(ya*sy):int(yb*sy),max(0,min(W-1,x))]<90).mean() if 0<=x<W else 0
  def row(y,xa,xb): y=int(round(y*sy)); return (L[max(0,min(H-1,y)),int(xa*sx):int(xb*sx)]<90).mean() if 0<=y<H else 0
  def best(f,v,a,b):
    cands=[v+d/10 for d in range(-15,16)]
    sc=[max(f(c-1/(2*sx),a,b),f(c,a,b),f(c+1/(2*sx),a,b)) for c in cands]
    i=int(np.argmax(sc)); return cands[i] if sc[i]>0.25 else v
  my=(y1-y0)*.15; mx=(x1-x0)*.15
  return best(col,x0,y0+my,y1-my),best(row,y0,x0+mx,x1-mx),best(col,x1,y0+my,y1-my),best(row,y1,x0+mx,x1-mx)
def snap(v,offs):
  offs=list(offs)+[30,32,40,50,64]
  o=min(offs,key=lambda o:abs(v-o))
  if abs(v-o)<=2.6: return o
  return round(v*2)/2
A={}
for f in sorted(glob.glob('site6/tw/stamps-2*.json')): A[f]=json.load(open(f))
newitems={}; OV={}; prev=[]; report=[]
for f,L_ in A.items():
  out=[]
  for x in L_:
    if x['id'] in DROP: report.append(('drop',x['id'])); continue
    if x['id'] not in B: out.append(x); continue
    code,k=x['id'].replace('st_','').rsplit('_',1)
    o=cutout(S[code]['imgs'][int(k)]['file'])
    if x['id'] not in PRE: o=trim(o)
    o=o.convert('RGBA')
    sx,sy=o.width/x['mmW'],o.height/x['mmH']
    Lm=np.array(o.convert('L')).astype(int)
    offs=[c['w'] for c in x.get('cuts',[])]+[c['h'] for c in x.get('cuts',[])]
    for n,bx in enumerate(B[x['id']],1):
      if bx[0]=='c':
        _,cx,cy=bx; d=27; x0,y0,x1,y1=cx-d/2,cy-d/2,cx+d/2,cy+d/2
      else: x0,y0,x1,y1=refine(Lm,*bx,sx,sy,x['id'] in DARK)
      OV.setdefault(x['id'],[]).append((x0,y0,x1,y1))
      im=o.crop((int(round(x0*sx)),int(round(y0*sy)),int(round(x1*sx)),int(round(y1*sy))))
      a=np.array(im)
      if bx[0]=='c':
        h,w=a.shape[:2]; yy,xx=np.mgrid[:h,:w]; m=((xx-(w-1)/2)/(w/2))**2+((yy-(h-1)/2)/(h/2))**2<=1
        a[...,3]=np.where(m,a[...,3],0); mw=mh=27.0
      else:
        mw,mh=snap(x1-x0,offs),snap(y1-y0,offs)
        if x['id'] not in DARK:
          h,w=a.shape[:2]; bw=max(2,int(0.75*sx)); lum=a[...,:3].mean(2)
          band=np.zeros((h,w),bool); band[:bw]=1; band[-bw:]=1; band[:,:bw]=1; band[:,-bw:]=1
          a[...,3]=np.where(band&(lum<90),0,a[...,3])
      im=Image.fromarray(a,'RGBA'); prev.append((x['id']+'#%d'%n,im))
      t=im.copy(); t.thumbnail((420,420),Image.LANCZOS)
      it={k2:v for k2,v in x.items() if k2 not in('cuts','img','sheet')}
      it.update({'id':f"{x['id']}_c{n}",'variant':f'小全張第{n}枚','size':f'{mw:g} × {mh:g} mm','mmW':mw,'mmH':mh,'img':b64(t),'fromSheet':True})
      if bx[0]=='c': it['round']=True
      out.append(it); report.append((it['id'],it['size']))
  json.dump(out,open(f.replace('site6','site7'),'w'),ensure_ascii=False)
# preview
W=1400; X=Y=rh=0; pos=[]; ims=[]
for nm,im in prev:
  t=im.copy(); t.thumbnail((170,170))
  if X+t.width>W: X=0; Y+=rh+18; rh=0
  pos.append((X,Y,nm)); ims.append(t); X+=t.width+8; rh=max(rh,t.height)
c=Image.new('RGB',(W,Y+rh+18),(60,90,70)); d=ImageDraw.Draw(c)
for (X,Y,nm),t in zip(pos,ims): c.paste(t,(X,Y),t); d.text((X,Y+t.height+2),nm,fill='white')
c.save('cutprev.png')
for r in report: print(*r)
# overlay
import os
os.makedirs('twov',exist_ok=True)

for f in OV:
  im=Image.open('twg/%s.png'%f).convert('RGB'); d=ImageDraw.Draw(im)  # trimmed frame
  for (a,b,c,e) in OV[f]: d.rectangle([a*8,b*8,c*8,e*8],outline=(255,0,255),width=3)
  im.save('twov/%s.png'%f)
