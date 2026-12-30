#!/usr/bin/env python3
"""Builds rawr.wad: all art, the jungle level and the palette. Everything here is original artwork made in code.
Usage: build_wad.py OUT.wad ZDBSP [preview_dir]"""
import sys, os, math, struct, subprocess, io
import numpy as np
from PIL import Image, ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE,'art')); os.chdir(os.path.join(HERE,'art'))
import game as G, themes as T, weapons as WP, cute
OUT,ZD=sys.argv[1],sys.argv[2]; PREV=sys.argv[3] if len(sys.argv)>3 else None
rng=np.random.default_rng(20261230)
art={}                                   # name -> (RGBA array, leftoffset, topoffset)
def add(name,im,lo=0,to=0,crop=False):
    a=np.asarray(im.convert('RGBA') if isinstance(im,Image.Image) else im).astype(np.uint8)
    if a.shape[2]==3: a=np.dstack([a,np.full(a.shape[:2],255,np.uint8)])
    if crop:
        ys,xs=np.where(a[...,3]>127); y0,x0=ys.min(),xs.min(); a=a[y0:ys.max()+1,x0:xs.max()+1]; lo-=x0; to-=y0
    art[name]=(a,int(lo),int(to))
# ---------------------------------------------------------------- dinosaurs
def white(im,k):
    a=np.asarray(im).astype(float).copy(); g=a[...,:3].mean(-1,keepdims=True)
    a[...,:3]=np.clip(a[...,:3]*(1-k)+k*255*np.clip(g/170+.35,0,1),0,255); return Image.fromarray(a.astype(np.uint8))
