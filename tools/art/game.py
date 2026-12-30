import numpy as np, pickle, os
from PIL import Image, ImageDraw, ImageFont
import dino
W,H,HV=320,200,168
rng=np.random.default_rng(7)
SKINS={'green':None,
 'rust':(['1e0e06','36180a','542810','783c18','a05424','c47236','e09656','f6c086'],['140a06','20100a','321a0e','482614','60341c','7c4626','9a5e36','b87a4c']),
 'blue':(['0c1424','14203a','1e3054','2a4674','3a6098','5280ba','78a4d6','aaccf0'],['080c16','0c1424','121e36','1a2c4c','243c64','32507e','446898','5e84b2'])}
R0=dino.R.copy()
def skin(k):
    dino.R[:]=R0
    if SKINS[k]:
        dino.R[0]=[dino.hx(h) for h in SKINS[k][0]]; dino.R[8]=[dino.hx(h) for h in SKINS[k][1]]
if os.path.exists('spr.pkl'): S=pickle.load(open('spr.pkl','rb'))
else:
    S={}
    for k in SKINS:
        skin(k)
        for a in (0,45,90,135,180):
            for w in range(4): S[k,a,w]=dino.render(a,walk=w*np.pi/2+.6,bob=[0,-1,0,-1][w])
        S[k,'roar',0]=dino.render(0,jaw=.62,arm=1); S[k,'roar',1]=dino.render(20,jaw=.62,arm=1)
        S[k,'hit',0]=dino.render(25,jaw=.62,arm=1.5,elev=2)
    skin('green'); pickle.dump(S,open('spr.pkl','wb'))
# ---- textures (own, procedural)
def noise(n,a): return (rng.random((n,n,1))-.5)*a
def wall():
    t=np.full((64,64,3),(104,92,80),float)+noise(64,22)
    y,x=np.mgrid[:64,:64]
    for bx in(0,32):
        for by in(0,22,44):
            t[by:by+1,bx:bx+32]+=30; t[by+20:by+22,bx:bx+32]-=46; t[by:by+22,bx+30:bx+32]-=40; t[by:by+22,bx:bx+1]+=22
            for cx,cy in((4,4),(26,4),(4,16),(26,16)): t[by+cy,bx+cx]+=50; t[by+cy+1,bx+cx]-=40
    t[56:]=t[56:]*.55
    return t
def strip():
    t=wall(); t[18:44]=(40,36,36)+noise(64,10)[18:44]
    for i in range(4):
        t[22:40,2+i*16:14+i*16]=(196,150,84)+noise(64,26)[22:40,2+i*16:14+i*16]
        t[22:40,2+i*16]=(240,206,140)
    for i in range(16): t[19:21,i*4:i*4+2]=(206,198,180); t[41:43,i*4:i*4+2]=(206,198,180)
    return t   # a strip of film negatives on the wall
def door():
    t=np.full((64,64,3),(70,74,84),float)+noise(64,14)
    t[:,:4]-=30;t[:,60:]-=30;t[:,31:33]-=44;t[::16]-=26;t[1::16]+=22
    t[20:30,22:42]=(170,30,22); t[21:23,23:41]=(236,80,58); return t
def flat(c,g):
    t=np.full((64,64,3),c,float)+noise(64,16)
    t[::g]-=22; t[:,::g]-=22; t[1::g]+=8; return t
