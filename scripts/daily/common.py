import json, os, glob
def merge_year_files(dirpath, items):
    """Add items to <dir>/stamps-YYYY.json by start year (newest first, existing order kept) and refresh stamps-index.json."""
    by = {}
    for it in items: by.setdefault(it['start'][:4], []).append(it)
    for y, new in by.items():
        p = os.path.join(dirpath, f'stamps-{y}.json')
        L = json.load(open(p, encoding='utf8')) if os.path.exists(p) else []
        L = new + L
        L.sort(key=lambda c: c['start'], reverse=True)
        json.dump(L, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    idx = []
    for p in glob.glob(os.path.join(dirpath, 'stamps-[0-9]*.json')):
        y = os.path.basename(p)[7:11]
        idx.append({'year': y, 'file': f'stamps-{y}.json', 'count': len(json.load(open(p, encoding='utf8'))), 'kb': os.path.getsize(p) // 1024})
    idx.sort(key=lambda e: e['year'], reverse=True)
    json.dump(idx, open(os.path.join(dirpath, 'stamps-index.json'), 'w', encoding='utf8'), ensure_ascii=False)
def all_items(dirpath):
    out = []
    for p in glob.glob(os.path.join(dirpath, 'stamps-[0-9]*.json')): out += json.load(open(p, encoding='utf8'))
    return out
