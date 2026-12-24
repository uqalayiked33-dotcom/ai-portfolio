# -*- coding: utf-8 -*-
"""声部平衡校核：分轨每小节 RMS + 相对层次 + 乐句走向。"""
import wave, numpy as np, glob, os, re, sys
SR=44100; PRE=0.10; BAR=2*60.0/112
ORDER=['黑管Ⅰ','黑管Ⅱ','高萨Ⅰ','高萨Ⅱ','中萨Ⅰ','中萨Ⅱ','次萨Ⅰ','次萨Ⅱ',
       '小号Ⅰ','小号Ⅱ','长号Ⅰ','长号Ⅱ','次中音Ⅰ','次中音Ⅱ','上低音','大号',
       '小鼓','大鼓','大镲']
def rms_bars(p):
    with wave.open(p,'rb') as w:
        n,ch=w.getnframes(),w.getnchannels()
        a=np.frombuffer(w.readframes(n),dtype=np.int16).astype(np.float32)/32768.0
    if ch>1: a=a.reshape(-1,ch).mean(axis=1)
    out=[]
    for j in range(4):
        s=int((PRE+j*BAR)*SR); e=int((PRE+(j+1)*BAR)*SR); seg=a[s:e]
        out.append(float(np.sqrt((seg**2).mean())) if len(seg) else 0.0)
    return out
dyn_dir, flat_dir = sys.argv[1], sys.argv[2]
D={}
for f in sorted(glob.glob(os.path.join(dyn_dir,'*_stem_*.wav'))):
    nm=re.sub(r'^.*_stem_|\.wav$','',os.path.basename(f))
    D[nm]=(rms_bars(os.path.join(flat_dir, 'jesus_m1_4_stem_%s.wav' % nm)),
           rms_bars(f))
mix_d = rms_bars(os.path.join(dyn_dir,'MIX.wav')); mix_f = rms_bars(os.path.join(flat_dir,'MIX.wav'))
print('%-8s %-27s %-27s %-27s'%('声部','平铺版 m1..m4','力度版 m1..m4','力度版相对层次(m1)'))
base = D.get('高萨Ⅰ',(None,[1]))[1][0] or 1e-9
for nm in ORDER:
    if nm not in D: continue
    o,n=D[nm]
    rel = ' '.join('%5.2f'%(x/base) for x in n)
    print('%-8s %-27s %-27s %s'%(nm,' '.join('%6.4f'%x for x in o),' '.join('%6.4f'%x for x in n),rel))
print()
print('%-8s %-27s %-27s'%('全混音',' '.join('%6.4f'%x for x in mix_f),' '.join('%6.4f'%x for x in mix_d)))
mo=[x/(mix_f[0] or 1e-9) for x in mix_f]; mn=[x/(mix_d[0] or 1e-9) for x in mix_d]
print('%-8s %-27s %-27s'%('相对m1',' '.join('%6.2f'%x for x in mo),' '.join('%6.2f'%x for x in mn)))
