import numpy as np, math
from scipy.spatial import Voronoi
from PIL import Image, ImageDraw, ImageChops
exec(open('mk.py').read().split('def render')[0])   # ipf, seeds, DIRS
def soft(c,k=0.2,g=(128,128,128)):return tuple(int(a*(1-k)+b*k) for a,b in zip(c,g))
def ipf2(d):
    d=np.abs(np.array(d,float));d=np.sort(d);v=np.array([d[1],d[0],d[2]])
    w=np.linalg.solve(E.T,v);w=np.clip(w,0,None);w=w/w.max();w=w**0.8
    return soft(tuple(int(c) for c in w*255))
def render(S,n,R,gbw,bg,ring,dirs,seed,twin_dir,band=0.11,ang=28):
    SS=4;W=S*SS;P=seed
    vor=Voronoi(np.vstack([P,[[9,9],[-9,9],[9,-9],[-9,-9]]]))
    cx=W/2;rad=R*W;tf=lambda p:(cx+p[0]*rad,cx+p[1]*rad)
    im=Image.new('RGBA',(W,W),bg or (0,0,0,0))
    grains=Image.new('RGBA',(W,W),(0,0,0,0));g=ImageDraw.Draw(grains)
    i0=int(np.argmin((P**2).sum(1)))
    polys=[]
    for i in range(n):
        poly=[tf(vor.vertices[k]) for k in vor.regions[vor.point_region[i]]];polys.append(poly)
        g.polygon(poly,fill=ipf2(dirs[i%len(dirs)])+(255,))
    # annealing twin band across the central grain
    gm=Image.new('L',(W,W),0);ImageDraw.Draw(gm).polygon(polys[i0],fill=255)
    a=math.radians(ang);u=(math.cos(a),math.sin(a));nv=(-u[1],u[0]);c0=tf(P[i0]);h=band*rad;L=2*W
    def ln(off):return [(c0[0]+nv[0]*off-u[0]*L,c0[1]+nv[1]*off-u[1]*L),(c0[0]+nv[0]*off+u[0]*L,c0[1]+nv[1]*off+u[1]*L)]
    bm=Image.new('L',(W,W),0);l1,l2=ln(-h),ln(h);ImageDraw.Draw(bm).polygon([l1[0],l1[1],l2[1],l2[0]],fill=255)
    tm=ImageChops.multiply(gm,bm)
    grains.paste(Image.new('RGBA',(W,W),ipf2(twin_dir)+(255,)),(0,0),tm)
    # grain boundaries (dark), then twin boundaries (white)
    for poly in polys:g.line(poly+[poly[0]],fill=(27,30,34,255),width=int(gbw*W),joint='curve')
    lm=Image.new('L',(W,W),0);d=ImageDraw.Draw(lm)
    for l in (l1,l2):d.line(l,fill=255,width=int(gbw*W*1.0))
    grains.paste(Image.new('RGBA',(W,W),(255,255,255,255)),(0,0),ImageChops.multiply(lm,gm))
    mask=Image.new('L',(W,W),0);ImageDraw.Draw(mask).ellipse([cx-rad,cx-rad,cx+rad,cx+rad],fill=255)
    im.paste(grains,(0,0),ImageChops.multiply(mask,grains.split()[3]))
    if ring:ImageDraw.Draw(im).ellipse([cx-rad,cx-rad,cx+rad,cx+rad],outline=ring[0],width=int(ring[1]*W))
    return im.resize((S,S),Image.LANCZOS)

import math
def layout(rings,jit,sd):
    r=np.random.default_rng(sd);P=[[0,0]]
    for (rr,m,ph) in rings:
        for k in range(m):
            a=ph+2*math.pi*k/m;P.append([rr*math.cos(a),rr*math.sin(a)])
    P=np.array(P,float);P[1:]+=r.normal(0,jit,(len(P)-1,2));return P
ink=(27,30,34,255)
BIG=[(1,0,1),(0,0,1),(0,1,2),(1,1,3),(1,2,2),(1,0,3),(2,1,4),(2,2,3),(1,1,1),(1,0,6),(3,1,4),(1,1,1),(1,1,6)]
PB=layout([(0.62,6,0.3),(1.12,6,0.3+math.pi/6)],0.04,1)
big=render(1024,len(PB),0.40,0.012,ink,((233,230,222,255),0.012),BIG,seed=PB,twin_dir=(1,1,1),band=0.14)
big.save('icon-1024.png')
SM=[(1,0,1),(0,0,1),(0,1,2),(1,1,3),(1,2,2),(1,0,3),(2,2,3)]
PS=layout([(0.95,6,0.3)],0.03,2)
small=render(256,len(PS),0.47,0.035,None,(ink,0.03),SM,seed=PS,twin_dir=(1,1,1),band=0.2)
small.save('fav-256.png')
