import numpy as np
from PIL import Image
from dino import V,ln,sph,ell,cap,su,roty,hx,F
SK,ST,BE,AC,EY,TE,MO,CH,CL=range(9)
base={BE:['5c4630','806444','a4845c','c4a478','dec296','f0dab2','faeccc','fff8e4'],
 EY:['0c0a10']*7+['ffffff'],TE:['8a7c68','a89a82','c4b69c','dccfb6','ece2cc','f6f0e0','fcfaf2','ffffff'],
 MO:['4a1014','6a181c','8a2428','a83438','c44a4c','da6462','ec8480','f8a8a0'],
 CH:['8c3c3c','a85050','c46464','dc7a76','ee918a','f8a69c','fcbab0','ffd0c6'],
 CL:['4c4438','685e4e','847864','a0927c','bcae96','d4c8b0','e8dec8','f8f2e2']}
def ramp(dark,mid,light):
    a,b,c=map(hx,(dark,mid,light));return [tuple(a+(b-a)*t/4) if t<=4 else tuple(b+(c-b)*(t-4)/3) for t in range(8)]
COL={'green':(ramp('123826','58b868','c8f4b0'),ramp('0c2a22','348a58','7ccc88'),ramp('6a2010','f0743c','ffc890')),
 'blue':(ramp('162c50','5a9ce0','c4e8ff'),ramp('102040','3a70b8','84b8ec'),ramp('6a4a10','f4b840','fff0a8')),
 'pink':(ramp('4a1838','e088b0','ffd8e8'),ramp('38122e','b85c90','eca0c4'),ramp('2c2460','8c78dc','d0c4ff')),
 'sand':(ramp('4c2c10','e4a850','ffe8a8'),ramp('3c200c','b87830','ecb468'),ramp('124044','3cb0a8','a8f0e0')),
 'violet':(ramp('281c50','8c78d8','d8ccff'),ramp('1c143c','6450b0','a898e4'),ramp('6a2010','f0743c','ffc890'))}
def table(c):
    r=[None]*9
    r[SK],r[ST],r[AC]=COL[c]
    for k,v in base.items(): r[k]=[hx(h) for h in v]
    return np.array([[np.array(x) for x in q] for q in r],F)
big=lambda p:np.full(p.shape[:-1],1e3,F)
def gait(walk,ph): return (0,0) if walk is None else (np.sin(walk+ph),max(0,np.cos(walk+ph)))
def stub(p,x,y,z,r,g,amp=5,lift=3.5,f=2.5):
    s,l=g;fx=x+s*amp;l=l*lift
    d=su(cap(p,(x,y,z),(fx,y,4.4+l),r,r*.86),ell(p,(fx+f,y,3.2+l),(r+1.6,r*.98,3.2)),2)
    c=big(p)
    for t in(-.5,0,.5): c=np.minimum(c,sph(p,(fx+f+r+.9-abs(t)*1.6,y+t*r*1.15,2.4+l),1.25))
    return d,c
def eyes(p,x,y,z,r): return np.minimum(ell(p,(x,y,z),(r*.8,r*.85,r*1.12)),ell(p,(x,-y,z),(r*.8,r*.85,r*1.12)))
def rex(p,walk=None,jaw=0,arm=0):
    b=ell(p,(-1,0,20),(11.5,11,12));b=su(b,ell(p,(9,0,41),(13,13.2,11.6)),5);b=su(b,ell(p,(19,0,37),(8.5,9.6,6.6)),4)
    sw=0 if walk is None else np.sin(walk)
    for a,c in(((-9,0,16,7.5),(-19,2*sw,13,4.6)),((-19,2*sw,13,4.6),(-27,4*sw,16,2.2))): b=su(b,cap(p,a[:3],c[:3],a[3],c[3]),3)
    cl=big(p)
    for s,ph in((1,0),(-1,np.pi)):
        l,c=stub(p,0,7*s,13,5.6,gait(walk,ph));b=su(b,l,2);cl=np.minimum(cl,c)
        b=su(b,cap(p,(8,9*s,25),(15,9.5*s,24+arm*9),2.9,2.3),1.4)
    te=big(p);mo=big(p)
    if jaw:
        pass
        for s in(1,-1): te=np.minimum(te,cap(p,(25.6,4*s,36.6),(26,3.9*s,34),1.3,.4))
    else:
        for s in(1,-1): te=np.minimum(te,cap(p,(25,4.4*s,35),(25.3,4.3*s,32.7),1.2,.4))
    ac=big(p)
    for x,z,r in((4,52.3,3.5),(-3.5,44,3.3),(-8.5,33.5,3),(-13,23,2.8),(-20,17,2.2)): ac=np.minimum(ac,ell(p,(x,0,z),(r,1.7,r*1.25)))
    return [(SK,b),(AC,ac),(EY,eyes(p,17.6,7.9,44.5,3.9)),(TE,te),(MO,mo),(CL,cl)]
