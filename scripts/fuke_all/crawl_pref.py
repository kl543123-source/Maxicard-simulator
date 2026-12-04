"""Crawl every 風景印 still in use (or 廃止予定) for one prefecture into site/jp/fuke/<NN>.json + site/jp/fuke/img/<id>.webp.
usage: crawl_pref.py SITE_DIR PREF_ID TODAY
Already abolished ones are left out. 廃止予定 come first (nearest end date first), then the rest by start date."""
import sys, os, re, json, html, subprocess, time, io
import numpy as np
from PIL import Image
SITE, PREF, TODAY = sys.argv[1], int(sys.argv[2]), sys.argv[3]
H = 'https://www.post.japanpost.jp'
OUT = os.path.join(SITE, 'jp', 'fuke'); IMG = os.path.join(OUT, 'img')
os.makedirs(IMG, exist_ok=True)
def get(url):
    for i in range(3):
        r = subprocess.run(['curl', '-sS', '-m', '60', '-A', 'Mozilla/5.0', url], capture_output=True).stdout
        if r: return r
        time.sleep(2)
    return b''
def lines(s):
    s = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', '\n', re.sub(r'(?i)<br\s*/?>', '\n', s)))
    return [l.strip() for l in t.split('\n') if l.strip()]
def iso(s):
    m = re.search(r'(\d{4})[年/](\d{1,2})[月/](\d{1,2})', s or '')
    return '%04d-%02d-%02d' % tuple(map(int, m.groups())) if m else ''
def after(L, key, n=1):
    for i, l in enumerate(L):
        if l == key: return L[i + 1:i + 1 + n]
    return []
def ink_webp(raw, longpx=360):
    a = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB')).astype(np.float32)
    ink = np.clip((200 - a.min(2)) / 150, 0, 1)
    ys, xs = np.where(ink > 0.35)
    if len(xs) == 0: return None, 1, 0
    ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h, w = ink.shape
    yy, xx = np.mgrid[0:h, 0:w]; r = ((yy - h / 2) / (h / 2)) ** 2 + ((xx - w / 2) / (w / 2)) ** 2
    m = ink > 0.35; outside = (m & (r > 1.10)).sum() / max(1, m.sum())
    rgba = np.zeros((h, w, 4), np.uint8); rgba[..., 3] = (ink * 255).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA'); s = longpx / max(w, h)
    im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'WEBP', quality=70, alpha_quality=60, method=6)
    return b.getvalue(), w / h, outside

# 1) list pages
entries = []
for page in range(1, 60):
    s = get(f'{H}/enjoy/culture/stamp/fuke/item.php?pref_id={PREF}&keywords=&page={page}').decode('utf8', 'replace')
    bl = s.split('class="post"')[1:]
    for b in bl:
        g = lambda r: (re.search(r, b, re.S).group(1).strip() if re.search(r, b, re.S) else '')
        entries.append(dict(id=int(g(r'detail\.php\?id=(\d+)')), title=html.unescape(g(r'class="title">([^<]*)')),
                            pref=g(r'class="pre">([^<]*)'), ab=g(r'class="abolition">([^<]*)'), thumb=g(r'<img src="([^"]+)"')))
    if len(bl) < 40: break
    time.sleep(0.5)
pref_name = next((e['pref'] for e in entries if e['pref']), str(PREF))
def abolished(e):
    ab = e['ab']
    if '廃止' not in ab or '予定' in ab: return False
    d = iso(ab); return not d or d < TODAY
keep = [e for e in entries if not abolished(e)]
print(f'{pref_name}：清單 {len(entries)} 局，扣掉已廃止 {len(entries) - len(keep)}，要抓 {len(keep)}', file=sys.stderr)

