#!/usr/bin/env python3
"""Makes every sound of the game from scratch. Usage: make_sounds.py OUTDIR"""
import sys,wave,os
import numpy as np
O=sys.argv[1]; os.makedirs(O,exist_ok=True); SR=22050; rng=np.random.default_rng(5)
t_=lambda s:np.arange(int(SR*s))/SR
def lp(x,f):
    a=1-np.exp(-2*np.pi*f/SR); y=np.zeros_like(x); s=0
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    return y
def reson(x,f,bw):
    y=np.zeros_like(x); y1=y2=0; f=np.broadcast_to(f,x.shape); r=np.exp(-np.pi*bw/SR); c=2*r*np.cos(2*np.pi*f/SR); g=(1-r)
    for i in range(len(x)): v=g*x[i]+c[i]*y1-r*r*y2; y[i]=v; y2=y1; y1=v
    return y
def save(n,x,peak=.8):
    x=x/np.abs(x).max()*peak; k=int(.004*SR); x[-k*4:]*=np.linspace(1,0,k*4)
    with wave.open(f'{O}/{n}.wav','wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes())
def click(s,f,d): t=t_(s); return reson(rng.standard_normal(len(t))*np.exp(-t/d),f,f*.5)
def mix(L,*p):
    y=np.zeros(int(SR*L))
    for at,x in p: i=int(at*SR); x=x[:len(y)-i]; y[i:i+len(x)]+=x
    return y
n1=lambda x:x/np.abs(x).max()
wind=lambda s:sum(np.roll(np.pad(n1(click(.02,2600,.003)),(0,int(SR*s)-int(SR*.02))),int(k*SR*.028)) for k in range(int(s/.028)-1))*.22
save('shutter',mix(.42,(0,n1(click(.05,3200,.006))),(.045,n1(click(.07,1500,.012))*.9),(.16,wind(.24))))
save('phone',mix(.16,(0,n1(click(.03,4200,.004))*.7),(.05,n1(click(.04,2400,.007)))),.6)
save('wide',mix(.45,(0,n1(click(.09,900,.018))),(.07,n1(click(.09,520,.022))),(.2,wind(.22))))
save('burst',mix(.09,(0,n1(click(.03,3000,.005))),(.035,n1(click(.04,1700,.008))*.8)),.65)
def interp(u,k): return np.interp(u,[a for a,_ in k],[b for _,b in k])
def voice(dur,pitch,mouth,env,size=1.3,rough=.35,breath=.10,drive=1.6,room=.22,seed=1):
    """An animal voice: a throat (pulses, every other one weaker = growl) through a moving mouth (four resonances), plus breath and a little room."""
    r=np.random.default_rng(seed); n=int(SR*dur); u=np.arange(n)/n
    wob=np.interp(np.arange(n),np.arange(0,n+400,400),np.cumsum(r.standard_normal(n//400+2))*.004); wob-=np.linspace(wob[0],wob[-1],n)
    ph=np.cumsum(interp(u,pitch)*(1+wob+.014*np.sin(2*np.pi*5.5*np.arange(n)/SR)))/SR; k=ph.astype(int); x=ph-k
    amp=(1-rough*(k%2))*(1+.10*r.standard_normal(k.max()+2)[k]); op=.62; pulse=np.where(x<op*.7,.5*(1-np.cos(np.pi*x/(op*.7))),np.where(x<op,np.cos(np.pi/2*(x-op*.7)/(op*.3)),0))
    src=np.diff(pulse*amp,prepend=0)*SR/220+breath*r.standard_normal(n)*(.35+pulse)
    y=src
    for f in range(3): y=reson(y,interp(u,[(a,m[f]) for a,m in mouth])*size,(90,120,190)[f]*size)*(6,3.4,2.2)[f]+(0,.10,.25)[f]*y
    y=y+.25*reson(src,3600*size,400); y=n1(y); y=n1(y-.80*np.pad(y,(1,0))[:-1]); y=np.tanh(y*drive*1.2); y=lp(y,7500)*interp(u,env)   # brighter, for a phone speaker
    ir=r.standard_normal(int(SR*.22))*np.exp(-np.arange(int(SR*.22))/(SR*.05)); wet=np.convolve(y,ir)[:n+int(SR*.15)]; y=np.pad(y,(0,len(wet)-n)); return n1(y+room*n1(wet)*np.abs(y).max())
# mouth shapes: r, aw, w, r (resonances in Hz for a grown-up; size makes the animal smaller)
R_,A_,W_=(330,1080,1600),(720,1080,2450),(340,680,2200)
RAWR=[(0,R_),(.14,R_),(.34,A_),(.58,A_),(.78,W_),(.90,R_),(1,R_)]; EN=[(0,0),(.06,.55),(.30,1),(.62,.9),(.86,.45),(1,0)]
CAND={1:voice(.72,[(0,250),(.3,430),(.6,400),(1,230)],RAWR,EN,1.32,.30),
 2:voice(.60,[(0,170),(.25,210),(.45,480),(.7,520),(1,330)],RAWR,EN,1.42,.45,.12),
 3:voice(.95,[(0,190),(.3,320),(.6,290),(1,140)],RAWR,EN,1.18,.62,.16,2.2),
 4:voice(1.25,[(0,95),(.3,165),(.6,150),(1,75)],RAWR,EN,.92,.55,.18,2.4,.32)}
save('rawr1',CAND[1],.85); save('rawr2',CAND[2],.8); save('rawr3',CAND[3],.9); save('rawr4',CAND[4],.9)
MOO=[(0,(300,850,2100)),(.3,(560,1000,2300)),(.7,(480,900,2200)),(1,(300,800,2100))]
save('trike1',voice(1.05,[(0,120),(.25,185),(.7,170),(1,105)],MOO,EN,1.0,.5,.12,2.0,.28,3),.9); save('trike2',voice(.55,[(0,150),(.4,235),(1,160)],MOO,EN,1.08,.4,.12,1.8,.2,4),.8)
def tone(f,d,dec=.12,h=.3): t=t_(d); return (np.sin(2*np.pi*f*t)+h*np.sin(4*np.pi*f*t))*np.exp(-t/dec)*np.minimum(1,t/.004)
save('caught',mix(.7,*[(i*.07,tone(f,.4,.14)) for i,f in enumerate((784,988,1175,1568))]),.6)
save('pickup',mix(.3,(0,tone(660,.12,.06)),(.08,tone(990,.2,.08))),.55); save('empty',mix(.12,(0,n1(click(.05,1200,.006)))),.5)
t=t_(.3); save('bump',lp(np.sin(2*np.pi*np.cumsum(np.interp(t,[0,.05,.3],[190,90,150]))/SR)*np.exp(-t/.09)+rng.standard_normal(len(t))*.25*np.exp(-t/.02),900),.8)
save('won',mix(1.6,*[(i*.14,tone(f,.9,.3)) for i,f in enumerate((523,659,784,1047))],(.62,tone(1319,.9,.35)),(.62,tone(1568,.9,.35)*.7)),.65)
g=t_(1.4); grind=lp(rng.standard_normal(len(g)),420)*(.6+.4*np.abs(np.sin(2*np.pi*5*g)))*np.interp(g,[0,.1,1.2,1.4],[0,1,1,0]); save('gate',mix(1.6,(0,n1(grind)),(1.25,n1(click(.2,110,.05))*1.0)),.8)
p_=t_(.34); rust=rng.standard_normal(len(p_))*np.interp(p_,[0,.03,.09,.14,.22,.34],[0,1,.25,.8,.3,0])*(.5+.5*np.abs(lp(rng.standard_normal(len(p_)),60))*6); save('paper',rust-lp(rust,1400),.4)
save('lock',mix(.2,(0,tone(2093,.05,.05,.1)),(.09,tone(2093,.07,.05,.1))),.35)

# ---------------------------------------------------------------- lab and city
OO=[(0,(260,620,2100)),(.35,(420,760,2200)),(.75,(360,680,2100)),(1,(260,600,2000))]
save('longneck',voice(1.5,[(0,150),(.2,205),(.5,262),(.8,214),(1,150)],OO,[(0,0),(.12,.8),(.5,1),(.8,.7),(1,0)],1.0,.12,.07,1.3,.38,7),.85)      # a soft, hollow call
EE=[(0,(420,1700,2700)),(.25,(560,2100,3000)),(.7,(480,1900,2900)),(1,(380,1500,2600))]
save('ptero',mix(.8,(0,voice(.34,[(0,620),(.25,1080),(1,760)],EE,EN,1.2,.35,.16,2.2,.25,8)),(.36,voice(.30,[(0,700),(.3,1180),(1,640)],EE,EN,1.2,.35,.16,2.2,.25,9)*.85)),.7)
d_=t_(.42); save('door',(lp(rng.standard_normal(len(d_)),2600)-lp(rng.standard_normal(len(d_)),300))*np.interp(d_,[0,.04,.26,.42],[0,1,.6,0])+np.sin(2*np.pi*np.cumsum(np.interp(d_,[0,.42],[190,420]))/SR)*.25*np.interp(d_,[0,.05,.35,.42],[0,1,1,0]),.55)
f_=t_(1.1); save('flashgun',mix(1.15,(0,n1(click(.12,1900,.02))),(.01,n1(rng.standard_normal(int(SR*.3))*np.exp(-np.arange(int(SR*.3))/SR/.05))*.9),(.12,np.sin(2*np.pi*np.cumsum(np.interp(f_,[0,1.1],[700,5200]))/SR)[:int(SR*1.0)]*np.interp(f_[:int(SR*1.0)],[0,.1,.9,1.0],[0,.16,.10,0]))),.85)      # pop, then charging up again
save('viewopen',mix(1.0,(0,n1(click(.12,420,.03))),(.05,n1(click(.06,1400,.01))*.6),*[(.2+k*.25,n1(click(.03,2600,.004))*.25) for k in range(3)]),.7); save('viewshut',mix(.5,(0,n1(click(.14,360,.04))),(.10,n1(click(.10,900,.02))*.8),(.24,n1(click(.05,1800,.008))*.5)),.85)
# ---------------------------------------------------------------- ambience: 16 second loops
def loopy(n_,x,peak):
    import subprocess
    k=int(SR*1.0); x=x.copy(); x[:k]=x[:k]*np.linspace(0,1,k)+x[-k:]*np.linspace(1,0,k); save(n_,np.concatenate([x[:-k]]),peak); p=f'{O}/{n_}.wav'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',p,'-c:a','libvorbis','-q:a','1',f'{O}/{n_}.ogg'],check=True); os.remove(p)
def spread(n,secs,make,lo,hi):
    y=np.zeros(int(SR*secs))
    for _ in range(n): v=make()*(lo+(hi-lo)*rng.random()); i=int(rng.random()*(len(y)-len(v)-SR*1.2)+SR*.1); y[i:i+len(v)]+=v
    return y
S_=17; hush=lambda f,a:lp(rng.standard_normal(int(SR*S_)),f)*a; tt=t_(S_); slow=lambda per,ph=0:.6+.4*np.sin(2*np.pi*tt/per+ph)
def bird():
    f=1900+rng.random()*2200; k=int(rng.integers(2,6)); return mix(k*.13+.2,*[(i*.13,np.sin(2*np.pi*np.cumsum(np.interp(t_(.1),[0,.05,.1],[f*(1+.12*rng.random()),f*1.25,f*.92]))/SR)*np.hanning(int(SR*.1))) for i in range(k)])
def blip(): f=[880,1175,1320,1760][int(rng.integers(0,4))]; return mix(.4,*[(i*.11,tone(f,.08,.05,.1)) for i in range(int(rng.integers(1,4)))])
def horn(): f=310+rng.random()*70; t=t_(.5); return lp((np.sign(np.sin(2*np.pi*f*t))+np.sign(np.sin(2*np.pi*f*1.26*t)))*np.interp(t,[0,.04,.42,.5],[0,1,1,0]),700)
def car(): t=t_(3.2); return lp(rng.standard_normal(len(t)),380)*np.exp(-((t-1.6)/.7)**2)*6
crick=np.sin(2*np.pi*4300*tt)*(np.sin(2*np.pi*31*tt)>.3)*(np.sin(2*np.pi*.9*tt)>.1)
loopy('amb1',hush(700,1.0)*slow(8.5)+spread(17,S_,bird,.03,.12)+crick*.006,.42)
loopy('amb2',np.sin(2*np.pi*60*tt)*.10+np.sin(2*np.pi*120*tt)*.07+np.sin(2*np.pi*180*tt)*.02+hush(900,.9)+spread(7,S_,blip,.02,.06),.30)
loopy('amb3',hush(160,2.2)*slow(6.2)+hush(1200,.25)+spread(5,S_,car,.05,.12)+spread(2,S_,horn,.015,.03)+crick*.004,.42)
if len(sys.argv)>2:                                             # a listening file: 1 to 4 beeps, then that voice twice
    parts=[]; at=0
    for k,v in CAND.items():
        for b_ in range(k): parts.append((at,tone(1200,.09,.05,.1)*.35)); at+=.16
        at+=.35
        for _ in range(2): parts.append((at,v)); at+=len(v)/SR+.35
        at+=.6
    O=os.path.dirname(sys.argv[2]) or '.'; save(os.path.basename(sys.argv[2])[:-4],mix(at,*parts),.85)
