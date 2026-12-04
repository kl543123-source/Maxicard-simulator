"""Update dates and counts in site/meta.json after the daily run. usage: update_meta.py SITE_DIR TODAY"""
import sys, os, re, json, datetime
SITE, TODAY = sys.argv[1], sys.argv[2]
p = os.path.join(SITE, 'meta.json'); m = json.load(open(p, encoding='utf8'))
t = datetime.date.fromisoformat(TODAY)
tw = json.load(open(os.path.join(SITE, 'tw', 'marks.json'), encoding='utf8'))
jp = json.load(open(os.path.join(SITE, 'jp', 'marks.json'), encoding='utf8'))
lo = (t - datetime.timedelta(days=30)).isoformat()
hi = max([x.get('end') or x.get('start') or TODAY for x in tw] + [TODAY])
m['tw'] = re.sub(r'郵戳收錄 \S+ 至 \S+ 的', f'郵戳收錄 {lo} 至 {hi} 的', m['tw'])
m['jp'] = re.sub(r'郵寄截止日在 \S+ 以後的 \d+ 個', f'郵寄截止日在 {TODAY} 以後的 {len(jp)} 個', m['jp'])
for k in ('tw', 'jp'): m[k] = re.sub(r'最後更新 [\d-]+', f'最後更新 {TODAY}', m[k])
m['updated'] = TODAY
json.dump(m, open(p, 'w', encoding='utf8'), ensure_ascii=False)
print(m['tw']); print(m['jp'])
