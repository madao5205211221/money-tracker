# -*- coding: utf-8 -*-
"""生成葫芦记账的安卓自适应图标 + 传统图标（铺满）。

策略：
  - 自适应图标 (adaptive icon) 由 background + foreground 两层组成。
    Google 规范里 foreground 的安全区只有中心 66x66/108，四周会被系统裁掉。
    为了让画面"铺满"，我们把前景的可见方形放大到接近 100/108，
    并让背景层用同一张图放大填充 —— 这样任何裁切形状下都不会露出纯色边。
  - 传统图标 (ic_launcher.png / ic_launcher_round.png) 直接铺满整张方图 / 圆图。
"""
import os
from PIL import Image, ImageDraw
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'android', 'app', 'src', 'main', 'res')
CACHE = os.path.join(ROOT, 'assets')

# 源图（用户给的星星图标，白底）
SRC = r'C:\Users\lxy\.workbuddy\clipboard-images\clipboard-2026-12-15T06-19-20-428Z-ef5946b8.png'

# 截图自带一圈深色细边框，先裁掉这么多像素
BORDER = 6

# 自适应图标规范
ADAPTIVE_TOTAL = 108   # 规范基准
ADAPTIVE_VISIBLE = 72  # 圆形/方形可见直径
# 前景里有效方形的边长（相对 108）。设为 96 表示画面几乎铺满、
# 只在极端裁切（圆形/水滴）时裁掉最外圈。
FG_CONTENT = 96


def build_master():
    """源图 → 1024x1024 主图（去边框、补成正方形、主体居中）。"""
    im = Image.open(SRC).convert('RGB')
    if BORDER:
        w, h = im.size
        im = im.crop((BORDER, BORDER, w - BORDER, h - BORDER))

    w, h = im.size
    side = max(w, h)

    # 用「非白像素」的包围盒找视觉中心，把主体摆到正方形正中
    gray = np.array(im.convert('L'))
    ys, xs = np.where(gray < 250)
    cx = (xs.min() + xs.max()) / 2 if len(xs) else w / 2
    cy = (ys.min() + ys.max()) / 2 if len(ys) else h / 2

    sq = Image.new('RGB', (side, side), (255, 255, 255))
    ox = int(round(side / 2 - cx))
    oy = int(round(side / 2 - cy))
    sq.paste(im, (ox, oy))
    print('border-cropped:', (w, h), '→ square:', (side, side), 'offset:', (ox, oy))

    master = sq.resize((1024, 1024), Image.LANCZOS)
    master.save(os.path.join(CACHE, 'icon_master.png'))
    return master


# 各密度对应的传统图标尺寸
DENSITIES = {
    'mdpi': 48,
    'hdpi': 72,
    'xhdpi': 96,
    'xxhdpi': 144,
    'xxxhdpi': 192,
}
# 自适应图标各密度总尺寸（108dp 基准）
ADAPTIVE_DENSITIES = {
    'mdpi': 108,
    'hdpi': 162,
    'xhdpi': 216,
    'xxhdpi': 324,
    'xxxhdpi': 432,
}


def main():
    master = build_master()

    for name, size in DENSITIES.items():
        d = os.path.join(RES, 'mipmap-' + name)
        os.makedirs(d, exist_ok=True)

        legacy = master.resize((size, size), Image.LANCZOS)
        legacy.save(os.path.join(d, 'ic_launcher.png'))

        # 圆形版本：铺满整圆
        big = size * 4
        canvas = master.resize((big, big), Image.LANCZOS)
        mask = Image.new('L', (big, big), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
        rnd = Image.new('RGBA', (big, big), (0, 0, 0, 0))
        rnd.paste(canvas, (0, 0), mask)
        rnd = rnd.resize((size, size), Image.LANCZOS)
        rnd.save(os.path.join(d, 'ic_launcher_round.png'))

        # 自适应前景：内容方形铺到 FG_CONTENT/108，中心对齐
        total = ADAPTIVE_DENSITIES[name]
        content = int(round(total * FG_CONTENT / ADAPTIVE_TOTAL))
        fg = Image.new('RGBA', (total, total), (0, 0, 0, 0))
        art = master.resize((content, content), Image.LANCZOS)
        off = (total - content) // 2
        fg.paste(art, (off, off))
        fg.save(os.path.join(d, 'ic_launcher_foreground.png'))
        print(f'{name}: total={total} content={content}')

    # 自适应背景：同一张图放大，确保任何裁切下都不会露纯色边
    bgs = Image.new('RGB', (1024, 1024))
    zoom = master.resize((1147, 1147), Image.LANCZOS)
    bgs.paste(zoom, (-62, -62))
    bgs.save(os.path.join(CACHE, 'icon_background.png'))

    # 启动图（splash）：居中留白
    splash = Image.new('RGB', (2732, 2732), (255, 255, 255))
    s = master.resize((900, 900), Image.LANCZOS)
    splash.paste(s, ((2732 - 900) // 2, (2732 - 900) // 2))
    splash.save(os.path.join(CACHE, 'splash.png'))

    print('done')


if __name__ == '__main__':
    main()
