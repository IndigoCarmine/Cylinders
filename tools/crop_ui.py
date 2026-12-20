"""Crop a screenshot from capture_ui.py to a 16:9 view of the 3D viewport.

python tools/crop_ui.py <screenshot.png> <out.png>
"""
import sys

from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
x, top, w, h = (int(v) for v in open(src + ".box").read().split())
im = Image.open(src)
height = min(h, round(w * 9 / 16))
width = round(height * 16 / 9)
im.crop((x, top, x + width, top + height)).convert("RGB").save(dst, optimize=True)
print("WROTE", dst, (width, height))
