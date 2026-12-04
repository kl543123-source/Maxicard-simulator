# usage: jp_small.py OUTDIR TODAY(YYYY-MM-DD)
import subprocess,re,html,json,os,sys,datetime
OUT,TODAY=sys.argv[1],sys.argv[2]; os.makedirs(OUT+'/img',exist_ok=True)
H='https://www.post.japanpost.jp'
def get(url,out=None):
  for _ in range(3):
    r=subprocess.run(['curl','-sS','-m','60','-A','Mozilla/5.0',url],capture_output=True).stdout
    if r: break
  if out: open(out,'wb').write(r)
  return r
def clean(x): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','\n',re.sub(r'(?i)<br\s*/?>','\n',x)))).strip()
def mailto(note, office, start=''):
  # 郵頼送付先 -> {zip, addr, office, attn}; None when the page gives no mailing address
  i=max(note.find('郵頼送付先'),note.find('下記のあて先'))
  if i<0: return None
  segs=re.split(r'〒\s*',note[i:])[1:]
  segs=[re.split(r'\s(?:※|・)|【|（留意点）|\(留意点\)|。|〒',x)[0].strip() for x in segs]
  segs=[x for x in segs if re.match(r'\d{3}-?\d{4}',x)]
  if not segs: return None
  seg=next((x for x in segs if office and office in x),segs[0])
  m=re.match(r'(\d{3})-?(\d{4})\s*(.*)',seg); zip_=m.group(1)+'-'+m.group(2); rest=m.group(3)
  k=rest.find(office) if office else -1
  if k<0:
    mm=re.search(r'\S*郵便局',rest); k=mm.start() if mm else -1; off=mm.group(0) if mm else office
  else: off=office
  if k>=0: addr,attn=rest[:k],rest[k+len(off):]
  else:
    j=rest.find('「'); addr,attn=(rest[:j],rest[j:]) if j>=0 else (rest,'')
  attn=re.sub(r'\s*(?:宛て|あて|宛)\s*(」?)\s*$',r'\1',attn.strip()).strip()
  q=re.findall(r'「[^「」]*(?:「[^」]*」[^「」]*)?」\s*記念押印担当',attn)
  if len(q)>1:  # one address for several days: keep the one for this item's date
    md='%d/%d'%(int(start[5:7]),int(start[8:10])) if start else ''
    attn=next((x for x in q if md and md in x),q[0])
  return {'zip':zip_,'addr':re.sub(r'\s+','',addr),'office':off,'attn':attn}
def d(y,m,dd): return f'{int(y):04d}-{int(m):02d}-{int(dd):02d}'
cut=(datetime.date.fromisoformat(TODAY)-datetime.timedelta(days=400)).isoformat()
items=[];p=1;stop=False
while not stop and p<200:
  s=get(f'{H}/enjoy/culture/stamp/small/index.php?p={p}').decode('utf-8','replace')
  blocks=re.findall(r'<table border="1" class="k_waku">(.*?)</table>',s,flags=re.S)
  if not blocks: break
  for b in blocks:
    b2=re.sub(r'<!--.*?-->','',b,flags=re.S)
    office=clean(re.search(r'class="k_t">(.*?)</td>',b2,flags=re.S).group(1))
    f={}
    for k,v in re.findall(r'class="k_mokuji">(.*?)</td>\s*<td[^>]*>(.*?)</td>',b2,flags=re.S): f[clean(k).rstrip(':：')]=v
    per=clean(f.get('使用期間',''))
    ds=re.findall(r'(\d{4})年(\d{1,2})月(\d{1,2})日',per)
    if not ds: continue
    start=d(*ds[0]); end=d(*ds[-1])
    note=clean(f.get('備考',''))
    dl=None
    m=re.search(r'(\d{4})[/年](\d{1,2})[/月](\d{1,2})日?\s*\([^)]*\)\s*(?:到着|必着|消印)',note) or re.search(r'(\d{4})[/年](\d{1,2})[/月](\d{1,2})日?[^。]{0,12}(?:到着分|必着)',note)
    if m: dl=d(*m.groups())
    nomail = bool(re.search(r'郵頼[^。]{0,10}(?:受け付け|受付|お受け)[^。]{0,6}(?:ておりません|いたしません|できません|不可)|郵頼不可|郵頼は(?:受け付け|行い|致し)ません',note))
    img=re.search(r'<img src="([^"]+kogata[^"]+)"',b2)
    if start<cut: stop=True
    items.append({'office':office,'start':start,'end':end,'name':clean(f.get('記念事項名称','')),'place':clean(f.get('開設場所','')),'deadline':dl,'nomail':nomail,'img':img.group(1) if img else None,'note':note[:600],'mail':mailto(note,office,start)})
  print('page',p,len(blocks),items[-1]['start'],file=sys.stderr); p+=1
keep=[i for i in items if max(i['end'],i['deadline'] or '0')>=TODAY]
for i in keep:
  if i['img']:
    fn=f"{OUT}/img/"+os.path.basename(i['img']); 
    if not os.path.exists(fn): get(H+i['img'],fn)
    i['file']=fn
json.dump(keep,open(f'{OUT}/small.json','w'),ensure_ascii=False,indent=1)
print(len(items),'seen',len(keep),'kept',sum(1 for i in keep if i['deadline']),'with deadline',sum(1 for i in keep if i['nomail']),'nomail',file=sys.stderr)
