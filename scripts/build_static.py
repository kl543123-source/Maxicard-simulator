#!/usr/bin/env python3
"""Build a plain static copy of the site for free hosting (GitHub Pages, Netlify, Cloudflare Pages).
Usage: python3 build_static.py <site dir> <out dir>
- index.html = maxicard.html wrapped as a full HTML document (sharedCrops kept as-is)
- PNG download uses a normal <a download> link (no Claude downloads capability there)
- copies tw/, jp/, meta.json; leaves out src/ and jp-src/ (only needed on Claude)"""
import sys, os, shutil, re
src, out = sys.argv[1], sys.argv[2]
page = open(os.path.join(src, 'maxicard.html'), encoding='utf8').read()
old = "    $('modalImg').src=URL.createObjectURL(blob); $('modal').hidden=false;"
new = ("    const u=URL.createObjectURL(blob);\n"
       "    if(!window.claude){ const a=document.createElement('a'); a.href=u; a.download='maxicard_'+new Date().toISOString().slice(0,10)+'.png'; document.body.appendChild(a); a.click(); setTimeout(()=>{a.remove();URL.revokeObjectURL(u);},4000); toast('已下載'); return; }\n"
       "    $('modalImg').src=u; $('modal').hidden=false;")
assert old in page, 'download fallback line changed; update build_static.py'
page = page.replace(old, new)
head = ('<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        '<style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n</head>\n<body>\n')
html = head + page + '\n</body>\n</html>\n'
if os.path.exists(out): shutil.rmtree(out)
os.makedirs(out)
open(os.path.join(out, 'index.html'), 'w', encoding='utf8').write(html)
for d in ('tw', 'jp'): shutil.copytree(os.path.join(src, d), os.path.join(out, d))
shutil.copy(os.path.join(src, 'meta.json'), out)
shutil.copy(os.path.join(src, 'manual.html'), out)
shutil.copy(os.path.join(src, 'letter.html'), out)
shutil.copytree(os.path.join(src, 'manual'), os.path.join(out, 'manual'))
open(os.path.join(out, '.nojekyll'), 'w').close()
n = len(re.findall(r'"sheetId"', re.search(r'id="sharedCrops">(.*?)</script>', page, re.S).group(1)))
print('built', out, 'shared crops:', n)
