# Walls, floors, skies and scenery of each level. Read by build_wad.py.
two=lambda a,b:np.concatenate([a,b],1)
def loop(sk):                                                   # a sky whose end runs into its start
    f=np.linspace(0,1,64)[None,:,None]; s2=sk[:,100:356].copy(); s2[:,-64:]=s2[:,-64:]*(1-f)+sk[:,36:100]*f; sky=np.zeros((128,256,3)); sky[4:104]=s2; sky[:4]=s2[0]; sky[104:]=s2[-1]; return sky
def ripple(col,hi,k,amp=1.0,cut=1.55):
    p=k*np.pi/2; y,x=np.mgrid[:64,:64]; s=np.sin(x*2*np.pi/32+2*np.sin(y*2*np.pi/64)+p)+np.sin((y*2+x)*2*np.pi/64-p); t=np.full((64,64,3),col,float)+s[...,None]*np.array((10,16,14))*amp+T.nz(8); t[s>cut]=hi; return t
def pic(fn,w,h,q=4):
    im=Image.new('RGB',(w*q,h*q)); fn(ImageDraw.Draw(im),q); return np.asarray(im.resize((w,h),Image.BOX)).astype(float)
def disc(d,q,kind,gold,bg):                                      # the round sign on every gate
    dk=tuple(int(v*.35) for v in bg); d.ellipse([28*q,34*q,100*q,106*q],fill=dk); d.ellipse([31*q,37*q,97*q,103*q],fill=bg); d.ellipse([31*q,37*q,97*q,103*q],outline=gold,width=3*q)
    if kind=='lens':
        d.ellipse([42*q,48*q,86*q,92*q],fill=(34,34,40)); d.ellipse([47*q,53*q,81*q,87*q],outline=(240,166,54),width=2*q); d.ellipse([52*q,58*q,76*q,82*q],fill=(70,84,150)); d.ellipse([55*q,60*q,65*q,68*q],fill=(190,216,250))
    elif kind=='flash':
        d.polygon([(x*q,y*q) for x,y in((70,44),(46,74),(61,74),(54,97),(83,64),(67,64),(76,44))],fill=(34,34,40)); d.polygon([(x*q,y*q) for x,y in((69,48),(50,72),(64,72),(59,88),(78,66),(63,66),(71,48))],fill=(255,226,110))
    else:
        d.rectangle([44*q,54*q,84*q,86*q],fill=(34,26,22)); d.rectangle([49*q,60*q,79*q,80*q],fill=(214,130,70))
        for i in range(6): d.rectangle([(46+i*6.4)*q,56*q,(49+i*6.4)*q,58*q],fill=(240,226,200)); d.rectangle([(46+i*6.4)*q,82*q,(49+i*6.4)*q,84*q],fill=(240,226,200))
