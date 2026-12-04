# usage: jp_cuts.py PDF  -> prints JSON list of single-stamp sizes [{w,h,round}] from 小切寸法 / 小切・印面寸法
import sys,re,subprocess,json,unicodedata
DEBUG=False
def W(t,i): return sum(2 if unicodedata.east_asian_width(c) in 'FW' else 1 for c in t[:i])
def price_split(raw):
    # returns (split_x, high_is_right) from the 売価 line when it has two prices, else None
    for l in raw:
        if '売' in l and '価' in l:
            ps=[(W(l,m.start()),int(m.group(1).replace(',',''))) for m in re.finditer(r'([\d,]{3,})\s*円',l)]
            if len(ps)==2: return (ps[1][0]-18, ps[1][1]>ps[0][1])
    return None
def cuts(pdf, by_column=False):
    t=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True,errors='replace').stdout
    raw=t.split('\n')
    L=[re.sub(r'[ 　]','',l) for l in raw]
    sp=price_split(raw)
    labels=[]
    for i,l in enumerate(L):
        if 'シート' in l and '寸法' in l and '縦' in l and '小切' not in l: labels.append((i,'sheet'))
        elif re.search(r'小切.{0,3}印面寸法',l): labels.append((i,'cut'))
        elif l.startswith('小切') or ('小切' in l and '寸' in l): labels.append((i,'cut'))
        elif re.match(r'^(（\d+）.*)?印面寸法',l) or l.startswith('印面寸法'): labels.append((i,'face'))
    if not labels: return []
    first=min(i for i,_ in labels); last=max(i for i,k in labels)
    out=[]
    for i in range(max(0,first-4),last+1):
        l=L[i]
        if '記念押印' in l or '返信' in l: continue
        items=re.findall(r'縦(\d+(?:\.\d)?)mm?\S{0,2}?×横(\d+(?:\.\d)?)|直径(\d+(?:\.\d)?)',l.replace('㎜','mm'))
        rl=raw[i].replace('㎜','mm'); xs=[m.start() for m in re.finditer(r'縦\s*\d|直径\s*\d',rl)]
        if not items: continue
        # nearest label
        cand=[x for x in labels if x[1]!='sheet'] or labels
        lab=min(cand,key=lambda x:(abs(x[0]-i), x[0]>i))
        # a line holding a label itself belongs to it
        own=[k for j,k in labels if j==i]
        kind=own[0] if own else lab[1]
        if kind!='cut': continue
        for j,(a,b,d) in enumerate(items):
            if d: c=dict(w=float(d),h=float(d),round=True)
            else: c=dict(w=float(b),h=float(a),round=False)
            if max(c['w'],c['h'])<10 or max(c['w'],c['h'])>60: continue
            col=None
            if sp and j<len(xs):
                segs=[m.start() for m in re.finditer(r'(?:^|\s{5,})(\S)',rl)]
                segs=[m.start(1) for m in re.finditer(r'(?:^|\s{5,})(\S)',rl)]
                x=W(rl,max([g for g in segs if g<=xs[j]] or [0]))
                col=('R' if x>=sp[0] else 'L')
            out.append((col,c))

    def uniq(lst):
        r=[]
        for c in lst:
            if c not in r: r.append(c)
        return r
    if not by_column: return uniq([c for _,c in out])
    if not sp or not any(k=='R' for k,_ in out): return {'all':uniq([c for _,c in out])}
    hi='R' if sp[1] else 'L'; lo='L' if hi=='R' else 'R'
    return {'high':uniq([c for k,c in out if k in (hi,None)]),'low':uniq([c for k,c in out if k in (lo,None)])}
if __name__=='__main__': print(json.dumps(cuts(sys.argv[1])))
