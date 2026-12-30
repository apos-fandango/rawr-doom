import numpy as np, pickle, os, math
from PIL import Image, ImageDraw
import game as G, cute
from game import F,HZ,EYE,HV,W,H
rg=np.random.default_rng(11)
def nz(a,h=64,w=64): return (rg.random((h,w,1))-.5)*a
def smooth(w,h,k,seed):
    r=np.random.default_rng(seed).random((h//k,w//k));t=np.zeros((h,w))
    for y in range(h):
        for x in range(w):
            u,v=x/k,y/k;i,j=int(u),int(v);a,b=u-i,v-j;a=a*a*(3-2*a);b=b*b*(3-2*b);g=lambda q,s:r[q%(h//k),s%(w//k)]
            t[y,x]=(g(j,i)*(1-a)+g(j,i+1)*a)*(1-b)+(g(j+1,i)*(1-a)+g(j+1,i+1)*a)*b
    return t
def pilt(fn,w,h,q=4,bg=(0,0,0,0)):
    im=Image.new('RGBA',(w*q,h*q),bg);d=ImageDraw.Draw(im);fn(d,q);a=np.asarray(im.resize((w,h),Image.BOX)).astype(float)
    a[...,3]=(a[...,3]>120)*255;a[...,:3]=np.clip(np.floor((a[...,:3]+nz(14,h,w))/9)*9,0,255);return a
# ---------- JUNGLE
def leafwall(seed,vines=True,ruin=False):
    r=np.random.default_rng(seed)
    def f(d,q):
        d.rectangle([0,0,64*q,128*q],fill=(14,34,20))
        if ruin:
            for y in range(0,128,16):
                for x in range(-16,64,32):
                    o=16 if (y//16)%2 else 0;g=int(r.integers(-12,12));d.rectangle([(x+o)*q,y*q,(x+o+30)*q,(y+14)*q],fill=(112+g,112+g,88+g));d.rectangle([(x+o)*q,y*q,(x+o+30)*q,(y+2)*q],fill=(150+g,150+g,118+g))
        n=150 if ruin else 620
        for i in range(n):
            x=r.random()*64;y=r.random()**(2.2 if ruin else 1)*128;l=4+r.random()*7;a=r.random()*math.pi+.0;t=i/n
            c=(int(18+70*t*r.random()),int(56+110*t),int(26+34*t))
            for ox in(-64,0,64):
                dx,dy=math.cos(a)*l,abs(math.sin(a))*l;nx,ny=-dy*.35,dx*.35
                d.polygon([((x+ox+px)*q,(y+py)*q) for px,py in((0,0),(dx/2+nx,dy/2+ny),(dx,dy),(dx/2-nx,dy/2-ny))],fill=c)
        if vines:
            for k in range(3):
                x=8+k*22;L=50+r.random()*60
                for y in range(int(L)): d.ellipse([(x+2.5*math.sin(y*.17+k)-1)*q,y*q,(x+2.5*math.sin(y*.17+k)+1.2)*q,(y+2)*q],fill=(120,150,60))
                d.ellipse([(x-2)*q,(L-1)*q,(x+4)*q,(L+5)*q],fill=[(240,120,150),(250,200,80),(230,110,70)][k])
    return pilt(f,64,128)[...,:3]
def grass(path):
    t=np.full((64,64,3),(66,112,46),float)+nz(46)+(smooth(64,64,16,4)[...,None]-.5)*50
    if path: m=smooth(64,64,16,9)[...,None];t=np.where(m>.38,np.array((138,104,64))+nz(34),t)
    return t
def sky_jungle():
    t=np.zeros((100,512,3));y=np.arange(100)[:,None]/100
    t[:]=(np.array((92,176,204))*(1-y)+np.array((236,232,176))*y)[:,None]
    c=smooth(512,100,32,5)+.5*smooth(512,96+4,16,6)[:100];t=np.where((c>.92)[...,None],t*.45+np.array((255,252,236))*.55,t)
    for k,(col,b,a) in enumerate([((132,168,120),62,14),((70,128,78),76,12)]):
        hgt=b-a*(smooth(512,32,32,20+k)[3]*1.2+smooth(512,32,8,30+k)[3]*.5)
        t=np.where(np.arange(100)[:,None,None]>hgt[None,:,None],np.array(col)+nz(18,100,512),t)
    return t
def fern(d,q):
    for i,a in enumerate(np.linspace(-1.35,1.35,11)):
        for t in np.linspace(.1,1,16):
            x=32+math.sin(a)*30*t;y=39-math.cos(a)*34*t+16*t*t*abs(a);s=5.4*(1-t)+1.4;c=(34+int(50*t),104+int(80*t)-abs(i-5)*5,44)
            d.ellipse([(x-s)*q,(y-s*.55)*q,(x+s)*q,(y+s*.55)*q],fill=c)
def palm(d,q):
    for y in range(24,150): x=40+9*math.sin((150-y)/62);w=4.4+(y-24)/50;d.rectangle([(x-w)*q,y*q,(x+w)*q,(y+1)*q],fill=(118,84,50) if y%7<5 else (78,54,34));d.rectangle([(x-w)*q,y*q,(x-w*.3)*q,(y+1)*q],fill=(154,114,70) if y%7<5 else (104,74,46))
    for i,a in enumerate(np.linspace(-1.9,1.9,9)):
        for t in np.linspace(0,1,22):
            x=48+math.sin(a)*42*t;y=25-math.cos(a)*22*t+30*t*t;s=6.5*(1-t)+1.5;d.ellipse([(x-s)*q,(y-s*.7)*q,(x+s)*q,(y+s*.7)*q],fill=(40+int(46*t),122+i%2*22+int(30*t),50))
def nest(d,q):
    d.ellipse([2*q,16*q,62*q,38*q],fill=(96,70,40));d.ellipse([8*q,14*q,56*q,30*q],fill=(58,40,26))
    for i,(x,c) in enumerate([(15,(248,226,190)),(37,(196,226,240)),(26,(250,206,214))]):
        y=4 if i<2 else 8;d.ellipse([x*q,y*q,(x+14)*q,(y+19)*q],fill=c);d.ellipse([(x+3)*q,(y+3)*q,(x+7)*q,(y+8)*q],fill=(255,255,250))
        for a,b in((8,12),(4,13),(10,6)): d.ellipse([(x+a)*q,(y+b)*q,(x+a+2.4)*q,(y+b+2.4)*q],fill=tuple(int(v*.72) for v in c))
    for i in range(60): x=rg.random()*58+2;y=25+rg.random()*11;d.line([x*q,y*q,(x+9)*q,(y+rg.random()*6-3)*q],fill=[(150,112,62),(118,86,48),(180,140,84)][i%3],width=q)
# ---------- LAB
def labwall(kind):
    def f(d,q):
        R=lambda a,b,c,e,col:d.rectangle([a*q,b*q,c*q,e*q],fill=col)
        R(0,0,64,128,(206,214,216))
        for y in(0,42,84): R(0,y,64,y+1,(240,246,246));R(0,y+40,64,y+42,(150,162,168))
        R(62,0,64,128,(164,174,180));R(0,96,64,104,(40,168,164));R(0,104,64,106,(24,110,112));R(0,118,64,128,(92,104,112))
        if kind=='tank':
            R(6,28,58,112,(60,74,84));R(10,32,54,108,(20,96,104))
            for y in range(32,108,2): k=(y-32)/76;R(10,y,54,y+2,(int(30+40*k),int(150+60*k),int(150+40*k)))
            d.ellipse([20*q,52*q,44*q,88*q],fill=(248,232,196));d.ellipse([24*q,57*q,31*q,67*q],fill=(255,255,244))
            for x,y,s in((33,60,4),(27,73,5),(37,74,4)): d.ellipse([x*q,y*q,(x+s)*q,(y+s)*q],fill=(230,150,110))
            for x,y in((14,44),(48,54),(16,80),(46,92),(49,38),(15,100)): d.ellipse([x*q,y*q,(x+3)*q,(y+3)*q],fill=(200,250,244))
            R(10,32,13,108,(150,226,222));R(6,24,58,30,(120,134,142))
        if kind=='mon':
            R(6,36,58,86,(44,52,62))
            R(9,39,36,64,(10,40,40));R(39,39,55,50,(16,46,30));R(39,53,55,64,(60,30,20))
            d.line([(9+i)*q if j==0 else (52-(9 if i%9==4 else -5 if i%9==5 else 0))*q for i in range(27) for j in(0,1)],fill=(90,250,170),width=q)
            for i in range(7): R(40+i*2,49-(i*5%8),41+i*2,49,(120,240,120));R(40,54+i*1.4,41+(i*7%12),54.6+i*1.4,(255,170,80))
            for i in range(8): 
                for j in range(3): R(10+i*6,69+j*5,13+i*6,72+j*5,[(230,80,60),(250,200,80),(90,200,220),(200,206,210)][(i*3+j)%4])
        if kind=='door':
            R(4,22,60,128,(110,122,132));R(8,26,31,128,(172,184,190));R(33,26,56,128,(172,184,190));R(12,44,27,66,(70,180,186));R(37,44,52,66,(70,180,186))
            for i in range(-3,9): d.polygon([(x*q,y*q) for x,y in((i*8,98),(i*8+4,98),(i*8-4,108),(i*8-8,108))],fill=(250,190,40)) 
            R(0,0,4,128,(150,160,168));R(60,0,64,128,(150,160,168));R(22,8,42,16,(40,200,120))
    return pilt(f,64,128)[...,:3]
def tiles():
    t=np.zeros((64,64,3));y,x=np.mgrid[:64,:64];t[:]=(200,208,208);t[((x//32+y//32)%2)==1]=(150,196,196);t+=nz(10);t[::32]-=40;t[:,::32]-=40;t[1::32]+=14;return t
def labceil():
    t=np.full((64,64,3),(168,178,184),float)+nz(8);t[::32]-=44;t[:,::32]-=44;return t
def labtable(d,q):
    R=lambda a,b,c,e,col:d.rectangle([a*q,b*q,c*q,e*q],fill=col)
    R(2,24,62,29,(236,242,242));R(2,29,62,31,(140,152,158));R(6,31,10,52,(120,132,140));R(54,31,58,52,(120,132,140));R(14,33,50,48,(176,188,194));R(16,40,48,41,(120,132,140))
    for x,c in((8,(240,90,120)),(16,(250,200,70)),(24,(90,220,140))): R(x,12,x+5,24,(214,236,240));R(x,17,x+5,24,c)
    d.polygon([(a*q,b*q) for a,b in((38,8),(43,8),(43,14),(50,24),(31,24),(38,14))],fill=(214,236,240));d.polygon([(a*q,b*q) for a,b in((36,17),(45,17),(50,24),(31,24))],fill=(150,110,230))
# ---------- CITY
def brick(shop,seed,col,lit_):
    r=np.random.default_rng(seed)
    def f(d,q):
        R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k)
        R(0,0,64,192,tuple(int(c*.6) for c in col))
        for y in range(0,192,6):
            for x in range(-12,64,12): g=r.integers(-9,9);R(x+(6 if y//6%2 else 0),y,x+(6 if y//6%2 else 0)+11,y+5,tuple(int(c+g) for c in col))
        for y in(8,54,96):
            for x in(8,38):
                on=r.random()<lit_;R(x-2,y-2,x+20,y+32,(60,52,62));c=(255,214,122) if on else (46,58,92);R(x,y,x+18,y+29,c)
                if on: R(x,y,x+18,y+8,(255,236,176))
                R(x+8,y,x+10,y+29,(60,52,62));R(x,y+14,x+18,y+16,(60,52,62));R(x-3,y+31,x+21,y+34,(150,140,140))
        if shop:
            R(0,132,64,192,(48,40,54));R(4,152,38,186,(255,220,140));R(42,152,60,192,(96,60,48));R(45,156,57,172,(255,220,140))
            for x,y,c in((8,170,(70,160,110)),(17,166,(200,80,70)),(26,172,(70,110,190))): R(x,y,x+7,186,c);d.ellipse([(x+1)*q,(y+3)*q,(x+6)*q,(y+8)*q],fill=(30,30,36))
            for i in range(8): R(i*8,138,i*8+8,150,[(232,84,60),(248,240,224)][i%2])
        else: R(0,184,64,192,(74,66,72))
    t=pilt(f,64,192)
    if shop:
        im=Image.fromarray(t[...,:3].astype(np.uint8));ImageDraw.Draw(im).rectangle([14,121,50,134],fill=(26,18,34));G.text(im,20,123,'FILM',(255,120,190),1,(90,20,60));t=np.asarray(im).astype(float)
    return t[...,:3]
def road():
    t=np.full((64,64,3),(70,68,80),float)+nz(26)+(smooth(64,64,16,8)[...,None]-.5)*22;return t
def lane(): t=road();t[29:35,8:44]=(232,206,120)+nz(24)[29:35,8:44];return t
def pave(): t=np.full((64,64,3),(128,118,126),float)+nz(16);t[::32]-=40;t[:,::32]-=40;t[1::32]+=14;return t
def sky_city():
    t=np.zeros((100,512,3));y=np.arange(100)/100
    for c in range(3): t[...,c]=np.interp(y,[0,.45,.8,1],[(44,34,86)[c],(142,72,132)[c],(248,150,110)[c],(255,206,140)[c]])[:,None]
    r=np.random.default_rng(3)
    for i in range(70): t[int(r.random()*45),int(r.random()*512)]=(250,240,255)
    for col,b,s in(((104,62,110),62,1),((52,38,76),74,2)):
        x=0
        while x<512:
            w=int(r.integers(12,30));h=int(b-r.integers(0,30));t[h:,x:x+w]=col
            for yy in range(h+3,97,5):
                for xx in range(x+2,min(511,x+w-2),4):
                    if r.random()<.35*s/2: t[yy:yy+2,xx]=(255,214,130)
            x+=w
    t[12:24,380:392]=np.where(((np.mgrid[:12,:12]-5.5)**2).sum(0)[...,None]<34,(255,246,214),t[12:24,380:392]);return t
def lamp(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k)
    R(22,18,26,126,(56,60,72));R(22,18,23.4,126,(104,110,126));R(18,118,30,128,(56,60,72));R(23,14,44,17,(56,60,72));d.ellipse([33*q,13*q,47*q,25*q],fill=(255,226,140));d.ellipse([36*q,15*q,44*q,22*q],fill=(255,252,226));d.pieslice([31*q,8*q,49*q,24*q],180,360,fill=(72,78,92))
def taxi(d,q):
    P=lambda c,*p:d.polygon([(a*q,b*q) for a,b in p],fill=c)
    P((244,186,44),(4,26),(20,24),(32,9),(70,9),(84,23),(104,26),(108,40),(2,40));P((255,220,110),(4,26),(20,24),(84,23),(104,26),(104,28),(4,28))
    P((70,96,132),(25,23),(34,12),(49,12),(49,23));P((70,96,132),(53,23),(53,12),(68,12),(78,23));P((140,176,206),(30,20),(35,13),(39,13),(33,21))
    for i in range(24): d.rectangle([(6+i*4)*q,(31+i%2*2)*q,(8+i*4)*q,(33+i%2*2)*q],fill=(34,30,34))
    d.rectangle([44*q,4*q,58*q,9*q],fill=(255,246,200))
    for x in(16,80): d.ellipse([x*q,32*q,(x+15)*q,47*q],fill=(28,26,32));d.ellipse([(x+4)*q,36*q,(x+11)*q,43*q],fill=(170,170,180))
    d.ellipse([2*q,28*q,7*q,33*q],fill=(255,250,210));d.ellipse([103*q,28*q,108*q,33*q],fill=(230,60,50))
mk=lambda f,w,h:Image.fromarray(pilt(f,w,h).astype(np.uint8))
def build():
    lc=labceil();lamp_=lc.copy();lamp_[12:52,12:52]=(246,255,255)
    return {
    'jungle':dict(M=["1121111121111","1...........1","2...........2","1...........1","1...........1","1...........3","1...........1","1...........1","2...........2","1...........1","1112111112111"],
      T=[None,leafwall(1),leafwall(2,False,True),leafwall(5,True,True)],H=128,fl=[grass(0),grass(1)],path=lambda x,y:(np.abs(y/64-5.5+.7*np.sin(x/90))<.95),sky=sky_jungle(),fog=(150,184,130),fd=1100,amb=1.12,
      props=[(330,205,mk(palm,96,152)),(560,500,mk(palm,96,152)),(270,430,mk(fern,64,42)),(400,478,mk(fern,64,42)),(470,228,mk(fern,64,42)),(620,250,mk(palm,96,152)),(240,250,mk(fern,64,42)),(420,412,mk(nest,64,40))]),
    'lab':dict(M=["1121311213111","1...........1","1...........1","3...........2","2...........1","1...........4","2...........1","3...........2","1...........1","1...........1","1121311213111"],
      T=[None,labwall('plain'),labwall('tank'),labwall('mon'),labwall('door')],H=112,fl=[tiles(),tiles()],path=lambda x,y:x<0,ce=lc,la=lamp_,fog=(150,176,184),fd=2400,amb=1.0,
      props=[(420,215,mk(labtable,64,52)),(330,470,mk(labtable,64,52)),(560,470,mk(labtable,64,52))]),
    'city':dict(M=["1213121312131","1...........1","1...........1","2...........2","1...........1","1...........1","1...........1","3...........3","1...........1","1...........1","1213121312131"],
      T=[None,brick(0,1,(136,78,72),.5),brick(1,2,(116,92,116),.7),brick(0,3,(96,104,126),.45)],H=176,fl=[road(),lane(),pave()],path=lambda x,y:(np.abs(y/64-5.5)<.5),sky=sky_city(),fog=(150,92,128),fd=1700,amb=.98,
      props=[(300,200,mk(lamp,50,128)),(520,200,mk(lamp,50,128)),(400,500,mk(lamp,50,128)),(640,500,mk(lamp,50,128)),(470,420,mk(taxi,110,48))])}
def view(th,px,py,ang,sprites,flash=0):
    M=np.array([[0 if c=='.' else int(c) for c in r] for r in th['M']]).T;CEIL=th['H'];fog=np.array(th['fog'],float)
    img=np.zeros((HV,W,3));z=np.zeros(W);ca,sa=math.cos(ang),math.sin(ang);ys=np.arange(HV)
    shade=lambda c,d:(c*np.floor(th['amb']*16)/16)*(1-(k:=np.minimum(.75,np.floor(d/60)*60/th['fd'])))+fog*k
    for c in range(W):
        k=(c+.5-160)/F;dx,dy=ca-k*sa,sa+k*ca;x,y=px/64,py/64;mx,my=int(x),int(y);ddx,ddy=abs(1/(dx or 1e-9)),abs(1/(dy or 1e-9));sx,sy=int(np.sign(dx)),int(np.sign(dy))
        tx=((mx+1-x) if dx>0 else (x-mx))*ddx;ty=((my+1-y) if dy>0 else (y-my))*ddy
        while 1:
            if tx<ty:d=tx;tx+=ddx;mx+=sx;side=0
            else:d=ty;ty+=ddy;my+=sy;side=1
            if M[mx,my]:break
        D=d*64;z[c]=D;u=int(((y+d*dy) if side==0 else (x+d*dx))%1*64);T=th['T'][M[mx,my]]
        top=HZ-(CEIL-EYE)*F/D;bot=HZ+EYE*F/D;r=(ys>=top)&(ys<bot);v=((ys[r]+.5-top)/(bot-top)*T.shape[0]).astype(int).clip(0,T.shape[0]-1)
        img[r,c]=shade(T[v,u]*(1 if side==0 else .84),D)
        yy=ys[ys>=bot]
        if len(yy):
            dd=EYE*F/(yy+.5-HZ);wx=px+dd*dx;wy=py+dd*dy;i,j=(wy%64).astype(int),(wx%64).astype(int);col=th['fl'][0][i,j];m=th['path'](wx,wy);col=np.where(m[:,None],th['fl'][1][i,j],col)
            if len(th['fl'])>2: pv=np.abs(wy/64-5.5)>2.5;col=np.where(pv[:,None],th['fl'][2][i,j],col)
            img[yy,c]=shade(col,dd[:,None])
        yy=ys[ys<top]
        if len(yy):
            if 'sky' in th: a=int((ang+math.atan(k))/(2*math.pi)*1024)%512;img[yy,c]=th['sky'][np.minimum(99,(yy*100/HZ).astype(int)),a]
            else:
                dd=(CEIL-EYE)*F/(HZ-yy-.5);wx=px+dd*dx;wy=py+dd*dy;i,j=(wy%64).astype(int),(wx%64).astype(int);la=((wx//64)%3==1)&((wy//64)%2==1)
                img[yy,c]=np.where(la[:,None],th['la'][i,j],shade(th['ce'][i,j],dd[:,None]))
    for sx_,sy_,im,pale,lift in sorted([(a,b,c,0,0) for a,b,c in th['props']]+sprites,key=lambda s:-((s[0]-px)*ca+(s[1]-py)*sa)):
        rx,ry=sx_-px,sy_-py;d=rx*ca+ry*sa;l=-rx*sa+ry*ca
        if d<24:continue
        s=F/d;a=np.asarray(im).astype(float);h,w=a.shape[:2];x0=160+l*s-w/2*s;gy=HZ+EYE*s;yb=gy+(3-lift)*s;y0=yb-h*s;sw=min(w*.3,24)
        for c in range(max(0,int(160+l*s-sw*s)),min(W,int(160+l*s+sw*s)+1)):
            e=((c+.5-(160+l*s))/(sw*s))**2
            if d<=z[c] and e<1: hh=4.5*s*math.sqrt(1-e);img[int(max(0,gy-hh)):int(min(HV,gy+hh)),c]*=.62
        for c in range(max(0,int(x0)),min(W,int(x0+w*s)+1)):
            u=int((c+.5-x0)//s)
            if d>z[c] or not 0<=u<w:continue
            yy=np.arange(max(0,int(y0)),max(0,min(HV,int(yb)+1)));vv=((yy+.5-y0)/s).astype(int);g=(vv>=0)&(vv<h);yy,vv=yy[g],vv[g]
            m=a[vv,u,3]>0;col=shade(a[vv,u,:3],d*.6)
            if pale:gg=col.mean(-1,keepdims=True);col=(gg*.7+col*.3)*(1-pale)+pale*255*np.clip(gg/170+.3,0,1)
            img[yy[m],c]=col[m]
    if flash:img=img+(255-img)*flash*.7+flash*20
    return np.clip(img,0,255)
THUMB={'rex':(24,16,60,46),'trike':(24,24,60,54),'long':(24,6,60,36),'ptero':(24,16,60,46)}
_c={}
def sp(k,c,a,w=None,**st):
    a%=360;fl=a>180;a2=360-a if fl else a;key=(k,c,a2,None if w is None else w%4,tuple(st.items()))
    if key not in _c:_c[key]=cute.render(k,c,a2,walk=None if w is None else (w%4)*math.pi/2+.6,**st)
    return _c[key].transpose(Image.FLIP_LEFT_RIGHT) if fl else _c[key]
def hud(im,frames,caught,msg):
    G.hud(im,frames,[],msg);d=ImageDraw.Draw(im)
    for i,(k,c) in enumerate(caught):
        x=122+i*23;d.rectangle([x,175,x+20,193],fill=(232,226,212));t=np.asarray(sp(k,c,0).crop(THUMB[k]).resize((21,18),Image.BOX)).copy();t[...,3]=(t[...,3]>110)*255;t=Image.fromarray(t);im.paste(t,(x,175),t)
    d.rectangle([264,184,316,198],fill=(74,68,64));G.text(im,276,186,f'{len(caught)}/12',(240,170,70))
def frame(th,px,py,ang,sprites,fr,caught,msg='',flash=0,bx=0,by=0,tx=160):
    v=view(th,px,py,ang,sprites,flash);im=Image.new('RGB',(W,H));vi=Image.fromarray(v.astype(np.uint8));im.paste(vi,(0,0))
    G.camera(im,vi.crop((int(tx)-66,36,int(tx)+66,116)),bx,by,flash);hud(im,fr,caught,msg);return im
