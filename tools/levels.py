# The three levels, drawn on a grid of 64-unit cells (y grows to the north), and the compiler that turns them into Doom maps.
C=64; s8=lambda s:s.encode().ljust(8,b'\0')
class Grid:
    def __init__(s,w,h): s.W,s.H=w,h; s.g=np.full((h,w),'#'); s.yy,s.xx=np.mgrid[:h,:w]
    def blob(s,cx,cy,rx,ry,ch,only=None):
        m=((s.xx+.5-cx)/rx)**2+((s.yy+.5-cy)/ry)**2<1
        if only: m&=np.isin(s.g,list(only))
        s.g[m]=ch
    def path(s,pts,r,ch,only=None):
        for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
            for t in np.linspace(0,1,60): s.blob(x0+(x1-x0)*t,y0+(y1-y0)*t,r,r,ch,only)
    def box(s,x0,y0,x1,y1,ch): s.g[y0:y1+1,x0:x1+1]=ch        # both corners included
    def edge(s): s.g[0,:]=s.g[-1,:]=s.g[:,0]=s.g[:,-1]='#'
    def free(s,x,y,r,ch):
        for dx in(-r,0,r):
            for dy in(-r,0,r):
                i,j=int(y+dy),int(x+dx)
                if not(0<=i<s.H and 0<=j<s.W) or s.g[i,j] not in ch: return False
        return True
