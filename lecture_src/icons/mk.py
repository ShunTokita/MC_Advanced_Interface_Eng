import numpy as np
from scipy.spatial import Voronoi
from PIL import Image, ImageDraw, ImageFilter
rng=np.random.default_rng(7)
E=np.array([[0,0,1],[1,0,1],[1,1,1]],float);E/=np.linalg.norm(E,axis=1)[:,None]
def ipf(d):
    d=np.abs(np.array(d,float));d=np.sort(d);x,y,z=d[1],d[0],d[2]   # z>=x>=y
    v=np.array([x,y,z]);w=np.linalg.solve(E.T,v);w=np.clip(w,0,None);w=w/w.max();w=w**0.55
    return tuple(int(c) for c in (w*255))
DIRS=[(0,0,1),(1,0,1),(1,1,1),(1,0,3),(1,1,2),(2,1,3),(0,1,2),(1,1,4),(3,1,4),(2,2,3),(1,0,5),(3,2,5),(1,2,2),(0,1,1)]
def seeds(n,it=40,seed=3):
    r=np.random.default_rng(seed);P=[]
    while len(P)<n:
        p=r.uniform(-1,1,2)
        if p@p<1:P.append(p)
    P=np.array(P)
    G=np.stack(np.meshgrid(np.linspace(-1,1,300),np.linspace(-1,1,300)),-1).reshape(-1,2);G=G[(G**2).sum(1)<1]
    for _ in range(it):
        lab=((G[:,None,:]-P[None])**2).sum(-1).argmin(1)
        P=np.array([G[lab==i].mean(0) if (lab==i).any() else P[i] for i in range(n)])
    return P
def render(S,n,R,gbw,bg,ring,colors_order,seed,hl=True):
    SS=4;W=S*SS;P=seeds(n,seed=seed)
    far=np.array([[9,9],[-9,9],[9,-9],[-9,-9]]);vor=Voronoi(np.vstack([P,far]))
    im=Image.new('RGBA',(W,W),(0,0,0,0));dr=ImageDraw.Draw(im)
    if bg: dr.rectangle([0,0,W,W],fill=bg)
    cx=W/2;rad=R*W
    tf=lambda p:(cx+p[0]*rad,cx+p[1]*rad)
    grains=Image.new('RGBA',(W,W),(0,0,0,0));g=ImageDraw.Draw(grains)
    for i in range(n):
        reg=vor.regions[vor.point_region[i]];poly=[tf(vor.vertices[k]) for k in reg]
        g.polygon(poly,fill=ipf(DIRS[colors_order[i]%len(DIRS)])+(255,),outline=(27,30,34,255),width=int(gbw*W))
    # highlighted boundary: the ridge nearest the centre, drawn white
    if hl:
        best=None
        for (a,b),rv in zip(vor.ridge_points,vor.ridge_vertices):
            if a<n and b<n and -1 not in rv:
                m=vor.vertices[rv].mean(0);d=m@m
                if best is None or d<best[0]:best=(d,rv)
        p1,p2=[tf(vor.vertices[k]) for k in best[1]]
        g.line([p1,p2],fill=(255,255,255,255),width=int(gbw*W*2.2))
    mask=Image.new('L',(W,W),0);ImageDraw.Draw(mask).ellipse([cx-rad,cx-rad,cx+rad,cx+rad],fill=255)
    im.paste(grains,(0,0),Image.composite(grains,Image.new('RGBA',(W,W)),mask).split()[3])
    if ring: ImageDraw.Draw(im).ellipse([cx-rad,cx-rad,cx+rad,cx+rad],outline=ring,width=int(ring_w*W))
    return im.resize((S,S),Image.LANCZOS)
ring_w=0.018
ORD=[0,1,2,3,4,5,6,7,8,9,10,11,12,13]
ink=(27,30,34,255)
big=render(1024,13,0.40,0.010,ink,(240,238,232,255),ORD,seed=5)
big.save('icon-1024.png')
small=render(256,6,0.47,0.035,None,(27,30,34,255),[0,1,2,4,3,5],seed=11)
small.save('fav-256.png')
