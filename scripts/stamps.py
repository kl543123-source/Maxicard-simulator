import subprocess,re,html,json,os,sys
D=sys.argv[1]; os.chdir(D)
def get(url,out=None):
  r=subprocess.run(['curl','-sSL','-m','60','--retry','3','-A','Mozilla/5.0',url],capture_output=True).stdout
  if out: open(out,'wb').write(r)
  return r
def txt(s):
  t=re.sub(r'<script.*?</script>','',s,flags=re.S);t=re.sub(r'<[^>]+>',' ',t);return re.sub(r'\s+',' ',html.unescape(t))
def fld(t,k,stop):
  m=re.search(k+r'\s*(.*?)\s*(?:'+stop+')',t); return m.group(1).strip() if m else ''
cands=[]
for p,hi in [('D',778),('B',362),('A',151),('E',6),('LD',26)]:
  for n in range(hi,hi-6,-1):
    if n<1: break
    cands.append(f'{p}{n:03d}')
cands.append('A151I')
out=[]
for c in cands:
  s=get(f'https://www.post.gov.tw/post/internet/W_stamphouse/index.jsp?ID=2803&file_name={c}').decode('utf-8','replace')
  t=txt(s)
  name=fld(t,'郵票名稱','所屬類別')
  date=fld(t,'發行日期','停售日期')
  m=re.search(r'民國(\d+)年(\d+)月(\d+)日',date)
  if not m: print(c,'nodate',name); continue
  y,mo,d=map(int,m.groups())
  key=(y,mo,d)
  if key<(115,10,28): print(c,'old',key,name); continue
  size=fld(t,'票 ?幅','小全張張幅'); sheet=fld(t,'小全張張幅','承 ?印 ?者')
  imgs=list(dict.fromkeys(re.findall(r'href="(https://www\.post\.gov\.tw/post/FileCenter/post_ww2/stamp_pic/stamp_bpic/'+c+r'_[^"]+)"',s)))
  if not imgs: imgs=list(dict.fromkeys(re.findall(r'src="(https://www\.post\.gov\.tw/post/FileCenter/post_ww2/stamp_pic/stamp_bpic/'+c+r'_[^"]+)"',s)))
  files=[]
  for k,iu in enumerate(imgs):
    iu=html.unescape(iu); fn=f'img/st_{c}_{k}'+os.path.splitext(iu)[1].lower()
    get(iu.replace(' ','%20'),fn); files.append({'file':fn,'src':iu})
  out.append({'code':c,'name':name,'date':f'{y+1911}-{mo:02d}-{d:02d}','size':size,'sheet':sheet,'imgs':files,'url':f'https://www.post.gov.tw/post/internet/W_stamphouse/index.jsp?ID=2803&file_name={c}'})
  print(c,key,name,size,'|',sheet,len(files))
# also D778 upcoming may not be in stamphouse
json.dump(out,open('stamps.json','w'),ensure_ascii=False,indent=1)
