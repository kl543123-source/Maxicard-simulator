"""Daily: add new Japanese 特殊切手 sheets (from 2025-01) to site/jp/stamps-YYYY.json + jp/hi/*.webp.
usage: jp_stamps_update.py SITE_DIR WORK_DIR TODAY
Sheet size = the シート寸法 in info.pdf that matches the image ratio; single sizes from 小切寸法 (jp_cuts.py).
年賀 issues and sheets whose ratio matches no size are skipped and listed for the monthly run."""
import sys, os, json, re, subprocess, io, base64
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import merge_year_files, all_items
from jp_cuts import cuts as get_cuts
SITE, WORK, TODAY = sys.argv[1], sys.argv[2], sys.argv[3]
JP = os.path.join(SITE, 'jp'); H = 'https://www.post.japanpost.jp'
os.makedirs(WORK, exist_ok=True); os.makedirs(os.path.join(JP, 'hi'), exist_ok=True)
def get(url, out):
    r = subprocess.run(['curl', '-sS', '-m', '90', '--retry', '2', '-A', 'Mozilla/5.0', '-o', out, '-w', '%{http_code} %{content_type}', url], capture_output=True, text=True).stdout
    return r.startswith('200') and os.path.exists(out) and os.path.getsize(out) > 1000 and 'html' not in r
lp = os.path.join(WORK, 'stamp.json')
if not get(H + '/enjoy/culture/stamp/archive/json/stamp.json', lp): sys.exit('日本切手清單抓不到')
L = json.load(open(lp, encoding='utf-8-sig'))
have = {re.sub(r'_\d+$', '', x['id'])[2:] for x in all_items(JP)}
def fmt(v): return '%g' % v
def enc(im, q=72):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
items, done, skipped = [], [], []
for x in L:
    m = re.search(r'archive/(\d{4})/(\d{4}_\d+)/', x.get('url', ''))
    if not m or not x.get('date'): continue
    k = x.get('key') or f'{m.group(1)}_{m.group(2)}'; date = x['date'][:10].replace('/', '-')
    if date < '2025-01-01' or k in have: continue
    title = x['title'].replace('　', ' ')
    if '年賀' in title: skipped.append(f'{title}（年賀，圖是單枚）'); continue
    base = H + x['url']
    pdf = os.path.join(WORK, k + '.pdf')
    if not get(H + x['pdf'], pdf): skipped.append(f'{title}（說明書 PDF 抓不到）'); continue
    t = re.sub(r'[ 　]', '', subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, errors='replace').stdout)
    big = [(float(a), float(b)) for a, b in re.findall(r'縦(\d+(?:\.\d)?)\S{0,3}×横(\d+(?:\.\d)?)', t) if max(float(a), float(b)) >= 60]
    sheets = []
    for n in range(1, 9):
        f = os.path.join(WORK, f'{k}__sheet{n}.jpg')
        if not get(base + f'sheet{n}.jpg', f): break
        sheets.append(f)
    if not sheets or not big: skipped.append(f'{title}（沒有全張圖或尺寸）'); continue
    CC = get_cuts(pdf, True)
    new, ok = [], True
    for i, f in enumerate(sheets):
        im = Image.open(f).convert('RGB'); ar = im.height / im.width
        e, Hh, Ww = min((abs((h / w) / ar - 1), h, w) for (h, w) in big + [(w, h) for (h, w) in big])
        if e > 0.02: ok = False; break
        CU = CC.get('all') if 'all' in CC else (CC['high'] if i == 0 else CC['low'])
        sm = [('直徑%s' % fmt(c['w'])) if c['round'] else '%s×%s' % (fmt(c['w']), fmt(c['h'])) for c in CU]
        it = dict(id=f'jp{k}_{i}', type='stamp', country='jp', cat=x['type'] or '特殊切手', name=title, start=date, src=base,
                  variant='全張' if len(sheets) == 1 else f'全張 {i + 1}', mmW=Ww, mmH=Hh, size=f'{fmt(Ww)} × {fmt(Hh)} mm',
                  sizeKnown=e < 0.01, sheet=True, cut=('單枚 ' + '、'.join(sm) + ' mm') if sm else '', cuts=CU, auto=True)
        it['img'] = enc(im.resize((round(Ww * 5), round(Hh * 5)), Image.LANCZOS))
        p = min(12, im.width / Ww)
        im.resize((round(Ww * p), round(Hh * p)), Image.LANCZOS).save(os.path.join(JP, 'hi', f'{it["id"]}.webp'), 'WEBP', quality=80, method=6)
        it['hi'] = f'jp/hi/{it["id"]}.webp'
        new.append(it)
    if not ok:
        for it in new: os.remove(os.path.join(SITE, it['hi']))
        skipped.append(f'{title}（全張比例對不上說明書尺寸）'); continue
    items += new; done.append(f'{title}（{date}，{len(new)} 張全張）')
if items: merge_year_files(JP, items)
print(f'日本切手：新增 {len(done)} 套')
for d in done: print('  +', d)
for s in skipped: print('  略過，留給每月更新：', s)
