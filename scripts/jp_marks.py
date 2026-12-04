# usage: jp_marks.py SMALL_JSON OUT_JSON   (images ink->alpha, default 32mm)
import json,io,base64,sys,os
import numpy as np
from PIL import Image
src,out=sys.argv[1],sys.argv[2]; base=os.path.dirname(os.path.dirname(os.path.abspath(src)))
def ink_img(path,longpx=360):
    a=np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    mn=a.min(2)
    ink=np.clip((200-mn)/150,0,1)
    ys,xs=np.where(ink>0.35)
    if len(xs)==0: return None,1,0
    y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    ink=ink[y0:y1,x0:x1]
    h,w=ink.shape
    yy,xx=np.mgrid[0:h,0:w]; r=((yy-h/2)/(h/2))**2+((xx-w/2)/(w/2))**2
    m=ink>0.35; outside=(m&(r>1.10)).sum()/max(1,m.sum())
    rgba=np.zeros((h,w,4),np.uint8); rgba[...,3]=(ink*255).astype(np.uint8)
    im=Image.fromarray(rgba,'RGBA'); s=longpx/max(w,h)
    im=im.resize((max(1,round(w*s)),max(1,round(h*s))),Image.LANCZOS)
    b=io.BytesIO(); im.save(b,'WEBP',quality=70,method=4)
    return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode(), w/h, outside
D=json.load(open(src)); R=[]
for i,x in enumerate(D):
    f=x.get('file')
    if not f: continue
    p=f
    img,ar,outside=ink_img(p)
    if not img: continue
    round_=abs(ar-1)<0.06 and outside<0.01
    if ar>=1: W,H=32.0,round(32/ar,1)
    else: W,H=round(32*ar,1),32.0
    it=dict(id='jpk%d_%s'%(i,os.path.basename(f).split('.')[0]),type='mark',country='jp',cat='小型印',
        name=x['name'],office=x['office'],start=x['start'],end=x['end'],deadline=x.get('deadline'),nomail=x.get('nomail',False),
        loc=x['office']+'｜'+x.get('place',''),mail=x.get('mail'),color='',sizeKnown=False,mmW=W,mmH=H,
        size=('直徑 32 mm（預設）' if round_ else '%g × %g mm（尺寸估計）'%(W,H)),
        src='https://www.post.japanpost.jp/enjoy/culture/stamp/small/index.php',img=img)
    R.append(it)
json.dump(R,open(out,'w'),ensure_ascii=False,separators=(',',':'))
print(len(R),os.path.getsize(out)//1024,'KB', sum(1 for r in R if '估計' in r['size']),'irregular')
