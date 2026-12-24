# -*- coding: utf-8 -*-
"""在指定谱表行带内定位小节线（细长竖笔画），输出小节网格。"""
from PIL import Image
import numpy as np, sys
Image.MAX_IMAGE_PIXELS = None

def find_barlines(a, y0, y1, x0=0, x1=None, minh=45, maxw=6, dark=140):
    sub = a[y0:y1, x0:(x1 or a.shape[1])]
    m = sub < dark
    H, W = m.shape
    colsum = m.sum(axis=0)
    cand = colsum >= minh
    out = []
    i = 0
    while i < W:
        if cand[i]:
            j = i
            while j < W and cand[j]:
                j += 1
            w = j - i
            if w <= maxw:
                ys = np.nonzero(m[:, i:j].any(axis=1))[0]
                if ys.size and (ys[-1] - ys[0]) >= minh:
                    out.append((x0 + i, x0 + j, y0 + int(ys[0]), y0 + int(ys[-1])))
            i = j
        else:
            i += 1
    return out

if __name__ == '__main__':
    y0, y1, x0, x1 = map(int, sys.argv[1:5])
    a = np.asarray(Image.open('score_src/page_1.png').convert('L'))
    for b in find_barlines(a, y0, y1, x0, x1):
        print('bar x=%4d..%4d  y=%4d..%4d h=%d' % (b[0], b[1], b[2], b[3], b[3] - b[2]))
