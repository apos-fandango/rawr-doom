"""Makes the background of each level, 24 second loops. Usage: make_ambience.py OUTDIR (needs ffmpeg)
Lab C was chosen; A, B and D stay so that the chance numbers, and with them the chosen sounds, do not change."""
import numpy as np, subprocess, wave, os, sys
O=sys.argv[1]; USE={"Lab C - bubbling and slow music":"amb2","Jungle new - birds and water":"amb1","City new - cars and far music":"amb3"}
SR=22050; r=np.random.default_rng(21); S=25; N=SR*S; tt=np.arange(N)/SR
t_=lambda s:np.arange(int(SR*s))/SR
def band(x,lo,hi):                      # steep filter: nothing left above hi
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); g=1/(1+(f/hi)**8)
    if lo: g*=1/(1+(lo/np.maximum(f,1e-6))**6)
    return np.fft.irfft(F*g,len(x))
rms=lambda x:np.sqrt((x**2).mean())
def soft(lo,hi,a): y=band(r.standard_normal(N)[:24*SR],lo,hi); y=y/rms(y)*a; return np.concatenate([y,y[:N-24*SR]])
whole=lambda f:round(f*24)/24
def cyc(k,ph=0,d=.4): return 1-d+d*np.sin(2*np.pi*k*tt/24+ph)      # slow swell, fits the 24 s loop
def hums(fs): return sum(a*np.sin(2*np.pi*whole(f)*tt+r.random()*6)*cyc(int(r.integers(1,5)),r.random()*6,.35) for f,a in fs)
def bell(f,d,dec,h=.2,att=.012): t=t_(d); return (np.sin(2*np.pi*f*t)+h*np.sin(4*np.pi*f*t)*np.exp(-t/dec))*np.exp(-t/dec)*np.minimum(1,t/att)
def seq(*p):
    L=max(at+len(x)/SR for at,x in p)+.01; y=np.zeros(int(L*SR)+2)
    for at,x in p: i=int(at*SR); y[i:i+len(x)]+=x
    return y
def place(ev):                          # sounds spread evenly with some chance, wrapping round the loop
    y=np.zeros(N); L=24*SR; k=len(ev)
    for i,v in enumerate(ev):
        at=int((i+.15+.7*r.random())/k*L); idx=(at+np.arange(len(v)))%L; np.add.at(y,idx,v)
    y[L:]=y[:N-L]; return y
ir=band(r.standard_normal(SR*2)*np.exp(-np.arange(SR*2)/(SR*.45)),200,2200); ir/=np.sqrt((ir**2).sum())
def hall(y,w): n=len(y); L=24*SR; z=y[:L]; e=np.fft.irfft(np.fft.rfft(z)*np.fft.rfft(ir,L),L); z=z+w*e; return np.concatenate([z,z[:n-L]])
def out(name,x,level):
    if name not in USE: return
    x=x[:24*SR]; x=x/rms(x)*level; pk=np.abs(x).max(); x=x if pk<.8 else np.tanh(x/pk*1.2)*.8
    p=f'{O}/{USE[name]}.wav'
    with wave.open(p,'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',p,'-c:a','libvorbis','-q:a','3',p[:-4]+'.ogg'],check=True); os.remove(p)
