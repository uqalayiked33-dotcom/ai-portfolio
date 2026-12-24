# -*- coding: utf-8 -*-
"""连通域分析：输出暗部符号的包围盒，用于判定简谱符号的垂直层次。"""
from PIL import Image
import numpy as np, sys

Image.MAX_IMAGE_PIXELS = None

def label(mask):
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    cur = 0
    boxes = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        lab[y0, x0] = cur
        miny = maxy = y0; minx = maxx = x0; n = 0
        while stack:
            y, x = stack.pop(); n += 1
            if y < miny: miny = y
            if y > maxy: maxy = y
            if x < minx: minx = x
            if x > maxx: maxx = x
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y+dy, x+dx
                    if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = cur
                        stack.append((yy, xx))
        boxes.append((minx, miny, maxx, maxy, n))
    return boxes

if __name__ == '__main__':
    x0, x1, y0, y1 = map(int, sys.argv[1:5])
    im = Image.open(sys.argv[5] if len(sys.argv) > 5 else 'score_src/page_1.png').convert('L')
    a = np.asarray(im.crop((x0, y0, x1, y1)))
    mask = a < 140
    boxes = label(mask)
    boxes = [b for b in boxes if b[4] >= 6]
    boxes.sort(key=lambda b: (b[0], b[1]))
    print('-- 共 %d 个符号 --' % len(boxes))
    for bx0, by0, bx1, by1, n in boxes:
        print('x=%4d..%4d (w=%3d)  y=%4d..%4d (h=%3d)  px=%5d' % (bx0+x0, bx1+x0, bx1-bx0+1, by0+y0, by1+y0, by1-by0+1, n))