ROT=[(0,'1'),(45,'2'),(90,'3'),(135,'4'),(180,'5')]; MIR={'2':'8','3':'7','4':'6'}
def dino(lump,kind,col):
    # art angle turns the dinosaur's left side to us; Doom's rotation 2..4 shows the same side
    fr={'A':dict(w=0),'B':dict(w=1),'C':dict(w=2),'D':dict(w=3),'E':dict(jaw=1,arm=1),'F':dict(jaw=1,arm=1.5),'G':dict(jaw=1,arm=.6)}
    for f,st in fr.items():
        st=dict(st); w=st.pop('w',None)
        for a,r in ROT:
            im=T.sp(kind,col,a,w,**st); n=lump+f+r+(f+MIR[r] if r in MIR else ''); add(n,im,42,74,True)
    base=T.sp(kind,col,20,None,jaw=1,arm=1)
    add(lump+'H0',white(base,.95),42,74,True); add(lump+'I0',white(base,.8),42,74,True); add(lump+'J0',white(base,.62),42,74,True)
    # the caught dinosaur turns into a little slide that floats up
    face=T.sp(kind,col,0).crop(T.THUMB[kind])
    for f,s,up in(('K',1.0,30),('L',.8,46),('M',.5,60)):
        S=Image.new('RGBA',(46,42),(244,240,228,255)); d=ImageDraw.Draw(S); d.rectangle([5,5,40,32],fill=(120,190,214,255)); f_=face.resize((36,28),Image.BOX); S.paste(f_,(5,5),f_)
        S=S.resize((int(46*s),int(42*s)),Image.BOX); add(lump+f+'0',S,S.width//2,S.height+up)
dino('DREX','rex','green'); dino('DTRI','trike','sand')
# ---------------------------------------------------------------- scenery and pick-ups
add('PALMA0',T.mk(T.palm,96,152),40,150,True); add('FERNA0',T.mk(T.fern,64,42),32,41,True); add('NESTA0',T.mk(T.nest,64,40),32,38,True)
def canister(d,q):
    d.rounded_rectangle([4*q,5*q,16*q,23*q],2*q,fill=(236,184,40)); d.rectangle([4*q,10*q,16*q,18*q],fill=(200,56,40)); d.rectangle([5*q,5*q,7*q,23*q],fill=(255,226,130))
    d.rectangle([3*q,3*q,17*q,6*q],fill=(60,60,66)); d.rectangle([8*q,0,12*q,3*q],fill=(110,110,118)); d.rectangle([3*q,22*q,17*q,24*q],fill=(60,60,66)); d.rectangle([16*q,8*q,23*q,20*q],fill=(150,88,52))
    for i in range(3): d.rectangle([(17+i*2)*q,9*q,(18+i*2)*q,10*q],fill=(240,220,190)); d.rectangle([(17+i*2)*q,18*q,(18+i*2)*q,19*q],fill=(240,220,190))
def filmbox(d,q):
    d.rectangle([2*q,6*q,34*q,26*q],fill=(236,184,40)); d.polygon([(2*q,6*q),(8*q,1*q),(40*q,1*q),(34*q,6*q)],fill=(255,222,120)); d.polygon([(34*q,6*q),(40*q,1*q),(40*q,21*q),(34*q,26*q)],fill=(176,128,24))
    d.rectangle([2*q,13*q,34*q,20*q],fill=(200,56,40)); d.ellipse([12*q,9*q,24*q,24*q],fill=(250,246,236)); d.ellipse([15*q,12*q,21*q,21*q],fill=(40,40,46))
def battery(w,h):
    def f(d,q):
        d.rounded_rectangle([1*q,4*q,(w-1)*q,(h-1)*q],2*q,fill=(52,56,62)); d.rectangle([(w/2-3)*q,1*q,(w/2+3)*q,4*q],fill=(180,184,190)); d.rectangle([2*q,(h*.42)*q,(w-2)*q,(h-3)*q],fill=(86,196,92)); d.rectangle([2*q,(h*.42)*q,4*q,(h-3)*q],fill=(170,240,160))
        c=w/2; d.polygon([(x*q,y*q) for x,y in((c+2,h*.46),(c-4,h*.72),(c,h*.72),(c-2,h*.92),(c+4,h*.64),(c,h*.64))],fill=(255,250,220))
    return f
def lens(d,q):
    d.ellipse([2*q,12*q,40*q,28*q],fill=(24,24,28)); d.rectangle([4*q,8*q,38*q,20*q],fill=(48,48,54)); d.rectangle([4*q,8*q,9*q,20*q],fill=(86,86,94)); d.rectangle([4*q,13*q,38*q,15*q],fill=(240,166,54))
    d.ellipse([1*q,1*q,41*q,15*q],fill=(30,30,34)); d.ellipse([6*q,3*q,36*q,13*q],fill=(60,70,120)); d.ellipse([11*q,4*q,23*q,9*q],fill=(150,190,240))
def motor(d,q):
    d.rounded_rectangle([2*q,8*q,48*q,26*q],3*q,fill=(44,44,50)); d.rectangle([2*q,8*q,48*q,11*q],fill=(92,92,100)); d.rounded_rectangle([38*q,1*q,49*q,26*q],3*q,fill=(58,58,64)); d.ellipse([40*q,2*q,47*q,7*q],fill=(214,60,40))
    for i in range(6): d.rectangle([(6+i*5)*q,15*q,(8+i*5)*q,23*q],fill=(24,24,28))
for n,f,w,h in(('FILMA0',canister,25,25),('FBOXA0',filmbox,42,28),('BATSA0',battery(12,22),12,22),('BATLA0',battery(22,30),22,30),('LENSA0',lens,43,30),('MOTRA0',motor,51,28)): add(n,T.mk(f,w,h),w//2,h-1)
def boat(d,q):
    d.polygon([(a*q,b*q) for a,b in((2,16),(94,16),(80,40),(16,40))],fill=(150,96,52)); d.polygon([(a*q,b*q) for a,b in((2,16),(94,16),(91,21),(5,21))],fill=(236,226,204)); d.polygon([(a*q,b*q) for a,b in((7,25),(89,25),(86,30),(10,30))],fill=(200,70,50))
    d.polygon([(a*q,b*q) for a,b in((13,35),(83,35),(80,40),(16,40))],fill=(104,62,34)); d.rectangle([20*q,12*q,34*q,16*q],fill=(120,76,42)); d.rectangle([58*q,12*q,72*q,16*q],fill=(120,76,42)); d.line([40*q,15*q,78*q,2*q],fill=(206,166,110),width=2*q); d.ellipse([74*q,0,86*q,6*q],fill=(206,166,110))
add('BOATA0',T.mk(boat,96,42),48,40,True)
# ---------------------------------------------------------------- cameras in the hand (drawn over the view by rd_game.c)
SP=WP.SP; flashon=lambda D:(WP.norm(D),D.r(74,34,96,43,(255,252,230)),D.e(92,35,95,38,(90,255,120)))
for n,im in(('CAMPHON',SP['phone']),('CAMNORM',SP['norm']),('CAMNFLS',WP.canvas(flashon)),('CAMWIDE',SP['wide']),('CAMBRST',SP['burst']),('CAMBRSI',WP.canvas(lambda D:WP.burst(D,False)))): add(n,im)
# ---------------------------------------------------------------- bottom bar
im=Image.new('RGB',(320,200)); G.hud(im,0,[],''); d=ImageDraw.Draw(im); n=(np.random.default_rng(2).random((32,320,1))-.5)*16
plain=np.full((32,320,3),(74,68,64),float)+n; plain=Image.fromarray(np.clip(plain,0,255).astype(np.uint8))
for box in((4,170,60,188),(64,170,115,198),(264,184,316,198)): im.paste(plain.crop((box[0],box[1]-168,box[2],box[3]-168)),box[:2])
G.text(im,67,173,'BATTERY',(198,186,170)); d.rectangle([68,184,110,196],fill=(20,18,18)); d.rectangle([111,187,113,193],fill=(20,18,18)); d.rectangle([69,185,109,195],fill=(44,38,38))
add('STBAR',im.crop((0,168,320,200)))
def glyph(s,col,k,w=None):
    g=Image.new('RGBA',(60,30),(0,0,0,0)); wd=int(G.BF.getlength(s)); m=Image.new('L',(max(1,wd),11),0); ImageDraw.Draw(m).text((0,0),s,255,font=G.BF); m=m.resize((m.width*k,m.height*k),0)
    g.paste((16,12,12,255),(k,k),m); g.paste(col+(255,),(0,0),m)
    if k>1: t=Image.new('L',m.size,0); t.paste(m.crop((0,0,m.width,m.height//2)),(0,0)); g.paste(tuple(min(255,c+46) for c in col)+(255,),(0,0),t)
    return g.crop((0,0,w or wd*k+1,11*k+1))
for i in range(10): add(f'BIGN{i}',glyph(str(i),(214,62,36),2)); add(f'SMLN{i}',glyph(str(i),(240,170,70),1))
add('SMLSLA',glyph('/',(240,170,70),1)); add('SMLPER',glyph('%',(240,170,70),1))
for i in range(33,96):
    g=glyph(chr(i),(255,196,120),1)
    if i==95: g=glyph('_',(255,196,120),1)
    add(f'STCFN{i:03d}',g)
for k,c,nm in(('rex','green','THMREX'),('trike','sand','THMTRI')):
    t=Image.new('RGBA',(21,19),(232,226,212,255)); f=np.asarray(T.sp(k,c,0).crop(T.THUMB[k]).resize((21,18),Image.BOX)).copy(); f[...,3]=(f[...,3]>110)*255; f=Image.fromarray(f); t.paste(f,(0,0),f); add(nm,t)
# ---------------------------------------------------------------- the paper map and its marks
yy_,xx_=np.mgrid[:168,:320]; pap=np.full((168,320,3),(228,206,160),float)+(T.smooth(320,176,16,51)[:168,:,None]-.5)*34+(T.smooth(320,176,8,52)[:168,:,None]-.5)*14+T.nz(9,168,320)
edge=np.minimum(np.minimum(xx_-6,313-xx_),np.minimum(yy_-5,162-yy_))+(T.smooth(320,176,8,53)[:168]-.5)*7; pap-=np.clip(12-edge,0,12)[...,None]*np.array((4.2,5.4,6.4))
for fx in(107,213): pap[:,fx]-=16; pap[:,fx+1]+=10
pap[84]-=12; pap[85]+=8; wood=np.array((58,40,28))+T.nz(12,168,320)+(np.sin(yy_/2.3+T.smooth(320,176,16,54)[:168]*5)*6)[...,None]; pap=np.where((edge<0)[...,None],wood*(1-.35*((edge>-4)[...,None])),pap)
im=Image.fromarray(np.clip(pap,0,255).astype(np.uint8)); tw=int(G.BF.getlength('THE JUNGLE')); m_=Image.new('L',(tw,11),0); ImageDraw.Draw(m_).text((0,0),'THE JUNGLE',255,font=G.BF); im.paste((84,54,32),(160-tw//2,9),m_)
PX={'.':None,'k':(40,28,20),'w':(248,244,232),'g':(64,150,72),'G':(150,220,130),'o':(214,130,50),'O':(255,206,110),'r':(204,60,44),'b':(90,150,190),'y':(240,178,60),'s':(120,116,104),'S':(176,170,146)}
def mark(n,rows): a=np.zeros((len(rows),len(rows[0]),4),np.uint8); [a.__setitem__((y,x),PX[ch]+(255,)) for y,r_ in enumerate(rows) for x,ch in enumerate(r_) if PX[ch]]; return Image.fromarray(a)
foot=['.k...k...k.','kgk.kgk.kgk','kGk.kGk.kGk','kGgkkGkkgGk','.kGgkGkgGk.','..kGgGgGk..','..kgGGGgk..','...kGGGk...','...kgGgk...','....kkk....']
MK={'MKFOOTR':foot,'MKFOOTT':[r_.replace('g','o').replace('G','O') for r_ in foot],'MKSLIDE':['kkkkkkkk','kwwwwwwk','kwbbbbwk','kwbGGbwk','kwgGGgwk','kwwwwwwk','kkkkkkkk'],
 'MKFILM':['.kkkk.','kyyyyk','krrrrk','kyyyyk','.kkkk.'],'MKBATT':['.kk.','kwwk','kGGk','kggk','kggk','kkkk'],'MKLENS':['.kkkkk.','kyyyyyk','kbbwbbk','kbbbbbk','.kkkkk.'],
 'MKBOAT':['......k......','.....kwk.....','.....kwwk....','.....kwwwk...','.....kkkkk...','kkkkkkkkkkkkk','kwwwwwwwwwwwk','.krrrrrrrrrk.','..kkkkkkkkk..'],
 'MKGATE1':['kkkkkkkkkkk','kSSSSSSSSSk','kSSkkkkkSSk','kSkbbwbbkSk','kSkbbbbbkSk','kSkbbbbbkSk','kSSkkkkkSSk','kSSSSSSSSSk','kSSSSSSSSSk','kkkkkkkkkkk'],
 'MKGATE2':['kkkkkkkkkkk','kSSSSSSSSSk','kSkkkkkkkSk','kSkwkwkwkSk','kSkoooookSk','kSkoooookSk','kSkwkwkwkSk','kSkkkkkkkSk','kSSSSSSSSSk','kkkkkkkkkkk'],
 'MKGATEO':['kkkkkkkkkkk','kSkkkkkkkSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kkk.....kkk']}
lx=30
for k_,word in(('MKFOOTR','SEEN'),('MKSLIDE','CAUGHT'),('MKGATE1','GATE'),('MKFILM','FILM'),('MKBATT','BATTERY')):
    i_=mark(k_,MK[k_]); im.paste(i_,(lx,154-i_.height//2),i_); lx+=i_.width+3; tw=int(G.BF.getlength(word)); m_=Image.new('L',(tw,11),0); ImageDraw.Draw(m_).text((0,0),word,255,font=G.BF); im.paste((84,54,32),(lx,149),m_); lx+=tw+7
print('legend ends at',lx); add('MAPPAPER',im)
for k_,v_ in MK.items(): add(k_,mark(k_,v_))
# ---------------------------------------------------------------- walls, floors, sky
two=lambda a,b:np.concatenate([a,b],1)
stone=T.leafwall(8,False,True); inner=stone.copy()
def slab():
    t=np.zeros((128,64,3))
    for y in range(0,128,16):
        o=16 if (y//16)%2 else 0
        for x in range(-32,64,32):
            g=rng.integers(-14,14); a,b=max(0,x+o),max(0,min(64,x+o+32)); t[y:y+16,a:b]=np.array((126,122,98))+g; t[y:y+2,a:b]+=26; t[y+14:y+16,a:b]-=44
            if 0<=x+o<64: t[y:y+16,x+o:x+o+2]-=36
    t+=T.nz(20,128,64); m=T.smooth(64,128,16,77); t=np.where((m>.62)[...,None],t*.55+np.array((40,78,36))*.6,t); return t
TEX={'LEAF':two(T.leafwall(1),T.leafwall(12)),'LEAFR':two(T.leafwall(2,False,True),T.leafwall(5,True,True)),'SLAB':two(slab(),slab())}
def gate(kind):
    t=np.concatenate([slab(),slab()],1)*.82+np.array((14,10,4)); im=Image.fromarray(np.clip(t,0,255).astype(np.uint8)).resize((512,512),0); d=ImageDraw.Draw(im); q=4; gold=(226,170,60); dk=(60,48,30)
    d.rectangle([0,0,511,511],outline=dk,width=20); d.rectangle([62*q,0,66*q,511],fill=(44,36,26)); d.ellipse([28*q,34*q,100*q,106*q],fill=dk); d.ellipse([31*q,37*q,97*q,103*q],fill=(150,140,108)); d.ellipse([31*q,37*q,97*q,103*q],outline=gold,width=3*q)
    if kind=='lens':
        d.ellipse([42*q,48*q,86*q,92*q],fill=(34,34,40)); d.ellipse([47*q,53*q,81*q,87*q],outline=(240,166,54),width=2*q); d.ellipse([52*q,58*q,76*q,82*q],fill=(70,84,150)); d.ellipse([55*q,60*q,65*q,68*q],fill=(190,216,250))
    else:
        d.rectangle([44*q,54*q,84*q,86*q],fill=(34,26,22)); d.rectangle([49*q,60*q,79*q,80*q],fill=(214,130,70))
        for i in range(6): d.rectangle([(46+i*6.4)*q,56*q,(49+i*6.4)*q,58*q],fill=(240,226,200)); d.rectangle([(46+i*6.4)*q,82*q,(49+i*6.4)*q,84*q],fill=(240,226,200))
    for x in(12,116):
        for y in(14,114): d.ellipse([(x-4)*q,(y-4)*q,(x+4)*q,(y+4)*q],fill=gold)
    return np.asarray(im.resize((128,128),Image.BOX)).astype(float)
TEX['GATE1']=gate('lens'); TEX['GATE2']=gate('film')
sk=T.sky_jungle(); f=np.linspace(0,1,64)[None,:,None]; s2=sk[:,100:356].copy(); s2[:,-64:]=s2[:,-64:]*(1-f)+sk[:,36:100]*f; sk=s2   # its end runs into its start
sky=np.zeros((128,256,3)); sky[4:104]=sk; sky[:4]=sk[0]; sky[104:]=sk[-1]; TEX['SKY1']=sky
def flat64(f): return np.clip(f,0,255)
def slabfloor():
    t=np.full((64,64,3),(120,114,92),float)+T.nz(24); t[::32]-=40; t[:,::32]-=40; t[1::32]+=16; m=T.smooth(64,64,16,31); return np.where((m>.66)[...,None],t*.5+np.array((44,84,40))*.55,t)
def water(k):
    p=k*np.pi/2; y,x=np.mgrid[:64,:64]; s=np.sin(x*2*np.pi/32+2*np.sin(y*2*np.pi/64)+p)+np.sin((y*2+x)*2*np.pi/64-p); t=np.full((64,64,3),(44,132,148),float)+s[...,None]*np.array((10,16,14))+T.nz(8); t[s>1.55]=(150,216,214); return t
FLAT={'GRASS':T.grass(0),'DIRT':np.full((64,64,3),(138,104,64),float)+T.nz(34)+(T.smooth(64,64,16,9)[...,None]-.5)*40,'SLABF':slabfloor(),'SAND':np.full((64,64,3),(222,198,146),float)+T.nz(26)+(T.smooth(64,64,16,41)[...,None]-.5)*26,**{f'FWATER{i+1}':water(i) for i in range(4)},'F_SKY1':np.full((64,64,3),(120,180,200),float)}
# ---------------------------------------------------------------- one palette for the level
tiles=[Image.fromarray(np.clip(TEX[k],0,255).astype(np.uint8)) for k in('LEAF','LEAFR','SLAB','GATE1','GATE2','SKY1')]+[Image.fromarray(np.clip(v,0,255).astype(np.uint8)) for k,v in FLAT.items() if k!='F_SKY1']
px=[np.asarray(t).reshape(-1,3) for t in tiles]
grp={'map':'MAPP','d1':'DREX','d2':'DTRI','cam':'CAM','hud':('ST','BIG','SML','THM'),'it':('FILM','FBOX','BAT','LENS','MOTR','NEST','BOAT'),'veg':('PALM','FERN')}
for k,p in grp.items(): px.append(np.concatenate([a[a[...,3]>127][:,:3] for n,(a,_,_) in art.items() if n.startswith(p)]))
smp=np.concatenate([q[rng.integers(0,len(q),m)] for q,m in zip(px,[9000,7000,6000,2500,2500,15000]+[5500]*4+[1500]*(len(tiles)-10)+[5000,17000,14000,8000,9000,9000,9000])])
q=Image.fromarray(smp[:len(smp)//256*256].reshape(-1,256,3).astype(np.uint8)).quantize(246,method=Image.Quantize.MEDIANCUT,kmeans=6,dither=0)
pal=np.array(q.getpalette()[:246*3]).reshape(-1,3); pal=pal[np.argsort(pal@np.array((.3,.59,.11)))]
fixed=np.array([(0,0,0),(255,122,80),(110,236,120),(255,255,255),(86,196,92),(230,170,50),(214,60,40),(12,12,14),(240,238,232)])
PAL=np.zeros((256,3),int); PAL[:9]=fixed; PAL[9:9+len(pal)]=pal
W3=np.array((.55,.77,.45))
def near(rgb):
    rgb=np.asarray(rgb,float).reshape(-1,3); u,inv=np.unique(np.round(rgb).astype(int),axis=0,return_inverse=True); out=np.zeros(len(u),np.uint8); P=PAL[:9+len(pal)]*W3
    for i in range(0,len(u),4096): out[i:i+4096]=(((u[i:i+4096,None]*W3)-P[None])**2).sum(-1).argmin(1)
    return out[inv.ravel()]
index=lambda a:near(np.clip(a[...,:3],0,255)).reshape(a.shape[:2])
def cmaps():
    o=b''; fog=np.array((30,50,38))
    for l in range(32): t=l/31; o+=near(PAL*(1-.90*t)+fog*(.55*t)).tobytes()
    g=PAL@np.array((.3,.59,.11)); o+=near(np.stack([255-g]*3,1)).tobytes(); o+=bytes(256); return o
def playpals():
    P=[PAL]+[PAL+(np.array((226,70,40))-PAL)*k/11 for k in range(1,9)]+[PAL+(np.array((255,255,250))-PAL)*k for k in(.14,.3,.5,.72)]+[PAL+(np.array((120,230,130))-PAL)*.16]
    return b''.join(np.clip(p,0,255).astype(np.uint8).tobytes() for p in P)
def patch(a,lo,to):
    h,w=a.shape[:2]; ix=index(a); op=a[...,3]>127; cols=b''; off=[]; base=8+4*w; memo={}
    for x in range(w):
        c=b''; y=0
        while y<h:
            if not op[y,x]: y+=1; continue
            s=y
            while y<h and op[y,x] and y-s<128: y+=1
            run=ix[s:y,x].tobytes(); c+=bytes([s,len(run),run[0]])+run+bytes([run[-1]])
        c+=b'\xff'
        if c not in memo: memo[c]=len(cols); cols+=c
        off.append(base+memo[c])
    return struct.pack('<4h',w,h,lo,to)+struct.pack(f'<{w}i',*off)+cols
# ---------------------------------------------------------------- the jungle level
# The level has its own dice, so changing a picture never moves a wall or a palm (this is the level as played on Dec 30, 2026).
rng=np.random.default_rng(); rng.bit_generator.state={'bit_generator': 'PCG64', 'state': {'state': 208026945677004449915803405425598666985, 'inc': 207986613836325071356495603179038742605}, 'has_uint32': 0, 'uinteger': 3682208729}
C=64; GW,GH=60,50; g=np.full((GH,GW),'#')
yy,xx=np.mgrid[:GH,:GW]
def blob(cx,cy,rx,ry,ch,only=None):
    m=((xx+.5-cx)/rx)**2+((yy+.5-cy)/ry)**2<1
    if only: m&=np.isin(g,list(only))
    g[m]=ch
def path(pts,r,ch,only=None):
    for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
        for t in np.linspace(0,1,60): blob(x0+(x1-x0)*t,y0+(y1-y0)*t,r,r,ch,only)
# y grows to the north. The way: start glade > ruins (wide lens) > gate A (needs the lens) > valley (motor drive in a nook)
# > nest clearing > courtyard > gate B (needs enough dinosaurs) > beach > the boat
NEED=18
blob(12,6,6,4.4,'.'); path([(12,8),(12,14)],1.9,'.'); blob(13,16,8.5,5.2,'.'); path([(16,7),(21,7)],1.6,'.'); blob(23,6.2,4.4,3.4,'.')          # start, glade, side nook
path([(9,20),(8,24)],1.8,'.'); blob(8,26.5,5.6,5.0,'.'); path([(20,16),(25,16)],1.8,'.')                                                   # pond nook, way to the ruins
path([(38,16),(44,13)],1.9,'.'); blob(45.5,9.5,8,5.6,'.'); path([(47,13),(51,19)],2.0,'.'); blob(51.5,20.5,5.2,4.8,'.'); path([(52,10),(55.5,6)],1.5,'.'); blob(55.8,5.4,2.7,2.9,'.')   # valley
path([(51,24),(47,30)],1.8,'.'); blob(45,31,6.4,4.6,'.'); path([(47,33),(51,39)],1.7,'.'); blob(52,41.5,5.6,5.0,'.')                        # tusk meadow, far nook
path([(42,33),(38,37)],2.0,'.'); blob(35,38.5,8.0,6.0,'.')                                                                                 # nest clearing
blob(9.5,41,7.6,6.0,'s')                                                                                                                   # beach
path([(12,4),(12,10),(13,16),(24,16)],1.05,'p','.'); path([(12,17),(9,20),(8,24)],1.05,'p','.'); path([(12,7),(21,7)],.8,'p','.'); path([(37,16),(44,12),(48,14),(51,19),(51,24),(46,30),(41,34),(36,38),(28,40)],1.05,'p','.'); path([(47,33),(51,40)],.85,'p','.')
blob(6.8,27.6,2.9,2.7,'w','.p'); blob(46.5,8.3,3,1.9,'h','.'); blob(47,8.2,1.6,1.0,'H','h'); blob(36,42.6,3.6,1.6,'h','.'); blob(53.5,43.5,2.8,1.7,'h','.'); blob(4,41,3.6,5.2,'w','s'); blob(8.6,41,1.5,1.5,'X','s')
g[11:21,25:34]='r'; g[15:18,28:31]='R'; g[15:17,24]='d'; g[12,27]=g[12,31]=g[19,27]=g[19,31]='#'; g[13:19,35:38]='R'; g[15:17,34]='A'      # ruins
g[37:44,20:27]='R'; g[39:41,27]='R'; g[38,22]=g[42,22]=g[38,25]=g[42,25]='#'; g[40:42,19]='B'; g[40:42,16:19]=np.where(g[40:42,16:19]=='#','s',g[40:42,16:19])
g[0,:]=g[-1,:]=g[:,0]=g[:,-1]='#'
KIND={'.':(0,128,'GRASS','F_SKY1',236,0),'p':(0,128,'DIRT','F_SKY1',240,0),'w':(-10,128,'FWATER1','F_SKY1',240,0),'h':(22,128,'GRASS','F_SKY1',240,0),'H':(44,128,'GRASS','F_SKY1',248,0),'s':(0,128,'SAND','F_SKY1',255,0),'X':(0,128,'SAND','F_SKY1',255,3),
 'r':(0,112,'SLABF','SLABF',184,0),'R':(0,128,'SLABF','F_SKY1',236,0),'d':(0,80,'SLABF','SLABF',190,0),'A':(0,0,'SLABF','SLABF',210,1),'B':(0,0,'SLABF','SLABF',220,2)}
sec=-np.ones((GH,GW),int); secs=[]
for y in range(GH):
    for x in range(GW):
        if g[y,x]=='#' or sec[y,x]>=0: continue
        st=[(y,x)]; sec[y,x]=len(secs)
        while st:
            a,b=st.pop()
            for p,q_ in((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if g[p,q_]==g[y,x] and sec[p,q_]<0: sec[p,q_]=len(secs); st.append((p,q_))
        secs.append(KIND[g[y,x]])
edges=[]                                                       # (v1,v2,front sector,back sector); front = right of v1->v2
for y in range(GH-1):
    for x in range(GW-1):
        a,b=sec[y,x],sec[y,x+1]                                # vertical edge at x+1
        if a!=b:
            v0,v1=(x+1,y),(x+1,y+1)
            edges.append((v0,v1,b,a) if b>=0 else (v1,v0,a,b))
        a,b=sec[y,x],sec[y+1,x]                                # horizontal edge at y+1
        if a!=b:
            v0,v1=(x,y+1),(x+1,y+1)
            edges.append((v0,v1,a,b) if a>=0 else (v1,v0,b,a))
nb={}
for a,b,_,_ in edges: nb.setdefault(a,set()).add(b); nb.setdefault(b,set()).add(a)
built=set()
for y in range(GH):
    for x in range(GW):
        if g[y,x] in 'rRdABX': built|={(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
pos={v:np.array(v,float) for v in nb}
for _ in range(3):
    new={}
    for v,p in pos.items():
        if v in built: new[v]=p; continue
        t=p*.45+.55*np.mean([pos[n_] for n_ in nb[v]],0); dl=t-np.array(v); new[v]=np.array(v)+np.clip(dl,-.42,.42)
    pos=new
for v in pos:
    if v not in built: pos[v]=pos[v]+(rng.random(2)-.5)*.10
vid={}; verts=[]
def vi(v):
    if v not in vid: vid[v]=len(verts); p=pos[v]*C; verts.append((int(round(p[0]))-GW*32,int(round(p[1]))-GH*32))
    return vid[v]
nxt={}
for i,(a,b,f,k) in enumerate(edges):
    if k<0: nxt[a]=i
offs={}
for i,(a,b,f,k) in enumerate(edges):                            # wall pattern runs on from line to line
    if k<0 and i not in offs:
        o=0; j=i
        while j is not None and j not in offs:
            offs[j]=int(o)%128; o+=np.hypot(*((pos[edges[j][1]]-pos[edges[j][0]])*C)); j=nxt.get(edges[j][1])
lines=b''; sides=b''; ns=0; s8=lambda s:s.encode().ljust(8,b'\0')
def side(off,up,lo,mid,s):
    global sides,ns; sides+=struct.pack('<hh',off,0)+s8(up)+s8(lo)+s8(mid)+struct.pack('<h',s); ns+=1; return ns-1
def gatetex(a,b,f,k):                                        # a gate is two cells wide: which half is this, seen from f?
    for s in(f,k):
        if k>=0 and secs[s][5] in(1,2):
            cells=np.argwhere(sec==s); lo_,hi_=cells[:,0].min(),cells[:,0].max()+1; return ('GATE1','GATE2')[secs[s][5]-1],lo_,hi_
    return None
def walltex(v,f):
    if secs[f][3]=='SLABF' or secs[f][2]=='SLABF': return 'SLAB'
    return 'LEAFR' if (math.sin(v[0]*.55)+math.sin(v[1]*.47+2))>1.15 else 'LEAF'
nl=0
for i,(a,b,f,k) in enumerate(edges):
    if k<0: r=side(offs[i],'-','-',walltex(a,f),f); lines+=struct.pack('<7H',vi(a),vi(b),1,0,0,r,65535)
    else:
        stone_=secs[f][2]=='SLABF' or secs[k][2]=='SLABF'; up='SLAB'; lo='SLAB' if stone_ else 'LEAF'; o1=o2=0; gt=gatetex(a,b,f,k)
        if gt: up=gt[0]; o1=(a[1]-gt[1])*64 if b[1]>a[1] else (gt[2]-a[1])*64; o2=(b[1]-gt[1])*64 if a[1]>b[1] else (gt[2]-b[1])*64
        r=side(o1,up,lo,'-',f); l=side(o2,up,lo,'-',k); lines+=struct.pack('<7H',vi(a),vi(b),4|(0 if stone_ else 0),0,0,r,l)
    nl+=1
things=b''; tl=[]
def th(x,y,t,ang=90,fl=7):
    global things; X,Y=int(x*C)-GW*32,int(y*C)-GH*32; things+=struct.pack('<5h',X,Y,ang,t,fl); tl.append((x,y,t))
th(12,3.6,1,90)
REX,TRI=3004,9
for x,y,a in((10.5,18.5,300),(18,13.8,200),(10.6,24.2,270),(27.2,14,180),(33.2,17.4,225),(43,7.4,180),(50.2,8,180),(48.6,11.8,225),(42.6,11.8,180),(53.5,22,225),(30.5,41,0),(38.5,41.2,300),(50.5,44,270),(55,40.5,200)): th(x,y,REX,a)
for x,y,a in((24.6,5.6,180),(9.6,29.4,270),(29.6,13.6,90),(39.6,8.6,0),(50.6,17.6,250),(55.6,4.6,110),(43.4,29.2,45),(46.6,33.4,270),(33.2,36.2,20),(54,37.8,150)): th(x,y,TRI,a)
for x,y in((7.6,16),(23.4,7.6),(6,30.6),(26.4,19.6),(41,14.4),(53.4,18.4),(41.6,30.6),(36.4,35.2),(24,41.4)): th(x,y,2007)                    # film rolls
for x,y in((52.6,44.4),): th(x,y,2048)                                                                                                    # film box
for x,y in((16.5,18.6),(11.4,28.6),(33,13),(46.8,8.2),(48.4,20.4),(48.6,30),(30.4,37),(56,43)): th(x,y,2011)                               # small battery
for x,y in((29.5,16.5),(21.2,38.4)): th(x,y,2012)                                                                                          # big battery
th(32.5,11.7,2001); th(56.4,6.3,2002)                                                                                                      # wide lens, motor drive
th(36.2,40.2,48); th(6.9,41,30)                                                                                                            # the nest, the boat
def free(x,y,r,ch):
    for dx in(-r,0,r):
        for dy in(-r,0,r):
            i,j=int(y+dy),int(x+dx)
            if not(0<=i<GH and 0<=j<GW) or g[i,j] not in ch: return False
    return True
bad=[(x,y,t) for x,y,t in tl if not free(x,y,.5 if t in(1,REX,TRI) else .25,'.pwhHrRdsX')]; assert not bad,('things inside a wall',bad)
n=0
for _ in range(9000):
    x,y=rng.random()*GW,rng.random()*GH; t=54 if n%4==0 else 47; r,gap=(.8,3.0) if t==54 else (.45,1.5)
    if n<150 and free(x,y,r,'.h') and all((x-a)**2+(y-b)**2>(gap if k in(54,47) else 1.5)**2 for a,b,k in tl): th(x,y,t); n+=1
sectors=b''.join(struct.pack('<hh',f,c)+s8(ft)+s8(ct)+struct.pack('<3h',l,0,tag) for f,c,ft,ct,l,tag in secs)
MAP=[('E1M1',b''),('THINGS',things),('LINEDEFS',lines),('SIDEDEFS',sides),('VERTEXES',b''.join(struct.pack('<hh',*v) for v in verts)),('SEGS',b''),('SSECTORS',b''),('NODES',b''),('SECTORS',sectors),('REJECT',b''),('BLOCKMAP',b'')]
def wad(lumps,kind=b'IWAD'):
    body=b''; dr=b''
    for n_,b in lumps: dr+=struct.pack('<ii',12+len(body),len(b))+s8(n_); body+=b+bytes(-len(b)%4)
    return struct.pack('<4sii',kind,len(lumps),12+len(body))+body+dr
def unwad(b):
    _,n_,o=struct.unpack('<4sii',b[:12]); return [(b[p+8:p+16].rstrip(b'\0').decode(),b[s:s+z]) for p in range(o,o+16*n_,16) for s,z in[struct.unpack('<ii',b[p:p+8])]]
open(os.path.join(HERE,'..','native','test_level.txt'),'w').write(f'{GW} {GH} {NEED}\n'+'\n'.join(''.join(r) for r in g)+'\n')          # for the test player
tmp=OUT+'.map.wad'; open(tmp,'wb').write(wad(MAP,b'PWAD')); subprocess.run([ZD,'-R','-o',tmp+'2',tmp],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); MAP=unwad(open(tmp+'2','rb').read()); os.remove(tmp); os.remove(tmp+'2')
# ---------------------------------------------------------------- put it together
pn=list(TEX); tx=[('AADUMMY',64,64,0)]+[(k,v.shape[1],v.shape[0],i) for i,(k,v) in enumerate(TEX.items())]; t1=b''; to=[]; o=4+4*len(tx)
for k,w,h,i in tx: b=s8(k)+struct.pack('<ihhih',0,w,h,0,1)+struct.pack('<5h',0,0,i,1,0); to.append(o+len(t1)); t1+=b
rgba=lambda v:np.dstack([np.clip(v,0,255),np.full(v.shape[:2],255)])
L=[('PLAYPAL',playpals()),('COLORMAP',cmaps())]+MAP+[('TEXTURE1',struct.pack('<i',len(tx))+struct.pack(f'<{len(tx)}i',*to)+t1),('PNAMES',struct.pack('<i',len(pn))+b''.join(s8('W_'+p) for p in pn))]
spr={k:v for k,v in art.items() if k[:4] in('DREX','DTRI','PALM','FERN','NEST','FILM','FBOX','BATS','BATL','LENS','MOTR','BOAT')}
L+=[(k,patch(*v)) for k,v in art.items() if k not in spr]
L+=[('S_START',b'')]+[(k,patch(*v)) for k,v in sorted(spr.items())]+[('S_END',b''),('P_START',b'')]+[('W_'+k,patch(rgba(v),0,0)) for k,v in TEX.items()]+[('P_END',b''),('F_START',b'')]+[(k,index(flat64(v)).tobytes()) for k,v in FLAT.items()]+[('F_END',b'')]
b=wad(L); open(OUT,'wb').write(b); import zlib
print(f'{OUT}: {len(b)} bytes, {len(zlib.compress(b,9))} compressed, {len(secs)} sectors, {nl} lines, {len(tl)} things, segs {len(dict(MAP)["SEGS"])//12}, nodes {len(dict(MAP)["NODES"])//28}')
if PREV:
    os.makedirs(PREV,exist_ok=True); S=14; m=Image.new('RGB',(GW*S,GH*S)); d=ImageDraw.Draw(m); co={'#':(20,40,24),'.':(80,140,60),'p':(150,112,70),'w':(50,140,160),'h':(110,170,80),'H':(140,200,100),'s':(222,198,146),'X':(255,240,180),'A':(240,160,40),'B':(230,80,50),'r':(110,104,90),'R':(170,164,130),'d':(90,84,70)}
    for y in range(GH):
        for x in range(GW): d.rectangle([x*S,(GH-1-y)*S,x*S+S,(GH-y)*S],fill=co[g[y,x]])
    for a,b_,f,k in edges:
        p,q2=pos[a]*S,pos[b_]*S; d.line([p[0],GH*S-p[1],q2[0],GH*S-q2[1]],fill=(255,255,255) if k<0 else (30,30,30),width=2)
    for x,y,t in tl:
        c={1:(255,255,255),REX:(60,255,90),TRI:(255,200,60),54:(10,70,20),47:(40,110,40)}.get(t,(240,60,200)); r=5 if t in(1,REX,TRI) else 3; d.ellipse([x*S-r,(GH-y)*S-r,x*S+r,(GH-y)*S+r],fill=c)
    m.save(PREV+'/map.png'); Image.fromarray(PAL.reshape(16,16,3).astype(np.uint8)).resize((320,320),0).save(PREV+'/pal.png')
    # entrance art for the app
    for nme,kw in dict(walk0=(90,0),walk1=(90,1),walk2=(90,2),walk3=(90,3),turn=(45,None),front=(0,None)).items(): T.sp('rex','green',kw[0],kw[1]).save(f'{PREV}/dino_{nme}.png')
    T.sp('rex','green',0,None,jaw=1,arm=1).save(PREV+'/dino_roar0.png'); T.sp('rex','green',20,None,jaw=1,arm=1).save(PREV+'/dino_roar1.png')
    T.sp('rex','green',45,None,jaw=1,arm=1).crop((8,4,76,78)).resize((432,470),0).save(PREV+'/icon.png')
