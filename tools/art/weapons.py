from themes import *
Q=4
def canvas(fn,w=170,h=112):
    L=Image.new('RGBA',(w*Q,h*Q),(0,0,0,0));d=ImageDraw.Draw(L)
    class D:
        def r(s,a,b,c,e,k,rad=0): d.rounded_rectangle([a*Q,b*Q,c*Q,e*Q],rad*Q,fill=k)
        def e(s,a,b,c,e_,k): d.ellipse([a*Q,b*Q,c*Q,e_*Q],fill=k)
        def p(s,k,*pts): d.polygon([(x*Q,y*Q) for x,y in pts],fill=k)
        def l(s,k,w_,*pts): d.line([(x*Q,y*Q) for x,y in pts],fill=k,width=int(w_*Q))
    fn(D());a=np.asarray(L.resize((w,h),Image.BOX)).copy();a[...,3]=(a[...,3]>127)*255
    n=(np.random.default_rng(1).random((h,w,1))-.5)*13;a[...,:3]=np.clip(np.floor((a[...,:3]+n)/9)*9,0,255);return Image.fromarray(a)
BK,DK,MD,HI=(30,30,33),(42,42,46),(66,66,72),(104,104,112);SKN,SK2,SL=(146,98,60),(178,126,82),(78,92,58)
def hands(D,x0,x1,y):
    for s,x in((1,x0),(-1,x1)):
        D.p(SL,(x-20*s,112),(x-13*s,y+34),(x+5*s,y+32),(x+10*s,112));D.r(min(x-11*s,x+9*s),y,max(x-11*s,x+9*s),y+44,(120,78,46),7);D.r(min(x-9*s,x-1*s),y+2,max(x-9*s,x-1*s),y+36,SKN,4)
def body(D,y=52,x0=37,x1=133):
    hands(D,x0,x1,y+8);D.r(x0,y,x1,112,BK,6);D.r(x0+1,y,x1-1,y+5,(84,84,90),4);D.r(x0+3,y+6,x1-3,112,DK,4)
    D.r(x0+6,y-4,x0+20,y+2,HI,2);D.r(x1-19,y-3,x1-7,y+2,(196,52,36),2);D.r(x0+13,y+11,x1-13,112,(12,12,14),2)
    for k in(0,11,22): D.e(x1-10,y+15+k,x1-4,y+21+k,(74,74,80))
    D.r(x0-3,y+17,x0+10,y+26,SK2,5)
def barrel(D,y,w0,w1,h,c,rings,hood=None):
    D.p(c[0],(85-w0,y),(85-w1,y-h),(85+w1,y-h),(85+w0,y));D.p(c[1],(85-w0,y),(85-w1,y-h),(85-w1*.45,y-h),(85-w0*.45,y))
    for t,k in rings: w=w0+(w1-w0)*t;yy=y-h*t;D.r(85-w,yy-2,85+w,yy+1.4,k)
    D.e(85-w1,y-h-w1*.16,85+w1,y-h+w1*.2,c[2])
def phone(D):
    hands(D,30,140,52);D.r(28,44,142,104,(24,24,28),7);D.r(28,44,142,46,(110,110,120),2);D.r(33,49,137,99,(6,6,8),4);D.r(22,62,34,71,SK2,5);D.r(136,62,148,71,SK2,5);D.e(127,69,136,78,(236,236,236));D.e(129,71,134,76,(206,52,36))
def norm(D):
    body(D);D.r(70,26,100,46,(34,34,38),3);D.r(72,27,98,31,MD,2);D.r(74,34,96,43,(20,20,22));D.r(78,46,92,53,(24,24,26),1);D.e(92,35,95,38,(255,80,40))
def wide(D):
    barrel(D,54,25,31,13,((38,38,42),(62,62,68),(18,18,22)),[(.35,(240,170,60)),(.6,(24,24,26))])
    for s in(1,-1): D.p((26,26,30),(85+s*31,43),(85+s*33,33),(85+s*17,36),(85+s*15,42))
    D.p((32,32,36),(72,41),(75,33),(95,33),(98,41));body(D)
