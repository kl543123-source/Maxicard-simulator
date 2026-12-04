# usage: stamps5.py OUTDIR MIN_DATE(YYYY-MM-DD)
import subprocess,re,html,json,os,sys,urllib.parse
from concurrent.futures import ThreadPoolExecutor
OUT=sys.argv[1]; MIN=sys.argv[2]; os.makedirs(OUT+'/img',exist_ok=True); os.makedirs(OUT+'/html',exist_ok=True)
B='https://www.post.gov.tw/post/internet/W_stamphouse/index.jsp'
def get(url,out=None):
  for _ in range(3):
    r=subprocess.run(['curl','-sSL','-m','60','-A','Mozilla/5.0',url],capture_output=True).stdout
    if r: break
  if out: open(out,'wb').write(r)
  return r
def txt(s):
  t=re.sub(r'<script.*?</script>','',s,flags=re.S);t=re.sub(r'<[^>]+>',' ',t);return re.sub(r'\s+',' ',html.unescape(t))
def fld(t,k,stop):
  m=re.search(k+r'\s*(.*?)\s*(?:'+stop+')',t); return m.group(1).strip() if m else ''
cats=['特種郵票','紀念郵票','常用郵票','郵資票','慈善郵票','航空郵票']
codes=[]
for c in cats:
  s=get(f'{B}?ID=2801&stamp_cat_standard={urllib.parse.quote(c)}&topage=1&PreRowDatas=120').decode('utf-8','replace')
  for m in dict.fromkeys(re.findall(r'file_name=([A-Za-z0-9]+)',s)):
    codes.append(m)
print(len(codes),'codes',file=sys.stderr)
def one(code):
  fn=f'{OUT}/html/{code}.html'
  s=open(fn,encoding='utf-8').read() if os.path.exists(fn) else get(f'{B}?ID=2803&file_name={code}',fn).decode('utf-8','replace')
  t=txt(s)
  date=fld(t,'發行日期','停售日期'); m=re.search(r'民國(\d+)年(\d+)月(\d+)日',date)
  if not m: return None
  y,mo,d=map(int,m.groups()); iso=f'{y+1911}-{mo:02d}-{d:02d}'
  if iso<MIN: return {'code':code,'old':True,'date':iso}
  name=fld(t,'郵票名稱','所屬類別')
  imgs=[]
  for title,href in re.findall(r'data-cycle-title="([^"]*)"[^>]*?href="([^"]+stamp_bpic/[^"]+)"',s,flags=re.S):
    title=html.unescape(title); href=html.unescape(href)
    if '全張' in title and '小全張' not in title: continue
    if '小全張' in title and '全張' in title.replace('小全張',''): continue
    imgs.append({'title':title,'url':href})
  imgs=list({i['url']:i for i in imgs}.values())
  for k,i in enumerate(imgs):
    f=f'{OUT}/img/{code}_{k}'+os.path.splitext(i['url'])[1].lower()
    if not os.path.exists(f) or os.path.getsize(f)<500: get(i['url'].replace(' ','%20'),f)
    i['file']=f
  return {'code':code,'name':name,'date':iso,'cat':fld(t,'所屬類別-主別','所屬類別-所有類別'),
    'size':fld(t,'票 ?幅','小全張張幅'),'sheet':fld(t,'小全張張幅','承 ?印 ?者'),'imgs':imgs,
    'url':f'{B}?ID=2803&file_name={code}'}
with ThreadPoolExecutor(6) as ex: res=[r for r in ex.map(one,codes) if r]
new=[r for r in res if not r.get('old')]
json.dump(new,open(f'{OUT}/stamps.json','w'),ensure_ascii=False,indent=1)
print(len(new),'issues',sum(len(r['imgs']) for r in new),'imgs',file=sys.stderr)
