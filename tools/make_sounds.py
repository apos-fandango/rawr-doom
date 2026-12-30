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
def rawr(dur,f0,f1,f2,size=1.0,growl=.45):
    t=t_(dur); u=t/dur; f=np.interp(u,[0,.18,.55,1],[f0*.9,f1,f1*.96,f2])*(1+.012*np.sin(2*np.pi*6*t)); ph=2*np.pi*np.cumsum(f)/SR
    src=sum(np.sin(k*ph)/k**.9 for k in range(1,18))*(1-growl+growl*np.abs(np.sin(np.pi*27*t)))+rng.standard_normal(len(t))*.12
    F1=np.interp(u,[0,.2,.5,.8,1],[380,880,820,460,380])*size; F2=np.interp(u,[0,.2,.5,.8,1],[1150,1500,1200,780,1200])*size
    y=reson(src,F1,110)+.8*reson(src,F2,140)+.3*reson(src,2700*size,250); return n1(y)*np.interp(u,[0,.06,.6,1],[0,1,.85,0])
save('rawr1',rawr(.62,300,470,250,1.25)); save('rawr2',rawr(.42,360,560,330,1.35,.3)); save('rawr3',rawr(.8,260,430,190,1.2,.6))
save('trike1',rawr(.75,150,235,120,.95,.5)); save('trike2',rawr(.45,180,280,170,1.0,.35))
def tone(f,d,dec=.12,h=.3): t=t_(d); return (np.sin(2*np.pi*f*t)+h*np.sin(4*np.pi*f*t))*np.exp(-t/dec)*np.minimum(1,t/.004)
save('caught',mix(.7,*[(i*.07,tone(f,.4,.14)) for i,f in enumerate((784,988,1175,1568))]),.6)
save('pickup',mix(.3,(0,tone(660,.12,.06)),(.08,tone(990,.2,.08))),.55); save('empty',mix(.12,(0,n1(click(.05,1200,.006)))),.5)
t=t_(.3); save('bump',lp(np.sin(2*np.pi*np.cumsum(np.interp(t,[0,.05,.3],[190,90,150]))/SR)*np.exp(-t/.09)+rng.standard_normal(len(t))*.25*np.exp(-t/.02),900),.8)
save('won',mix(1.6,*[(i*.14,tone(f,.9,.3)) for i,f in enumerate((523,659,784,1047))],(.62,tone(1319,.9,.35)),(.62,tone(1568,.9,.35)*.7)),.65)
save('lock',mix(.2,(0,tone(2093,.05,.05,.1)),(.09,tone(2093,.07,.05,.1))),.35)
