import numpy as np
from PIL import Image
F=np.float32
def V(*a): return np.array(a,F)
def ln(v): return np.sqrt((v*v).sum(-1))
def sph(p,c,r): return ln(p-V(*c))-r
def ell(p,c,r):
    q=p-V(*c); r=V(*r); k0=ln(q/r); k1=ln(q/(r*r)); return k0*(k0-1)/np.maximum(k1,1e-4)
def cap(p,a,b,ra,rb):
    a=V(*a);b=V(*b);pa=p-a;ba=b-a;h=np.clip((pa@ba)/(ba@ba),0,1)
    return ln(pa-h[...,None]*ba)-(ra+(rb-ra)*h)
def box(p,c,h,r):
    q=np.abs(p-V(*c))-(V(*h)-r); return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def su(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def roty(p,c,t):
    c=V(*c);q=p-c;s,o=np.sin(t),np.cos(t)
    return np.stack([q[...,0]*o+q[...,2]*s,q[...,1],-q[...,0]*s+q[...,2]*o],-1)+c
SK,SP,EY,PU,TE,MO,CL=range(7)
def scene(p,walk=None,jaw=.12,bob=0,arm=0):
    """returns list of (material, distance)"""
    p0=p; p=p-V(0,0,bob)
    skin=ell(p,(0,0,27),(14,10.5,13))
    skin=su(skin,ell(p,(6,0,32),(9,9,10)),6)
    skin=su(skin,cap(p,(8,0,36),(12,0,46),8,7),5)
    skin=su(skin,ell(p,(14,0,51),(10,8.6,8)),4)
    skin=su(skin,box(p,(24,0,51),(9,6.6,4.2),3),4)
    sw=0 if walk is None else np.sin(walk)
    pts=[(-8,0,25,8.5),(-17,3*sw,20,6),(-27,6*sw,18,4),(-37,8*sw,21,1.6)]
    for a,b in zip(pts,pts[1:]): skin=su(skin,cap(p,a[:3],b[:3],a[3],b[3]),3)
    for s in(1,-1): skin=su(skin,ell(p,(17,5.4*s,56),(4.5,3,3)),2)  # brow
    for s in(1,-1): skin=np.minimum(skin,sph(p,(32,2.6*s,54),1.1)) # nostril bumps
    claws=np.full(p.shape[:-1],1e3,F)
    for s in(1,-1):                                  # legs
        ph=0 if walk is None else walk+(0 if s>0 else np.pi)
        fx=0 if walk is None else 8*np.sin(ph); lift=0 if walk is None else 5*max(0,np.cos(ph))
        hip=(-1,8*s,22+bob); knee=(4+fx*.6,9.5*s,14+lift*.8); ank=(-3+fx,9.5*s,6+lift); toe=(6+fx,9.8*s,2.6+lift)
        leg=cap(p0,hip,knee,8,5.5); leg=su(leg,cap(p0,knee,ank,5,3.4),2.5); leg=su(leg,cap(p0,ank,toe,3.4,3.2),2)
        skin=su(skin,leg,2.5)
        for d in(-2.6,0,2.6): claws=np.minimum(claws,cap(p0,(toe[0]+1,toe[1]+d,toe[2]-.8),(toe[0]+5,toe[1]+d*1.2,1+lift),1.5,.6))
        el=(16,9.5*s,31+arm*3); ha=(21,8*s,32+arm*8)
        a=su(cap(p,(9,8.5*s,35),el,3.4,2.4),cap(p,el,ha,2.4,2.1),1)
        skin=su(skin,a,1.5)
        for d in(-1.2,1.2): claws=np.minimum(claws,cap(p,(ha[0],ha[1]+d,ha[2]),(ha[0]+3.2,ha[1]+d*1.3,ha[2]-1.6+arm*2),1,.4))
    q=roty(p,(14,0,47),-jaw)                          # lower jaw
    jw=box(q,(22,0,44.6),(9.5,5.6,2.3),1.8); skin=su(skin,jw,1.2)
    mouth=box(roty(p,(13,0,47),-jaw*.5),(22,0,47),(9.2,5.0+(1.7 if jaw>.3 else 0),.5+jaw*5),.4)
    teeth=np.full(p.shape[:-1],1e3,F)
    for s in(1,-1):
        for x in(20,23.5,27,30): teeth=np.minimum(teeth,cap(p,(x,5.6*s,47.8),(x,5.7*s,44.6),1.15,.25))
        for x in(21.7,25.2,28.7): teeth=np.minimum(teeth,cap(q,(x,4.8*s,46),(x,4.9*s,48.6),1.0,.25))
        teeth=np.minimum(teeth,cap(p,(32.3,1.9*s,47.8),(32.4,1.9*s,44.8),1.1,.25))
    sp=np.full(p.shape[:-1],1e3,F)
    for x,z,h in[(10,59,6),(3,51,7),(-3,42,8),(-11,35,8),(-19,28,6),(-27,23,4.5)]:
        sp=np.minimum(sp,cap(p,(x,0,z-2),(x-h*.55,0,z+h*.75),2.9,.4))
    eye=np.minimum(sph(p,(20,5.9,54),3.1),sph(p,(20,-5.9,54),3.1))
    pu=np.minimum(sph(p,(22.3,6.7,54),1.7),sph(p,(22.3,-6.7,54),1.7))
    skin=np.maximum(skin,-(mouth-.2)) if jaw>.3 else skin
    return [(SK,skin),(SP,sp),(EY,eye),(PU,pu),(TE,teeth),(MO,mouth),(CL,claws)]
RAMP={SK:['0c1c12','143020','1d4a2c','28663a','358448','4da35a','74c072','a4da92'],
 'st':['08100e','0a1814','0e241c','143226','1a4230','24543a','346a46','4c8258'],
 'be':['3a2a18','5c4426','806238','a4824e','c4a468','dcc286','eedaa8','fbf0cc'],
 SP:['3a0e08','5e180e','8a2414','b4361e','d84e2c','f06c42','fc9266','ffbc98'],
 EY:['6a5a18','8a7820','b09a2a','d4bc38','f0d84c','fcea78','fff4a8','ffffff'],
 PU:['080808']*6+['181818','f8f8f8'],
 TE:['6a604c','8c8066','aea284','ccc0a2','e2d8bc','f0e8d2','faf6e8','ffffff'],
 MO:['200406','34080a','4c0e10','681618','842022','a02e2e','b84040','cc5656'],
 CL:['201c18','38322a','544a3e','746856','948670','b4a68c','d0c4aa','e8e0ca']}
hx=lambda h:np.array([int(h[i:i+2],16) for i in(0,2,4)],F)
R=np.stack([np.stack([hx(h) for h in RAMP[k]]) for k in(SK,SP,EY,PU,TE,MO,CL,'be','st')])
def render(ang,W=84,H=78,ss=3,elev=6,scale=1.0,**kw):
    a=np.radians(ang);e=np.radians(elev)
    fwd=-V(np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)); right=V(-np.sin(a),np.cos(a),0); up=np.cross(right,fwd)*1
    w,h=W*ss,H*ss
    X,Y=np.meshgrid((np.arange(w)+.5)/ss-W/2,H-4-(np.arange(h)+.5)/ss)
    o=X[...,None]*right/scale+(Y[...,None]/scale-0)*V(0,0,1)/1-fwd*90
    o=o.reshape(-1,3).astype(F);n=len(o);t=np.zeros(n,F);live=np.arange(n);hit=np.zeros(n,bool)
    f=lambda p:np.minimum.reduce([d for _,d in scene(p,**kw)])
    for _ in range(70):
        d=f(o[live]+t[live,None]*fwd); t[live]+=d*.85
        hit[live[d<.06]]=True; live=live[(d>=.06)&(t[live]<190)]
        if not len(live):break
    idx=np.where(hit)[0];p=o[idx]+t[idx,None]*fwd
    ds=scene(p,**kw);mat=np.argmin(np.stack([d for _,d in ds]),0)
    N=np.stack([f(p+V(*(np.eye(3)[i]*.15)))-f(p-V(*(np.eye(3)[i]*.15))) for i in range(3)],-1);N/=ln(N)[:,None]+1e-6
    L=-fwd*.62+right*-.45+V(0,0,.72);L/=np.linalg.norm(L)
    dif=np.clip(N@L,0,1); ao=np.clip(f(p+N*3)/3,0,1)*.5+np.clip(f(p+N*7)/7,0,1)*.5
    rim=np.clip(1+N@fwd,0,1)
    v=(.16+.86*dif)*(.45+.55*ao)-.10*rim**2
    r=mat.copy(); sk=mat==SK
    b=p-V(0,0,kw.get('bob',0))
    belly=sk&(np.abs(b[:,1])<7.2)&(((N[:,0]*.75-N[:,2]*.65)>.28)&(b[:,2]<46)&(b[:,2]>14)&(b[:,0]>-6)|((b[:,2]<44.5)&(b[:,2]>38)&(b[:,0]>14)))
    r[belly]=7
    wob=b[:,0]+b[:,2]*.35+1.2*np.sin(b[:,2]*.5)
    st=sk&~belly&(N[:,2]>-.15)&((wob%9)<3.2)&(b[:,2]>20)&(b[:,0]<13)
    r[st]=8; v[st]-=.10
    v[belly&((b[:,2]%4)<.9)]-=.12
    glint=(mat==PU)&(N@(L)>.80); v[mat==PU]=.1; v[glint]=1
    v[mat==EY]=np.clip(v[mat==EY]*1.2+.25,0,.95)
    acc=np.zeros((n,3),F);cnt=np.zeros(n,F);rr=np.zeros(n,int)
    # vote per output pixel: average shade, dominant ramp
    val=np.zeros(n,F);val[idx]=v;hitf=hit.astype(F);rr[idx]=r
    g=lambda q:q.reshape(H,ss,W,ss).transpose(0,2,1,3).reshape(H,W,-1)
    hv,vv,rv=g(hitf),g(val),g(rr)
    cov=hv.mean(-1);out=np.zeros((H,W,4),np.uint8)
    wt=np.array([1,1.25,1.5,2.4,1.7,1,1.3,1,1.])
    votes=np.stack([((rv==k)*hv).sum(-1)*wt[k] for k in range(9)],-1);best=votes.argmax(-1)
    m=(rv==best[...,None])*hv; sh=(vv*m).sum(-1)/np.maximum(m.sum(-1),1)
    rng=np.random.default_rng(3).random((H,W))-.5
    lev=np.clip(np.floor(sh*8.2+rng*.7),0,7).astype(int)
    out[...,:3]=R[best,lev];out[...,3]=(cov>=.5)*255
    # dark outline inside silhouette bottom/right
    A=out[...,3]>0
    ed=A&~(np.roll(A,-1,0)&np.roll(A,-1,1)); lev2=np.maximum(lev-2,0); out[ed,:3]=R[best,lev2][ed]
    return Image.fromarray(out)
if __name__=='__main__':
    import sys,time
    t=time.time()
    ims=[render(0),render(35,walk=1.0),render(90,walk=0.),render(20,jaw=.6,arm=1,elev=4)]
    s=Image.new('RGB',(84*4,78),(86,80,74))
    for i,m in enumerate(ims): s.paste(m,(84*i,0),m)
    s.resize((84*16,78*4),0).save('t.png');print(time.time()-t)
