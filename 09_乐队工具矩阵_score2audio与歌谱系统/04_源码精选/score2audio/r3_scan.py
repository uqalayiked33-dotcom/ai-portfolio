# -*- coding: utf-8 -*-
"""全页结构测量：每行谱表的竖直小节线 + 排练号方框。"""
import numpy as np
from PIL import Image
import sys

PAGE = sys.argv[1] if len(sys.argv) > 1 else 'score_src/page_1.png'
im = Image.open(PAGE).convert('L')
a = np.array(im)
H, W = a.shape
dark = a < 128
print('page', PAGE, im.size, '总黑像素', int(dark.sum()))

# 行带（用已知的首行数据外推，或自动找）
ROWS = [('黑管','管乐1',285,530),('高萨','管乐1',588,785),('中萨','管乐1',838,1035),
        ('次萨','管乐1',1092,1262),('小号','管乐2',1343,1568),('长号','管乐2',1692,1860),
        ('次中音','管乐2',1958,2112),('上低音','管乐2',2210,2312),('大号','管乐2',2412,2528),
        ('小鼓','打击',2672,2820),('大鼓','打击',2893,3016),('大镲','打击',3069,3156)]

def vlines(y0, y1, frac=0.72):
    band = dark[y0:y1, :]
    col = band.sum(axis=0) / float(y1 - y0)
    hit = col > frac
    out, s = [], None
    for i, h in enumerate(hit):
        if h and s is None: s = i
        elif not h and s is not None:
            out.append((s + i - 1) // 2); s = None
    if s is not None: out.append((s + len(hit) - 1) // 2)
    return out

allsets = {}
for name, grp, y0, y1 in ROWS:
    vs = [x for x in vlines(y0, y1) if x > 150]
    allsets[name] = vs
    print('%-7s %3d 条: %s' % (name, len(vs), vs))

# 按参考行（高萨）对齐，检查一致性
ref = allsets['高萨']
print('\n=== 以高萨为基准，各行覆盖情况 ===')
for name, vs in allsets.items():
    cov = sum(1 for x in ref if any(abs(x - y) <= 6 for y in vs))
    print('%-7s 命中 %2d/%2d' % (name, cov, len(ref)))

# 排练号方框：找接近正方、边长 50~120 的闭合框
print('\n=== 排练号方框候选 ===')
