from lib import *
import lib


def construir():
    reset(**R); world((.02,.045,.06),.9); fg=((.022,.055,.075),6,14); g=np.random.default_rng(5)
    h=.024 if not Q else .04; lo=V(-1.75,-1.75,-1.75); P=grid(lo,V(1.75,1.75,1.75),h); r=np.linalg.norm(P,axis=-1); nz=noise3(r.shape,.14/h,2)*.018
    cx=P@np.asarray(V(.28,-.80,.53)/np.linalg.norm(V(.28,-.80,.53)),np.float32)
    mem=np.maximum(np.abs(r+nz-1.55)-.06,cx-.30)
    mesh('mem',*iso(mem,lo,h),mat('mem',(.20,.50,.62),var=(3,.25),bump=((24,.45,'v'),(60,.15,'n')),rough=.35,coat=.4,rim=((.4,.9,1),.7,2.3),fog=fg))
    cit=np.maximum(r-1.47,cx+.38+nz*3); mesh('cit',*iso(cit,lo,h),mat('cit',(.16,.36,.46),var=(3,.4),bump=((14,.5,'n'),),rough=.4,coat=.4,rim=((.3,.8,1),.3,2.5),fog=fg))
    nc=V(-.22,-.18,.12); rn=np.linalg.norm(P-np.asarray(nc,np.float32),axis=-1); corte=(P-np.asarray(nc,np.float32))@np.asarray(V(.62,-.62,.48)/np.linalg.norm(V(.62,-.62,.48)),np.float32)
    nu=np.maximum(np.abs(rn+nz*.5-.60)-.035,corte-.26); nu2=np.maximum(rn-.55,corte-.12+nz*3)
    mesh('nu',*iso(nu,lo,h),mat('nu',(.42,.16,.58),bump=((15,.8,'v'),),rough=.35,coat=.4,rim=((.85,.5,1),.7,2.3),fog=fg)); mesh('nu2',*iso(nu2,lo,h),mat('nu2',(.55,.25,.66),var=(9,.5),bump=((12,.9,'n'),),rough=.45,rim=((.8,.5,1),.3,2.4),fog=fg))
    nl=bolas('nl',[(*(nc+V(.12,-.12,.09)),.2)],mat('nl',(.85,.28,.42),bump=((14,.7,'n'),),rough=.4,rim=((1,.6,.7),.6,2.2),fog=fg),4)
    er=np.abs(np.mod((rn+.05*np.sin(P[...,0]*9+P[...,2]*7)+.04*np.sin(P[...,2]*13)-.70)/.115,1)-.5)*.115-.024; er=np.maximum(er,np.maximum(rn-1.06,.68-rn)); er=np.maximum(er,np.maximum(P[...,0]+.10,cx+.10)); er=np.maximum(er,r-1.45)
    mesh('er',*iso(er,lo,h),mat('er',(.24,.42,.78),bump=((42,.5,'v'),),rough=.35,coat=.3,rim=((.5,.75,1),.6,2.3),fog=fg))
    hm=.013 if not Q else .02; lm=V(-.42,-.24,-.24); Pm=grid(lm,V(.42,.24,.24),hm); d=cone(Pm,(-.2,0,0),(.2,0,0),.17,.17); cr=np.abs(np.mod((Pm[...,0]+.012*np.sin(Pm[...,2]*30))/.068,1)-.5)*.068-.014; cr=np.maximum(cr,d+.03); cr=np.maximum(cr,np.where(np.mod(np.floor(Pm[...,0]/.068),2)>0,Pm[...,2]-.09,-Pm[...,2]-.09))
    mi=np.minimum(np.maximum(np.abs(d+.018)-.018,-(Pm[...,1]+.04)),np.maximum(cr,-(Pm[...,1]+.02))); mm=mesh('mi',*iso(mi,lm,hm),mat('mi',(.88,.30,.06),bump=((30,.25,'n'),),rough=.32,coat=.5,rim=((1,.6,.25),.6,2.3),fog=fg))
    ejes=[V(.72,-.42,-.12),V(.55,-.72,-.62),V(.98,-.05,.45),V(-.25,-.85,-.72),V(.12,-.75,-1.0),V(.45,.0,.92),V(-.85,-.55,-.55)]; mit=[]
    for k,q in enumerate(ejes): mit.append((mm if k==0 else inst(mm.data,(0,0,0)),q,(g.uniform(-.3,.3),g.uniform(-.7,.7),g.uniform(-.4,.4)),g.uniform(.78,1.0)))
    gol=[]
    for k in range(6):
        a=np.linspace(-1.0,1.0,26); rr=.34+.075*k; gol.append(tube(np.c_[.78+rr*np.sin(a)*.8,-.62+0*a,-.98+rr*np.cos(a)*.62-.02*k],.032*np.sqrt(np.clip(1-(a/1.03)**4,.05,1))+.004,12))
    gv,gf=join(gol); gv=gv*1.0; gv[:,1]=-.42+(gv[:,1]+.62)*4.2; mesh('go',gv+V(-.25,-.12,.32),gf,mat('go',(.90,.62,.16),bump=((26,.3,'n'),),rough=.32,coat=.4,rim=((1,.85,.4),.6,2.3),fog=fg))
    pts=[]
    while len(pts)<150:
        q=g.uniform(-1.4,1.4,3); 
        if np.linalg.norm(q)<1.38 and -.42<q@(V(.28,-.80,.53)/np.linalg.norm(V(.28,-.80,.53)))<-.2 and np.linalg.norm(q-nc)>.72: pts.append((*q,g.uniform(.022,.055)))
    bolas('vs',pts,mat('vs',(.35,.80,.45),rough=.3,coat=.5,rim=((.6,1,.7),.6,2.2),fog=fg))
    luces(1.1,con=(.35,.75,1),bor=(.8,.4,1)); D=dust(70,(-3,-3,-3),(3,4,3),.008,(.6,.9,1),1.4)
    def mover(t,u):
        for k,(o,q,r_,s) in enumerate(mit): o.location=q+V(math.sin(t*1.4+k*2),0,math.cos(t*1.2+k))*.025; o.rotation_euler=(r_[0]+.12*math.sin(t*1.5+k),r_[1]+.10*math.cos(t+k),r_[2]); o.scale=(s,)*3
        drift(D,t)
    return mover,{'completa':('una célula abierta por la mitad: núcleo, mitocondrias y todo lo que tiene dentro',orb(.05,6.6,2.9),(0,-.1,-.05),orb(.45,5.7,2.5),(0,-.1,-.05),6.3,5.3,50,2.4),
        'mitocondria':('la mitocondria, la central de energía de la célula, muy de cerca',(1.5,-2.5,.7),(.7,-.45,-.15),(1.0,-2.3,.4),(.7,-.45,-.14),2.2,1.85,48,2),
        'nucleo':('el núcleo de la célula abierto, donde se guarda el ADN',(.9,-2.5,1.4),(-.1,-.25,.15),(.3,-2.4,1.2),(-.12,-.25,.14),2.5,2.2,46,2)}
