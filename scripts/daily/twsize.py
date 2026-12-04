"""Find the vertical size text 「(郵戳尺寸:直徑3.6公分)」 at the right edge of a Taiwan postmark image and read it with tesseract.
text_cut(L) -> x where the text strip starts (or None); read_size(img, x) -> '3.6' / '3.6x3.5' / None"""
import re, subprocess, tempfile, os
import numpy as np
from PIL import Image, ImageOps

def text_cut(L):
    ink = L < 200
    cols = ink.sum(axis=0) > 0
    w = len(cols); x = w - 1
    while x > 0 and not cols[x]: x -= 1
    R = x
    gap = 0
    while x > 0 and R - x < 0.15 * w:
        if cols[x]: gap = 0
        else:
            gap += 1
            if gap >= 5: return x + gap
        x -= 1
    return None

def read_size(rgb_img, x):
    strip = rgb_img.crop((x, 0, rgb_img.width, rgb_img.height)).convert('L')
    strip = strip.rotate(90, expand=True)
    strip = strip.resize((strip.width * 3, strip.height * 3), Image.LANCZOS)
    strip = ImageOps.expand(strip, 30, fill=255)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 's.png'); strip.save(p)
        out = subprocess.run(['tesseract', p, '-', '--psm', '7', '-l', 'eng'], capture_output=True, text=True).stdout
    t = out.replace(' ', '').replace('×', 'x').replace('X', 'x').replace(',', '.')
    t = re.sub(r'(?<=\d)[oO]', '0', t)
    m = re.search(r'(\d(?:\.\d)?)x(\d(?:\.\d)?)', t)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        if 1.5 <= a <= 8 and 1.5 <= b <= 8: return '%gx%g' % (a, b)
    m = re.search(r'(\d\.\d)', t)
    if m and 1.5 <= float(m.group(1)) <= 8: return '%g' % float(m.group(1))
    return None