def rexp(p,N,r,st):
    b=(r==SK)&(np.abs(p[:,1])<7.6)&(p[:,2]<31)&(p[:,2]>8)&(p[:,0]>3)&(N[:,0]>.25); r[b]=BE
    w=(r==SK)&(N[:,2]>-.1)&(np.abs(p[:,1])<9)&(((p[:,0]+p[:,2]*.5)%8.5)<2.7)&(p[:,0]<7); r[w]=ST
    face(p,r,(20,10.2,37.4),2.9)
    if not st.get('jaw'): smile(p,r,34.4,8,17)
    else: grin(p,r,36.4,7,6.6,14)
    for s in(1,-1): r[(r==SK)&(ln(p-V(26.4,2.8*s,40.2))<1.15)]=ST
def face(p,r,c,s):
    for k in(1,-1): r[(r==SK)&(ln((p-V(c[0],c[1]*k,c[2]))*V(.8,1,1.2))<s)]=CH
def grin(p,r,z,w,h,x0):
    k=(r==SK)|(r==BE)|(r==CH);y,q=p[:,1],z-p[:,2]
    m=k&(p[:,0]>x0)&(q>0)&((y/w)**2+(q/h)**2<1);r[m]=MO
    r[m&((y/(w*.72))**2+((q-h)/(h*.62))**2<1)]=CH
def smile(p,r,z,w,x0):
    q=z+(p[:,1]/w)**2*2.6; r[(r==SK)&(np.abs(p[:,2]-q)<.62)&(p[:,0]>x0)&(np.abs(p[:,1])<w)]=MO
def trike(p,walk=None,jaw=0,arm=0):
    h=arm*2
    b=ell(p,(-7,0,18),(15,11.5,11));b=su(b,cap(p,(-18,0,16),(-29,0,11),6,2),4);b=su(b,ell(p,(14,0,25+h),(11.5,11,10)),4)
    b=su(b,ell(p,(23,0,20.5+h),(6.5,6.5,5.6)),3)
    cl=big(p)
    for x,s,ph in((4,1,0),(4,-1,np.pi),(-15,1,np.pi),(-15,-1,0)):
        l,c=stub(p,x,7.6*s,12,5,gait(walk,ph),4,3,1.2);b=su(b,l,2);cl=np.minimum(cl,c)
    q=roty(p,(7,0,32+h),.38);ac=ell(q,(6,0,35+h),(3,17,14.5));b2=ell(q,(7.4,0,34.5+h),(2.6,13.6,11.4))
    te=big(p)
    for t in np.linspace(-1.25,1.25,7): te=np.minimum(te,sph(q,(6,17*np.sin(t),35+h+14.5*np.cos(t)),2.2))
    for s in(1,-1): te=np.minimum(te,cap(p,(17.5,5.2*s,34+h),(25,6.4*s,43+h),2.3,.7))
    te=np.minimum(te,cap(p,(27,0,25+h),(29.6,0,30.5+h),2.2,.8))
    mo=big(p)
    return [(SK,np.minimum(b,b2)),(AC,ac),(EY,eyes(p,21.2,7.5,28+h,3.6)),(TE,te),(MO,mo),(CL,cl)]
def trikep(p,N,r,st):
    h=st.get('arm',0)*2
    r[(r==SK)&(N[:,2]<-.35)&(p[:,2]>8)]=BE
    r[(r==SK)&(p[:,0]<4)&(p[:,2]>15)&((np.sin(p[:,0]*.62)+np.sin(p[:,1]*.62+1)+np.sin(p[:,2]*.62))>1.25)]=ST
    r[(r==SK)&(p[:,2]>38+h)&(p[:,0]<16)&(np.abs(np.abs(p[:,1])-6)<2.2)]=ST
    face(p,r,(21.5,8.6,21.5+h),2.7)
    if not st.get('jaw'): smile(p,r,18.2+h,6,20)
    else: grin(p,r,20.4+h,5.4,5.4,17)
