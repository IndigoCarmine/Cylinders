"""Crop docs/listing/icon_512.png to its content, centre it and save a 256 x 256 icon.png."""
import os
import sys

from PIL import Image

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(root, "docs", "listing", "icon_512.png")
dst = os.path.join(root, "docs", "listing", "icon.png")
im = Image.open(src).convert("RGBA")
box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
im = im.crop(box)
side = int(max(im.size) / 0.92)           # 4 % margin on each side
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
canvas.resize((256, 256), Image.LANCZOS).save(dst, optimize=True)
print("WROTE", dst, Image.open(dst).size)
os.remove(src) if "--keep" not in sys.argv else None
