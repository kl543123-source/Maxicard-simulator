"""Daily: add new Taiwan 臨時郵局／紀念戳 to site/tw/marks.json, drop ones that ended > 30 days ago.
usage: tw_marks.py SITE_DIR WORK_DIR TODAY(YYYY-MM-DD)
Existing items are kept as they are (sizes fixed by hand stay). New items: size read from the
vertical text on the image with tesseract; if unreadable, 36 mm and sizeKnown=false."""
import sys, os, re, json, html, io, base64, subprocess, datetime
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twsize import text_cut, read_size

SITE, WORK, TODAY = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(os.path.join(WORK, 'img'), exist_ok=True)
H = 'https://www.post.gov.tw'
def get(url, out=None):
    r = subprocess.run(['curl', '-sSL', '-m', '60', '--retry', '3', '-A', 'Mozilla/5.0', url], capture_output=True).stdout
    if out: open(out, 'wb').write(r)
    return r
def txt(s):
    t = re.sub(r'<script.*?</script>', '', s, flags=re.S); t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', html.unescape(t))
def b64(im):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=82, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

def proc_mark(f, cut_x):
    im = Image.open(f).convert('RGBA'); a = np.array(im).astype(float)
    rgb = a[..., :3]; al = a[..., 3] / 255
    L = rgb.min(axis=2) * al + 255 * (1 - al)
    ink = L < 200
    if cut_x is not None:
        ink[:, cut_x:] = False; L[:, cut_x:] = 255
    ys, xs = np.where(ink)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    alpha = np.clip((235 - L) * 255 / 170, 0, 255)
    out = np.dstack([rgb, alpha]).astype(np.uint8)[y0:y1, x0:x1]
    o = Image.fromarray(out, 'RGBA'); o.thumbnail((480, 480), Image.LANCZOS)
    arr = np.array(o).astype(float); m = arr[..., 3] > 128
    arr[..., :3] = np.median(arr[..., :3][m], axis=0) if m.any() else 0
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')

today = datetime.date.fromisoformat(TODAY)
d1, d2 = today - datetime.timedelta(days=30), today + datetime.timedelta(days=30)
path = os.path.join(SITE, 'tw', 'marks.json')
marks = json.load(open(path, encoding='utf8'))
have = {m['id'] for m in marks}
lists = {}
for id_ in ('507', '506'):
    url = (f'{H}/post/internet/Philately/index.jsp?ID={id_}&year1={d1.year}&month1={d1.month:02d}&date1={d1.day:02d}'
           f'&year2={d2.year}&month2={d2.month:02d}&date2={d2.day:02d}&PreRowDatas=100&topage=1')
    lists[id_] = get(url).decode('utf-8', 'replace')
if not any('sz_stampmark_dtl' in s for s in lists.values()):
    sys.exit('台灣郵戳清單抓不到（網站可能改版或擋住）')
LISTNAMES = sorted(set(re.findall(r'名稱： (.*?) 設置地點及時間：', txt(lists['507']))), key=len, reverse=True)
links = []
for id_, s in lists.items():
    for sn in re.findall(r'sz_stampmark_dtl\.jsp\?temp_sn=(\d+)&(?:amp;)?ID=' + id_, s):
        if (sn, id_) not in links: links.append((sn, id_))
added, unknown = [], []
def conv(x):
    y, mo, d = map(int, x.split('/')); y = y + 1911 if y < 1911 else y
    return f'{y}-{mo:02d}-{d:02d}'
for sn, id_ in links:
    if 'm' + sn in have: continue
    url = f'{H}/post/internet/Philately/sz_stampmark_dtl.jsp?temp_sn={sn}&ID={id_}'
    s = get(url).decode('utf-8', 'replace'); t = txt(s)
    imgs = list(dict.fromkeys(html.unescape(i) for i in re.findall(r'(?:src|href)="([^"]*stampmark/picture/[^"]+)"', s)))
    imgs = [i for i in imgs if not i.lower().endswith('.pdf')]
    if not imgs: print('沒有戳圖', url); continue
    iu = imgs[0]; iu = H + iu if iu.startswith('/') else iu
    fn = os.path.join(WORK, 'img', f'pm_{sn}' + os.path.splitext(iu)[1].lower()); get(iu, fn)
    try: Image.open(fn).verify()
    except Exception: print('戳圖打不開', url); continue
    m = re.search(r'(?:臨時郵局查詢|紀念郵戳查詢)\s+(.*?)\s+(?:「版權|設置地點)', t); name = m.group(1) if m else '?'
    loc = re.search(r'設置地點\s+(.*?)\s+(?:開始日期|列印)', t); loc = loc.group(1) if loc else ''
    sd = re.search(r'開始日期\s+(\d+/\d+/\d+)', t); ed = re.search(r'結束日期\s+(\d+/\d+/\d+)', t)
    color = re.search(r'蓋用顏色\s+(\S+?)\s+設', t)
    start = conv(sd.group(1)) if sd else ''; end = conv(ed.group(1)) if ed else start
    a = np.array(Image.open(fn).convert('RGBA')).astype(float); al = a[..., 3] / 255
    x = text_cut(a[..., :3].min(axis=2) * al + 255 * (1 - al))
    sz = read_size(Image.open(fn).convert('RGB'), x) if x else None
    o = proc_mark(fn, x)
    if sz:
        p = [float(v) * 10 for v in sz.split('x')]
        mmw = mmh = max(p)
        sztxt = ('直徑 %g cm' % (p[0] / 10)) if len(p) == 1 else sz.replace('x', ' × ') + ' cm'
        known = True
    else:
        mmw = mmh = 36.0; sztxt = '網頁未標示，預設約 3.6 cm'; known = False; unknown.append(name)
    w_, h_ = o.size
    if w_ >= h_: mw = max(mmw, mmh); mh = mw * h_ / w_
    else: mh = max(mmw, mmh); mw = mh * w_ / h_
    for nm in LISTNAMES:
        if name.startswith(nm + ' ') or name == nm: name = nm; break
    name = name.replace('（', '(').replace('）', ')')
    item = {'id': 'm' + sn, 'type': 'mark', 'cat': '臨時郵局' if id_ == '507' else '紀念戳', 'name': name, 'start': start, 'end': end,
            'loc': loc, 'color': color.group(1) if color else '', 'size': sztxt, 'sizeKnown': known,
            'mmW': round(mw, 1), 'mmH': round(mh, 1), 'src': url, 'img': b64(o)}
    if known: item['sizeAuto'] = True   # read by OCR; the monthly check may correct it
    marks.append(item); added.append(f"{name}（{start}，{sztxt}）")
cutoff = (today - datetime.timedelta(days=10)).isoformat()   # can be applied up to 10 days after the last day; older = expired, dropped (user 2026-12-04)
before = len(marks)
marks = [m for m in marks if (m.get('end') or m.get('start') or '9999') >= cutoff]
removed = before - len(marks)
marks.sort(key=lambda m: m.get('start', ''))
json.dump(marks, open(path, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print(f'台灣郵戳：新增 {len(added)}，移除 {removed}，共 {len(marks)}')
for a in added: print('  +', a)
if unknown: print('  尺寸讀不到、先用 36 mm：', '、'.join(unknown))