def longn(p,walk=None,jaw=0,arm=0):
    sw=0 if walk is None else np.sin(walk)
    b=ell(p,(-8,0,19),(15,11.5,11));b=su(b,cap(p,(1,0,23),(9,0,48),7.6,5.6),6);b=su(b,ell(p,(13,0,54),(10.5,10,9)),3.5);b=su(b,ell(p,(21,0,51),(6.6,7.4,5.4)),3)
    for a,c in(((-20,0,17,6.6),(-30,3*sw,12,3.8)),((-30,3*sw,12,3.8),(-39,6*sw,15,1.8))): b=su(b,cap(p,a[:3],c[:3],a[3],c[3]),3)
    cl=big(p)
    for x,s,ph in((3,1,0),(3,-1,np.pi),(-16,1,np.pi),(-16,-1,0)):
        l,c=stub(p,x,7.4*s,12,5.2,gait(walk,ph),4,3,1);b=su(b,l,2);cl=np.minimum(cl,c)
    ac=big(p)
    for x,z in((7,62.4),(2.5,52),(-.4,43),(-3.4,34),(-10,30.6),(-17,28)): ac=np.minimum(ac,ell(p,(x,0,z),(2.7,1.7,3)))
    mo=big(p)
    return [(SK,b),(AC,ac),(EY,eyes(p,19.2,6.3,56.4,3.5)),(MO,mo),(CL,cl)]
def longp(p,N,r,st):
    r[(r==SK)&(p[:,0]>3)&(np.abs(p[:,1])<5)&(p[:,2]>14)&(p[:,2]<44)&(N[:,0]>.45)]=BE
    r[(r==SK)&(p[:,2]>17)&(p[:,0]<4)&((np.sin(p[:,0]*.7)+np.sin(p[:,1]*.7)+np.sin(p[:,2]*.7+1))>1.35)]=ST
    face(p,r,(20,8,50.4),2.4)
    if not st.get('jaw'): smile(p,r,48.8,6,18)
    else: grin(p,r,50.8,5.6,5.4,16)
    for s in(1,-1): r[(r==SK)&(ln(p-V(26.6,2.2*s,53.2))<1.)]=ST
def ptero(p,walk=None,jaw=0,arm=0):
    f=(np.sin(walk) if walk is not None else .5);z=2*f
    b=ell(p,(-1,0,33-z),(9.5,9,10));b=su(b,ell(p,(8,0,48-z),(11,11,10)),4);b=su(b,cap(p,(16,0,45-z),(28,0,42.5-z),5,1.6),3)
    ac=su(cap(p,(3,0,56-z),(-9,0,63-z),4.4,1.7),cap(p,(7,0,57-z),(0,0,60-z),2,2),2)
    cl=big(p)
    for s in(1,-1):
        t=f*.55*s; c,o=np.cos(t),np.sin(t);q=p-V(-2,6*s,37-z)
        q=np.stack([q[...,0],q[...,1]*c+q[...,2]*o,-q[...,1]*o+q[...,2]*c],-1)
        w=ell(q,(-4,14*s,0),(9-0*s,17,1.7));w=np.maximum(w,-(ell(q,(-15,16*s,0),(7,6,6)))); ac=np.minimum(ac,w)
        b=su(b,cap(q,(3,-2*s,0),(4,14*s,.6),3,2.2),1);b=su(b,cap(q,(4,14*s,.6),(-6,29*s,0),2.2,1),1)
        cl=np.minimum(cl,sph(q,(6.4,14*s,.6),1.6))
        b=su(b,cap(p,(-3,4*s,25-z),(-5,4.4*s,19-z),2.8,2.2),1);cl=np.minimum(cl,ell(p,(-3.4,4.4*s,17.4-z),(3.4,2.4,1.7)))
    mo=big(p)
    if jaw: b=np.minimum(b,cap(p,(15,0,40-z),(24,0,35-z),3.2,1.3));mo=cap(p,(14,0,42-z),(22,0,39.6-z),3,1.6)
    return [(SK,b),(AC,ac),(EY,eyes(p,14.6,6.9,50.4-z,3.7)),(MO,mo),(CL,cl)]
def pterop(p,N,r,st):
    w=st.get('walk');z=2*(np.sin(w) if w is not None else .5)
    r[(r==SK)&(p[:,0]>2)&(np.abs(p[:,1])<6)&(p[:,2]<38-z)&(p[:,2]>24-z)]=BE
    r[(r==SK)&(p[:,0]>19.5)]=BE
    face(p,r,(16.4,8.4,44.6-z),2.6)
