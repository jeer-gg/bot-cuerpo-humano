from lib import *
# El corazón visto desde abajo se dispara: cada latido lanza una onda y salpica chispas doradas
LAT=2.55  # latidos por segundo (~150 por minuto)


def construir():
    s=reset(**R); world((.014,.02,.05),.9)
    lo=V(-1.5,-1.2,-2.7); h=.02 if not Q else .03; P=grid(lo,V(1.5,1.3,2.6),h)
    ven=smin(cone(P,(.15,.05,.22),(.62,-.2,-.88),.62,.25),cone(P,(-.3,-.25,.18),(.42,-.38,-.68),.48,.24),.1)
    atr=smin(ball(P,(-.72,.02,.42),(.36,.38,.42)),ball(P,(-.42,-.42,.68),(.24,.17,.15)),.12)
    atr=np.minimum(atr,smin(ball(P,(.68,-.08,.62),(.24,.2,.15)),ball(P,(.2,.45,.65),(.5,.38,.36)),.1))
    def chain(pts,r,n=22):
        c=curve(pts,n); r=np.broadcast_to(r,(n,)); d=None
        for i in range(n-1):
            q=cone(P,c[i],c[i+1],r[i],r[i+1]); d=q if d is None else smin(d,q,.02)
        return d
    pul=chain([(-.1,-.45,.45),(.08,-.42,.85),(.28,-.2,1.18),(.6,.05,1.32),(1.3,.2,1.38)],.2)
    pul=smin(pul,chain([(.25,-.1,1.15),(-.2,.3,1.15),(-1.3,.3,1.1)],.15),.08)
    aor=chain([(.0,0,.5),(-.2,-.12,1.05),(-.14,-.02,1.5),(.14,.16,1.75),(.42,.36,1.6),(.5,.7,1.0),(.0,1.0,-1.2),(-.1,1.0,-3)],.2,34)
    for x,y,dx in((-.1,.02,-.25),(.1,.14,0),(.3,.27,.25)): aor=smin(aor,chain([(x,y,1.75),(x+dx*.5,y,2.2),(x+dx,y,2.7)],.08,8),.08)
    vei=np.minimum(chain([(-.66,.1,.5),(-.64,.08,1.2),(-.6,.1,2.7)],.165,10),chain([(-.7,.2,.2),(-.68,.25,-.6),(-.68,.3,-1.7),(-.7,.3,-3)],.17,12))
    par=np.stack([ven,atr,pul,aor,vei],-1)
    F=smin(smin(smin(smin(ven,atr,.05),pul,.05),aor,.045),vei,.05)
    F=F+noise3(F.shape,.09/h,3)*.012+noise3(F.shape,.03/h,4)*.003
    v,f=iso(F,lo,h)
    smp=lambda A,q,o=1: map_coordinates(A,((q-lo)/h).T,order=o,mode='nearest')
    G=np.gradient(gaussian_filter(F,1.5),h)
    # coronarias
    paths=[]
    def walk(p,d,r,n,lvl,tgt=None):
        p=np.array(p,float); d=np.array(d,float); pts=[]; nb=0; wob=rng.uniform(0,6)
        for i in range(n):
            for _ in range(3):
                g=np.array([smp(q,p[None])[0] for q in G]); g/=np.linalg.norm(g)+1e-9; p=p-g*(smp(F,p[None])[0]-r*.35)
            if smp(ven,p[None])[0]>.09: break
            pts.append(p.copy())
            if tgt is not None and i<n*.8:
                t=np.array(tgt)-p; d=d+.12*t/(np.linalg.norm(t)+.1)
            d=d-g*(d@g); d/=np.linalg.norm(d); sd=np.cross(g,d); d=d+sd*(.22*math.sin(i*.5+wob)+rng.normal(0,.16))
            d/=np.linalg.norm(d); p=p+d*.028
            if lvl<3 and i>3 and i%(8+2*lvl)==0:
                nb+=1; e=1 if nb%2 else -1
                walk(p,d*.75+sd*e*.8,r*(.55 if lvl==0 else .5),int(n*(.55 if lvl==0 else .5)),lvl+1)
        if len(pts)>4:
            k=np.linspace(1,.25,len(pts)); k[:4]*=(.12,.5,.8,.95) if lvl==0 or r==.024 else 1; q=np.array(pts); q[1:-1]=(q[:-2]+q[1:-1]*2+q[2:])/4; paths.append((q,r*k,lvl))
    walk((.22,-.6,.45),(.2,-.2,-1),.036,58,0,(.72,-.4,-1.0))
    walk((-.45,-.62,.42),(-.4,.2,-1),.034,60,0,(-.1,-.55,-.7))
    walk((.6,-.35,.42),(.6,.1,-1),.030,46,0,(.85,-.1,-.6))
    walk((.0,-.72,.3),(.1,0,-1),.024,46,1,(.4,-.6,-.7))
    from scipy.spatial import cKDTree
    main=np.concatenate([q for q,r,l in paths if l<=1]); dm=cKDTree(main).query(v)[0]
    w=np.exp(-np.maximum(np.stack([smp(par[...,i],v) for i in range(5)],1),0)/.035); w/=w.sum(1)[:,None]+1e-9
    C=np.array([[.42,.045,.035],[.40,.07,.055],[.36,.10,.16],[.62,.17,.12],[.16,.09,.22]]); col=w@C
    nz=smp(noise3(F.shape,.05/h,9),v); groove=np.exp(-((v[:,2]-.42+.1*v[:,0])/.12)**2)*(w[:,0]+w[:,1])
    fat=np.clip(ss(.055-dm+nz*.03,0,.06)*.7+ss(groove+nz*.25,.6,1.1)*.8,0,1)*(1-w[:,3]-w[:,2]*.7)
    col=col*(1-fat[:,None])+fat[:,None]*V(.78,.42,.14)
    fg=((.02,.03,.07),8,18)
    M=mat('h',attr='Col',var=(5,.3),bump=((70,.18,'n'),(16,.3,'n')),rough=.33,coat=.55,rim=((1,.42,.22),.55,2.4),fog=fg)
    o=mesh('h',v,f,M,attrs={'Col':col})
    cv,cf=join([tube(q,r,8) for q,r,l in paths]); cc=np.concatenate([np.repeat((V(.55,.02,.02) if i%3 else V(.2,.05,.16))[None],len(q)*8,0) for i,(q,r,l) in enumerate(paths)])
    c=mesh('c',cv,cf,mat('c',attr='Col',rough=.25,coat=.8,rim=((1,.1,.05),.3,3)),attrs={'Col':cc})
    a2=np.linspace(0,2*np.pi,120); av,af=tube(np.c_[np.cos(a2),0*a2,np.sin(a2)],.010,8); on=[mesh('onda',av,af,mat('on',(1,.6,.2),emit=lambda N,L,co:(2.2,(1,.50,.14)))) for _ in range(3)]
    v0,f0=ico(2); b0=mesh('oro',v0,f0,mat('oro',(1,.6,.1),emit=lambda N,L,co:(6,(1,.60,.12)))); b0.location=(0,0,-99); g=np.random.default_rng(3); O=[]
    cp=np.concatenate([q[::2] for q,r,l in paths if l<=1])
    for _ in range(90): O.append((inst(b0.data,(0,0,-99),sc=.02*g.uniform(.6,1.4)),paths[int(g.integers(0,min(4,len(paths))))][0],g.random(),g.uniform(.5,1.0)))
    area((-3,-4,-2.6),(0,0,0),2,300,(1,.80,.66)); area((3.6,1.4,2.4),(0,0,.3),1.8,560,(.35,.55,1)); area((-3.4,2,1.5),(0,0,.4),1.6,330,(1,.32,.16)); area((1.5,-4.5,3),(0,0,.3),2,90,(1,.9,.85)); D=dust(80,(-3,-3.6,-3),(3,3,3.5),.011,(1,.75,.6),1.4)
    def beat(x,ph):
        e=ss(ph,.04,.18)*(1-ss(ph,.34,.66)); a=ss(ph,.78,.9)*(1-ss(ph,.92,1.0)); w=1-ss(x[:,2],.15,.75); A=1-ss(np.abs(x[:,2]-.5),.1,.4)
        c0=V(.2,-.1,.3); q=x-c0; k=1-.17*e*w+.035*(1-e)*w-.06*a*A; q=q*np.c_[k,k,1-.11*e*w]; th=.26*e*w*np.clip(-q[:,2],0,1.2); ca,sa=np.cos(th),np.sin(th)
        return c0+np.c_[q[:,0]*ca-q[:,1]*sa,q[:,0]*sa+q[:,1]*ca,q[:,2]]
    def mover(t,u,toma):
        T=t*LAT; ph=T%1; setv(o,beat(v,ph)); setv(c,beat(cv,ph)); golpe=math.exp(-((ph-.16)/.10)**2)
        for k,x in enumerate(on):
            q=((T-k)%3)-.15; x.location=(.15,.9,.1); x.scale=((.9+2.6*q),)*3 if 0<q<1.25 else (0.001,)*3; x.data.materials[0].node_tree.nodes
        for x,cam_,a0,ve in O: q=(a0+t*ve)%1; p=cam_[int(q*(len(cam_)-1))]; x.location=tuple(beat(p[None]*1.0+[[0,-.045,0]],ph)[0])
        o.location=c.location=(0,0,.05*golpe); drift(D,t)
    return mover,{'t1':vista((1.9,-5.2,-2.7),(.12,-.1,.05),(.9,-4.2,-1.7),(.16,-.15,-.02),lente=52,f=2.2)}