def compile_level(n,G_,KIND,solid,wall,step,gates,things,deco,rg,need,start,first):
    """first: what the first gate wants (camera slot or -1, number of dinosaurs). KIND: letter -> floor, ceiling, floor picture, ceiling picture, light, tag (1, 2 gates; 3 the way out; 9 doors that open by themselves), Doom's light effect"""
    g,GW,GH=G_.g,G_.W,G_.H; sec=-np.ones((GH,GW),int); secs=[]; doors=0
    for y in range(GH):
        for x in range(GW):
            if g[y,x]=='#' or sec[y,x]>=0: continue
            st=[(y,x)]; sec[y,x]=len(secs)
            while st:
                a,b=st.pop()
                for p,q_ in((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if g[p,q_]==g[y,x] and sec[p,q_]<0: sec[p,q_]=len(secs); st.append((p,q_))
            k=tuple(KIND[g[y,x]])+(0,)*(7-len(KIND[g[y,x]]))
            if k[5]==9: doors+=1; k=k[:5]+(9+doors,)+k[6:]
            secs.append(k)
    edges=[]                                                   # (v1,v2,front sector,back sector); front = right of v1->v2
    for y in range(GH-1):
        for x in range(GW-1):
            a,b=sec[y,x],sec[y,x+1]                            # vertical edge at x+1
            if a!=b:
                v0,v1=(x+1,y),(x+1,y+1); edges.append((v0,v1,b,a) if b>=0 else (v1,v0,a,b))
            a,b=sec[y,x],sec[y+1,x]                            # horizontal edge at y+1
            if a!=b:
                v0,v1=(x,y+1),(x+1,y+1); edges.append((v0,v1,a,b) if a>=0 else (v1,v0,b,a))
    nb={}
    for a,b,_,_ in edges: nb.setdefault(a,set()).add(b); nb.setdefault(b,set()).add(a)
    built=set()
    for y in range(GH):
        for x in range(GW):
            if g[y,x] in solid: built|={(x,y),(x+1,y),(x,y+1),(x+1,y+1)}
    pos={v:np.array(v,float) for v in nb}
    for _ in range(3):
        new={}
        for v,p in pos.items():
            if v in built: new[v]=p; continue
            t=p*.45+.55*np.mean([pos[n_] for n_ in nb[v]],0); dl=t-np.array(v); new[v]=np.array(v)+np.clip(dl,-.42,.42)
        pos=new
    for v in pos:
        if v not in built: pos[v]=pos[v]+(rg.random(2)-.5)*.10
    vid={}; verts=[]
    def vi(v):
        if v not in vid: vid[v]=len(verts); p=pos[v]*C; verts.append((int(round(p[0]))-GW*32,int(round(p[1]))-GH*32))
        return vid[v]
    nxt={a:i for i,(a,b,f,k) in enumerate(edges) if k<0}; offs={}
    for i,(a,b,f,k) in enumerate(edges):                        # wall pattern runs on from line to line
        if k<0 and i not in offs:
            o=0; j=i
            while j is not None and j not in offs:
                offs[j]=int(o)%128; o+=np.hypot(*((pos[edges[j][1]]-pos[edges[j][0]])*C)); j=nxt.get(edges[j][1])
    lines=b''; sides=[]
    def side(off,up,lo,mid,s): sides.append(struct.pack('<hh',off,0)+s8(up)+s8(lo)+s8(mid)+struct.pack('<h',s)); return len(sides)-1
    def gatetex(a,b,f,k):                                      # a gate or door is two cells wide: which half is this?
        for s in(f,k):
            t=secs[s][5]
            if t in(1,2) or t>9:
                cells=np.argwhere(sec==s); ax=1 if a[0]==b[0] else 0; col=0 if ax==1 else 1; lo_,hi_=cells[:,col].min(),cells[:,col].max()+1
                return gates[min(t,3)-1],lo_,hi_,ax
    for i,(a,b,f,k) in enumerate(edges):
        if k<0: r=side(offs[i],'-','-',wall(a,b,secs[f]),f); lines+=struct.pack('<7H',vi(a),vi(b),1,0,0,r,65535)
        else:
            up,lo=step(secs[f],secs[k]); o1=o2=0; gt=gatetex(a,b,f,k)
            if gt: up,l_,h_,ax=gt; o1=(a[ax]-l_)*64 if b[ax]>a[ax] else (h_-a[ax])*64; o2=(b[ax]-l_)*64 if a[ax]>b[ax] else (h_-b[ax])*64
            r=side(o1,up,lo,'-',f); l=side(o2,up,lo,'-',k); lines+=struct.pack('<7H',vi(a),vi(b),4,0,0,r,l)
    tl=[]; th=b''
    def put(x,y,t,ang=90,fl=7):
        nonlocal th; th+=struct.pack('<5h',int(x*C)-GW*32,int(y*C)-GH*32,ang,t,fl); tl.append((x,y,t))
    put(*start[:2],1,start[2]); things(put)
    walk=''.join(k for k in KIND); D_={d[4] for d in DINOS}|{1}
    bad=[(x,y,t) for x,y,t in tl if not G_.free(x,y,.5 if t in D_ else .25,walk)]; assert not bad,('things inside a wall in level',n,bad)
    deco(put,tl,rg)
    sectors=b''.join(struct.pack('<hh',f,c)+s8(ft)+s8(ct)+struct.pack('<3h',l,sp,tag) for f,c,ft,ct,l,tag,sp in secs)
    MAP=[(f'E1M{n}',b''),('THINGS',th),('LINEDEFS',lines),('SIDEDEFS',b''.join(sides)),('VERTEXES',b''.join(struct.pack('<hh',*v) for v in verts)),('SEGS',b''),('SSECTORS',b''),('NODES',b''),('SECTORS',sectors),('REJECT',b''),('BLOCKMAP',b'')]
    open(os.path.join(HERE,'..','native',f'test_level{n}.txt'),'w').write(f'{GW} {GH} {need} {first[0]} {first[1]}\n'+'\n'.join(''.join(r) for r in g)+'\n')      # for the test player
    tmp=OUT+'.map.wad'; open(tmp,'wb').write(wad(MAP,b'PWAD')); subprocess.run([ZD,'-R','-o',tmp+'2',tmp],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); MAP=unwad(open(tmp+'2','rb').read()); os.remove(tmp); os.remove(tmp+'2')
    dn=sum(t in D_ for _,_,t in tl)-1; print(f'level {n}: {len(secs)} sectors, {len(edges)} lines, {len(tl)} things, {dn} dinosaurs, segs {len(dict(MAP)["SEGS"])//12}, subsectors {len(dict(MAP)["SSECTORS"])//4}')
    if PREV:
        S=14; m=Image.new('RGB',(GW*S,GH*S),(20,30,34)); d=ImageDraw.Draw(m); fl=LOOK[n]['flat']
        for y in range(GH):
            for x in range(GW):
                if g[y,x]!='#': k=KIND[g[y,x]]; c=fl[k[2]].reshape(-1,3).mean(0)*(.35+.65*k[4]/255) if k[5]!=3 else np.array((255,240,180)); c=np.array((240,140,40)) if k[5] in(1,2) else np.array((90,200,220)) if k[5]==9 else c; d.rectangle([x*S,(GH-1-y)*S,x*S+S,(GH-y)*S],fill=tuple(int(v) for v in c))
        for a,b_,f,k in edges:
            p,q2=pos[a]*S,pos[b_]*S; d.line([p[0],GH*S-p[1],q2[0],GH*S-q2[1]],fill=(255,255,255) if k<0 else (30,30,30),width=2 if k<0 else 1)
        for x,y,t in tl:
            c=(255,255,255) if t==1 else (255,60,60) if t in D_ else (250,220,60) if t in(2001,2002,2003,2004,2006) else (240,120,220) if 2000<t<2100 else (10,60,30); r=5 if t in D_ else 5 if 2000<t<2007 else 3; d.ellipse([x*S-r,(GH-y)*S-r,x*S+r,(GH-y)*S+r],fill=c,outline=(0,0,0))
        m.save(f'{PREV}/map{n}.png')
    return MAP
def wad(lumps,kind=b'IWAD'):
    body=b''; dr=b''
    for n_,b in lumps: dr+=struct.pack('<ii',12+len(body),len(b))+s8(n_); body+=b+bytes(-len(b)%4)
    return struct.pack('<4sii',kind,len(lumps),12+len(body))+body+dr
def unwad(b):
    _,n_,o=struct.unpack('<4sii',b[:12]); return [(b[p+8:p+16].rstrip(b'\0').decode(),b[s:s+z]) for p in range(o,o+16*n_,16) for s,z in[struct.unpack('<ii',b[p:p+8])]]
def many(put,t,pts):
    for p in pts: put(p[0],p[1],t,*(p[2:3]))
FILM,FBOX,BATS,BATL,BULB,SHEET,WIDE,MOTOR,FLASH,TELE,VIEW=2007,2048,2011,2012,2010,2047,2001,2002,2003,2004,2006
REX,TRI,REXB,TRIV,LON,PTE,REXS,LONP,PTEB=[d[4] for d in DINOS]
MAPS={}
# ================================================================ 1: the jungle, exactly as played on Dec 30, 2026
# The level has its own dice, so changing a picture never moves a wall or a palm.
rg=np.random.default_rng(); rg.bit_generator.state={'bit_generator':'PCG64','state':{'state':208026945677004449915803405425598666985,'inc':207986613836325071356495603179038742605},'has_uint32':0,'uinteger':3682208729}
J=Grid(60,50); blob,path,g=J.blob,J.path,J.g
# The way: start glade > ruins (wide lens) > gate 1 (needs the lens) > valley (motor drive in a nook) > nest clearing > courtyard > gate 2 (18 dinosaurs) > beach > the boat
blob(12,6,6,4.4,'.'); path([(12,8),(12,14)],1.9,'.'); blob(13,16,8.5,5.2,'.'); path([(16,7),(21,7)],1.6,'.'); blob(23,6.2,4.4,3.4,'.')          # start, glade, side nook
path([(9,20),(8,24)],1.8,'.'); blob(8,26.5,5.6,5.0,'.'); path([(20,16),(25,16)],1.8,'.')                                                   # pond nook, way to the ruins
path([(38,16),(44,13)],1.9,'.'); blob(45.5,9.5,8,5.6,'.'); path([(47,13),(51,19)],2.0,'.'); blob(51.5,20.5,5.2,4.8,'.'); path([(52,10),(55.5,6)],1.5,'.'); blob(55.8,5.4,2.7,2.9,'.')   # valley
path([(51,24),(47,30)],1.8,'.'); blob(45,31,6.4,4.6,'.'); path([(47,33),(51,39)],1.7,'.'); blob(52,41.5,5.6,5.0,'.')                        # tusk meadow, far nook
path([(42,33),(38,37)],2.0,'.'); blob(35,38.5,8.0,6.0,'.'); blob(9.5,41,7.6,6.0,'s')                                                       # nest clearing, beach
path([(12,4),(12,10),(13,16),(24,16)],1.05,'p','.'); path([(12,17),(9,20),(8,24)],1.05,'p','.'); path([(12,7),(21,7)],.8,'p','.'); path([(37,16),(44,12),(48,14),(51,19),(51,24),(46,30),(41,34),(36,38),(28,40)],1.05,'p','.'); path([(47,33),(51,40)],.85,'p','.')
blob(6.8,27.6,2.9,2.7,'w','.p'); blob(46.5,8.3,3,1.9,'h','.'); blob(47,8.2,1.6,1.0,'H','h'); blob(36,42.6,3.6,1.6,'h','.'); blob(53.5,43.5,2.8,1.7,'h','.'); blob(4,41,3.6,5.2,'w','s'); blob(8.6,41,1.5,1.5,'X','s')
g[11:21,25:34]='r'; g[15:18,28:31]='R'; g[15:17,24]='d'; g[12,27]=g[12,31]=g[19,27]=g[19,31]='#'; g[13:19,35:38]='R'; g[15:17,34]='A'      # ruins
g[37:44,20:27]='R'; g[39:41,27]='R'; g[38,22]=g[42,22]=g[38,25]=g[42,25]='#'; g[40:42,19]='B'; g[40:42,16:19]=np.where(g[40:42,16:19]=='#','s',g[40:42,16:19]); J.edge()
def jt(th):
    many(th,REX,((10.5,18.5,300),(18,13.8,200),(10.6,24.2,270),(27.2,14,180),(33.2,17.4,225),(43,7.4,180),(50.2,8,180),(48.6,11.8,225),(42.6,11.8,180),(53.5,22,225),(30.5,41,0),(38.5,41.2,300),(50.5,44,270),(55,40.5,200)))
    many(th,TRI,((24.6,5.6,180),(9.6,29.4,270),(29.6,13.6,90),(39.6,8.6,0),(50.6,17.6,250),(55.6,4.6,110),(43.4,29.2,45),(46.6,33.4,270),(33.2,36.2,20),(54,37.8,150)))
    many(th,FILM,((7.6,16),(23.4,7.6),(6,30.6),(26.4,19.6),(41,14.4),(53.4,18.4),(41.6,30.6),(36.4,35.2),(24,41.4))); th(52.6,44.4,FBOX)
    many(th,BATS,((16.5,18.6),(11.4,28.6),(33,13),(46.8,8.2),(48.4,20.4),(48.6,30),(30.4,37),(56,43))); many(th,BATL,((29.5,16.5),(21.2,38.4)))
    th(32.5,11.7,WIDE); th(56.4,6.3,MOTOR); th(36.2,40.2,48); th(6.9,41,30)                                                                 # lens, motor drive, nest, boat
def jd(th,tl,rg):
    n=0
    for _ in range(9000):
        x,y=rg.random()*60,rg.random()*50; t=54 if n%4==0 else 47; r,gap=(.8,3.0) if t==54 else (.45,1.5)
        if n<150 and J.free(x,y,r,'.h') and all((x-a)**2+(y-b)**2>(gap if k in(54,47) else 1.5)**2 for a,b,k in tl): th(x,y,t); n+=1
MAPS[1]=compile_level(1,J,{'.':(0,128,'GRASS','F_SKY1',236,0),'p':(0,128,'DIRT','F_SKY1',240,0),'w':(-10,128,'FWATER1','F_SKY1',240,0),'h':(22,128,'GRASS','F_SKY1',240,0),'H':(44,128,'GRASS','F_SKY1',248,0),'s':(0,128,'SAND','F_SKY1',255,0),'X':(0,128,'SAND','F_SKY1',255,3),
 'r':(0,112,'SLABF','SLABF',184,0),'R':(0,128,'SLABF','F_SKY1',236,0),'d':(0,80,'SLABF','SLABF',190,0),'A':(0,0,'SLABF','SLABF',210,1),'B':(0,0,'SLABF','SLABF',220,2)},'rRdABX',
 lambda a,b,s:'SLAB' if 'SLABF' in s[2:4] else 'LEAFR' if (math.sin(a[0]*.55)+math.sin(a[1]*.47+2))>1.15 else 'LEAF',
 lambda f,k:('SLAB','SLAB' if 'SLABF' in(f[2],k[2]) else 'LEAF'),('GATE1','GATE2','-'),jt,jd,rg,18,(12,3.6,90),(1,0))
# ================================================================ 2: the lab
# Lift hall > hall of tanks > server room in the dark (flash gun), nursery, greenhouse (telephoto) > light sensor gate (needs the flash gun) > great hall > gate 2 (20 dinosaurs) > lift
L=Grid(56,50); b=L.box
b(3,4,10,11,'r'); b(5,6,8,9,'l'); b(11,7,11,8,'='); b(12,6,17,9,'c'); b(18,7,18,8,'=')                                                    # arrival, corridor
b(19,3,32,13,'r'); [b(x,y,x+1,y+1,'l') for x in(21,25,29) for y in(5,10)]; [b(x,7,x+1,8,'#') for x in(23,27)]                               # hall of tanks
b(33,7,33,8,'='); b(34,3,50,17,'g'); L.blob(42,10,5.0,3.4,'y','g'); L.blob(42.5,10.2,2.4,1.5,'Y','y'); L.path([(34,8),(37,8),(40,14.6),(46,14.6),(49,9),(47,4.6),(38,4.6),(36,7)],.95,'q','g')     # greenhouse
b(24,14,25,14,'='); b(22,15,27,20,'c'); b(24,17,25,18,'l'); b(21,17,21,18,'='); b(4,14,20,26,'n'); [b(x,y,x+1,y+1,'u') for x in(6,11,16) for y in(16,22)]; b(9,19,9,21,'#'); b(14,19,14,21,'#')            # hub, nursery
b(28,17,28,18,'='); b(29,20,32,20,'c'); b(29,16,32,21,'c'); b(33,18,33,19,'='); b(34,19,50,26,'k'); [b(x,y,x+3,y,'#') for x in(36,42) for y in(21,23,25)]; b(48,21,48,25,'#')    # server room
b(24,21,25,21,'A'); b(22,22,27,24,'c'); b(24,25,25,25,'='); b(24,26,25,27,'c'); b(12,28,42,43,'M'); [b(x,y,x+1,y+1,'m') for x in(15,21,27,33,38) for y in(30,35,40)]; [b(x,y,x+1,y+1,'#') for x in(18,30) for y in(32,38)]; L.blob(25,36.5,3.2,2.2,'w','M')
b(43,34,43,35,'='); b(44,31,52,39,'g'); b(46,33,50,37,'y')                                                                              # small garden off the great hall
b(11,40,11,41,'='); b(7,38,10,43,'c'); b(7,34,8,37,'c'); b(7,33,8,33,'B'); b(5,29,10,32,'c'); b(6,30,9,31,'X'); L.edge()                      # to the lift
def lt(th):
    many(th,REXB,((22,11,270),(30,4.8,180),(26.4,12.2,225),(14.6,7.6,180),(23,19.6,270),(30.6,17.2,180),(15.4,40.6,0),(28,30,270),(40.6,41,200),(9,41.6,0)))
    many(th,TRIV,((8,24.4,315),(18,16,200),(13,24.8,270),(40.6,24.2,180),(41,20.2,180),(34.6,30.4,200),(21,35,315),(48,32,180)))
    many(th,LON,((38,12,180),(47.4,6.4,200),(48,14,180),(36,38,180),(17,30,0),(25,41,270)))
    many(th,PTE,((44.6,5.4,180),(37,15.4,0),(31,41.4,250),(38,32.4,200),(49.4,38,200)))
    many(th,FILM,((20,12.4),(35.4,16),(5,19.6),(19.4,25),(49.6,25.6),(13.4,28.4),(41.4,28.4),(45,32),(23,23))); many(th,FBOX,((42.4,10.4),(50,36)))
    many(th,BATS,((31.4,12.4),(5,15.4),(34.8,25.4),(49.6,16),(22.6,42),(41,38),(26.6,15.6))); many(th,BATL,((12,20.4),(45,38.6)))
    many(th,BULB,((38,24.6),(46.6,20.4),(49.4,19.8),(32,17.6),(27,22.6),(13.6,42),(41,30.4),(8,36))); th(46.6,25.6,FLASH); th(49.4,4.4,TELE)
    many(th,6001,((21.6,3.9),(28.4,3.9),(4.4,10.4),(9.4,4.6),(13.4,14.8),(33,42.4),(18.4,42.4))); many(th,6002,((5,17.2),(8.2,15),(12.4,23.4),(17.4,20.4),(6.4,25.4),(19.4,22.4),(10.6,17.4)))
    many(th,6003,((32.4,3.6),(29.6,20.6),(35,20),(50,24),(12.6,38),(42,42.6),(23,15.6))); many(th,6004,((10.2,10.6),(12.8,6.6),(19.6,3.6),(27.4,20.4),(41.2,26.4),(12.8,28.7),(9.8,32.2)))
def ld(th,tl,rg):
    n=0
    for _ in range(4000):
        x,y=rg.random()*56,rg.random()*50; t=6005 if n%5==0 else 6006; r,gap=(.8,2.6) if t==6005 else (.45,1.4)
        if n<46 and L.free(x,y,r,'gyY') and all((x-a)**2+(y-b)**2>(gap if k in(6005,6006) else 1.4)**2 for a,b,k in tl): th(x,y,t); n+=1
def lw(a,b,s):
    if s[2]=='LMETAL' and s[4]<150: return 'LABSRV'
    if s[3]=='F_SKY1': return 'LABGLS'
    if s[2]=='LWARM': return 'LABTNK'
    h=(int(a[0])//2*7+int(a[1])//2*5)%6; return 'LABMON' if h==0 else 'LABTNK' if h==1 and s[1]>110 else 'LABWAL'
MAPS[2]=compile_level(2,L,{'r':(0,128,'LTILE','LCEIL',212,0),'l':(0,128,'LTILE','LLAMP',250,0),'c':(0,112,'LTILE','LCEIL',196,0),'n':(0,128,'LWARM','LCEIL',204,0),'u':(0,128,'LWARM','LLAMP',250,0),'k':(0,112,'LMETAL','LMETAL',112,0,17),
 'g':(0,160,'LGRASS','F_SKY1',236,0),'q':(0,160,'LTILE','F_SKY1',240,0),'y':(20,160,'LGRASS','F_SKY1',240,0),'Y':(40,160,'LGRASS','F_SKY1',250,0),'M':(0,192,'LTILE','LCEIL',204,0),'m':(0,192,'LTILE','LLAMP',250,0),'w':(-14,192,'NUKAGE1','LCEIL',240,0),
 '=':(0,0,'LMETAL','LMETAL',200,9),'A':(0,0,'LMETAL','LMETAL',210,1),'B':(0,0,'LMETAL','LMETAL',210,2),'X':(0,112,'LEXIT','LLAMP',250,3)},'rlcnukgqyYMmw=ABX',lw,
 lambda f,k:('LABWAL','LABWAL'),('GATE3','GATE4','LABDOR'),lt,ld,np.random.default_rng(22),20,(4.6,7.5,0),(5,0))
# ================================================================ 3: the city at dusk
# First avenue > side streets and garage > road block (8 dinosaurs) > second avenue, cinema (view camera), square > third avenue > the film lab (24 dinosaurs)
Y=Grid(62,54); b=Y.box
def avenue(x0,x1,y):                                            # seven cells deep: pavement, road, middle line, road, pavement
    b(x0,y,x1,y+6,'s'); b(x0,y+1,x1,y+5,'o'); b(x0+2,y+3,x1-2,y+3,'l')
def street(x,y0,y1): b(x,y0,x+6,y1,'s'); b(x+1,y0,x+5,y1,'o'); b(x+3,y0+2,x+3,y1-2,'v')
avenue(3,57,4); avenue(3,57,22); avenue(3,57,41); street(27,11,21); street(3,29,40); street(51,29,40); b(28,5,32,9,'o'); b(28,23,32,27,'o'); b(4,23,8,27,'o'); b(52,23,56,27,'o'); b(4,42,8,46,'o'); b(52,42,56,46,'o')
b(27,14,33,14,'#'); b(28,14,31,14,'A'); b(28,13,31,13,'K'); b(28,15,31,15,'K')                                                                                                  # road block
[b(x,4,x+7,4,'t') for x in(8,38)]; [b(x,28,x+7,28,'t') for x in(18,34)]; [b(x,22,x+5,22,'t') for x in(12,44)]; b(40,47,47,47,'t'); b(12,47,17,47,'t'); b(26,47,33,47,'t')          # low shops
b(38,11,39,11,'i'); b(37,12,56,19,'i'); [b(x,y,x,y,'#') for x in(41,46,51) for y in(14,17)]; [b(x,15,x+2,16,'j') for x in(38,43,48,53)]                          # garage
b(12,11,13,11,'z'); b(6,12,22,19,'p'); Y.blob(14,15.6,4.2,2.6,'q','p'); b(12,11,13,15,'q'); Y.blob(16.5,16,1.9,1.4,'w','qp')                                    # little park
b(18,29,19,29,'C'); b(12,30,25,38,'C'); [b(x,y,x+2,y,'#') for x in(14,20) for y in(33,36)]                                                                      # cinema
b(36,29,37,29,'z'); b(32,30,46,38,'z'); Y.blob(39,34,2.6,2.0,'f','z'); b(47,33,50,34,'z')                                                                       # square
[b(x,y,x+1,y,'L') for x in(6,14,22,36,46,54) for y in(4,10,22,28,41,47) if Y.g[y,x]=='s' and Y.g[y,x+1]=='s']; [b(x,y,x,y+1,'L') for x in(3,9,51,57) for y in(32,37) if Y.g[y,x]=='s']
b(29,48,30,48,'B'); b(26,49,33,51,'x'); b(28,50,31,51,'X'); Y.edge()
def ct(th):
    many(th,REXS,((16,8,180),(24,6,180),(35.4,8.4,180),(49,7,180),(43.4,18,180),(54.6,13.4,200),(10,24,0),(24,26,180),(41,24.4,180),(6,34,90),(16,31.6,270),(34,36,0),(54,36,90),(20,44,180),(38,45,180)))
    many(th,TRI,((20,13.4,200),(48.4,13.4,180),(30,19,90),(47,26,180),(23.4,35,180),(54.4,31,90),(10,45,0),(48,43,180)))
    many(th,LONP,((9,17.4,315),(41.6,33,180),(6.4,43.4,0),(33,43.4,180),(17,25.4,0)))
    many(th,PTEB,((29.6,8,180),(52.4,6,180),(35.4,25,180),(43.4,36.6,180),(12,43,0),(26,43.6,0),(5.4,31,90)))
    many(th,FILM,((7,8.4),(21.6,18.6),(39,18.6),(53.4,18.6),(4.4,27),(24.6,31),(45.4,31),(55.6,27),(9,39),(56,45.4))); many(th,FBOX,((55,15),(13,37.4)))
    many(th,BATS,((13,9.4),(7,13.4),(47.4,18.4),(21,23.4),(49.6,27.4),(33,31),(53,39.4),(22,46.4),(44,42.4))); many(th,BATL,((56,8.6),(23.6,37.6),(45.6,37.4)))
    many(th,BULB,((37.8,13),(50,18.6),(26,24.6),(13,31),(45,33),(57,43),(3.6,43.4))); many(th,SHEET,((25,37.6),(56.4,12.8),(39,30.8),(4.4,46.4),(55.4,46.6))); th(13.4,34.6,VIEW)
    many(th,6007,[(x+(.3 if x==3 else .7 if x==57 else .5),y+({4:.3,22:.3,41:.3,10:.7,28:.7,47:.7}.get(y,.5))) for x,y in((6,4),(14,10),(22,4),(36,10),(46,10),(54,10),(14,28),(22,28),(46,28),(6,28),(54,22),(36,22),(22,41),(46,41),(14,41),(54,47),(3,33),(57,33),(3,38),(57,38))]); many(th,6008,((19,6),(45,8.6),(38.6,26),(13.6,23.8),(44.4,45.6),(53.4,34),(55.8,19.2)))
    many(th,6009,((26,4.3),(34.4,10.7),(10.4,22.3),(42.4,28.7),(24.6,47.7),(50.4,41.3))); many(th,6010,((28.6,13.4),(31.8,13.2),(30.4,13.6),(28.4,15.6),(31.6,15.8),(38,12.8)))
    many(th,6011,((10.4,4.3),(35.4,4.3),(24.4,28.7),(48.4,22.3),(35.4,47.7),(9.4,47.7))); many(th,6013,((18,10.7),(41,10.7),(28.4,28.7),(33.4,22.3),(20.6,47.7),(38.4,41.3))); th(39,34,6014)
    many(th,6012,((7.4,18.4),(10.4,13.6),(20.6,16.6),(12,18.2),(33.4,37.4),(45.4,35.2),(34.4,31.4),(8,15.4)))
CW={'t':('SHOP1','SHOP2','SHOP3')}
def cw(a,b,s):
    if s[3]=='CCONC' and s[2]=='CCONC' or s[2]=='CLAMP' or s[3]=='CLAMP': return 'CONCW'
    if s[2]=='CCARP': return 'CINEW'
    if s[1]==136: return CW['t'][(int(a[0])//9+int(a[1])//9)%3]
    return ('BRICK1','BRICK2','BRICK3')[(int(a[0])//11+int(a[1])//9*2)%3]
MAPS[3]=compile_level(3,Y,{'s':(8,256,'CPAVE','F_SKY1',200,0),'K':(0,136,'CROAD','F_SKY1',204,0),'t':(8,136,'CPAVE','F_SKY1',224,0),'L':(8,256,'CPAVE','F_SKY1',244,0),'o':(0,256,'CROAD','F_SKY1',192,0),'l':(0,256,'CLANE','F_SKY1',200,0),'v':(0,256,'CLANEV','F_SKY1',200,0),
 'p':(8,256,'CGRASS','F_SKY1',200,0),'q':(8,256,'CPLAZA','F_SKY1',208,0),'w':(0,256,'LAVA1','F_SKY1',210,0),'z':(8,256,'CPLAZA','F_SKY1',212,0),'f':(24,256,'CPLAZA','F_SKY1',224,0),'i':(8,120,'CCONC','CCONC',136,0),'j':(8,120,'CCONC','CLAMP',216,0),'C':(8,136,'CCARP','CDARK',184,0),
 'A':(0,0,'CROAD','CCONC',190,1),'B':(8,8,'CPAVE','CCONC',220,2),'x':(8,128,'CCARP','CLAMP',236,0),'X':(8,128,'CPLAZA','CLAMP',255,3)},'stLKolvzijCABxXpqwf',cw,
 lambda f,k:('CONCW' if 'CCONC' in(f[3],k[3]) or 'CLAMP' in(f[3],k[3]) else 'CINEW' if 'CCARP' in(f[2],k[2]) else 'BRICK1','CONCW'),('GATE5','GATE6','-'),ct,lambda th,tl,rg:None,np.random.default_rng(33),24,(5,7.5,0),(-1,8))
