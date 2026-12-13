#!/usr/bin/env python3
"""
Aquarium for Tidbyt (64x32), by Anita Bhatia.
A planted nature tank: two goldfish, three neon-style fish, driftwood, stones,
ribbon grass and red stem plants, a bubble tube, and a hermit crab in the corner.
Each run renders a fresh ~15 s animated WebP with one random surprise
(feeding, eel or cherry shrimp) about a third of the time, and the crab
pops out at a random moment about half the time.

Usage:
  python3 aquarium.py                 # writes aquarium.webp next to this file
  python3 aquarium.py --preview       # also writes aquarium_preview.gif (scaled up)
Needs Pillow:  python3 -m pip install --user pillow
"""
import math, random, os, sys, time
from PIL import Image, ImageDraw

W,H=64,32
def lerp(a,b,t): t=max(0,min(1,t)); return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
# 1 head orange .. 4 pink body, T fins/tail, E eye, h highlight
FISH_A=[
"......TT......",
"T....T44321...",
"TT..443322h1..",
".TTT44332211E.",
"TT..443322111.",
"T....T4432....",
".......T......",
]
FISH_B=[
"......TT......",
".T...T44321...",
".TT.443322h1..",
"..TT44332211E.",
".TT.443322111.",
".T...T4432....",
".......T......",
]
PALETTES=[  # head -> tail gradient, fin colour
    [(255,128,40),(255,112,60),(250,110,100),(245,130,150),(250,175,190)],
    [(255,150,50),(255,125,55),(255,110,80),(240,110,120),(250,170,170)],
    [(250,115,90),(245,120,120),(240,135,160),(235,150,190),(245,195,215)],
    [(255,170,70),(255,140,60),(250,120,90),(245,125,140),(252,190,180)],
    [(255,240,225),(255,160,90),(250,120,90),(240,130,150),(250,200,200)],   # calico-ish
]
def fish_sprite(pal,frame,face_right,dim=1.0):
    g=FISH_A if frame%2==0 else FISH_B
    out=[]
    for y,r in enumerate(g):
        for x,c in enumerate(r):
            col=None
            if c in '1234': col=pal[int(c)-1]
            elif c=='T': col=pal[4]
            elif c=='E': col=(20,20,30)
            elif c=='h': col=(255,235,210)
            if col:
                col=tuple(int(v*dim) for v in col)
                out.append(((x if face_right else 13-x),y,col,c=='T'))
    return out
def draw_sprite(im,pix,ox,oy,fin_alpha=0.6):
    for x,y,c,fin in pix:
        px,py=int(ox+x),int(oy+y)
        if 0<=px<W and 0<=py<H:
            im.putpixel((px,py), lerp(im.getpixel((px,py)),c,fin_alpha) if fin else c)
def flakes_state(f,start):
    r=random.Random(5); out=[]
    for i in range(9):
        x0=r.uniform(14,50); t0=start+i*4; sp=r.uniform(0.18,0.28)
        if f>=t0:
            y=(f-t0)*sp; x=x0+math.sin((f-t0)*0.15+i)*1.2
            if y<24: out.append((x,y,i))
    return out

def sub_y(x): return int(25 + 4*(x/63)**1.2)
WATER_TOP=(92,104,168); WATER_BOT=(36,36,82)
SAND=(176,172,192); SAND_DK=(140,134,162); SAND_LT=(205,202,218)
STONE=(74,58,92); STONE_HI=(118,100,138); STONE_DK=(44,34,58)
WOOD=(92,52,56); WOOD_HI=(140,88,78); WOOD_DK=(56,30,40)
R_DK=(110,36,48); R_MD=(186,66,58); R_LT=(236,112,78); R_HI=(250,160,110)
G_DK=(34,84,52); G_MD=(88,146,58); G_LT=(160,204,82); G_HI=(210,232,128)
def P(im,x,y,c):
    x,y=int(x),int(y)
    if 0<=x<W and 0<=y<H: im.putpixel((x,y),c)
