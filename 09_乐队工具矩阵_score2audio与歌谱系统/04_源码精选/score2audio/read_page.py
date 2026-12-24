# -*- coding: utf-8 -*-
"""全页读取：连通域 -> 分类 -> 全局图样聚类（打印 ASCII 供认字）-> 按小节/声部输出符号序列。"""
from PIL import Image
import numpy as np, sys
Image.MAX_IMAGE_PIXELS = None

ROWS = [('黑管', 285, 530), ('高萨', 588, 785), ('中萨', 838, 1035), ('次萨', 1092, 1262),
        ('小号', 1342, 1568), ('长号', 1692, 1860), ('次中音', 1958, 2112), ('上低音', 2210, 2312),
        ('大号', 2412, 2528), ('小鼓', 2670, 2820), ('大鼓', 2893, 3016), ('大镲', 3069, 3188)]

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
    return boxes

def vec_of(mask, b, size=(16, 24)):
    p = mask[b['y0']:b['y1']+1, b['x0']:b['x1']+1].astype(np.uint8) * 255
    im = Image.fromarray(p).resize(size, Image.LANCZOS)
    return (np.asarray(im) > 110).astype(np.uint8).reshape(-1)

def art(v, w=16, h=24):
    return [''.join('#' if v[r*w+c] else '.' for c in range(w)) for r in range(h)]

def main(x0, x1, show_art=True):
    a = np.asarray(Image.open('score_src/page_1.png').convert('L'))
    allglyphs = []
    for name, y0, y1 in ROWS:
        sub = a[y0:y1, x0:x1]
        m = sub < 140
        for b in label(m):
            if b['n'] < 15: continue
            b = dict(b); b['x0'] += x0; b['x1'] += x0; b['y0'] += y0; b['y1'] += y0
            b['w'] = b['x1']-b['x0']+1; b['h'] = b['y1']-b['y0']+1; b['row'] = name
            allglyphs.append(b)
    big = [b for b in allglyphs if 26 <= b['h'] <= 50 and 8 <= b['w'] <= 42]
    crops = {}
    for name, y0, y1 in ROWS:
        sub = (a[y0:y1, x0:x1] < 140)
        crops[name] = (sub, y0, x0)
    clusters = []
    for i, b in enumerate(big):
        sub, y0, x0 = crops[b['row']]
        v = vec_of(sub, dict(x0=b['x0']-x0, y0=b['y0']-y0, x1=b['x1']-x0, y1=b['y1']-y0))
        placed = False
        for cl in clusters:
            inter = int(((v == 1) & (cl['ref'] == 1)).sum()); union = int(((v == 1) | (cl['ref'] == 1)).sum())
            if union and inter/union >= 0.72:
                cl['idx'].append(i); placed = True; break
        if not placed:
            clusters.append(dict(ref=v, idx=[i], rep=(b['row'], b['x0'], b['y0'], b['h'], b['w'])))
    cid = {}
    for ci, cl in enumerate(clusters):
        for i in cl['idx']: cid[i] = ci
    if show_art:
        print('==== 图样类共 %d 类 ====' % len(clusters))
        for ci, cl in enumerate(clusters):
            print('--- C%02d  次数=%d  样本=%s x=%d y=%d h=%d w=%d ---' % (ci, len(cl['idx']), cl['rep'][0], cl['rep'][1], cl['rep'][2], cl['rep'][3], cl['rep'][4]))
            for ln in art(cl['ref']):
                print('   ' + ln)
    out = []
    for i, b in enumerate(big):
        out.append((b['row'], int(b['x0']), int(cid[i]), int(b['y0']), int(b['h']), int(b['w'])))
    return out, allglyphs

if __name__ == '__main__':
    x0, x1 = int(sys.argv[1]), int(sys.argv[2])
    out, allg = main(x0, x1, show_art=(len(sys.argv) < 4))
    import json
    with open('glyphs.json', 'w') as f:
        json.dump(dict(big=out, all=[{k: int(v) if hasattr(v,'item') else v for k, v in b.items()} for b in allg]), f)
    print('已保存 glyphs.json; big=%d all=%d' % (len(out), len(allg)))
