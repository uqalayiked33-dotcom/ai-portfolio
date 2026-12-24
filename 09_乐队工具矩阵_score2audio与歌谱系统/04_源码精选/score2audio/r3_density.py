# -*- coding: utf-8 -*-
"""全页织体密度扫描：每行 × 每小节的墨量 -> 乐句/织体结构。"""
import numpy as np
from PIL import Image

BARS = [228,445,648,850,970,1188,1380,1605,1777,1977,2182,2387,2559,2722,2946,
        3160,3321,3470,3655,3804,3933,4083,4222,4368,4511,4656,4825]
ROWS = [('黑管',285,530),('高萨',588,785),('中萨',838,1035),('次萨',1092,1262),
        ('小号',1343,1568),('长号',1692,1860),('次中音',1958,2112),
        ('上低音',2210,2312),('大号',2412,2528),
        ('小鼓',2672,2820),('大鼓',2893,3016),('大镲',3069,3156)]

im = Image.open('score_src/page_1.png').convert('L')
a = np.array(im); dark = (a < 128)

M = np.zeros((len(ROWS), len(BARS)-1), dtype=int)
for i,(name,y0,y1) in enumerate(ROWS):
    for j in range(len(BARS)-1):
        x0, x1 = BARS[j]+9, BARS[j+1]-9
        M[i,j] = int(dark[y0:y1, x0:x1].sum())

print('小节区间:')
for j in range(len(BARS)-1):
    print('  m%-2d  x%d-%d  (宽%d)' % (j+1, BARS[j], BARS[j+1], BARS[j+1]-BARS[j]))

print('\n行 × 小节 墨量 (每格 4 字符宽度示意，按行归一化):')
hdr = '        ' + ''.join('%4d' % (j+1) for j in range(len(BARS)-1))
print(hdr)
for i,(name,_,_) in enumerate(ROWS):
    row = M[i]; mx = row.max() or 1
    vis = ''.join('%4s' % ('#'*min(4,int(round(4*v/mx))) or '.') for v in row)
    print('%-7s %s' % (name, vis))

print('\n各小节总墨量（全谱表）:')
tot = M.sum(axis=0); tmx = tot.max()
for j,v in enumerate(tot):
    bar = '#'*int(round(40*v/tmx))
    print('  m%-2d %7d  %s' % (j+1, v, bar))
