# -*- coding: utf-8 -*-
"""按 小节×声部 汇总符号：数字(含上下加点的八度/时值记号)、保持音线、减时梁、休止。"""
import json, sys
LAB = {0:'0',1:'4',2:'2',3:'1',4:'7',5:'6',6:'#',7:'5',8:'f',9:'3',10:'4',11:'X',12:'X'}
BAR = [227,444,647,849,969,1187]
g = json.load(open('glyphs.json'))
big = g['big']; allg = g['all']
rows = ['黑管','高萨','中萨','次萨','小号','长号','次中音','上低音','大号','小鼓','大鼓','大镲']
def cat(b):
    w = b['x1']-b['x0']+1; h = b['y1']-b['y0']+1
    if w <= 6 and h >= 45: return 'BARLINE'
    if 6 <= w <= 14 and 6 <= h <= 14: return 'dot'
    if h <= 6 and w >= 14: return 'bar'
    if 26 <= h <= 50: return 'sym'
    return 'other'
for r in rows:
    digits = [b for b in big if b[0] == r]
    if not digits: continue
    ys = sorted(set(d[3] for d in digits))
    levels = []
    for y in ys:
        if levels and y - levels[-1][-1] <= 12: levels[-1].append(y)
        else: levels.append([y])
    lv = [min(l) for l in levels]
    print('\n########## %s  数字层 y0=%s ##########' % (r, lv))
    for mi in range(4):
        x0, x1 = BAR[mi], BAR[mi+1]
        seg = [b for b in allg if b['row'] == r and x0 < b['x0'] < x1]
        seg.sort(key=lambda b: (b['x0'], b['y0']))
        items = []
        for b in seg:
            c = cat(b)
            if c == 'other': continue
            yc = (b['y0']+b['y1'])//2
            lvl = min(range(len(lv)), key=lambda i: abs(lv[i]+19-yc)) if c == 'sym' else None
            items.append((b['x0'], c, b['y0'], b['y1'], b['x1']-b['x0']+1, lvl))
        txt = []
        for x, c, y0, y1, w, lvl in items:
            if c == 'sym':
                bi = [d for d in digits if d[1] == x and d[3] == y0]
                lab = LAB.get(bi[0][2], '?') if bi else '?'
                txt.append('L%s:%s@%d' % (lvl, lab, x))
            elif c == 'dot':
                txt.append('dot@%d,y%d' % (x, y0))
            elif c == 'bar':
                txt.append('bar@%d-%d,y%d' % (x, x+w-1, y0))
            elif c == 'BARLINE':
                txt.append('|@%d' % x)
        print('  m%d [%d-%d]: %s' % (mi+1, x0, x1, '  '.join(txt)))
