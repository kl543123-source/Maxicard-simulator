"""Japan 特殊切手 database, one year at a time (by issue date): site/jp/kitte/YYYY.json + t/ (thumbs) + h/ (sharp sheets).
usage: crawl_year.py SITE_DIR YEAR
Three page formats on the Japan Post site:
  A 2018-  /archive/...      sheetN.jpg + info.pdf (シート寸法, 小切寸法, design text)
  B 2004-2018 classic *_t.html  *_sheetN_large.jpg, シート寸法 / 印面寸法 / design text on the page
  C 1997-2003 classic index.html  image/NN.jpg (no sheet size: picture only, not placeable)
Years already in the simulator (site/jp/stamps-YYYY.json) get metadata only, pointing at those items (ref)."""
import sys, os, re, json, html, subprocess, io
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from jp_cuts import cuts as pdf_cuts
SITE, YEAR = sys.argv[1], sys.argv[2]
H = 'https://www.post.japanpost.jp'
OUT = os.path.join(SITE, 'jp', 'kitte'); T = os.path.join(OUT, 't'); HI = os.path.join(OUT, 'h')
for d in (T, HI): os.makedirs(d, exist_ok=True)
WORK = os.path.join(os.environ.get('RUNNER_TEMP', '/tmp'), 'kitte', YEAR); os.makedirs(WORK, exist_ok=True)

def get(url, out=None):
    r = subprocess.run(['curl', '-sSL', '-m', '90', '--retry', '2', '-A', 'Mozilla/5.0', '-w', '\n%{http_code}', url], capture_output=True).stdout
    body, _, code = r.rpartition(b'\n')
    if code != b'200' or len(body) < 200: return None
    if out: open(out, 'wb').write(body)
    return body
def text(s):
    s = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', '\n', re.sub(r'(?i)<br\s*/?>', '\n', s)))
    return [l.strip() for l in t.split('\n') if l.strip()]
def design(L):
    for i, l in enumerate(L):
        if 'デザインについて' in l or l in ('切手デザイン', '意匠'):
            out = []
            for x in L[i + 1:i + 30]:
                if re.match(r'^(その他|発行枚数|売価|版式|【|郵趣|このページ|販売)', x): break
                out.append(x)
            if out: return ' '.join(out)[:700]
    return ''
def pairs(s):
    s = s.replace('㎜', 'mm').replace(' ', '').replace('　', '')
    c = []
    for a, b, d in re.findall(r'縦(\d+(?:\.\d+)?)mm?×横(\d+(?:\.\d+)?)|直径(\d+(?:\.\d+)?)', s):
        x = dict(w=float(d), h=float(d), round=True) if d else dict(w=float(b), h=float(a), round=False)
        if x not in c: c.append(x)
    return c
def save_imgs(iid, im, mmW=None, mmH=None):
    t = im.copy(); t.thumbnail((320, 320), Image.LANCZOS); t.save(os.path.join(T, iid + '.webp'), 'WEBP', quality=72, method=6)
    if mmW:
        p = min(8, im.width / mmW); im = im.resize((round(mmW * p), round(mmH * p)), Image.LANCZOS)
    else:
        im.thumbnail((1600, 1600), Image.LANCZOS)
    im.save(os.path.join(HI, iid + '.webp'), 'WEBP', quality=74, method=6)
    return 'jp/kitte/t/%s.webp' % iid, 'jp/kitte/h/%s.webp' % iid
def fit(im, big):
    ar = im.height / im.width
    return min(((abs((h / w) / ar - 1), h, w) for (h, w) in big + [(w, h) for (h, w) in big]), default=None)
def fmt(v): return '%g' % v

lp = os.path.join(WORK, 'stamp.json')
if not get(H + '/enjoy/culture/stamp/archive/json/stamp.json', lp): sys.exit('清單抓不到')
L = [x for x in json.load(open(lp, encoding='utf-8-sig')) if x.get('date', '').startswith(YEAR) and x.get('url')]
sim = {}
sp = os.path.join(SITE, 'jp', 'stamps-%s.json' % YEAR)
if os.path.exists(sp):
    for it in json.load(open(sp, encoding='utf8')): sim.setdefault(re.sub(r'_\d+$', '', it['id'])[2:], []).append(it['id'])
