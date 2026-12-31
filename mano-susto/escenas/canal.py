from lib import *
# Dentro del canal del oído, volando con la onda de sonido hasta que el tímpano se sacude
def construir():
    reset(**R); world((.10,.045,.03),.5); fg=((.16,.055,.035),9,22)
    n,m=360,220; y=np.linspace(-4,8,n); a=np.arange(m)*2*np.pi/m; Y,A=np.meshgrid(y,a,indexing='ij'); g=noise3((n,m),(7,9),2); g2=noise3((n,m),(2,3),4); g3=noise3((n,m),(18,5),6)
    eje=lambda y:np.c_[.55*np.sin(y*.42),y,.38*np.sin(y*.30+.8)]
    r=1.55+.13*g+.02*g2+.12*g3+.12*np.cos(2*A+.4); c=eje(y); v=np.stack([r*np.cos(A)*.88+c[:,0,None],Y,r*np.sin(A)*1.08+c[:,2,None]],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); k=(j+1)%m; F=np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1).reshape(-1,4)
    mesh('canal',v,F,mat('piel',(.56,.24,.15),var=(1.6,.22),bump=((9,.3,'n'),(34,.35,'v'),(80,.2,'n')),rough=.36,coat=.3,sss=.2,sssr=(.3,.08,.05),fog=fg))
    q=np.random.default_rng(2); pel=[]                     # vello solo en la parte de fuera, como en la realidad
    for _ in range(170):
        yy=q.uniform(-3.4,2.6); aa=q.uniform(0,2*np.pi); ii=int((yy+4)/12*(n-1)); p=v[ii*m+int(aa/2/np.pi*m)%m]; d=np.array([c[ii,0],yy-1.4,c[ii,2]])-p; d/=np.linalg.norm(d); l=q.uniform(.35,.85); s=np.linspace(0,1,8)[:,None]
        pel.append(tube(p+d*s*l+np.array([0,-.35,-.1])*s**2*l,np.linspace(.012,.002,8),5))
    mesh('vello',*join(pel),mat('vello',(.10,.045,.02),rough=.4,fog=fg))
    # tímpano: membrana perlada, inclinada, con el mango del martillo detrás
    nr,na=90,160; R_,T_=np.meshgrid(np.linspace(0,1,nr),np.arange(na)*2*np.pi/na,indexing='ij'); X=R_*np.cos(T_)*1.55; Z=R_*np.sin(T_)*1.8; e=eje(np.array([7.2]))[0]
    mango=np.exp(-((X+.10*(Z-.0)-.05)/.10)**2)*ss(Z,-.25,.05)*(1-ss(Z,1.35,1.6)); cono=np.exp(-((np.arctan2(Z,X)+1.05)/.20)**2)*ss(R_,.10,.35)*(1-ss(R_,.7,.95))
    col=V(.62,.50,.42)*np.ones(X.shape+(1,)); col=col*(1-mango[...,None]*.6)+mango[...,None]*.6*V(.86,.70,.48); col=col+cono[...,None]*V(.30,.30,.32); bor=ss(R_,.86,1)[...,None]; col=col*(1-bor)+bor*V(.60,.26,.19)
    ven=np.exp(-(noise3(X.shape,(2.2,5),8)/.10)**2)*(R_>.35)*.5; col=col*(1-ven[...,None])+ven[...,None]*V(.55,.10,.08)
    i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k=(j+1)%na; Ft=np.stack([i*na+j,i*na+k,(i+1)*na+k,(i+1)*na+j],-1).reshape(-1,4)
    def tim(t,f):
        d=.42*(1-R_)**1.3-.10*mango+f*.13*np.sin(R_*15-t*52)*(1-R_**4)*(.4+R_)   # embudo hacia dentro + vibración
        return np.stack([X+e[0],7.0+d+Z*.32,Z+e[2]],-1).reshape(-1,3)
    ti=mesh('timpano',tim(0,0),Ft,mat('tim',attr='Col',bump=((14,.10,'n'),),rough=.20,coat=.9,sss=.25,sssr=(.3,.15,.1),rim=((1,.8,.65),.35,2.4)),attrs={'Col':col.reshape(-1,3)})
    on=[]                                                    # frentes de la onda de sonido
    for q_ in range(5):
        a2=np.linspace(0,2*np.pi,90); vv,ff=tube(np.c_[1.12*np.cos(a2),0*a2,1.32*np.sin(a2)],.016,8); on.append(mesh('onda',vv,ff,mat('onda',(1,.8,.4),emit=lambda N,L,co:(2.6,(1,.60,.18)))))
    area((.2,-3.6,.6),(0,4,0),1.2,170,(1,.88,.76)); area((.9,3.4,1.0),(0,7,0),.8,95,(1,.86,.72)); area((-.7,5,-.9),(.2,7.2,0),.6,40,(.6,.75,1))
    def mover(t,u,toma):
        k=ss(u,.42,.62); setv(ti,tim(t,k*(1-.35*ss(u,.8,1))))
        for q_,o in enumerate(on):
            y_=-3.0+(u*13-q_*1.05); e_=eje(np.array([y_]))[0]; o.location=tuple(e_) if -3<y_<6.7 else (0,-99,0); o.scale=(1-.06*q_,)*3
    a_=eje(np.array([-2.9,3.6])); return mover,{'t1':vista(tuple(a_[0]),tuple(eje(np.array([2.5]))[0]),tuple(a_[1]),(e[0],7.2,e[2]),foco=(e[0],7.2,e[2]),foco2=(e[0],7.2,e[2]),lente=26,f=2.2)}