TX=[None,wall(),strip(),door()]; FL=flat((84,76,66),32); CE=flat((62,60,62),16)
LA=CE.copy(); LA[16:48,16:48]=(250,226,170)+noise(64,16)[16:48,16:48]
M=["111111111111","1....1111..1","1..........1","2..........2","1..........3","2..........2","1..........1","1....1111..1","111111111111"]
M=np.array([[0 if c=='.' else int(c) for c in r] for r in M]).T   # M[x,y]
LAMPS={(3,4),(6,4),(9,4),(6,2),(6,6)}
F=160.;EYE=41.;CEIL=104.;HZ=80
def lit(d): return np.clip(1.12-np.floor(d/40)*.052,.22,1.05)
def view(px,py,ang,sprites,flash=0):
    img=np.zeros((HV,W,3));z=np.zeros(W);ca,sa=np.cos(ang),np.sin(ang)
    ys=np.arange(HV)
    for c in range(W):
        k=(c+.5-160)/F; dx,dy=ca-k*sa,sa+k*ca
        x,y=px/64,py/64;mx,my=int(x),int(y)
        ddx,ddy=abs(1/(dx or 1e-9)),abs(1/(dy or 1e-9));sx,sy=np.sign(dx),np.sign(dy)
        tx=((mx+1-x) if dx>0 else (x-mx))*ddx;ty=((my+1-y) if dy>0 else (y-my))*ddy
        while True:
            if tx<ty: d=tx;tx+=ddx;mx+=int(sx);side=0
            else: d=ty;ty+=ddy;my+=int(sy);side=1
            if M[mx,my]:break
        D=d*64;z[c]=D;u=int(((y+d*dy) if side==0 else (x+d*dx))%1*64)
        top=HZ-(CEIL-EYE)*F/D;bot=HZ+EYE*F/D
        r=(ys>=top)&(ys<bot);v=((ys[r]+.5-top)/(bot-top)*CEIL)%64
        img[r,c]=TX[M[mx,my]][v.astype(int),u]*lit(D)*(1 if side==0 else .82)
        for q,h,t in((ys>=bot,EYE,FL),(ys<top,CEIL-EYE,CE)):
            yy=ys[q]
            if not len(yy):continue
            dd=h*F/np.abs(yy+.5-HZ);wx=px+dd*dx;wy=py+dd*dy
            i,j=(wy%64).astype(int),(wx%64).astype(int);col=t[i,j]
            L=lit(dd)
            cell=np.array([(int(a//64),int(b//64)) in LAMPS for a,b in zip(wx,wy)])
            if t is CE: col=np.where(cell[:,None],LA[i,j],col);L=np.where(cell,1,L)
            else: L=L+np.where(cell,.22,0)
            img[q,c]=col*L[:,None]
    for (sx_,sy_,im,pale) in sorted(sprites,key=lambda s:-((s[0]-px)**2+(s[1]-py)**2)):
        rx,ry=sx_-px,sy_-py;d=rx*ca+ry*sa;l=-rx*sa+ry*ca
        if d<20:continue
        s=F/d;a=np.asarray(im).astype(float);h,w=a.shape[:2]
        x0=160+l*s-w/2*s;yb=HZ+EYE*s+3*s;y0=yb-h*s
        # soft floor shadow
        for c in range(max(0,int(x0+w*.2*s)),min(W,int(x0+w*.8*s))):
            if d>z[c]:continue
            e=((c-(160+l*s))/(w*.3*s))**2
            if e<1:
                hh=4.5*s*np.sqrt(1-e);cy=HZ+EYE*s; a0,b0=int(max(0,cy-hh)),int(min(HV,cy+hh)); img[a0:b0,c]*=.55
        for c in range(max(0,int(x0)),min(W,int(x0+w*s)+1)):
            if d>z[c]:continue
            u=int((c+.5-x0)/s)
            if not 0<=u<w:continue
            yy=np.arange(max(0,int(y0)),min(HV,int(yb)+1));vv=((yy+.5-y0)/s).astype(int);g=(vv>=0)&(vv<h);yy,vv=yy[g],vv[g]
            m=a[vv,u,3]>0; col=a[vv,u,:3]*min(1.05,lit(d)+.08)
            if pale: 
                gy=col.mean(-1,keepdims=True);col=(gy*.75+col*.25)*(1-pale)+pale*255*np.clip(gy/150+.35,0,1)
            img[yy[m],c]=col[m]
    if flash: img=img+(255-img)*flash*.8+flash*26
    return np.clip(img,0,255)
BF=ImageFont.load_default_imagefont()
def text(im,x,y,s,col,k=1,sh=(16,12,12)):
    w=int(BF.getlength(s));m=Image.new('L',(w,11),0);ImageDraw.Draw(m).text((0,0),s,255,font=BF);m=m.crop(m.getbbox())
    m=m.resize((m.width*k,m.height*k),0);im.paste(sh,(x+k,y+k),m);im.paste(col,(x,y),m)
    if k>1:
        g=Image.new('L',m.size,0);g.paste(m.crop((0,0,m.width,m.height//2)),(0,0));im.paste(tuple(min(255,c+46) for c in col),(x,y),g)
    return m.width
def camera(im,live,dx,dy,flash):
    """camera seen from behind, held low in the middle; own drawing at 4x"""
    q=4;L=Image.new('RGBA',(150*q,92*q),(0,0,0,0));d=ImageDraw.Draw(L)
    rr=lambda b,r,f:d.rounded_rectangle([v*q for v in b],r*q,fill=f)
    el=lambda b,f:d.ellipse([v*q for v in b],fill=f)
    # sleeves + gloves
    for s in(0,1):
        X=(lambda a,b:(a,b)) if s==0 else (lambda a,b:(150-b,150-a))
        a,b=X(0,26);d.polygon([(p*q,y*q) for p,y in ([(0,92),(6,62),(24,58),(34,92)] if s==0 else [(150,92),(144,62),(126,58),(116,92)])],fill=(74,66,44))
        a,b=X(9,30);rr((a,34,b,76),8,(120,78,46))
        a,b=X(11,20) if s==0 else X(20,28);rr((a,36,b,70),4,(146,98,60))
    # flash unit
    rr((57,2,93,24),3,(34,34,38));rr((59,3,91,8),2,(62,62,68));rr((66,24,84,29),1,(24,24,26))
    d.rectangle([61*q,10*q,89*q,20*q],fill=(255,252,230) if flash else (22,22,24))
    el((85,12,88,15),(255,80,40) if not flash else (90,255,120))
    # body
    rr((24,28,126,92),6,(30,30,33));rr((25,28,125,33),4,(78,78,84));rr((28,34,122,92),4,(40,40,44))
    rr((62,24,88,36),3,(44,44,48));rr((67,27,83,34),2,(10,10,12))
    rr((30,24,44,31),2,(96,96,102));rr((106,25,118,31),2,(196,52,36))
    rr((38,38,112,86),2,(12,12,14))
    for y in(44,56,68): el((114,y,120,y+6),(70,70,76))
    # thumbs over the edge
    rr((21,44,35,54),5,(150,102,62));rr((115,74,129,84),5,(150,102,62))
    S_=L.resize((120,74),Image.BOX);a=np.asarray(S_).copy();a[...,3]=(a[...,3]>127)*255
    n=(np.random.default_rng(1).random((74,120,1))-.5)*14;a[...,:3]=np.clip(np.floor((a[...,:3]+n)/10)*10,0,255)
    S_=Image.fromarray(a);S_.paste(live.resize((56,34),Image.BOX),(32,32))
    dd=ImageDraw.Draw(S_);o=(255,122,80)
    for x,y,sx,sy in((46,36,1,1),(73,36,-1,1),(46,61,1,-1),(73,61,-1,-1)): dd.line([(x,y+5*sy),(x,y),(x+5*sx,y)],fill=o)
    im.paste(S_,(108+dx,HV-68+dy),S_)
def hud(im,frames,caught,msg):
    d=ImageDraw.Draw(im);n=(np.random.default_rng(2).random((32,320,1))-.5)*16
    b=np.full((32,320,3),(74,68,64),float)+n;b[0]=(136,126,116);b[1]=(104,96,90);b[-1]=(30,28,28)
    im.paste(Image.fromarray(np.clip(b,0,255).astype(np.uint8)),(0,168))
    for x in(62,116,262): d.line([(x,170),(x,198)],fill=(34,30,30));d.line([(x+1,170),(x+1,198)],fill=(118,108,100))
    text(im,12,170+2,f'{frames:02d}',(214,62,36),2);text(im,14,190,'FRAMES',(198,186,170))
    text(im,70,174,'ISO',(198,186,170));text(im,70,186,'400',(240,170,70)); text(im,92,174,'f/2',(198,186,170));text(im,92,186,'1/60',(240,170,70)) 
    # strip of film with the caught ones
    d.rectangle([120,171,258,197],fill=(22,18,18))
    for i in range(23): d.rectangle([122+i*6,172,124+i*6,173],fill=(170,160,146));d.rectangle([122+i*6,195,124+i*6,196],fill=(170,160,146))
    for i in range(6):
        x=122+i*23;d.rectangle([x,175,x+20,193],fill=(92,62,40) if i>=len(caught) else (212,204,188))
        if i<len(caught):
            t=S[caught[i],0,0].crop((28,8,56,34)).resize((20,18),Image.BOX);t=np.asarray(t).copy();t[...,3]=(t[...,3]>110)*255;t=Image.fromarray(t);im.paste(t,(x,175),t)
    text(im,272,174,'CAUGHT',(198,186,170));text(im,276,186,f'{len(caught)}/12',(240,170,70))
    if msg: text(im,6,5,msg,(255,176,96))
def frame(px,py,ang,sprites,fr,caught,msg='',flash=0,bobx=0,boby=0,tx=160):
    v=view(px,py,ang,sprites,flash);im=Image.new('RGB',(W,H));vi=Image.fromarray(v.astype(np.uint8));im.paste(vi,(0,0))
    camera(im,vi.crop((int(tx)-66,36,int(tx)+66,116)),bobx,boby,flash>.3);hud(im,fr,caught,msg);return im
def spr(k,a,w):
    a%=360;fl=a>180; a2=360-a if fl else a; im=S[k,a2,w]; return im.transpose(Image.FLIP_LEFT_RIGHT) if fl else im
