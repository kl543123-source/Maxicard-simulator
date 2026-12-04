import json,io,base64,os
import numpy as np,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from jp_cuts import cuts as get_cuts
from PIL import Image
B='/tmp/claude-0/-home-user/297297f6-64df-57e0-b021-c41d53627653/scratchpad/'
S=json.load(open(B+'jpst/sizes.json'))
PPM=5  # px per mm
def enc(im,q=72):
    b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6); return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
def fmt(v): return ('%g'%v)
byyear={}
for x in S:
    k=x['key']; date=x['date'].replace('/','-')
    src='https://www.post.japanpost.jp/enjoy/culture/stamp/archive/%s/%s/'%(k[:4],k[5:])
    CC=get_cuts(B+'jpst/pdf/%s.pdf'%k,True)
    n=len(x['sheets'])
    for i,s in enumerate(x['sheets']):
        im=Image.open(B+'jpsheet/'+s['f'])
        it=dict(id='jp%s_%d'%(k,i),type='stamp',country='jp',cat=x['type'] or '特殊切手',name=x['title'].replace('　',' '),start=date,src=src)
        if '年賀' in x['title'] and s['fit'] and s['fit'][0]>0.01:   # New Year stamps: images are singles, not sheets
            from PIL import ImageDraw
            im=im.convert('RGBA'); w0,h0=im.size
            mask=im.convert('RGB').copy()
            for c in [(0,0),(w0-1,0),(0,h0-1),(w0-1,h0-1)]:
                if mask.getpixel(c)!=(255,0,255): ImageDraw.floodfill(mask,c,(255,0,255),thresh=40)
            a=np.array(im); m=np.all(np.array(mask)==(255,0,255),axis=2); a[m,3]=0
            ys,xs=np.where(~m); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
            if i<2: W,H=21.5,25.5
            else: W,H=25.5,51.0
            im=Image.fromarray(a)
            it.update(variant=['110円','85円','110円＋寄附金','85円＋寄附金'][i],mmW=W,mmH=H,size='%s × %s mm'%(fmt(W),fmt(H)),sizeKnown=True)
            im=im.resize((int(W*12),int(H*12)),Image.LANCZOS)
        else:
            e,H,W=s['fit']
            # sizes for this sheet: two price columns -> sheet1 = higher value (110円), sheet2 = lower (85円)
            if 'all' in CC: CU=CC['all']
            else: CU=CC['high'] if i==0 else CC['low']
            if k=='2026_1006_01': CU=[c for c in CC['all'] if (c['h']>c['w'])==(i==0)]
            sm=[('直徑%s'%fmt(c['w'])) if c['round'] else '%s×%s'%(fmt(c['w']),fmt(c['h'])) for c in CU]
            cut=('單枚 '+'、'.join(sm)+' mm') if sm else ''
            label='全張' if n==1 else '全張 %d'%(i+1)
            if k=='2026_0420_01' and i>0: label='切手帳 %d'%i
            it.update(variant=label,mmW=W,mmH=H,size='%s × %s mm'%(fmt(W),fmt(H)),sizeKnown=e<0.01,sheet=True,cut=cut,cuts=CU)
            im=im.convert('RGB').resize((round(W*PPM),round(H*PPM)),Image.LANCZOS)
        it['img']=enc(im)
        y=date[:4]; byyear.setdefault(y,[]).append(it)
os.makedirs(B+'site6/jp',exist_ok=True)
idx=[]
for y in sorted(byyear):
    L=sorted(byyear[y],key=lambda t:t['start'],reverse=True)
    p=B+'site6/jp/stamps-%s.json'%y; json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
    kb=os.path.getsize(p)//1024; idx.append(dict(year=y,file='stamps-%s.json'%y,count=len(L),kb=kb)); print(y,len(L),kb,'KB')
idx.sort(key=lambda e:e['year'],reverse=True); json.dump(idx,open(B+'site6/jp/stamps-index.json','w'),ensure_ascii=False)
