#!/usr/bin/env python3
"""Make sharp full-size Japanese sheet images: jp/hi/<id>.webp at 12 px/mm (never upscaled), quality 80,
and set each sheet entry's "hi" field. The page uses "hi" when placing or cropping; list thumbnails keep the small inline "img" (5 px/mm).
Usage: python3 jp_hires.py <site dir> <sizes.json> <jpsheet dir>   (sizes.json / jpsheet = jp_stamps.py outputs)"""
import json,glob,os,sys
from PIL import Image
site,sizes,sheets=sys.argv[1:4]
src={}
for x in json.load(open(sizes)):
  for i,s in enumerate(x['sheets']): src['jp%s_%d'%(x['key'],i)]=s
os.makedirs(os.path.join(site,'jp/hi'),exist_ok=True)
for f in sorted(glob.glob(os.path.join(site,'jp/stamps-2*.json'))):
  L=json.load(open(f))
  for it in L:
    if not it.get('sheet') or it['id'] not in src: continue
    im=Image.open(os.path.join(sheets,src[it['id']]['f'])).convert('RGB')
    p=min(12, im.size[0]/it['mmW'])
    im=im.resize((round(it['mmW']*p),round(it['mmH']*p)),Image.LANCZOS)
    im.save(os.path.join(site,'jp/hi/%s.webp'%it['id']),'WEBP',quality=80,method=6)
    it['hi']='jp/hi/%s.webp'%it['id']
  json.dump(L,open(f,'w'),ensure_ascii=False,separators=(',',':'))
