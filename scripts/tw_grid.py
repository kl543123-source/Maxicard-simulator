import json,glob,sys,re
sys.path.insert(0,'scr')
from PIL import Image,ImageDraw
exec(re.split(r'\niss=json',open('scr/build5.py').read())[0].split('S5,OUT=')[0])
exec('def cutout'+open('scr/build5.py').read().split('def cutout')[1].split('def best')[0])
import numpy as np
def trim(o):
  a=np.array(o.convert('RGB')).astype(int).sum(2)/3
  al=np.array(o)[...,3] if o.mode=='RGBA' else None
  dark=(a<45)
  if al is not None: dark|=(al<10)
  rows=np.where(dark.mean(1)<0.6)[0]; cols=np.where(dark.mean(0)<0.6)[0]
  return o.crop((cols[0],rows[0],cols[-1]+1,rows[-1]+1))
S={r['code']:r for r in json.load(open('s5/stamps.json'))}
A=[]
for f in sorted(glob.glob('site6/tw/stamps-*.json')): A+=json.load(open(f))
src={}
for x in A:
  if not x.get('cuts'): continue
  code,k=x['id'].replace('st_','').rsplit('_',1)
  r=S.get(code)
  if not r: print('nosrc',x['id']); continue
  o=trim(cutout(r['imgs'][int(k)]['file']))
  P=8; W,H=int(x['mmW']*P),int(x['mmH']*P)
  im=o.resize((W,H)).convert('RGB'); d=ImageDraw.Draw(im)
  for m in range(0,int(x['mmW'])+1,5):
    d.line([(m*P,0),(m*P,H)],fill=(255,0,0) if m%10==0 else (0,160,255),width=1)
    if m%10==0: d.text((m*P+2,2),str(m),fill=(255,0,0))
  for m in range(0,int(x['mmH'])+1,5):
    d.line([(0,m*P),(W,m*P)],fill=(255,0,0) if m%10==0 else (0,160,255),width=1)
    if m%10==0: d.text((2,m*P+2),str(m),fill=(255,0,0))
  im.save('twg/%s.png'%x['id']); src[x['id']]=r['imgs'][int(k)]['file']
json.dump(src,open('twg/src.json','w'))