items, notes = [], []
for x in L:
    url = x['url']; date = x['date'][:10].replace('/', '-'); title = x['title'].strip('「」 ').replace('　', ' ')
    key = re.sub(r'\W+', '_', url.split('/stamp/')[-1].split('/collection/')[-1].replace('archive/', '').replace('tokusyu/', '').replace('.html', '').replace('index', '')).strip('_')
    base = dict(issue=key, name=title, start=date, cat=x.get('type') or '特殊切手', kw=x.get('keyword', ''), src=H + url)
    s = get(H + url)
    if not s: notes.append(title + '（頁面打不開）'); items.append(dict(base, id='jk' + key, desc='', sheets=[])); continue
    Lt = text(s.decode('utf8', 'replace'))
    desc = design(Lt); sheets = []
    if '/archive/' in url:
        k = re.search(r'archive/(\d{4})/(\d{4}_\d+)', url); k = k.group(1) + '_' + k.group(2)
        page = s.decode('utf8', 'replace')
        pdfs = list(dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"', page)))
        pdfs = [u for u in pdfs if 'leaflet' not in u] or ['info.pdf']
        pdfu = pdfs[0] if pdfs[0].startswith('http') else (H + pdfs[0] if pdfs[0].startswith('/') else H + url + pdfs[0])
        pdf = os.path.join(WORK, k + '.pdf'); have_pdf = bool(get(pdfu, pdf))
        pics = [u for u in dict.fromkeys(re.findall(r'(?:src|href)="((?:sheet|img_item_)\d+\.jpg)"', page))]
        if have_pdf:
            pt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, errors='replace').stdout
            if not desc: desc = design([l.strip() for l in pt.split('\n') if l.strip()])
        if k in sim:   # already in the simulator: metadata only
            items.append(dict(base, id='jk' + key, desc=desc, ref=sim[k], sheets=[])); continue
        big = [(float(a), float(b)) for a, b in re.findall(r'縦(\d+(?:\.\d)?)\S{0,3}×横(\d+(?:\.\d)?)', re.sub(r'[ 　]', '', pt)) if max(float(a), float(b)) >= 60] if have_pdf else []
        CC = pdf_cuts(pdf, True) if have_pdf else {'all': []}
        if isinstance(CC, list): CC = {'all': CC}
        for n, pu in enumerate(pics or ['sheet%d.jpg' % j for j in range(1, 9)], 1):
            raw = get(H + url + pu)
            if not raw:
                if pics: continue
                break
            im = Image.open(io.BytesIO(raw)).convert('RGB'); i = n - 1
            CU = CC.get('all') if 'all' in CC else (CC['high'] if i == 0 else CC['low'])
            f = fit(im, big); iid = 'jk%s_%d' % (key, i)
            if f and f[0] < 0.02: tp, hp = save_imgs(iid, im, f[2], f[1]); sheets.append(dict(id=iid, img=tp, hi=hp, mmW=f[2], mmH=f[1], cuts=CU))
            else: tp, hp = save_imgs(iid, im); sheets.append(dict(id=iid, img=tp, hi=hp, cuts=CU))
    elif re.search(r'_t\d*\.html$|[ab]_t\.html$', url):
        stem = re.search(r'/(h\d+)', url).group(1) if re.search(r'/(h\d+)', url) else '@@'
        from urllib.parse import urljoin
        allimg = list(dict.fromkeys(urljoin(H + url, u) for u in re.findall(r'(?:src|href)="([^"]+\.(?:jpg|png|gif))"', s.decode('utf8', 'replace'))))
        allimg = [u for u in allimg if stem in u.rsplit('/', 1)[-1] and 'layout' not in u]
        imgs = [u for u in allimg if not (u.endswith('.jpg') and u[:-4] + '_large.jpg' in allimg)]
        joined = '\n'.join(Lt)
        big = []
        for m in re.finditer(r'シート寸法\s*\n?(.{0,40})', joined):
            for c in pairs(m.group(1)):
                if max(c['w'], c['h']) >= 60: big.append((c['h'], c['w']))
        CU = []
        for m in re.finditer(r'(?:小切・印面寸法|印面寸法|小切寸法)\s*\n?((?:.*\n){0,6})', joined): CU += [c for c in pairs(m.group(1)) if c not in CU and max(c['w'], c['h']) < 60]
        for i, u in enumerate(imgs):
            raw = get(u)
            if not raw: continue
            try: im = Image.open(io.BytesIO(raw)).convert('RGB')
            except Exception: continue
            if max(im.size) < 100: continue
            f = fit(im, big) if max(im.size) >= 250 else None; iid = 'jk%s_%d' % (key, i)
            if f and f[0] < 0.03: tp, hp = save_imgs(iid, im, f[2], f[1]); sheets.append(dict(id=iid, img=tp, hi=hp, mmW=f[2], mmH=f[1], cuts=CU))
            else: tp, hp = save_imgs(iid, im); sheets.append(dict(id=iid, img=tp, hi=hp, cuts=CU))
    else:
        page = s.decode('utf8', 'replace'); burl = (H + url).rsplit('/', 1)[0] + '/'
        rel = [u for u in dict.fromkeys(re.findall(r'(?:src|href)="((?:img|image)/[^"]+\.(?:jpg|gif|png))"', page))]
        big_imgs = [u for u in rel if not (u.replace('_s.', '.') != u and u.replace('_s.', '.') in rel)]
        CU = []
        for m in re.finditer(r'印面寸法\s*\n?((?:.*\n){0,8})', '\n'.join(Lt)): CU += [c for c in pairs(m.group(1)) if c not in CU and max(c['w'], c['h']) < 60]
        i = 0
        for u in big_imgs[:10]:
            raw = get(burl + u.replace('_s.jpg', '.jpg')) or get(burl + u)
            if not raw: continue
            try: im = Image.open(io.BytesIO(raw)).convert('RGB')
            except Exception: continue
            if max(im.size) < 150: continue
            iid = 'jk%s_%d' % (key, i); i += 1; tp, hp = save_imgs(iid, im); sheets.append(dict(id=iid, img=tp, hi=hp, cuts=CU))
    for sh in sheets:   # a picture of one stamp whose ratio matches a stamp size -> placeable as a single
        if 'mmW' in sh or not sh['cuts']: continue
        im = Image.open(os.path.join(SITE, sh['hi'])); ar = im.height / im.width
        e, c = min(((abs((c['h'] / c['w']) / ar - 1), c) for c in sh['cuts']), key=lambda t: t[0])
        if e < 0.04: sh.update(mmW=c['w'], mmH=c['h'], single=True, round=c['round'])
    if not sheets: notes.append(title + '（沒有圖）')
    elif any('mmW' not in sh for sh in sheets): notes.append(title + '（全張尺寸不明，只能看圖）')
    items.append(dict(base, id='jk' + key, desc=desc, sheets=sheets))
items.sort(key=lambda i: i['start'], reverse=True)
json.dump(items, open(os.path.join(OUT, '%s.json' % YEAR), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
ip = os.path.join(OUT, 'index.json')
idx = json.load(open(ip, encoding='utf8')) if os.path.exists(ip) else []
idx = [e for e in idx if e['year'] != YEAR] + [dict(year=YEAR, file='jp/kitte/%s.json' % YEAR, count=len(items))]
idx.sort(key=lambda e: e['year'], reverse=True)
json.dump(idx, open(ip, 'w', encoding='utf8'), ensure_ascii=False)
ok = sum(1 for i in items if i['sheets'] and all('mmW' in s for s in i['sheets']))
print(f'{YEAR} 年：{len(items)} 套，可放上模擬台 {ok} 套，有說明 {sum(1 for i in items if i["desc"])} 套')
for n in notes: print('  ', n)
