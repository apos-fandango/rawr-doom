# Colours and the finished file. Read by build_wad.py.
# 256 colours: the first part is shared by dinosaurs, cameras and the bottom bar, the rest belongs to the level.
fixed=np.array([(0,0,0),(255,122,80),(110,236,120),(255,255,255),(86,196,92),(230,170,50),(214,60,40),(12,12,14),(240,238,232)]); NS,NL=152,104
W3=np.array((.55,.77,.45)); rng=np.random.default_rng(99)
def pick(px,counts,n):
    smp=np.concatenate([q[rng.integers(0,len(q),m)] for q,m in zip(px,counts)]); smp=smp[:len(smp)//256*256]
    q=Image.fromarray(smp.reshape(-1,256,3).astype(np.uint8)).quantize(n,method=Image.Quantize.MEDIANCUT,kmeans=6,dither=0); p=np.array(q.getpalette()[:n*3]).reshape(-1,3); return p[np.argsort(p@np.array((.3,.59,.11)))]
solid_=lambda a:a[a[...,3]>127][:,:3]
shared=[np.concatenate([solid_(a) for n,(a,_,_) in art.items() if n.startswith(p)]) for p in [d[0] for d in DINOS]+['CAM',('ST','BIG','SML','THM','LB'),('FILM','FBOX','BAT','LENS','MOTR','TELE','FLSH','VIEW','BULB','SHEE'),('MAPP','MK')]]
SH=pick(shared,[9000,9000,5000,6000,8000,7000,3000,7000,3000,12000,8000,9000,6000],NS-9)
props={}; PALS={}
for n,L_ in LOOK.items():
    for lump,fn,w,h,lo,to in L_['prop']:
        a=np.asarray(T.mk(fn,w,h)).astype(np.uint8); props[lump]=(n,a,lo,to)
    imgs=[np.clip(v,0,255).reshape(-1,3) for v in L_['tex'].values()]+[np.clip(v,0,255).reshape(-1,3) for v in L_['flat'].values()]+[solid_(a) for m,a,_,_ in props.values() if m==n]
    P=np.zeros((256,3),int); P[:9]=fixed; P[9:NS]=SH; P[NS:NS+NL]=pick(imgs,[9000 if k.startswith('SKY') else 5200 for k in L_['tex']]+[3600]*len(L_['flat'])+[4000]*len(L_['prop']),NL); PALS[n]=P
def near(rgb,P,upto):
    rgb=np.asarray(rgb,float).reshape(-1,3); u,inv=np.unique(np.round(rgb).astype(int),axis=0,return_inverse=True); out=np.zeros(len(u),np.uint8); Q=P[:upto]*W3
    for i in range(0,len(u),4096): out[i:i+4096]=(((u[i:i+4096,None]*W3)-Q[None])**2).sum(-1).argmin(1)
    return out[inv.ravel()]
def index(a,n=0): return near(np.clip(a[...,:3],0,255),PALS[n or 1],256 if n else NS).reshape(a.shape[:2])     # level 0 = shared
def cmaps(n):
    P,fog=PALS[n],np.array(LOOK[n]['fog']); o=b''
    for l in range(32): t=l/31; o+=near(P*(1-.90*t)+fog*(.55*t),P,256).tobytes()
    g=P@np.array((.3,.59,.11)); o+=near(np.stack([255-g]*3,1),P,256).tobytes(); o+=bytes(256); return o
def playpals(n):
    P=PALS[n]; Q=[P]+[P+(np.array((226,70,40))-P)*k/11 for k in range(1,9)]+[P+(np.array((255,255,250))-P)*k for k in(.14,.3,.5,.72)]+[P+(np.array((120,230,130))-P)*.16]
    return b''.join(np.clip(p,0,255).astype(np.uint8).tobytes() for p in Q)
def patch(a,lo,to,n=0):
    h,w=a.shape[:2]; ix=index(a,n); op=a[...,3]>127; cols=b''; off=[]; base=8+4*w; memo={}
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
TEX=[(k,n,v) for n,L_ in LOOK.items() for k,v in L_['tex'].items()]; pn=[k for k,_,_ in TEX]
tx=[('AADUMMY',64,64,0)]+[(k,v.shape[1],v.shape[0],i) for i,(k,_,v) in enumerate(TEX)]; t1=b''; to=[]; o=4+4*len(tx)
for k,w,h,i in tx: b=s8(k)+struct.pack('<ihhih',0,w,h,0,1)+struct.pack('<5h',0,0,i,1,0); to.append(o+len(t1)); t1+=b
rgba=lambda v:np.dstack([np.clip(v,0,255),np.full(v.shape[:2],255)])
Lm=[]
for n in MAPS: s_='' if n==1 else str(n); Lm+=[(('PLAYPAL' if n==1 else f'PLAYPA{n}'),playpals(n)),(('COLORMAP' if n==1 else f'COLORMA{n}'),cmaps(n))]
for n in MAPS: Lm+=MAPS[n]
Lm+=[('TEXTURE1',struct.pack('<i',len(tx))+struct.pack(f'<{len(tx)}i',*to)+t1),('PNAMES',struct.pack('<i',len(pn))+b''.join(s8('W_'+p) for p in pn))]
items=('FILM','FBOX','BATS','BATL','LENS','MOTR','TELE','FLSH','VIEW','BULB','SHEE'); issp=lambda k:len(k)>=6 and (k[:4] in items or k[:4] in {d[0] for d in DINOS})
Lm+=[(k,patch(*v)) for k,v in art.items() if not issp(k)]
sp_=[(k,patch(*v)) for k,v in art.items() if issp(k)]+[(k+'A0',patch(a,lo,to_,n)) for k,(n,a,lo,to_) in props.items()]
Lm+=[('S_START',b'')]+sorted(sp_)+[('S_END',b''),('P_START',b'')]+[('W_'+k,patch(rgba(v),0,0,n)) for k,n,v in TEX]+[('P_END',b''),('F_START',b''),('F_SKY1',bytes(4096))]+[(k,index(np.clip(v,0,255),n).tobytes()) for n,L_ in LOOK.items() for k,v in L_['flat'].items()]+[('F_END',b'')]
b=wad(Lm); open(OUT,'wb').write(b); import zlib; print(f'{OUT}: {len(b)} bytes, {len(zlib.compress(b,9))} compressed, {len(Lm)} lumps')
if PREV:
    os.makedirs(PREV,exist_ok=True)
    for kind,col in(('rex','green'),('trike','sand'),('long','blue'),('ptero','pink')):           # entrance art for the app
        for nme,kw in dict(walk0=(90,0),walk1=(90,1),walk2=(90,2),walk3=(90,3),turn=(45,None),front=(0,None)).items(): T.sp(kind,col,kw[0],kw[1]).save(f'{PREV}/{kind}_{nme}.png')
        T.sp(kind,col,0,None,jaw=1,arm=1).save(f'{PREV}/{kind}_roar0.png'); T.sp(kind,col,20,None,jaw=1,arm=1).save(f'{PREV}/{kind}_roar1.png')
    ks=[k for k,_,_ in TEX]; S=Image.new('RGB',(7*132,((len(ks)+6)//7)*132))
    for i,(k,n,v) in enumerate(TEX): S.paste(Image.fromarray(PALS[n][index(np.clip(v,0,255),n)].astype(np.uint8)).crop((0,0,128,128)),((i%7)*132,i//7*132))
    S.save(PREV+'/tex.png'); S=Image.new('RGB',(10*114,300),(120,120,130))
    for i,(k,(n,a,_,_)) in enumerate(props.items()): m=Image.fromarray(np.dstack([PALS[n][index(a,n)],a[...,3]]).astype(np.uint8)); S.paste(m,((i%10)*114,(i//10)*156),m)
    S.save(PREV+'/props.png')
