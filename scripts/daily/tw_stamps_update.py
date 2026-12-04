"""Daily: add newly issued Taiwan stamps (郵票寶藏) to site/tw/stamps-YYYY.json, automatic cuts only.
usage: tw_stamps_update.py SITE_DIR WORK_DIR TODAY
小全張 are added whole (with 票幅 sizes for the crop dialog); 聯票 are split evenly by build5.py.
Hand-cut singles from 小全張 are left for the monthly run. New items carry auto=true."""
import sys, os, json, subprocess, datetime, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import merge_year_files, all_items
SITE, WORK, TODAY = sys.argv[1], sys.argv[2], sys.argv[3]
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TW = os.path.join(SITE, 'tw')
os.makedirs(WORK, exist_ok=True)
mind = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=60)).isoformat()
subprocess.run([sys.executable, os.path.join(S, 'stamps5.py'), WORK, mind], check=True)
have = {x['cat'] for x in all_items(TW)}
iss = json.load(open(os.path.join(WORK, 'stamps.json'), encoding='utf8'))
new = [r for r in iss if r['code'] not in have and r['date'] <= TODAY]
if not new:
    print('台灣郵票：沒有新發行的'); sys.exit(0)
json.dump(new, open(os.path.join(WORK, 'stamps.json'), 'w', encoding='utf8'), ensure_ascii=False)
out = os.path.join(WORK, 'out')
subprocess.run([sys.executable, os.path.join(S, 'build5.py'), WORK, out], check=True)
subprocess.run([sys.executable, os.path.join(S, 'tw_sheet_cuts.py'), out, os.path.join(WORK, 'cache')], check=True, stdout=subprocess.DEVNULL)
items = []
for p in glob.glob(os.path.join(out, 'stamps-[0-9]*.json')):
    for it in json.load(open(p, encoding='utf8')):
        it['auto'] = True; items.append(it)
merge_year_files(TW, items)
print(f'台灣郵票：新增 {len(new)} 套、{len(items)} 項')
for r in new:
    n = sum(1 for i in items if i['cat'] == r['code'])
    sheet = any(i['cat'] == r['code'] and i.get('variant') == '小全張' for i in items)
    print(f"  + {r['code']} {r['name']}（{r['date']}，{n} 項{'，含小全張，單枚等每月裁切' if sheet else ''}）")
