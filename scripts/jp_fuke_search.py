import re,html,subprocess,json,time,urllib.parse,sys
raw=open(sys.argv[1],encoding='utf8').read().split('\n')
norm=lambda s:s.strip().replace('淺草','浅草').replace('神戶','神戸').replace('鹿兒島','鹿児島')
names=[]
for x in raw:
    x=norm(x)
    if x and x not in names: names.append(x)
def search(k):
    R=[]
    for page in range(1,30):
        u='https://www.post.japanpost.jp/enjoy/culture/stamp/fuke/item.php?'+urllib.parse.urlencode({'pref_id':'','keywords':k,'page':page})
        s=subprocess.run(['curl','-s',u],capture_output=True).stdout.decode('utf8','ignore')
        bl=s.split('class="post"')[1:]
        if not bl: break
        for b in bl:
            g=lambda r:(re.search(r,b,re.S).group(1).strip() if re.search(r,b,re.S) else '')
            R.append(dict(id=int(g(r'detail.php\?id=(\d+)')),title=html.unescape(g(r'class="title">([^<]*)')),pref=g(r'class="pre">([^<]*)'),ab=g(r'class="abolition">([^<]*)'),date=g(r'class="date">([^&<]*)')))
        if len(bl)<40: break
        time.sleep(0.3)
    return R
out={}
for k in names:
    target=k if k.endswith('郵便局') else k+'郵便局'
    R=search(k)
    ex=[r for r in R if r['title']==target or re.sub(r'（.*?）|\(.*?\)','',r['title'])==target]
    out[k]=dict(all=len(R),exact=ex)
    print(k,len(R),[(r['id'],r['pref'],r['ab'],r['date']) for r in ex],flush=True)
    time.sleep(0.3)
json.dump(out,open('fk2/bulk.json','w'),ensure_ascii=False,indent=1)
