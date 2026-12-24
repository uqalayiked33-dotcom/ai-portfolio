import numpy as np
from PIL import Image
A = np.array(Image.open('score_src/page_1.png').convert('L'))

def art(y0, y1, x0=215, x1=985, cols=150):
    cw = (x1-x0)/cols; ch = cw*2.0
    rows = int((y1-y0)/ch)
    out=[]
    for r in range(rows):
        line=''
        for c in range(cols):
            ys=int(y0+r*ch); ye=int(ys+ch); xs=int(x0+c*cw); xe=int(xs+cw)
            blk = A[max(0,ys):max(1,ye), xs:max(1,xe)]
            line += '#' if blk.size and blk.min()<150 else '.'
        out.append(f"{int(y0+r*ch):4d}|{line}")
    return '\n'.join(out)

if __name__ == '__main__':
    import sys
    y0,y1 = int(sys.argv[1]), int(sys.argv[2])
    print(art(y0,y1))
