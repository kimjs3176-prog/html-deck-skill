#!/usr/bin/env python3
"""장 그림 폴더 → 한 장짜리 미리보기.  python3 scripts/sheet.py shots/ 미리보기.jpg [열 수]"""
import os, sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
def slide_order(f):
    stem = f[:-4]
    return (0, int(stem)) if stem.isascii() and stem.isdecimal() else (1, f)


fs = sorted((f for f in os.listdir(src) if f.endswith('.png')), key=slide_order)
w, h = 480, 270
rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w + (cols + 1) * 8, rows * h + (rows + 1) * 8), (20, 20, 24))
for k, f in enumerate(fs):
    with Image.open(os.path.join(src, f)) as raw:
        im = raw.convert('RGB').resize((w, h), Image.LANCZOS)
    x, y = 8 + (k % cols) * (w + 8), 8 + (k // cols) * (h + 8)
    sheet.paste(im, (x, y))
    d = ImageDraw.Draw(sheet)      # 밝은 테마에서도 보이게 어두운 바탕 위에 번호
    d.rectangle((x, y, x + 26, y + 18), fill=(20, 20, 24))
    d.text((x + 7, y + 4), f[:-4], fill=(255, 230, 0))
sheet.save(out, quality=88)
print(out)