MOD={'rex':(rex,rexp),'trike':(trike,trikep),'long':(longn,longp),'ptero':(ptero,pterop)}
def render(kind,col,ang,W=84,H=78,ss=3,elev=6,zoom=1.0,**st):
    if zoom!=1: W,H=int(round(84*zoom/2))*2,int(round(78*zoom))
    scene,paint=MOD[kind];R=table(col);a=np.radians(ang);e=np.radians(elev)
    fwd=-V(np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e));right=V(-np.sin(a),np.cos(a),0);w,h=W*ss,H*ss
    X,Y=np.meshgrid((np.arange(w)+.5)/ss-W/2,H-4-(np.arange(h)+.5)/ss)
    X,Y=X/zoom,Y/zoom
    o=(X[...,None]*right+Y[...,None]*V(0,0,1)-fwd*90).reshape(-1,3).astype(F);n=len(o);t=np.zeros(n,F);live=np.arange(n);hit=np.zeros(n,bool)
    f=lambda p:np.minimum.reduce([d for _,d in scene(p,**st)])
    t+=40
    for _ in range(80):
        d=f(o[live]+t[live,None]*fwd);t[live]+=d*.75;hit[live[d<.07]]=True;live=live[(d>=.07)&(t[live]<150)]
        if not len(live):break
    idx=np.where(hit)[0];p=o[idx]+t[idx,None]*fwd;ds=scene(p,**st)
    mat=np.array([m for m,_ in ds])[np.argmin(np.stack([d for _,d in ds]),0)]
    N=np.stack([f(p+V(*(np.eye(3)[i]*.2)))-f(p-V(*(np.eye(3)[i]*.2))) for i in range(3)],-1);N/=ln(N)[:,None]+1e-6
    unit=lambda v:v/np.linalg.norm(v)
    L=unit(-fwd*.62-right*.45+V(0,0,.75));ao=np.clip(f(p+N*3)/3,0,1)*.5+np.clip(f(p+N*7)/7,0,1)*.5
    v=(.30+.74*np.clip(N@L,0,1))*(.52+.48*ao)-.08*np.clip(1+N@fwd,0,1)**2
    r=mat.copy();paint(p,N,r,st)
    e_=r==EY;v[e_]=.1;v[e_&((N@unit(-fwd*.75-right*.35+V(0,0,.62)))>.90)]=1.
    v[e_&((N@unit(-fwd*.8+right*.45-V(0,0,.45)))>.975)]=1.
    v[r==MO]=np.clip(v[r==MO]*.45,.1,.3) if st.get('jaw') else .13
    g=lambda q:q.reshape(H,ss,W,ss).transpose(0,2,1,3).reshape(H,W,-1)
    val=np.zeros(n,F);val[idx]=v;rr=np.zeros(n,int);rr[idx]=r;hv,vv,rv=g(hit.astype(F)),g(val),g(rr)
    wt=[1,1.2,1,1.2,1.7,1.5,1.7,1.1,1.2];best=np.stack([((rv==k)*hv).sum(-1)*wt[k] for k in range(9)],-1).argmax(-1)
    m=(rv==best[...,None])*hv;sh=(vv*m).sum(-1)/np.maximum(m.sum(-1),1);ep=(best==EY);sh[ep]=np.where(sh[ep]>.42,1,.1)
    rn=np.random.default_rng(3).random((H,W))-.5
    lev=np.clip(np.floor(sh*8.1+rn*.35),0,7).astype(int);lev[ep]=np.where(sh[ep]>.5,7,0)
    out=np.zeros((H,W,4),np.uint8);out[...,:3]=np.clip(R[best,lev],0,255);A=hv.mean(-1)>=.5;out[...,3]=A*255
    ed=A&~(np.roll(A,-1,0)&np.roll(A,-1,1)&np.roll(A,1,1));out[ed,:3]=np.clip(R[best,np.maximum(lev-2,0)],0,255)[ed]
    return Image.fromarray(out)
if __name__=='__main__':
    s=Image.new('RGB',(84*5,78*4),(82,76,71))
    for j,(k,c) in enumerate([('rex','green'),('trike','sand'),('long','blue'),('ptero','pink')]):
        for i,m in enumerate([render(k,c,0),render(k,c,45,walk=.9),render(k,c,90,walk=2.4),render(k,c,180),render(k,c,20,jaw=1,arm=1,walk=5.)]): s.paste(m,(84*i,78*j),m)
    s.resize((s.width*3,s.height*3),0).save('t2.png')