def tele(D):
    barrel(D,54,20,13,50,((214,210,198),(244,242,234),(24,24,28)),[(.12,(40,40,44)),(.2,(40,40,44)),(.45,(206,60,40)),(.62,(60,60,64)),(.66,(60,60,64)),(.7,(60,60,64)),(.96,(40,40,44))]);D.r(66,46,104,54,(50,50,54),2);body(D)
def burst(D,film=True):
    barrel(D,54,17,17,8,((38,38,42),(62,62,68),(18,18,22)),[(.5,(24,24,26))]);body(D);D.r(37,102,133,112,(52,52,58),3)
    for i in range(12): D.r(40+i*7.8,104,44+i*7.8,111,(34,34,38))
    D.e(118,38,132,51,(56,56,62));D.e(121,40,129,48,HI)
    if film:
     for x,y,a in((141,50,.5),(152,34,1.1),(146,14,1.9),(160,6,2.6),(158,58,.2)):
         c,s=math.cos(a),math.sin(a);R=lambda u,v:(x+u*c-v*s,y+u*s+v*c)
         D.p((38,24,18),R(-7,-5),R(7,-5),R(7,5),R(-7,5));D.p((214,130,70),R(-5,-2.6),R(5,-2.6),R(5,2.6),R(-5,2.6))
         for u in(-5,-1.7,1.7,5):
             for v in(-4,4): p=R(u,v);D.e(p[0]-.8,p[1]-.8,p[0]+.8,p[1]+.8,(240,220,190))
def flashgun(D):
    D.r(77,56,93,112,(150,154,164),4);D.r(79,56,83,112,(214,218,226),2)
    for y in range(72,108,6): D.r(77,y,93,y+2,(96,100,110))
    D.p((112,74,44),(60,112),(66,84),(106,84),(114,112));D.r(69,78,101,102,SKN,8)
    for i in range(3): D.r(69,80+i*7,101,86+i*7,SK2 if i==0 else (160,110,70),3)
    D.e(45,2,125,64,(120,124,134));D.e(48,3,122,61,(196,200,210));D.e(55,9,115,55,(228,232,238));D.e(64,16,106,48,(250,250,246))
    for a in np.linspace(0,2*math.pi,16,endpoint=False): D.l((168,172,184),.9,(85+20*math.cos(a),32+15*math.sin(a)),(85+36*math.cos(a),32+28*math.sin(a)))
    D.e(75,20,95,44,(255,244,190));D.e(79,23,86,32,(255,255,255));D.r(80,42,90,52,(150,120,60),2)
def viewcam(D):
    W1,W2,W3=(122,72,36),(162,102,54),(88,50,26);D.p(W3,(40,112),(66,96),(76,96),(56,112));D.p(W3,(130,112),(104,96),(94,96),(114,112))
    D.r(52,20,118,30,W3,2);D.r(56,8,114,26,W1,2);D.r(57,8,113,10,W2);D.e(74,2,96,20,(196,160,80));D.e(77,4,93,17,(40,40,46))
    for i in range(6): D.p((52,26,26) if i%2 else (92,42,38),(50-i*2,24+i*3),(120+i*2,24+i*3),(121+i*2,28+i*3),(49-i*2,28+i*3))
    D.r(34,38,136,108,W1,3);D.r(35,38,135,41,W2,2);D.r(35,38,38,108,W2,2);D.r(43,46,127,100,(22,18,16),1)
    for x,y in((38,42),(130,42),(38,101),(130,101)): D.e(x-1.5,y-1.5,x+3.5,y+3.5,(214,178,90))
    D.p((36,34,44),(20,112),(24,56),(32,40),(38,42),(34,112));D.p((36,34,44),(150,112),(146,56),(138,40),(132,42),(136,112));D.r(140,66,156,84,SKN,7);D.r(146,40,149,72,(180,184,190),1);D.e(143,34,152,42,(200,50,40))