# ---------------------------------------------------------------- 1: jungle
def slab():
    t=np.zeros((128,64,3))
    for y in range(0,128,16):
        o=16 if (y//16)%2 else 0
        for x in range(-32,64,32):
            g=rng.integers(-14,14); a,b=max(0,x+o),max(0,min(64,x+o+32)); t[y:y+16,a:b]=np.array((126,122,98))+g; t[y:y+2,a:b]+=26; t[y+14:y+16,a:b]-=44
            if 0<=x+o<64: t[y:y+16,x+o:x+o+2]-=36
    t+=T.nz(20,128,64); m=T.smooth(64,128,16,77); t=np.where((m>.62)[...,None],t*.55+np.array((40,78,36))*.6,t); return t
def stonegate(kind):
    t=np.concatenate([slab(),slab()],1)*.82+np.array((14,10,4)); im=Image.fromarray(np.clip(t,0,255).astype(np.uint8)).resize((512,512),0); d=ImageDraw.Draw(im); q=4; gold=(226,170,60)
    d.rectangle([0,0,511,511],outline=(60,48,30),width=20); d.rectangle([62*q,0,66*q,511],fill=(44,36,26)); disc(d,q,kind,gold,(150,140,108))
    for x in(12,116):
        for y in(14,114): d.ellipse([(x-4)*q,(y-4)*q,(x+4)*q,(y+4)*q],fill=gold)
    return np.asarray(im.resize((128,128),Image.BOX)).astype(float)
def slabfloor():
    t=np.full((64,64,3),(120,114,92),float)+T.nz(24); t[::32]-=40; t[:,::32]-=40; t[1::32]+=16; m=T.smooth(64,64,16,31); return np.where((m>.66)[...,None],t*.5+np.array((44,84,40))*.55,t)
SKYF=np.full((64,64,3),(120,180,200),float)
LOOK={1:dict(fog=(30,50,38),
 tex={'LEAF':two(T.leafwall(1),T.leafwall(12)),'LEAFR':two(T.leafwall(2,False,True),T.leafwall(5,True,True)),'SLAB':two(slab(),slab()),'GATE1':stonegate('lens'),'GATE2':stonegate('film'),'SKY1':loop(T.sky_jungle())},
 flat={'GRASS':T.grass(0),'DIRT':np.full((64,64,3),(138,104,64),float)+T.nz(34)+(T.smooth(64,64,16,9)[...,None]-.5)*40,'SLABF':slabfloor(),'SAND':np.full((64,64,3),(222,198,146),float)+T.nz(26)+(T.smooth(64,64,16,41)[...,None]-.5)*26,**{f'FWATER{i+1}':ripple((44,132,148),(150,216,214),i) for i in range(4)}},
 prop=[('PALM',T.palm,96,152,40,150),('FERN',T.fern,64,42,32,41),('NEST',T.nest,64,40,32,38),('BOAT',boat,96,42,48,40)])}
# ---------------------------------------------------------------- 2: lab
def server(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); r=np.random.default_rng(5); R(0,0,128,128,(30,36,46))
    for x in range(0,128,32):
        R(x+1,4,x+30,124,(48,56,70)); R(x+1,4,x+3,124,(84,96,114)); R(x+4,8,x+27,120,(18,22,30))
        for y in range(10,118,9):
            R(x+5,y,x+26,y+6,(38,46,60)); R(x+5,y,x+26,y+1,(70,82,100))
            for k in range(5): c=[(70,240,130),(70,200,250),(250,170,60),(40,60,70),(40,60,70)][int(r.integers(0,5))]; R(x+15+k*2.2,y+3,x+16.2+k*2.2,y+4.4,c)
def glass(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(150,200,196)); r=np.random.default_rng(8)
    for i in range(240):
        x,y=r.random()*128,58+r.random()**.7*66; s=2+r.random()*6; c=(int(50+60*r.random()),int(120+70*r.random()),int(70+30*r.random())); d.ellipse([(x-s)*q,(y-s*.6)*q,(x+s)*q,(y+s*.6)*q],fill=c)
    for i in range(3): d.polygon([(a*q,b*q) for a,b in((14+i*42,0),(26+i*42,0),(4+i*42,128),(-8+i*42,128))],fill=(186,224,220)) if i%2==0 else None
    for x in(0,42,85,126): R(x,0,x+3,128,(232,240,240)); R(x+3,0,x+4,128,(120,150,152))
    for y in(0,62,124): R(0,y,128,y+3,(232,240,240)); R(0,y+3,128,y+4,(120,150,152))
def slidedoor(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(196,206,212)); R(62,0,66,128,(90,102,112))
    for s in(4,68): R(s,4,s+56,124,(214,224,228)); R(s,4,s+56,6,(246,250,250)); R(s+12,30,s+44,58,(70,176,184)); R(s+14,32,s+26,56,(140,220,222)); R(s,84,s+56,94,(40,168,164))
    for i in range(-2,18): d.polygon([(a*q,b*q) for a,b in((i*8,112),(i*8+4,112),(i*8-4,122),(i*8-8,122))],fill=(250,190,40))
def blast(kind):
    def f(d,q):
        R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(96,108,122)); R(0,0,128,5,(156,168,180)); R(0,0,5,128,(156,168,180)); R(123,0,128,128,(58,66,78)); R(0,122,128,128,(58,66,78)); R(62,0,66,128,(44,52,62))
        for y in(12,112):
            for i in range(-2,18): d.polygon([(a*q,b*q) for a,b in((i*8+4,y),(i*8+8,y),(i*8+2,y+7),(i*8-2,y+7))],fill=(250,190,40))
        disc(d,q,kind,(60,210,200),(196,208,214))
    return pic(f,128,128)
