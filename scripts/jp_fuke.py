# usage: jp_fuke.py SEL_JSON OUT_JSON  (風景印, default 36mm)
import json,sys,os,re
sys.argv_saved=list(sys.argv)
src,out=sys.argv[1],sys.argv[2]
code=re.sub(r'(?m)^src,out=.*$','',open(os.path.join(os.path.dirname(__file__),'jp_marks.py')).read().split('D=json.load')[0])
exec(code)
R=[]
for x in json.load(open(src)):
    img,ar,outside=ink_img(x['file'],longpx=360)
    round_=abs(ar-1)<0.06 and outside<0.01
    if ar>=1: W,H=36.0,round(36/ar,1)
    else: W,H=round(36*ar,1),36.0
    m=re.match(r'(\d+)年(\d+)月(\d+)日',x.get('start') or '')
    st='%04d-%02d-%02d'%tuple(map(int,m.groups())) if m else ''
    R.append(dict(id='jpf%d'%x['id'],type='mark',country='jp',cat='風景印',name=x['office'],office=x['office'],start=st,end='',
        loc=(x.get('addr') or '')+('｜'+x['desc'] if x.get('desc') else ''),color='',sizeKnown=False,mmW=W,mmH=H,
        size=('直徑 36 mm（預設）' if round_ else '%g × %g mm（尺寸估計）'%(W,H)),
        src='https://www.post.japanpost.jp/enjoy/culture/stamp/fuke/detail.php?id=%d'%x['id'],img=img))
json.dump(R,open(out,'w'),ensure_ascii=False,separators=(',',':'))
for r in R: print(r['name'],r['size'],r['start'])