LEAF=[
"...LLH",
".LLMMH",
"LMMMMD",
"DMMDD.",
".DD...",
]
LEAF_SM=[
"..LH",
"LMMH",
"DMD.",
]
LC={'L':G_LT,'H':G_HI,'M':G_MD,'D':G_DK}
def leaf(im,x,y,flip=False,small=False):
    g=LEAF_SM if small else LEAF
    w=len(g[0])
    for yy,r in enumerate(g):
        for xx,c in enumerate(r):
            if c in LC: P(im,x+((w-1-xx) if flip else xx),y+yy,LC[c])
def lance(im,x,y,dirn,n,red=False):
    lt,hi,dk=(R_LT,R_HI,R_DK) if red else (G_LT,G_HI,G_DK)
    for i in range(n):
        P(im,x+dirn*(i+1),y-(i+1)//2,lt if i<n-1 else hi)
        P(im,x+dirn*(i+1),y-(i+1)//2+1,dk)
def stem_plant(im,x,top,f=0,i=0,red=False,red_top=False):
    base=sub_y(x)
    for y in range(top,base):
        sway=int(round(math.sin(f*0.06+i)*(base-y)/(base-top)*0.9))
        k=base-y
        topzone = red or (red_top and k>(base-top)*0.65)
        P(im,x+sway,y,R_DK if topzone else G_DK)
        if k%3==0 and k>2:
            lance(im,x+sway,y,1 if (k//3)%2 else -1,3 if k<(base-top)-2 else 2,red=topzone)
    P(im,x,top-1,R_HI if (red or red_top) else G_HI)
def background():
    rnd=random.Random(21)
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
    for y in range(H): d.line((0,y,63,y),fill=lerp(WATER_TOP,WATER_BOT,(y/31)**1.1))
    # soft back-wall plant silhouettes for depth
    for x in range(0,64):
        h=int(6+5*math.sin(x*0.35)+4*math.sin(x*0.11+1))
        for y in range(sub_y(x)-h,sub_y(x)):
            if (x+y)%2==0 or y>sub_y(x)-h+2: P(im,x,y,lerp(WATER_BOT,(40,70,78),0.55))
    # sand
    for x in range(W):
        for y in range(sub_y(x),H):
            c=SAND if (y-sub_y(x))<2 else lerp(SAND,SAND_DK,0.5)
            r=rnd.random()
            if r<0.10: c=SAND_DK
            elif r<0.16: c=SAND_LT
            P(im,x,y,c)
    for x in range(W): P(im,x,sub_y(x),SAND_LT)
    return im
def hardscape(im):
    d=ImageDraw.Draw(im)
    # driftwood: low sweeping root across the sand, rising at the right end
    for x0,y0,x1,y1,w in [(18,28,44,24,3),(44,24,52,17,2),(30,26,26,21,2),(48,20,55,15,1)]:
        n=max(abs(x1-x0),abs(y1-y0))*2
        for i in range(n+1):
            t=i/n; x=x0+(x1-x0)*t; y=y0+(y1-y0)*t
            for k in range(w):
                P(im,x,y-k,WOOD_HI if k==w-1 else (WOOD_DK if k==0 else WOOD))
    # stone cluster centre-left
    for poly in [[(17,28),(19,21),(24,18),(29,20),(31,28)],[(28,28),(31,23),(35,23),(37,28)],[(9,29),(11,26),(15,26),(16,29)]]:
        d.polygon(poly,fill=STONE)
        d.line(poly[1:3],fill=STONE_HI); d.line(poly[0:2],fill=STONE_HI)
        d.line((poly[0],poly[-1]),fill=STONE_DK)
    # pebbles
    for x,y in [(40,29),(41,29),(57,30),(6,30),(46,30)]: P(im,x,y,STONE)
def plants(im,f):
    # vallisneria ribbons, back left, swaying
    for i,(x,h) in enumerate([(1,20),(3,23),(5,18),(7,21),(9,16),(11,19)]):
        for k in range(h):
            s=math.sin(f*0.08+i*1.1+k*0.18)*(k/h)*2.5
            P(im,x+s,sub_y(x)-1-k,lerp(G_DK,G_MD,k/h) if k<h-3 else G_LT)
    # stem plants, back right
    for i,(x,top,red,rt) in enumerate([(50,8,False,False),(54,5,False,False),(58,9,False,True),(61,12,False,False),
                                       (37,9,True,False),(40,6,True,False),(43,11,True,False),
                                       (17,10,False,True),(12,12,False,False)]):
        stem_plant(im,x,top,f,i,red,rt)
    return
def plants_front(im,f):
    for i,(x,h) in enumerate([(35,14),(36,11),(38,15),(39,12),(41,14),(42,10),(44,13)]):
        for k in range(h):
            sw=math.sin(f*0.08+i*1.3+k*0.2)*(k/h)*2.2
            P(im,x+sw,sub_y(x)-1-k,lerp(G_DK,G_MD,k/h) if k<h-3 else G_LT)
    # anubias-style leaves on the stones and driftwood (focal point)
    for x,y,fl,sm in [(16,15,True,False),(22,13,False,False),(27,15,False,False),(19,18,True,True),(25,18,False,True),(31,19,False,True),
                      (43,18,True,False),(48,15,False,True),(46,20,False,True)]:
        leaf(im,x,y,fl,sm)
    for x0,y0,x1,y1 in [(21,20,19,17),(24,20,25,17),(27,20,29,18),(46,23,45,21)]:
        n=max(abs(x1-x0),abs(y1-y0))
        for i in range(n+1): P(im,x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,G_DK)
    # foreground tufts
    for x,red in [(4,False),(13,True),(38,False),(41,True),(46,False),(33,False),(60,False),(57,False)]:
        for k in range(3):
            P(im,x,sub_y(x)-1-k,(R_MD if k<2 else R_LT) if red else (G_MD if k<2 else G_LT))
        P(im,x+1,sub_y(x)-1,R_DK if red else G_DK); P(im,x-1,sub_y(x)-2,R_LT if red else G_LT)
def bubble_tube(im,f):
    # clear airline tube down the back-left glass, air stone on the sand, rising bubbles
    tx=8
    for y in range(0,sub_y(tx)-1): P(im,tx,y,lerp(im.getpixel((tx,y)),(190,195,230),0.45))
    for x in (tx-1,tx,tx+1): P(im,x,sub_y(tx)-1,(150,150,175))
    r=random.Random(9)
    for b in range(7):
        sp=r.uniform(0.35,0.55); off=r.uniform(0,30)
        y=(sub_y(tx)-2)-((f*sp+off)%(sub_y(tx)-2))
        x=tx+1+math.sin((f+b*7)*0.25)*1.2+(1 if b%2 else 0)
        big=y<10 and b%3==0
        P(im,x,y,(220,230,250))
        if big: P(im,x+1,y,(200,215,245)); P(im,x,y-1,(200,215,245))
def surface(im,f):
    for x in range(W):
        v=math.sin(x*0.5+f*0.15)+math.sin(x*0.21-f*0.08)
        P(im,x,0,lerp(im.getpixel((x,0)),(200,210,245),0.55 if v>1.1 else 0.25))
        if v>1.5: P(im,x,1,lerp(im.getpixel((x,1)),(180,195,240),0.3))
SHRIMP=["..rr.k","rRRRRr",".l.l.."]
def shrimp(im,t):
    # darts across the sand in short hops, left to right
    if t<0 or t>120: return
    hops=[(0,4),(15,14),(35,22),(55,31),(80,40),(100,62)]
    x=hops[0][1]
    for i in range(len(hops)-1):
        (t0,x0),(t1,x1)=hops[i],hops[i+1]
        if t0<=t<t1:
            k=(t-t0)/(t1-t0); x=x0+(x1-x0)*min(1,k*3)   # quick dart, then pause
    y=sub_y(int(x))-3
    for yy,r in enumerate(SHRIMP):
        for xx,c in enumerate(r):
            col={'r':(220,60,60),'R':(240,80,70),'k':(20,16,24),'l':(200,70,70)}.get(c)
            if col: P(im,x+xx,y+yy,col)
def eel(im,t):
    # slides out to the left from a burrow at the base of the big stone, looks around, slides back
    if t<0 or t>120: return
    if t<25: L=t/25*9
    elif t<90: L=9
    else: L=max(0,9-(t-90)/30*9)
    n=int(L)
    if n<1: return
    bx,by=17,27
    body=(232,226,210); belly=(250,246,236); dk=(60,52,70)
    for k in range(n):
        x=bx-k; y=by+round(math.sin(k*0.9-t*0.2)*0.6*(k/9))
        P(im,x,y,body); P(im,x,y+1,belly); P(im,x,y-1,dk)
        if k%3==1: P(im,x,y,(40,34,50))
        if k%3==2: P(im,x,y,(230,190,80))
    # head at the tip, facing out (left)
    hx=bx-n; hy=by+round(math.sin(n*0.9-t*0.2)*0.6*(n/9))
    look_up = (t//18)%3==1
    P(im,hx,hy,body); P(im,hx,hy-1,dk); P(im,hx-1,hy,body); P(im,hx,hy+1,belly)
    P(im,hx,hy-1 if look_up else hy-1,(240,200,60))   # yellow eye
    if (t//10)%4==2: P(im,hx-1,hy+1,dk)               # opens its mouth now and then
# hermit crab lives near the bottom-right corner
SHELL=["..ab.",".abba","abaab","aabba",".aaa."]
def crab(im,t,start):
    sx,sy=51,sub_y(51)-5
    k=t-start
    peek= 0<=k<70; out=12<=k<58
    if out:
        for i,lx in enumerate((sx-1,sx-2,sx-3)):
            ly=sy+3+((k//3+i)%2)
            P(im,lx,ly,(255,200,170)); P(im,lx-1,ly+1,(255,200,170))
        for px,py in ((sx-4,sy+2),(sx-5,sy+2),(sx-5,sy+1)): P(im,px,py,(255,150,110))
    if peek:
        P(im,sx-1,sy+1,(255,200,170)); P(im,sx-1,sy,(255,200,170)); P(im,sx-2,sy-1,(20,16,24)); P(im,sx,sy-1,(20,16,24)) if out else None
    for y,r in enumerate(SHELL):
        for x,c in enumerate(r):
            if c!='.': P(im,sx+x,sy+y,(236,214,196) if c=='a' else (176,112,98))
class Fish:
    def __init__(s,i):
        r=random.Random(300+i)
        s.px=r.uniform(0,6.28); s.py=r.uniform(0,6.28); s.x=0; s.y=0; s.right=True
        s.pal=[PALETTES[0],PALETTES[2]][i]
        s.cy=[6,14][i]; s.cx=[22,38][i]; s.ax=[14,13][i]; s.ay=[3,3][i]; s.wy=[0.023,0.031][i]
        s.wx=[0.016,0.012][i]
        s.wx2=[0.037,0.029][i]; s.wy2=[0.051,0.043][i]; s.p2=r.uniform(0,6.28)
    def path(s,f):
        def pos(ff):
            x=s.cx+s.ax*math.sin(s.wx*ff+s.px)+5*math.sin(s.wx2*ff+s.p2)
            y=s.cy+s.ay*math.sin(s.wy*ff+s.py)+1.5*math.sin(s.wy2*ff+s.p2*2)
            return x,y
        x,y=pos(f); x2,_=pos(f+1)
        return x,y,x2>=x
class Small:
    def __init__(s,i):
        r=random.Random(700+i)
        s.cx=[26,36,31][i]; s.cy=[4,8,12][i]; s.ax=[14,12,16][i]; s.ay=r.uniform(1,2)
        s.wx=r.uniform(0.02,0.035); s.wy=r.uniform(0.04,0.07); s.p=r.uniform(0,6.28); s.q=r.uniform(0,6.28)
    def pos(s,f):
        x=s.cx+s.ax*math.sin(s.wx*f+s.p)+2*math.sin(f*0.09+s.q); y=s.cy+s.ay*math.sin(s.wy*f+s.q)
        x2=s.cx+s.ax*math.sin(s.wx*(f+1)+s.p)+2*math.sin((f+1)*0.09+s.q)
        return x,y,x2>=x
def small_fish(im,x,y,right):
    silver=(215,225,240); blue=(80,200,255); tail=(170,185,210); eye=(20,20,30)
    pts=[(0,0,tail),(1,0,blue),(2,0,blue),(3,0,blue),(4,0,silver),(0,1,tail),(1,1,silver),(2,1,silver),(3,1,silver),(4,0,silver)]
    for dx,dy,c in pts: P(im,x+(dx if right else 4-dx),y+dy,c)
    P(im,x+(4 if right else 0),y,eye)
FEED_X=44
def frame(f,fish,base,scene=None,t=0,crab_at=40,smalls=()):
    im=base.copy(); plants(im,f)
    hardscape(im); plants_front(im,f)
    if scene=='eel': eel(im,t)
    bubble_tube(im,f); surface(im,f)
    flakes=flakes_state(t,0) if scene=='feed' else []
    w=min(1,t/25) if (scene=='feed' and 0<t<105) else 0
    cy_feed=min(12,4+t*0.12) if scene=='feed' else 0
    for i,s in enumerate(fish):
        x,y,right=s.path(f)
        if w>0:
            side=[fl for fl in flakes if (fl[0]<32)==(i==0)]
            if side:
                fx,fy,_=side[0]
                tx=fx-12 if i==0 else fx+1; ty=fy-3
            else:
                tx,ty=(8,8) if i==0 else (44,10)
            x=x*(1-w)+tx*w; y=y*(1-w)+ty*w; right=(i==0)
        s.x,s.y,s.right=x,y,right
    crab(im,f,crab_at)
    if scene=='shrimp': shrimp(im,t)
    for j,sm in enumerate(smalls):
        x,y,right=sm.pos(f)
        if w>0:
            side=[fl for fl in flakes if (fl[0]<32)==(j==0)]
            fx,fy=(side[-1][0],side[-1][1]) if side else (x,y)
            tx=fx-5+j*2 if j==0 else fx+2+(j-1)*4; ty=fy+3+j
            x=x*(1-w)+tx*w; y=y*(1-w)+ty*w; right=(j==0)
        small_fish(im,x,y,right)
    for i in sorted(range(len(fish)),key=lambda i:fish[i].cy):
        s=fish[i]; draw_sprite(im,fish_sprite(s.pal,f//4+i,s.right),s.x,s.y)
    for fx,fy,_ in flakes:
        P(im,fx,fy,(255,225,140)); P(im,fx+1,fy,(240,170,90))
    # rimless glass edges
    for y in range(H):
        P(im,0,y,lerp(im.getpixel((0,y)),(200,205,240),0.35)); P(im,63,y,lerp(im.getpixel((63,y)),(200,205,240),0.35))
    return im

# ---------------------------------------------------------------------------
# Render one showing
# ---------------------------------------------------------------------------
FRAMES = 110          # ~15 s on screen
FRAME_MS = 140
STEP = 2              # simulation steps per frame

def render(seed=None):
    rnd = random.Random(seed if seed is not None else time.time())
    base = background()
    fish = [Fish(i) for i in range(2)]
    smalls = [Small(i) for i in range(3)]
    f0 = rnd.randint(0, 5000)                      # fish start somewhere new each time
    total = FRAMES * STEP
    scene = None
    if rnd.random() < 0.34:
        scene = rnd.choice(["feed", "eel", "shrimp"])
    scene_len = {"feed": 110, "eel": 120, "shrimp": 125}.get(scene, 0)
    scene_start = rnd.randint(10, max(10, total - scene_len - 10)) if scene else 0
    crab_at = rnd.randint(0, total - 70) if (scene is None and rnd.random() < 0.5) else 99999
    out = []
    for k in range(FRAMES):
        f = f0 + k * STEP
        t = k * STEP - scene_start
        active = scene if (scene and 0 <= t < scene_len) else None
        out.append(frame(f, fish, base, active, t, crab_at=crab_at + f0, smalls=smalls))
    return out

def led(im, S=6):
    big = Image.new("RGB", (W * S, H * S), (0, 0, 0)); d = ImageDraw.Draw(big)
    for y in range(H):
        for x in range(W):
            d.rectangle((x * S, y * S, x * S + S - 2, y * S + S - 2), fill=im.getpixel((x, y)))
    return big

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    frames = render()
    path = os.path.join(here, "aquarium.webp")
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, lossless=True)
    print("wrote", path)
    if "--preview" in sys.argv:
        big = [led(fr) for fr in frames]
        p = os.path.join(here, "aquarium_preview.gif")
        big[0].save(p, save_all=True, append_images=big[1:], duration=FRAME_MS, loop=0)
        print("wrote", p)
