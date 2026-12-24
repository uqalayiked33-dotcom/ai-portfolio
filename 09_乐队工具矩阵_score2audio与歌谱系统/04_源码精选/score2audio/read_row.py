# -*- coding: utf-8 -*-
"""整行符号提取：连通域 -> 分类 -> 数字图样聚类（输出 ASCII 供人工认字）-> 按小节输出。"""
from PIL import Image
import numpy as np, sys, json
Image.MAX_IMAGE_PIXELS = None

def label(mask):
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    cur = 0; boxes = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]: continue
        cur += 1; stack = [(y0, x0)]; lab[y0, x0] = cur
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
                        lab[yy, xx] = cur; stack.append((yy, xx))
        boxes.append(dict(x0=minx, y0=miny, x1=maxx, y1=maxy, n=n))
    return boxes, lab

def norm_patch(mask, box, size=(16, 24)):
    p = mask[box['y0']:box['y1']+1, box['x0']:box['x1']+1].astype(np.uint8)*255
    im = Image.fromarray(p).resize(size, Image.LANCZOS)
    return (np.asarray(im) > 110).astype(np.uint8).reshape(-1)

def ascii_art(vec, w=16, h=24):
    out = []
    for r in range(h):
        out.append(''.join('#' if vec[r*w+c] else '.' for c in range(w)))
    return out

def run(y0, y1, x0, x1, bars, save_prefix=None):
    a = np.asarray(Image.open('score_src/page_1.png').convert('L'))
    sub = a[y0:y1, x0:x1]
    mask = sub < 140
    boxes, lab = label(mask)
    for b in boxes:
        b['x0'] += x0; b['x1'] += x0; b['y0'] += y0; b['y1'] += y0
        b['w'] = b['x1']-b['x0']+1; b['h'] = b['y1']-b['y0']+1
    boxes = [b for b in boxes if b['n'] >= 15]
    digits = [b for b in boxes if 28 <= b['h'] <= 48 and 11 <= b['w'] <= 38 and b['n'] > 180]
    # 聚类
    vecs = [norm_patch(mask, dict(x0=b['x0']-x0, y0=b['y0']-y0, x1=b['x1']-x0, y1=b['y1']-y0)) for b in digits]
    clusters = []
    for i, v in enumerate(vecs):
        placed = False
        for cl in clusters:
            ref = cl['ref']
            inter = int(((v==1)&(ref==1)).sum()); union = int(((v==1)|(ref==1)).sum())
            if union and inter/union > 0.78:
                cl['idx'].append(i); placed = True; break
        if not placed:
            clusters.append(dict(ref=v, idx=[i]))
    print('== 行带 y=%d..%d  共 %d 符号, %d 数字, %d 图样类 ==' % (y0, y1, len(boxes), len(digits), len(clusters)))
    for ci, cl in enumerate(clusters):
        print('--- 图样类 %d  (出现 %d 次) ---' % (ci, len(cl['idx'])))
        for line in ascii_art(cl['ref']):
            print('   ' + line)
    # 给每个数字打类标签（占位 #ci），并输出按小节的布局
    for b, ci in ((digits[i], next(c for c, cl in enumerate(clusters) if i in cl['idx'])) for i in range(len(digits))):
        b['cid'] = ci
    levels = sorted(set(b['y0'] for b in digits))
    print('--- 数字 y0 分布 ---', levels)
    grid = []
    for b in sorted(digits, key=lambda b: b['x0']):
        grid.append((b['x0'], b['cid'], b['y0'], b['h']))
    for g in grid:
        print('digit x=%4d cls=%2d y0=%4d h=%d' % g)
    return

if __name__ == '__main__':
    y0, y1, x0, x1 = map(int, sys.argv[1:5])
    run(y0, y1, x0, x1, None)
