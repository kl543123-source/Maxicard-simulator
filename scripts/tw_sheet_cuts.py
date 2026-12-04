# usage: tw_sheet_cuts.py TW_DIR CACHE_DIR  -> adds cuts=[{w,h,round}] (from 郵票寶藏「票幅」) to every 小全張 entry
import json,glob,re,html,os,subprocess,sys
D,C=sys.argv[1],sys.argv[2]; os.makedirs(C,exist_ok=True)
def page(cat):
    f=os.path.join(C,cat+'.html')
    if not os.path.exists(f) or os.path.getsize(f)<20000:
        subprocess.run(['curl','-s','-m','60','-o',f,'https://www.post.gov.tw/post/internet/W_stamphouse/index.jsp?ID=2803&file_name='+cat])
    s=open(f,encoding='utf-8',errors='replace').read()
    t=html.unescape(re.sub(r'<[^>]+>',' ',s)); return re.sub(r'\s+',' ',t)
def parse(t):
    m=re.search(r'票 ?幅 (.{1,60}?)[（(]毫米',t)
    if not m: return []
    out=[]
    for a,b,d in re.findall(r'(\d+(?:\.\d+)?) ?[×xX] ?(\d+(?:\.\d+)?)|直徑 ?(\d+(?:\.\d+)?)',m.group(1)):
        c=dict(w=float(d),h=float(d),round=True) if d else dict(w=float(a),h=float(b),round=False)
        if c not in out: out.append(c)
    return out
for f in sorted(glob.glob(os.path.join(D,'stamps-*.json'))):
    L=json.load(open(f)); ch=0
    for x in L:
        if x.get('variant')=='小全張' and x.get('cat'):
            cu=parse(page(x['cat']))
            if cu: x['cuts']=cu; ch+=1
            print(x['cat'],x['name'][:16],cu)
    if ch: json.dump(L,open(f,'w'),ensure_ascii=False,separators=(',',':'))
