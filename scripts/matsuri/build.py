"""地方祭典：從全國風景印說明找出有提到的祭典，寫成 site/jp/matsuri.json 給節日月曆用。

用法：python scripts/matsuri/build.py site
- 祭典清單與日期規則在 scripts/matsuri/festivals_src.json（人工整理，一次查好；日期固定的記規則，每年自動推算）。
- 每天跟著自動更新跑：重新數每個祭典被幾枚風景印提到、挑推薦搜尋字。不上網。
- 沒有任何風景印提到的祭典不會出現在月曆上（使用者：搜到沒風景印的祭典也沒得做）。
- 最後列出「說明裡像祭典名、但清單還沒收」的字，留給之後人工補進 festivals_src.json。
"""
import sys, os, re, json, glob, collections

SITE = sys.argv[1] if len(sys.argv) > 1 else 'site'
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = json.load(open(os.path.join(HERE, 'festivals_src.json'), encoding='utf8'))

marks = []
for f in sorted(glob.glob(os.path.join(SITE, 'jp', 'fuke', '[0-9][0-9].json'))):
    marks += json.load(open(f, encoding='utf8'))

STOP = set('''背景 遠景 遠望 外枠 風景 特産 特産品 名産 市花 町花 村花 県花 市木 町木 村木 市の花 町の花 無形 無形民俗 文化財 無形文化財 重要
民俗 指定 郷土 郷土芸能 伝統 伝統的 伝統芸能 芸能 当局 局舎 地区 地域 キャラクター デザイン モチーフ 図案 シンボル 中央 様子 絵柄 風景印
重要無形民俗文化財 県指定 市指定 町指定 国指定 天然記念物 史跡 名勝 毎年 開催 祭り まつり 祭礼 大祭 例大祭 行事 奉納 日本 日本三大 三大 有名
中心 代表 題材 使用 配置 イメージ 意匠 由来 所在 歴史 遺産 名所 名産品 重文 生息 外観 開通 車両 外形 光景 毎年行 局前 演出 統一性 様子及
付近 周辺 一つ 一部 近く 全国 象徴 輪郭 左上 右上 左下 右下 上部 下部 現在 江戸時代 明治 大正 昭和 平成 令和 年間 最大 最古 世界 日本一
'''.split())
# things people search for at a festival: floats, shrines, lanterns, flags...
OBJ = ['神輿', 'みこし', '山車', '屋台', '山鉾', '曳山', '提灯', 'ちょうちん', '灯籠', '燈籠', '太鼓', '獅子', '旗', '幟', 'のぼり', '武者', '騎馬',
       '花火', '行列', '神社', '大社', '神宮', '八幡', '天満宮', '寺', '笠', '面', '鬼', '天狗', '龍', '竜', '舟', '船', '馬', '扇', '踊り子', '舞妓']
TOK = re.compile(r'[一-龥々ァ-ヶー]{2,}')
CITY = (re.compile(r'^(?:[^市\s]{1,6}?郡)?([^\s\d０-９]{1,5}?)市(?!市)'), re.compile(r'^(?:[^\s]{1,6}?郡)?([^\s\d０-９]{1,5}?)(?:区|町|村)'))


def city(m):
    a = m.get('addr') or ''
    pf = m.get('pref') or ''
    a = a[a.rfind(pf) + len(pf):] if pf and pf in a else a.split(' ', 1)[-1]
    x = CITY[0].search(a) or CITY[1].search(a)
    return x.group(1) if x and len(x.group(1)) >= 2 else ''


def hits(fe):
    out = []
    for m in marks:
        d = m.get('desc') or ''
        if not any(q in d for q in fe['q']):
            continue
        if fe.get('pref') and m.get('pref') not in fe['pref']:
            continue
        if fe.get('addr') and not any(a in (m.get('addr') or '') for a in fe['addr']):
            continue
        out.append(m)
    return out


def keywords(fe, ms):
    own = fe['q'] + [fe['name']]
    skip = lambda t: len(t) > 8 or t in STOP or 'キャラ' in t or '文化' in t or any(t in o or o in t for o in own) or t.endswith(('郵便局', '描く', '配す'))
    cnt = collections.Counter()
    for m in ms:
        seen = set()
        for t in TOK.findall(m.get('desc') or ''):
            t = re.sub('及$', '', t)
            if not skip(t) and t not in seen:
                seen.add(t); cnt[t] += 1
    kw = []
    cities = collections.Counter(c for c in map(city, ms) if c)
    for c, _ in cities.most_common(2):
        if not any(c in k or k in c for k in kw): kw.append(c)
    objs = [t for t in cnt if any(o in t for o in OBJ)]
    objs.sort(key=lambda t: (-cnt[t], len(t)))
    for t in objs[:3]:
        if not any(t in k or k in t for k in kw): kw.append(t)
    for t, _ in sorted(cnt.items(), key=lambda kv: (-kv[1], len(kv[0]))):
        if len(kw) >= 7: break
        if t not in kw and not any(t in k or k in t for k in kw): kw.append(t)
    return kw[:7]


out, empty, covered = [], [], set()
for fe in SRC:
    ms = hits(fe)
    covered |= {m['id'] for m in ms}
    if not ms:
        empty.append(fe['name']); continue
    out.append({'name': fe['name'], 'pref': fe.get('pref', []), 'when': fe['when'], 'n': len(ms),
                'ids': [m['id'] for m in ms], 'kw': keywords(fe, ms)})

dst = os.path.join(SITE, 'jp', 'matsuri.json')
new = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
old = open(dst, encoding='utf8').read() if os.path.exists(dst) else ''
if new != old:
    open(dst, 'w', encoding='utf8').write(new)
print(f'地方祭典：{len(out)} 個（共 {sum(x["n"] for x in out)} 枚風景印）' + ('，已更新' if new != old else '，沒有變動'))
if empty:
    print('清單裡但目前沒有風景印提到：' + '、'.join(empty))

# festival-looking words not yet in the list (for a person to review later)
SUF = r'(?:祭り?|まつり|祭礼|山笠|だんじり|くんち|花火大会|ねぷた|ねぶた)'
GEN = {'祭', '祭り', 'まつり', '夏祭り', '秋祭り', '春祭り', '大祭', '例祭', '例大祭', '花火大会', '奇祭', '火祭り', '市民祭', '市民祭り'}
pat = re.compile(r'([一-龥ァ-ヶー々]{2,}|[ぁ-ゟ]{3,})' + SUF)
cand = collections.Counter()
for m in marks:
    if m['id'] in covered: continue
    for x in pat.finditer(m.get('desc') or ''):
        w = x.group(0)
        if w not in GEN: cand[w] += 1
top = [f'{w}({n})' for w, n in cand.most_common(25)]
if top:
    print('可能可以補進清單的祭典名：' + '、'.join(top))
