from lib import *
# La adrenalina en la sangre: una arteria en marea roja con chispas doradas que adelantan a los glóbulos; la cámara va subida en uno
def construir():
    reset(**R); world((.20,.02,.015),.35); fg=((.30,.03,.018),6,26); g=np.random.default_rng(9)
    n,m=420,200; y=np.linspace(-6,40,n); a=np.arange(m)*2*np.pi/m; Y,A=np.meshgrid(y,a,indexing='ij'); eje=lambda y:np.c_[1.9*np.sin(y*.17),y,1.3*np.sin(y*.13+.6)]; c=eje(y)
    r=3.3+.10*noise3((n,m),(5,7),2)+.16*np.sin(A*9+.6*np.sin(Y*.4))*ss(np.abs(np.sin(Y*.09)),.0,.6)+.10*noise3((n,m),(14,2.2),5)   # pliegues a lo largo, como el revestimiento real
    v=np.stack([r*np.cos(A)+c[:,0,None],Y,r*np.sin(A)+c[:,2,None]],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); k=(j+1)%m
    mesh('pared',v,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1).reshape(-1,4),mat('pa',(.50,.10,.07),var=(1.1,.3),bump=((2.6,.4,'v'),(16,.25,'n')),rough=.33,coat=.7,rim=((1,.3,.15),.3,2),fog=fg))
    M=mat('gr',(.60,.016,.012),var=(2,.18),bump=((26,.05,'n'),),rough=.30,coat=.4,rim=((1,.16,.06),.6,2.6),fog=fg); base=rbcmesh(M); base.location=(0,-99,0); P=[]
    while len(P)<210:
        q=V(g.uniform(-2.7,2.7),g.uniform(0,40),g.uniform(-2.7,2.7))
        if math.hypot(q[0],q[2])<2.7 and all(np.linalg.norm(q-p)>.98 for p in P): P.append(q)
    B=[(inst(base.data,q,sc=float(g.uniform(.5,.6))),q,g.uniform(-1.8,1.8,3),g.uniform(0,6,3),g.uniform(.86,1.12)) for q in P]
    yo=inst(base.data,(0,0,0),sc=1.0)                       # el glóbulo que nos lleva
    v0,f0=ico(2); mo=mat('oro',(1,.6,.1),emit=lambda N,L,co:(7,(1,.60,.12))); b0=mesh('oro',v0,f0,mo); b0.location=(0,-99,0); O=[]
    for q in range(320):                                     # tríos de bolitas: moléculas estilizadas
        O.append((g.uniform(0,2*np.pi),2.75*math.sqrt(g.random()),g.uniform(0,40),g.uniform(1.5,2.3),[inst(b0.data,(0,-99,0),sc=s) for s in (.050,.034,.030)],g.uniform(0,6)))
    area((-1,-3.8,2.2),(0,6,0),2,200,(1,.86,.76)); area((1.6,9,2.0),(1,5,-1),1.5,340,(1,.6,.4)); area((1.4,19,2.2),(1.6,12,-1),1.6,560,(1,.55,.3)); oro=area((.6,3.2,1.6),(0,2,-1),1,90,(1,.65,.22))
    def pos(x,y_,z): e=eje(np.array([y_]))[0]; return (e[0]+x,y_,e[2]+z)
    def mover(t,u,toma):
        k=ss(u,.05,.45)
        for o,q,w,r0,sp in B:
            y_=(q[1]-t*1.6*sp)%40-5; ce=max(0,1-abs(y_+2.0)/4.0); rr=math.hypot(q[0],q[2])+1e-6; ab=max(1,(1+.95*ce)/rr) if ce>0 else 1
            o.location=pos(q[0]*ab,y_,q[2]*ab); o.rotation_euler=r0+w*t*.8
        for a0,r0,y0,ve,bs,f in O:
            y_=-6+((y0+t*(9*ve))%40); an=a0+.6*math.sin(y_*.4+f); p=np.array(pos(r0*math.cos(an),y_,r0*math.sin(an)))
            for q,b in enumerate(bs): b.location=tuple(p+np.array([.055*math.cos(f+q*2.1+t*6),.075*(q-1),.055*math.sin(f+q*2.1+t*6)])) if (y0/40)<k else (0,-99,0)
        yo.location=(.0,-.55,-.92+.05*math.sin(t*5)); yo.rotation_euler=(.16+.05*math.sin(t*4),.06*math.sin(t*3),t*.5); oro.data.energy=130*k
    e=lambda y_:eje(np.array([y_]))[0]; return mover,{'t1':vista((0,-3.4,.55),tuple(e(7)),(.25,-2.9,.45),tuple(e(8)+[.3,0,.1]),foco=(0,.5,-.4),foco2=(0,1.2,-.3),lente=27,f=1.6)}
