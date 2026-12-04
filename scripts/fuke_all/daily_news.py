"""Daily: re-crawl the prefectures named in 風景印新着情報 (new / 廃止予定 / 廃止), only those already in site/jp/fuke/index.json.
usage: daily_news.py SITE_DIR TODAY"""
import sys, os, re, json, html, subprocess
SITE, TODAY = sys.argv[1], sys.argv[2]
idx = json.load(open(os.path.join(SITE, 'jp', 'fuke', 'index.json'), encoding='utf8'))
by = {x['pref']: x['pref_id'] for x in idx}
s = subprocess.run(['curl', '-sS', '-m', '60', '-A', 'Mozilla/5.0', 'https://www.post.japanpost.jp/enjoy/culture/stamp/fuke/index.php'], capture_output=True).stdout.decode('utf8', 'replace')
prefs = sorted({by[p] for p in re.findall(r'class="pre">([^<]+)<', s) if p in by})
if not prefs: print('風景印：新着情報沒有已收錄的縣'); sys.exit(0)
for pid in prefs:
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crawl_pref.py'), SITE, str(pid), TODAY], stderr=subprocess.DEVNULL)