def metal(c,seam): t=np.full((64,64,3),c,float)+T.nz(12); t[::32]-=seam; t[:,::32]-=seam; t[1::32]+=seam*.4; t[16::32,16::32]+=36; return t
def warm(): t=np.zeros((64,64,3)); y,x=np.mgrid[:64,:64]; t[:]=(228,206,176); t[((x//16+y//16)%2)==1]=(214,186,152); t+=T.nz(10); return t
def lampflat():
    t=T.labceil(); t[8:56,8:56]=(246,255,255); t[8:56,30:34]=(200,212,216); return t
def eggtube(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); d.ellipse([2*q,76*q,42*q,90*q],fill=(70,82,94)); R(2,74,42,83,(110,124,136)); R(2,74,42,76,(190,202,210)); R(6,10,38,76,(60,170,174)); R(6,10,11,76,(170,232,228)); R(34,10,38,76,(36,120,126))
    d.ellipse([13*q,34*q,32*q,62*q],fill=(248,232,196)); d.ellipse([16*q,38*q,22*q,47*q],fill=(255,255,246))
    for x,y in((24,42),(18,52),(26,54)): d.ellipse([x*q,y*q,(x+4)*q,(y+4)*q],fill=(230,150,110))
    for x,y in((13,20),(28,26),(15,66),(30,68),(22,16)): d.ellipse([x*q,y*q,(x+3)*q,(y+3)*q],fill=(214,250,246))
    d.ellipse([2*q,4*q,42*q,16*q],fill=(150,164,174)); d.ellipse([2*q,2*q,42*q,13*q],fill=(214,224,228))
def drum(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); d.ellipse([1*q,32*q,27*q,42*q],fill=(150,120,20)); R(1,6,27,37,(236,190,40)); R(1,6,6,37,(255,226,110)); R(22,6,27,37,(170,130,24)); R(1,14,27,16,(150,116,20)); R(1,27,27,29,(150,116,20)); d.ellipse([1*q,1*q,27*q,11*q],fill=(250,212,80)); d.polygon([(a*q,b*q) for a,b in((14,16),(20,26),(8,26))],fill=(40,34,20))
def plant(d,q):
    d.polygon([(a*q,b*q) for a,b in((14,52),(42,52),(38,72),(18,72))],fill=(226,232,232)); d.rectangle([12*q,49*q,44*q,54*q],fill=(246,250,250))
    for i,a in enumerate(np.linspace(-1.2,1.2,9)):
        for t in np.linspace(.1,1,14): x=28+math.sin(a)*24*t; y=50-math.cos(a)*44*t+12*t*t*abs(a); s=4.6*(1-t)+1.6; d.ellipse([(x-s)*q,(y-s*.7)*q,(x+s)*q,(y+s*.7)*q],fill=(40+int(50*t),130+int(70*t)-i%2*20,70))
W=T.labwall
LOOK[2]=dict(fog=(26,38,46),
 tex={'LABWAL':two(W('plain'),W('plain')),'LABTNK':two(W('tank'),W('plain')),'LABMON':two(W('plain'),W('mon')),'LABSRV':pic(server,128,128),'LABGLS':pic(glass,128,128),'LABDOR':pic(slidedoor,128,128),'GATE3':blast('flash'),'GATE4':blast('film'),'SKY2':loop(np.clip(T.sky_jungle()*.92+np.array((14,16,22)),0,255))},
 flat={'LTILE':T.tiles(),'LCEIL':T.labceil(),'LLAMP':lampflat(),'LMETAL':metal((92,102,116),34),'LWARM':warm(),'LGRASS':T.grass(0)*.96+np.array((4,8,10)),'LEXIT':metal((230,190,70),60),**{f'NUKAGE{i+1}':ripple((40,190,170),(200,255,240),i,1.4) for i in range(3)}},
 prop=[('LTAB',T.labtable,64,52,32,51),('EGGT',eggtube,44,92,22,88),('DRUM',drum,28,44,14,41),('PLNT',plant,56,74,28,73),('LPAL',T.palm,96,152,40,150),('LFER',T.fern,64,42,32,41)])
# ---------------------------------------------------------------- 3: city
def bricks(seed,col,lit,shop=None):
    r=np.random.default_rng(seed)
    def f(d,q):
        R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,tuple(int(c*.6) for c in col))
        for y in range(0,128,8):
            for x in range(-16,128,16): g=int(r.integers(-9,9)); o=8 if y//8%2 else 0; R(x+o,y,x+o+15,y+7,tuple(int(c+g) for c in col))
        for fl in((0,) if shop else (0,64)):
            for x in range(10,128,32):
                y=fl+12; on=r.random()<lit; R(x-3,y-3,x+17,y+37,(58,50,62)); c=(255,214,122) if on else (46,58,96); R(x,y,x+14,y+34,c)
                if on: R(x,y,x+14,y+8,(255,238,184)); R(x+2,y+20,x+6,y+34,(200,140,80)) if r.random()<.5 else None
                else: d.polygon([(a*q,b*q) for a,b in((x+2,y+30),(x+12,y+6),(x+14,y+6),(x+4,y+30))],fill=(70,84,126))
                R(x+6.4,y,x+7.8,y+34,(58,50,62)); R(x,y+16,x+14,y+17.6,(58,50,62)); R(x-4,y+36,x+18,y+39,(156,146,146))
        if shop:
            name,neon,aw=shop; R(0,60,128,128,(44,38,52)); R(0,56,128,60,(150,140,140))
            for i in range(16): d.polygon([(a*q,b*q) for a,b in((i*8,78),(i*8+8,78),(i*8+9,90),(i*8-1,90))],fill=[aw,(248,240,224)][i%2])
            R(6,92,78,124,(255,222,146)); R(6,92,78,96,(255,242,200)); R(84,90,118,128,(92,58,46)); R(88,94,114,116,(255,222,146)); R(110,112,113,116,(230,190,80))
            for k in range(5): x=10+k*13.5; c=[(70,160,110),(200,80,70),(70,110,190),(240,170,60),(150,90,170)][int(r.integers(0,5))]; R(x,108,x+9,124,c); d.ellipse([(x+1.5)*q,110*q,(x+7.5)*q,116*q],fill=(30,30,36)); d.ellipse([(x+3)*q,111.5*q,(x+6)*q,114.5*q],fill=(150,190,230))
            R(18,60,110,77,(22,16,32))
        else: R(0,122,128,128,(80,72,80))
    t=pic(f,128,128)+T.nz(8,128,128)
    if shop:
        im=Image.fromarray(np.clip(t,0,255).astype(np.uint8)); w=int(G.BF.getlength(shop[0])); G.text(im,64-w//2,64,shop[0],shop[1],1,tuple(int(v*.4) for v in shop[1])); t=np.asarray(im).astype(float)
    return t
def concrete(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(126,122,130))
    for x in(0,64): R(x,0,x+2,128,(96,92,102)); R(x+2,0,x+3,128,(150,146,152))
    R(0,84,128,96,(240,186,60)); R(0,96,128,98,(150,112,40)); R(0,118,128,128,(88,84,96)); [d.ellipse([(x+s)*q,y*q,(x+s+4)*q,(y+4)*q],fill=(100,96,106)) for x in(0,64) for s in(14,46) for y in(18,54)]
def cinema(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(112,34,48))
    for x in range(0,128,16): R(x,0,x+7,128,(128,42,56))
    R(0,0,128,8,(226,170,70)); R(0,104,128,110,(226,170,70)); R(0,110,128,128,(70,24,36))
    for x,bg,k in((12,(60,110,170),0),(74,(230,150,70),1)):
        R(x-3,19,x+45,93,(226,170,70)); R(x,22,x+42,90,bg)
        if k==0: d.ellipse([(x+8)*q,34*q,(x+34)*q,60*q],fill=(120,214,120)); d.ellipse([(x+13)*q,42*q,(x+17)*q,49*q],fill=(20,20,24)); d.ellipse([(x+25)*q,42*q,(x+29)*q,49*q],fill=(20,20,24)); R(x+10,58,x+32,84,(120,214,120)); R(x+15,62,x+27,84,(240,220,180))
        else: d.polygon([(a*q,b*q) for a,b in((x,90),(x+21,40),(x+42,90))],fill=(110,60,90)); d.ellipse([(x+13)*q,28*q,(x+29)*q,44*q],fill=(255,236,170))
        R(x+4,78,x+38,84,(250,244,230))
def shopgate(kind,sign):
    def f(d,q):
        R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(0,0,128,128,(96,92,108))
        for y in range(4,128,8): R(0,y,128,y+1.5,(140,136,152)); R(0,y+5,128,y+7,(62,58,72))
        R(0,0,6,128,(52,46,60)); R(122,0,128,128,(52,46,60)); disc(d,q,kind,(255,122,150),(226,214,206)); R(20,8,108,28,(24,16,34))
    t=pic(f,128,128); im=Image.fromarray(np.clip(t,0,255).astype(np.uint8)); w=int(G.BF.getlength(sign)); G.text(im,64-w//2,14,sign,(255,130,180),1,(96,24,60)); return np.asarray(im).astype(float)
def carpet(): t=np.full((64,64,3),(134,36,50),float)+T.nz(18); y,x=np.mgrid[:64,:64]; m=(np.abs((x%32)-16)+np.abs((y%32)-16)); t[m<5]=(214,150,70); t[(m>12)&(m<14)]=(168,60,66); return t
def paving(): t=T.pave(); t[::16]-=10; return t
def plazaflat(): t=np.zeros((64,64,3)); y,x=np.mgrid[:64,:64]; t[:]=(168,140,132); t[((x//16+y//16)%2)==1]=(142,112,116); t+=T.nz(14); t[::16]-=24; t[:,::16]-=24; return t
def lane2(): return np.transpose(T.lane(),(1,0,2))
def conc(c): t=np.full((64,64,3),c,float)+T.nz(18)+(T.smooth(64,64,16,61)[...,None]-.5)*22; return t
def cone(d,q): d.polygon([(a*q,b*q) for a,b in((11,2),(14,2),(21,30),(4,30))],fill=(244,112,40)); d.polygon([(a*q,b*q) for a,b in((8.6,12),(16.4,12),(18.4,20),(6.8,20))],fill=(250,246,236)); d.rectangle([0,30*q,25*q,34*q],fill=(196,80,28))
def hydrant(d,q): d.rectangle([6*q,10*q,20*q,34*q],fill=(206,48,40)); d.rectangle([6*q,10*q,9*q,34*q],fill=(246,110,90)); d.ellipse([5*q,3*q,21*q,16*q],fill=(226,64,50)); d.rectangle([2*q,16*q,24*q,22*q],fill=(176,36,32)); d.rectangle([4*q,33*q,22*q,37*q],fill=(150,30,28)); d.rectangle([11*q,0,15*q,4*q],fill=(240,200,80))
def bin_(d,q): d.rectangle([3*q,8*q,25*q,40*q],fill=(64,110,86)); d.rectangle([3*q,8*q,7*q,40*q],fill=(110,164,130)); [d.rectangle([(9+i*5)*q,14*q,(11+i*5)*q,38*q],fill=(44,80,62)) for i in range(3)]; d.ellipse([1*q,3*q,27*q,13*q],fill=(90,140,112))
def tree(d,q):
    r=np.random.default_rng(6); d.rectangle([34*q,70*q,42*q,122*q],fill=(104,72,52)); d.rectangle([34*q,70*q,36*q,122*q],fill=(146,104,74)); d.rectangle([22*q,114*q,54*q,126*q],fill=(150,130,128)); d.rectangle([22*q,114*q,54*q,117*q],fill=(200,184,178))
    for i in range(330): a=r.random()*6.28; k=r.random()**.6; x,y=38+math.cos(a)*k*33,42+math.sin(a)*k*38; s=2.5+r.random()*4; c=(int(66+50*r.random()),int(96+56*r.random()),int(60+26*r.random())) if r.random()<.86 else (236,170,90); d.ellipse([(x-s)*q,(y-s*.8)*q,(x+s)*q,(y+s*.8)*q],fill=c)
def column(d,q):
    R=lambda a,b,c,e,k:d.rectangle([a*q,b*q,c*q,e*q],fill=k); R(4,12,40,92,(60,86,96)); R(4,12,9,92,(110,140,150)); R(9,20,37,60,(255,206,110)); d.ellipse([15*q,28*q,31*q,46*q],fill=(214,60,50)); d.ellipse([19*q,32*q,27*q,42*q],fill=(255,240,200)); R(9,64,37,86,(120,190,214)); R(12,70,34,73,(250,250,250)); R(12,77,28,80,(250,250,250)); R(1,8,43,14,(44,62,72)); d.pieslice([4*q,-4*q,40*q,20*q],180,360,fill=(64,150,130)); R(2,90,42,96,(44,62,72))
def fountain(d,q):
    d.ellipse([2*q,58*q,94*q,84*q],fill=(168,156,160)); d.ellipse([7*q,59*q,89*q,79*q],fill=(70,120,170)); d.rectangle([43*q,34*q,53*q,68*q],fill=(190,178,180)); d.ellipse([28*q,30*q,68*q,42*q],fill=(190,178,180)); d.ellipse([32*q,30*q,64*q,38*q],fill=(110,170,214))
    for a in np.linspace(-1,1,9):
        for t in np.linspace(0,1,16): x=48+a*34*t; y=32-70*t*(1-t)*.62*(1.4-abs(a))+t*t*34; d.ellipse([(x-1.5)*q,(y-1.5)*q,(x+1.5)*q,(y+1.5)*q],fill=(210,238,255))
LOOK[3]=dict(fog=(34,24,52),
 tex={'BRICK1':bricks(1,(136,78,72),.5),'BRICK2':bricks(2,(104,92,122),.62),'BRICK3':bricks(9,(120,104,92),.4),'SHOP1':bricks(3,(136,78,72),.8,('CAFE',(120,230,250),(232,84,60))),'SHOP2':bricks(4,(104,92,122),.8,('LENSES',(255,206,90),(60,140,190))),'SHOP3':bricks(5,(120,104,92),.8,('ONE HOUR PHOTO',(255,120,190),(90,150,90))),'CONCW':pic(concrete,128,128),'CINEW':pic(cinema,128,128),'GATE5':shopgate('film','ROAD CLOSED'),'GATE6':shopgate('film','FILM LAB'),'SKY3':loop(T.sky_city())},
 flat={'CROAD':T.road(),'CLANE':T.lane(),'CLANEV':lane2(),'CPAVE':paving(),'CGRASS':T.grass(0)*.62+np.array((10,8,34)),'CPLAZA':plazaflat(),'CCONC':conc((112,108,118)),'CCARP':carpet(),'CDARK':metal((58,40,58),20),'CLAMP':np.where(np.abs(np.mgrid[:64,:64][1]-32)[...,None]<9,np.array((255,244,206.)),conc((96,92,104))),**{f'LAVA{i+1}':ripple((64,104,160),(190,220,250),i,1.0) for i in range(4)}},
 prop=[('LAMP',T.lamp,50,128,25,126),('TAXI',T.taxi,110,48,55,46),('HYDR',hydrant,26,38,13,37),('CONE',cone,26,35,13,34),('BINS',bin_,28,42,14,40),('TREE',tree,76,128,38,125),('POST',column,44,98,22,95),('FOUN',fountain,96,86,48,80)])