pick=lambda a:a[int(r.integers(0,len(a)))]
blip=lambda:seq(*[(i*.13,bell(pick((660,784,880,1047)),.35,.09)*.8) for i in range(int(r.integers(1,4)))])
drip=lambda:(lambda t,f:np.sin(2*np.pi*np.cumsum(np.interp(t,[0,.05,.16],[f,f*1.9,f*2.1]))/SR)*np.exp(-t/.035)*np.minimum(1,t/.004))(t_(.16),380+r.random()*260)
bubbles=lambda:seq(*[(i*.09+r.random()*.05,drip()*(.4+.6*r.random())) for i in range(int(r.integers(4,9)))])
tick=lambda:band(np.pad(r.standard_normal(200)*np.exp(-np.arange(200)/40),(50,900)),500,1600)
relay=lambda:seq((0,tick()),(.09,tick()*.6))
chat=lambda:seq(*[(i*.07,bell(pick((523,587,659,784)),.09,.03,.1,.005)) for i in range(int(r.integers(6,12)))])
door=lambda:(lambda t:band(r.standard_normal(len(t)),120,500)*np.interp(t,[0,.1,.7,.9],[0,1,.7,0])*.35+np.sin(2*np.pi*np.cumsum(np.interp(t,[0,.9],[210,320]))/SR)*np.interp(t,[0,.15,.75,.9],[0,.5,.4,0])*.5)(t_(.9))
hum=[(110,.5),(110.25,.4),(220,.35),(220.5,.2),(330,.12),(440.5,.05)]
# --- the lab
out('Lab A - soft hum and blips',hall(hums(hum)*.10+place([blip() for _ in range(6)])*.07,.5),.055)
out('Lab B - computer room',hall(hums([(147,.4),(147.3,.3),(294,.3),(294.4,.2),(441,.08)])*.07+place([chat() for _ in range(5)])*.05+place([relay() for _ in range(9)])*.12+place([blip() for _ in range(3)])*.05,.35),.05)
pad=sum(np.interp((tt%24)/24,[0,.02+i/4,.12+i/4,.2+i/4,.33+i/4 if i<3 else .98,1],[0,0,1,1,0,0])*sum(np.sin(2*np.pi*whole(f)*tt+r.random()*6)+.5*np.sin(2*np.pi*whole(f*1.003)*tt) for f in ch) for i,ch in enumerate(((220,277.2,329.6),(196,246.9,370),(174.6,261.6,329.6),(196,293.7,370))))
out('Lab C - bubbling and slow music',hall(pad*.03+place([bubbles() for _ in range(6)])*.10+place([bell(pick((880,1109,1319)),1.6,.5) for _ in range(4)])*.03,.7),.05)
out('Lab D - almost silent',hall(place([blip(),drip(),door(),drip(),chat(),blip(),drip(),relay()])*.12,.9),.022)
# --- jungle and city without the noise
def bird():
    f=1300+r.random()*1500; k=int(r.integers(2,6)); return seq(*[(i*.13,np.sin(2*np.pi*np.cumsum(np.interp(t_(.1),[0,.05,.1],[f*(1+.12*r.random()),f*1.25,f*.92]))/SR)*np.hanning(int(SR*.1))) for i in range(k)])
hoot=lambda:seq(*[(a,bell(f,.4,.16,.1,.05)) for a,f in ((0,392),(.32,392),(.75,330))])
frog=lambda:seq(*[(i*.16,(lambda t:np.sin(2*np.pi*240*t)*(.5+.5*np.sin(2*np.pi*38*t))*np.hanning(len(t)))(t_(.12))) for i in range(int(r.integers(2,5)))])
out('Jungle new - birds and water',hall(soft(120,420,.012)*cyc(3)+place([bird()*(.4+.6*r.random()) for _ in range(20)])*.05+place([hoot() for _ in range(3)])*.05+place([frog() for _ in range(4)])*.05+place([bubbles() for _ in range(6)])*.035,.4),.035)
car=lambda:(lambda t:band(r.standard_normal(len(t)),80,330)*np.exp(-((t-1.8)/.8)**2)*2.2+np.sin(2*np.pi*np.cumsum(np.interp(t,[0,1.6,2.0,3.6],[150,146,124,120]))/SR)*np.exp(-((t-1.8)/.8)**2)*.5)(t_(3.6))
horn=lambda:(lambda t,f:band((np.sign(np.sin(2*np.pi*f*t))+np.sign(np.sin(2*np.pi*f*1.26*t)))*np.interp(t,[0,.04,.42,.5],[0,1,1,0]),150,900))(t_(.5),310+r.random()*70)
steps=[(0,440),(.5,523),(1.,659),(1.75,587),(2.5,440),(3.5,392)]
jazz=lambda k:seq(*[(a,bell(f*k,1.0,.3,.35,.03)) for a,f in steps])
out('City new - cars and far music',hall(soft(70,240,.02)*cyc(2)+place([car() for _ in range(5)])*.06+place([horn() for _ in range(2)])*.012+place([jazz(1),jazz(.75)])*.022,.6),.045)