# 2) details + images
old = {}
p = os.path.join(OUT, '%02d.json' % PREF)
if os.path.exists(p): old = {x['id']: x for x in json.load(open(p, encoding='utf8'))}
items, fails = [], []
for n, e in enumerate(keep):
    iid = 'jpf%d' % e['id']
    s = get(f'{H}/enjoy/culture/stamp/fuke/detail.php?id={e["id"]}').decode('utf8', 'replace')
    L = lines(s)
    desc = ' '.join(after(L, '意匠図案説明', 1))
    start = iso(' '.join(after(L, '使用開始日', 1)))
    end = iso(' '.join(after(L, '廃止年月日', 1))) or (iso(e['ab']) if '廃止' in e['ab'] else '')
    if end and end < TODAY: continue
    addr = ''
    if '開設場所' in L:
        i = L.index('開設場所'); addr = ' '.join(x for x in L[i + 1:i + 3] if not x.startswith('※'))
    mail = None
    if '【郵頼送付先】' in L:
        i = L.index('【郵頼送付先】'); seg = L[i + 1:i + 4]
        if seg and re.match(r'〒\d{3}-?\d{4}', seg[0]):
            mail = {'zip': seg[0][1:], 'addr': seg[1] if len(seg) > 1 else '', 'attn': seg[2] if len(seg) > 2 else ''}
    note = ''
    if '備考' in L:
        i = L.index('備考'); j = L.index('郵便局情報') if '郵便局情報' in L else i + 12
        note = ' '.join(L[i + 1:j])[:400]
    f = os.path.join(IMG, '%d.webp' % e['id'])
    if iid in old and os.path.exists(f):
        W, H_, size = old[iid]['mmW'], old[iid]['mmH'], old[iid]['size']
    else:
        raw = get(H + e['thumb'].replace('/./', '/').replace('_thum', '')) if e['thumb'] else b''
        try: webp, ar, outside = ink_webp(raw)
        except Exception: webp = None
        if not webp: fails.append(e['title']); continue
        open(f, 'wb').write(webp)
        round_ = abs(ar - 1) < 0.06 and outside < 0.01
        W, H_ = (36.0, round(36 / ar, 1)) if ar >= 1 else (round(36 * ar, 1), 36.0)
        size = '直徑 36 mm（預設）' if round_ else '%g × %g mm（尺寸估計）' % (W, H_)
    items.append(dict(id=iid, type='mark', country='jp', cat='風景印', name=e['title'], office=e['title'], pref=pref_name,
                      start=start, end=end, desc=desc, addr=addr, mail=mail, note=note, mmW=W, mmH=H_, size=size, sizeKnown=False,
                      src=f'{H}/enjoy/culture/stamp/fuke/detail.php?id={e["id"]}', img='jp/fuke/img/%d.webp' % e['id']))
    if n % 20 == 0: print(n, e['title'], file=sys.stderr)
    time.sleep(0.4)
items.sort(key=lambda x: (0, x['end']) if x['end'] else (1, ''))
items = [x for x in items if x['end']] + sorted([x for x in items if not x['end']], key=lambda x: x['start'], reverse=True)
json.dump(items, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
# remove images no longer used in this prefecture file
used = {x['img'].split('/')[-1] for x in items}
for x in old.values():
    fn = x['img'].split('/')[-1]
    if fn not in used and os.path.exists(os.path.join(IMG, fn)): os.remove(os.path.join(IMG, fn))
# index
ip = os.path.join(OUT, 'index.json')
idx = json.load(open(ip, encoding='utf8')) if os.path.exists(ip) else []
idx = [x for x in idx if x['pref_id'] != PREF] + [dict(pref_id=PREF, pref=pref_name, file='jp/fuke/%02d.json' % PREF, count=len(items),
                                                         ending=sum(1 for x in items if x['end']), updated=TODAY)]
idx.sort(key=lambda x: x['pref_id'])
json.dump(idx, open(ip, 'w', encoding='utf8'), ensure_ascii=False)
print(f'{pref_name}：{len(items)} 枚（廃止予定 {sum(1 for x in items if x["end"])}），失敗 {len(fails)} {"、".join(fails)}')
