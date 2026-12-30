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
# ---------------------------------------------------------------- dinosaurs: lump, species, colour, size, number in the level
DINOS=[('DREX','rex','green',1,3004),('DTRI','trike','sand',1,9),('DRXB','rex','blue',1,5002),('DTRV','trike','violet',1,5003),('DLON','long','blue',1.35,5004),('DPTE','ptero','pink',1,5005),('DRXS','rex','sand',1,5006),('DLOP','long','pink',1.35,5007),('DPTB','ptero','blue',1,5008)]
def white(im,k):
    a=np.asarray(im).astype(float).copy(); g=a[...,:3].mean(-1,keepdims=True)
    a[...,:3]=np.clip(a[...,:3]*(1-k)+k*255*np.clip(g/170+.35,0,1),0,255); return Image.fromarray(a.astype(np.uint8))
ROT=[(0,'1'),(45,'2'),(90,'3'),(135,'4'),(180,'5')]; MIR={'2':'8','3':'7','4':'6'}
def dino(n_,lump,kind,col,z):
    # art angle turns the dinosaur's left side to us; Doom's rotation 2..4 shows the same side
    lo,to=int(round(84*z/2)),int(round(78*z))-4; zk={} if z==1 else dict(zoom=z)
    fr={'A':dict(w=0),'B':dict(w=1),'C':dict(w=2),'D':dict(w=3),'E':dict(jaw=1,arm=1),'F':dict(jaw=1,arm=1.5),'G':dict(jaw=1,arm=.6)}
    for f,st in fr.items():
        st=dict(st); w=st.pop('w',None)
        for a,r in ROT:
            im=T.sp(kind,col,a,w,**st,**zk); n=lump+f+r+(f+MIR[r] if r in MIR else ''); add(n,im,lo,to,True)
    base=T.sp(kind,col,20,None,jaw=1,arm=1,**zk)
    add(lump+'H0',white(base,.95),lo,to,True); add(lump+'I0',white(base,.8),lo,to,True); add(lump+'J0',white(base,.62),lo,to,True)
    # the caught dinosaur turns into a little slide that floats up
    face=T.sp(kind,col,0).crop(T.THUMB[kind])
    for f,s,up in(('K',1.0,30),('L',.8,46),('M',.5,60)):
        S=Image.new('RGBA',(46,42),(244,240,228,255)); d=ImageDraw.Draw(S); d.rectangle([5,5,40,32],fill=(120,190,214,255)); f_=face.resize((36,28),Image.BOX); S.paste(f_,(5,5),f_)
        S=S.resize((int(46*s),int(42*s)),Image.BOX); add(lump+f+'0',S,S.width//2,S.height+up)
    t=Image.new('RGBA',(21,19),(232,226,212,255)); f=np.asarray(face.resize((21,18),Image.BOX)).copy(); f[...,3]=(f[...,3]>110)*255; f=Image.fromarray(f); t.paste(f,(0,0),f); add(f'THM{n_}',t)
import pickle
CACHE=os.environ.get('DINO_CACHE')                             # drawing the dinosaurs takes a while; optional file to keep them in
if CACHE and os.path.exists(CACHE): art.update(pickle.load(open(CACHE,'rb')))
else:
    for n_,(l_,k_,c_,z_,_) in enumerate(DINOS): dino(n_,l_,k_,c_,z_)
    if CACHE: pickle.dump(art,open(CACHE,'wb'))
# ---------------------------------------------------------------- scenery and pick-ups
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
def tele_(d,q):
    d.rounded_rectangle([2*q,6*q,62*q,22*q],3*q,fill=(236,232,220)); d.rectangle([2*q,6*q,62*q,9*q],fill=(255,254,248)); d.rectangle([44*q,4*q,64*q,24*q],fill=(230,226,214)); d.rectangle([40*q,5*q,44*q,23*q],fill=(204,60,42)); d.rectangle([14*q,6*q,20*q,22*q],fill=(60,60,66)); d.rectangle([28*q,6*q,32*q,22*q],fill=(60,60,66)); d.ellipse([60*q,3*q,70*q,25*q],fill=(34,34,40)); d.ellipse([62*q,7*q,68*q,21*q],fill=(80,100,170)); d.rectangle([20*q,22*q,28*q,28*q],fill=(60,60,66))
def flsh(d,q):
    d.rounded_rectangle([20*q,22*q,28*q,46*q],2*q,fill=(150,154,164)); d.ellipse([2*q,0,46*q,32*q],fill=(150,154,164)); d.ellipse([4*q,2*q,44*q,30*q],fill=(226,230,238)); d.ellipse([15*q,7*q,33*q,25*q],fill=(255,244,190)); d.ellipse([18*q,9*q,24*q,15*q],fill=(255,255,255))
def viewc(d,q):
    W1,W2=(136,82,42),(178,114,62)
    for a,b_ in((8,2),(26,26),(44,50)): d.line([26*q,30*q,b_*q,56*q],fill=(96,58,30),width=3*q)
    d.rectangle([6*q,4*q,46*q,32*q],fill=W1); d.rectangle([6*q,4*q,46*q,7*q],fill=W2)
    for i in range(5): d.rectangle([(12+i*4)*q,8*q,(14+i*4)*q,28*q],fill=(110,44,40)); d.rectangle([(14+i*4)*q,8*q,(16+i*4)*q,28*q],fill=(64,28,28))
    d.ellipse([32*q,9*q,50*q,27*q],fill=(214,178,90)); d.ellipse([35*q,12*q,47*q,24*q],fill=(34,34,40)); d.ellipse([38*q,14*q,42*q,18*q],fill=(180,206,240))
def bulb(d,q):
    d.ellipse([2*q,0,18*q,17*q],fill=(255,240,170)); d.ellipse([5*q,3*q,10*q,8*q],fill=(255,255,255)); d.rectangle([7*q,15*q,13*q,23*q],fill=(160,130,66)); d.rectangle([7*q,17*q,13*q,18*q],fill=(110,84,40)); d.rectangle([7*q,20*q,13*q,21*q],fill=(110,84,40))
def sheet(d,q):
    d.polygon([(a*q,b_*q) for a,b_ in((3,5),(27,2),(30,25),(6,28))],fill=(30,30,34)); d.polygon([(a*q,b_*q) for a,b_ in((6,8),(25,6),(27,22),(9,25))],fill=(214,130,70)); d.polygon([(a*q,b_*q) for a,b_ in((9,20),(14,13),(19,18),(23,11),(26,22),(9,24))],fill=(150,78,40))
for n,f,w,h in(('TELEA0',tele_,72,30),('FLSHA0',flsh,48,48),('VIEWA0',viewc,54,58),('BULBA0',bulb,20,25),('SHEEA0',sheet,33,30)): add(n,T.mk(f,w,h),w//2,h-1)
# ---------------------------------------------------------------- cameras in the hand (drawn over the view by rd_game.c)
SP=WP.SP; flashon=lambda D:(WP.norm(D),D.r(74,34,96,43,(255,252,230)),D.e(92,35,95,38,(90,255,120)))
for n,im in(('CAMPHON',SP['phone']),('CAMNORM',SP['norm']),('CAMNFLS',WP.canvas(flashon)),('CAMWIDE',SP['wide']),('CAMBRST',SP['burst']),('CAMBRSI',WP.canvas(lambda D:WP.burst(D,False))),('CAMTELE',SP['tele']),('CAMFLSH',SP['flash']),('CAMFLSO',WP.canvas(lambda D:(WP.flashgun(D),D.e(62,12,108,50,(150,154,164)),D.e(76,20,94,43,(214,206,170)),D.e(80,23,86,31,(255,255,255)),D.r(80,42,90,52,(150,120,60),2)))),('CAMVIEW',SP['view'])): add(n,im)
# ---------------------------------------------------------------- bottom bar
im=Image.new('RGB',(320,200)); G.hud(im,0,[],''); d=ImageDraw.Draw(im); n=(np.random.default_rng(2).random((32,320,1))-.5)*16
plain=np.full((32,320,3),(74,68,64),float)+n; plain=Image.fromarray(np.clip(plain,0,255).astype(np.uint8))
for box in((4,170,60,188),(64,170,115,198),(264,184,316,198)): im.paste(plain.crop((box[0],box[1]-168,box[2],box[3]-168)),box[:2])
G.text(im,67,173,'BATTERY',(198,186,170)); d.rectangle([68,184,110,196],fill=(20,18,18)); d.rectangle([111,187,113,193],fill=(20,18,18)); d.rectangle([69,185,109,195],fill=(44,38,38))
im.paste(plain.crop((4,21,60,31)),(4,189)); add('STBAR',im.crop((0,168,320,200)))
for n_,w_ in(('LBFILM','FRAMES'),('LBBULB','BULBS'),('LBSHEE','SHEETS')):
    t_=Image.new('RGBA',(60,12),(0,0,0,0)); m_=Image.new('L',(int(G.BF.getlength(w_)),11),0); ImageDraw.Draw(m_).text((0,0),w_,255,font=G.BF); t_.paste((16,12,12,255),(1,1),m_); t_.paste((198,186,170,255),(0,0),m_); add(n_,t_.crop((0,0,m_.width+1,12)))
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
# ---------------------------------------------------------------- the paper map and its marks
yy_,xx_=np.mgrid[:168,:320]; pap=np.full((168,320,3),(228,206,160),float)+(T.smooth(320,176,16,51)[:168,:,None]-.5)*34+(T.smooth(320,176,8,52)[:168,:,None]-.5)*14+T.nz(9,168,320)
edge=np.minimum(np.minimum(xx_-6,313-xx_),np.minimum(yy_-5,162-yy_))+(T.smooth(320,176,8,53)[:168]-.5)*7; pap-=np.clip(12-edge,0,12)[...,None]*np.array((4.2,5.4,6.4))
for fx in(107,213): pap[:,fx]-=16; pap[:,fx+1]+=10
pap[84]-=12; pap[85]+=8; wood=np.array((58,40,28))+T.nz(12,168,320)+(np.sin(yy_/2.3+T.smooth(320,176,16,54)[:168]*5)*6)[...,None]; pap=np.where((edge<0)[...,None],wood*(1-.35*((edge>-4)[...,None])),pap)
im=Image.fromarray(np.clip(pap,0,255).astype(np.uint8)); 
for i_,w_ in enumerate(('THE JUNGLE','THE LAB','THE CITY')):
    t_=Image.new('RGBA',(int(G.BF.getlength(w_)),11),(0,0,0,0)); m_=Image.new('L',t_.size,0); ImageDraw.Draw(m_).text((0,0),w_,255,font=G.BF); t_.paste((84,54,32,255),(0,0),m_); add(f'MKNAME{i_+1}',t_)
PX={'.':None,'k':(40,28,20),'w':(248,244,232),'g':(64,150,72),'G':(150,220,130),'o':(214,130,50),'O':(255,206,110),'r':(204,60,44),'b':(90,150,190),'y':(240,178,60),'s':(120,116,104),'S':(176,170,146),'P':(232,140,180)}
def mark(n,rows): a=np.zeros((len(rows),len(rows[0]),4),np.uint8); [a.__setitem__((y,x),PX[ch]+(255,)) for y,r_ in enumerate(rows) for x,ch in enumerate(r_) if PX[ch]]; return Image.fromarray(a)
foot=['.k...k...k.','kgk.kgk.kgk','kGk.kGk.kGk','kGgkkGkkgGk','.kGgkGkgGk.','..kGgGgGk..','..kgGGGgk..','...kGGGk...','...kgGgk...','....kkk....']
MK={'MKFOOTR':foot,'MKFOOTT':[r_.replace('g','o').replace('G','O') for r_ in foot],'MKFOOTL':[r_.replace('g','b').replace('G','w') for r_ in foot],'MKFOOTP':['.....k.....','....kPk....','kk..kPk..kk','kPkkkPkkkPk','kPPPPPPPPPk','.kkPPPPPkk.','...kPPPk...','....kPk....','....kPk....','.....k.....'],'MKSLIDE':['kkkkkkkk','kwwwwwwk','kwbbbbwk','kwbGGbwk','kwgGGgwk','kwwwwwwk','kkkkkkkk'],
 'MKFILM':['.kkkk.','kyyyyk','krrrrk','kyyyyk','.kkkk.'],'MKBATT':['.kk.','kwwk','kGGk','kggk','kggk','kkkk'],'MKLENS':['.kkkkk.','kyyyyyk','kbbwbbk','kbbbbbk','.kkkkk.'],
 'MKBOAT':['......k......','.....kwk.....','.....kwwk....','.....kwwwk...','.....kkkkk...','kkkkkkkkkkkkk','kwwwwwwwwwwwk','.krrrrrrrrrk.','..kkkkkkkkk..'],
 'MKEXIT':['kkkkkkkkkk','kGGGGGGGGk','kGwwGGwwGk','kGwGwwGwGk','kGwGwwGwGk','kGwwGGwwGk','kGGGGGGGGk','kkkkkkkkkk'],
 'MKGATE1':['kkkkkkkkkkk','kSSSSSSSSSk','kSSkkkkkSSk','kSkbbwbbkSk','kSkbbbbbkSk','kSkbbbbbkSk','kSSkkkkkSSk','kSSSSSSSSSk','kSSSSSSSSSk','kkkkkkkkkkk'],
 'MKGATE2':['kkkkkkkkkkk','kSSSSSSSSSk','kSkkkkkkkSk','kSkwkwkwkSk','kSkoooookSk','kSkoooookSk','kSkwkwkwkSk','kSkkkkkkkSk','kSSSSSSSSSk','kkkkkkkkkkk'],
 'MKGATEO':['kkkkkkkkkkk','kSkkkkkkkSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kSk.....kSk','kkk.....kkk']}
lx=30
for k_,word in(('MKFOOTR','SEEN'),('MKSLIDE','CAUGHT'),('MKGATE1','GATE'),('MKFILM','FILM'),('MKBATT','BATTERY')):
    i_=mark(k_,MK[k_]); im.paste(i_,(lx,154-i_.height//2),i_); lx+=i_.width+3; tw=int(G.BF.getlength(word)); m_=Image.new('L',(tw,11),0); ImageDraw.Draw(m_).text((0,0),word,255,font=G.BF); im.paste((84,54,32),(lx,149),m_); lx+=tw+7
print('legend ends at',lx); add('MAPPAPER',im)
for k_,v_ in MK.items(): add(k_,mark(k_,v_))
exec(open(os.path.join(HERE,'looks.py')).read())
exec(open(os.path.join(HERE,'levels.py')).read())
exec(open(os.path.join(HERE,'assemble.py')).read())
