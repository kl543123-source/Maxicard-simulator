import subprocess,re,html,json,os,sys
D=sys.argv[1]; os.chdir(D)
def get(url,out=None):
  r=subprocess.run(['curl','-sSL','-m','60','--retry','3','-A','Mozilla/5.0',url],capture_output=True).stdout
  if out: open(out,'wb').write(r)
  return r
def txt(s):
  t=re.sub(r'<script.*?</script>','',s,flags=re.S);t=re.sub(r'<[^>]+>',' ',t);return re.sub(r'\s+',' ',html.unescape(t))
os.makedirs('img',exist_ok=True)
marks=[];fails=[]
lst=open('l507.html',encoding='utf-8',errors='replace').read()+open('l506.html',encoding='utf-8',errors='replace').read()
links=[]
for m in re.findall(r'sz_stampmark_dtl\.jsp\?temp_sn=(\d+)&(?:amp;)?ID=(\d+)',lst):
  if m not in links: links.append(m)
for sn,id_ in links:
  url=f'https://www.post.gov.tw/post/internet/Philately/sz_stampmark_dtl.jsp?temp_sn={sn}&ID={id_}'
  s=get(url).decode('utf-8','replace'); open(f'pm_{sn}.html','w').write(s)
  t=txt(s)
  imgs=re.findall(r'(?:src|href)="([^"]*stampmark/picture/[^"]+)"',s)
  imgs=list(dict.fromkeys(html.unescape(i) for i in imgs))
  j=t.find('列印'); body=t[j:j+700]
  rec={'kind':'mark','sn':sn,'cat':'臨時郵局' if id_=='507' else '紀念戳','url':url,'text':body,'imgs':[]}
  for k,iu in enumerate(imgs):
    if iu.startswith('/'): iu='https://www.post.gov.tw'+iu
    fn=f'img/pm_{sn}_{k}'+os.path.splitext(iu)[1].lower()
    get(iu,fn); rec['imgs'].append(fn)
  if not imgs: fails.append(url)
  marks.append(rec)
json.dump({'marks':marks,'fails':fails},open('marks.json','w'),ensure_ascii=False,indent=1)
print(len(marks),'marks',len(fails),'fails')
