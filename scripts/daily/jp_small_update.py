"""Daily: refresh Japan 小型印 (site/jp/marks.json) with scripts/jp_small.py + scripts/jp_marks.py.
usage: jp_small_update.py SITE_DIR WORK_DIR TODAY
Keeps the id of items already on the site (same image file), so saved simulations still match."""
import sys, os, json, subprocess, io, base64
from PIL import Image
SITE, WORK, TODAY = sys.argv[1], sys.argv[2], sys.argv[3]
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(WORK, exist_ok=True)
subprocess.run([sys.executable, os.path.join(S, 'jp_small.py'), WORK, TODAY], check=True)
new_path = os.path.join(WORK, 'marks.json')
subprocess.run([sys.executable, os.path.join(S, 'jp_marks.py'), os.path.join(WORK, 'small.json'), new_path], check=True)
new = json.load(open(new_path, encoding='utf8'))
path = os.path.join(SITE, 'jp', 'marks.json')
old = json.load(open(path, encoding='utf8'))
if len(new) < max(5, len(old) // 3):
    sys.exit(f'日本小型印只抓到 {len(new)} 個（原本 {len(old)}），可能是網站改版，這次不更新')
new = [i for i in new if (i.get('deadline') or i.get('end') or '9999') >= TODAY]   # expired (mail deadline passed) are dropped, user 2026-12-04
key = lambda i: i['id'].split('_', 1)[1]   # image file name part
old_by = {key(i): i for i in old}
def recompress(url):
    im = Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1])))
    b = io.BytesIO(); im.save(b, 'WEBP', quality=70, alpha_quality=60, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
out, added = [], []
for i in new:
    o = old_by.get(key(i))
    if o:
        i['id'] = o['id']; i['img'] = o['img']
        for k in ('mmW', 'mmH', 'size', 'sizeKnown'): i[k] = o.get(k, i[k])   # keep hand-adjusted sizes
    else:
        i['img'] = recompress(i['img']); added.append(f"{i['name']}（{i['office']}）")
    out.append(i)
json.dump(out, open(path, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print(f'日本小型印：新增 {len(added)}，移除 {len(set(old_by) - {key(i) for i in out})}，共 {len(out)}')
for a in added: print('  +', a)
