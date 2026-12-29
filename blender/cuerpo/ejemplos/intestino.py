from lib import *
import lib


def construir():
    reset(**R); world((.20,.05,.035),.6); fg=((.12,.03,.021),4.5,13); g=np.random.default_rng(2)
    seg,nr=22,26; th=np.arange(seg)*2*np.pi/seg; vv=[];ff=[];bs=[];cc=[];o=0
    suelo=lambda x,y: .13*x*x+.14*np.sin(y*.9)+.05*np.sin(x*3+y)
    for a in range(-10,11):
        for b in range(0,34):
            x=(a+.5*(b%2))*.40+g.normal(0,.035); y=-1.5+b*.34+g.normal(0,.035); L=g.uniform(.95,1.3); r=g.uniform(.125,.155); s=np.linspace(0,1,nr); rr=r*(1.25-.35*ss(s,0,.35))*np.sqrt(np.clip(1-np.clip((s-.82)/.18,0,1)**2,0,1))+.001; rr*=1+.05*np.sin(s*26+a)
            c=np.stack([x+rr[:,None]*np.cos(th),y+rr[:,None]*np.sin(th),np.repeat((s*L)[:,None],seg,1)],-1).reshape(-1,3); c[:,2]+=suelo(x,y)-.08; vv.append(c); bs.append(np.repeat(np.c_[s,np.full(nr,x),np.full(nr,y)],seg,0)); k=ss(s,.1,.95)[:,None]; cc.append(np.repeat(V(.40,.03,.028)*(1-k)+k*V(.80,.24,.15),seg,0))
            i,j=np.meshgrid(np.arange(nr-1),np.arange(seg),indexing='ij'); q=(j+1)%seg; ff.append(np.stack([i*seg+j,i*seg+q,(i+1)*seg+q,(i+1)*seg+j],-1).reshape(-1,4)+o); o+=len(c)
    v=np.concatenate(vv); B=np.concatenate(bs); ob=mesh('vi',v,np.concatenate(ff),mat('vi',attr='Col',var=(5,.2),bump=((75,.35,'v'),(24,.25,'n')),rough=.36,coat=.45,rim=((1,.55,.4),.55,2.3),fog=fg),attrs={'Col':np.concatenate(cc)})
    x,y=np.meshgrid(np.linspace(-6,6,90),np.linspace(-4,14,120),indexing='ij'); p=np.stack([x,y,suelo(x,y)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(89),np.arange(119),indexing='ij'); mesh('su',p,np.stack([i*120+j,(i+1)*120+j,(i+1)*120+j+1,i*120+j+1],-1).reshape(-1,4),mat('su',(.42,.06,.05),bump=((8,.5,'n'),),rough=.4,coat=.4,fog=fg))
    NU=[]
    for c,n in(((1,.72,.15),36),((.35,.85,.30),24),((.95,.93,.85),22)):
        m=mesh('nu',*ico(3),mat('nu',c,bump=((9,.4,'n'),),rough=.3,coat=.6,rim=(c,.7,2),fog=fg)); m.location=(0,0,-999)
        for _ in range(n): NU.append((inst(m.data,(0,0,0),sc=float(g.uniform(.035,.085))),V(g.uniform(-2.2,2.2),g.uniform(-1,8),g.uniform(.75,2.4)),g.uniform(0,6)))
    area((-2,-2.5,4.5),(0,1.5,.8),2.4,330,(1,.88,.78)); area((3,5,4),(0,3,.5),2.4,520,(1,.55,.4)); area((-3,6,3),(0,3,.5),2,320,(1,.75,.4)); area((1.5,-2.5,1.2),(0,1,.5),1,40,(1,.5,.4))
    def mover(t,u):
        s=B[:,0]**2; w=v.copy(); w[:,0]+=s*.20*np.sin(t*2.6+B[:,2]*1.3+B[:,1]*.5); w[:,1]+=s*.13*np.cos(t*2.1+B[:,1]*1.7+B[:,2]*.4); w[:,2]-=s*.03; setv(ob,w)
        for o,q,f in NU: o.location=(q[0]+.12*math.sin(t*1.5+f),q[1]-t*.35,q[2]-.10*t+.06*math.sin(t*2+f*3))
    return mover,{'campo':('el interior del intestino: miles de deditos (vellosidades) que se mecen y atrapan nutrientes',(-.6,-3.4,3.2),(.1,1.2,.4),(.3,-2.7,2.8),(.1,1.3,.4),3.9,3.6,34,1.6),
        'ras':('entre los deditos del intestino, a ras, con nutrientes flotando',(-.4,-2.6,1.35),(.2,1.5,.95),(.2,-2.2,1.25),(.2,1.5,.95),2.4,2.2,38,1.6)}
