#!/usr/bin/env python3
"""冷白平衡：白天图交付前压黄。傍晚冷暖版不跑。
用法: cool_white.py <图...>  输出到同目录 coldwhite/<名>-coldwhite.jpg
"""
import sys, os
from PIL import Image, ImageEnhance

for f in sys.argv[1:]:
    im = Image.open(f).convert("RGB")
    r, g, b = im.split()
    r = r.point(lambda x: min(255, int(x * 0.87)))
    g = g.point(lambda x: min(255, int(x * 0.99)))
    b = b.point(lambda x: min(255, int(x * 1.14 + 4)))
    im = Image.merge("RGB", (r, g, b))
    im = ImageEnhance.Color(im).enhance(0.93)
    im = ImageEnhance.Brightness(im).enhance(1.02)
    d = os.path.join(os.path.dirname(os.path.abspath(f)), "coldwhite")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, os.path.splitext(os.path.basename(f))[0] + "-coldwhite.jpg")
    im.save(out, quality=95)
    print(out)