SP={k:canvas(f) for k,f in dict(phone=phone,norm=norm,wide=wide,tele=tele,burst=burst,flash=flashgun,view=viewcam).items()}
def shot(th,sprites,kind,label,tx,n,caught,flash=0,zoom=132):
    v=view(th,100,352,0,sprites,flash);vi=Image.fromarray(v.astype(np.uint8));im=Image.new('RGB',(W,H));im.paste(vi,(0,0));S_=SP[kind].copy();d=ImageDraw.Draw(S_);o=(255,122,80)
    def crop(cx,cy,w,h): cx=min(max(cx,w/2),320-w/2);cy=min(max(cy,h/2),168-h/2);return vi.crop((int(cx-w/2),int(cy-h/2),int(cx+w/2),int(cy+h/2)))
    def br(a,b,c,e,s=5):
        for x,y,sx,sy in((a,b,1,1),(c,b,-1,1),(a,e,1,-1),(c,e,-1,-1)): d.line([(x,y+s*sy),(x,y),(x+s*sx,y)],fill=o)
    if kind=='phone': S_.paste(crop(tx,96,140,76).resize((90,48),Image.BOX),(35,50));br(63,56,97,94)
    elif kind=='view': S_.paste(crop(tx,92,220,140).resize((84,54),Image.BOX).rotate(180),(43,46));[d.line([(43+21*i,46),(43+21*i,99)],fill=(120,150,150)) for i in(1,2,3)];[d.line([(43,46+18*i),(126,46+18*i)],fill=(120,150,150)) for i in(1,2)]
    elif kind!='flash':
        a=crop(160,84,320,164) if kind=='wide' else crop(tx,84 if kind=='tele' else 96,zoom,zoom*.62);S_.paste(a.resize((70,44),Image.BOX if a.width>70 else 0),(50,64))
        if kind=='wide': [br(x,76,x+13,92,3) for x in(58,76,92)]
        else: br(66,70,104,102)
        if kind=='burst': G.text(S_,88,66,'x12',(255,220,120),1)
    im.paste(S_,(75,HV-(112 if kind=='tele' else 104)+(6 if kind=='burst' else 0)),S_);hud(im,n,caught,label);return im
if __name__=='__main__':
    T=build();J,L,C=T['jungle'],T['lab'],T['city'];s=sp;c0=[('ptero','pink'),('rex','green')]
    fs=[shot(J,[(215,320,s('rex','green',0,1),0,0),(420,395,s('trike','sand',315,1),0,0)],'phone','1 PHONE',116,99,[],0),
     shot(L,[(250,290,s('trike','violet',0,1),0,0),(420,420,s('long','green',315,1),0,0)],'norm','2 CAMERA',95,24,c0),
     shot(J,[(225,272,s('rex','blue',20,1),0,0),(270,325,s('trike','sand',0,2),0,0),(240,432,s('rex','sand',340,1),0,0),(300,400,s('ptero','pink',0,1),0,40)],'wide','3 WIDE LENS',160,22,c0),
     shot(C,[(330,280,s('trike','green',30,1),0,0),(330,430,s('rex','sand',330,1),0,0)],'burst','4 BURST',110,36,c0),
     shot(J,[(610,318,s('long','blue',45,1),0,0),(330,470,s('rex','green',315,2),0,0)],'tele','5 TELEPHOTO',149,20,c0,0,44),
     shot(C,[(230,290,s('rex','pink',0,1),.62,0),(260,430,s('trike','violet',0,1),.62,0),(330,270,s('long','green',0,1),.62,0),(330,400,s('ptero','blue',0,1),.62,40)],'flash','6 FLASH GUN',160,19,c0,.42),
     shot(L,[(250,290,s('long','pink',0,1),0,0),(290,410,s('rex','blue',0,1),0,0),(420,352,s('trike','sand',0,1),0,0),(420,300,s('ptero','violet',0,1),0,40)],'view','7 VIEW CAMERA',160,4,c0)]
    X=Image.new('RGB',(1288,1624),(24,22,24))
    for i,f in enumerate(fs): X.paste(f.resize((640,400),0),(324 if i==0 else ((i-1)%2)*648,((i+1)//2)*408))
    X.save('Rawr Doom cameras.png')
