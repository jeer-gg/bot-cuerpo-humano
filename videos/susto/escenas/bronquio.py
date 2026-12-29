from lib import *
# Por dentro de un bronquio: el músculo se afloja, el túnel plegado se abre y entra una ráfaga de aire
def construir():
    reset(**R); world((.12,.05,.05),.5); fg=((.20,.075,.07),8,24); n,m=380,300; y=np.linspace(-5,16,n); a=np.arange(m)*2*np.pi/m; Y,A=np.meshgrid(y,a,indexing='ij'); g=noise3((n,m),(9,5),2); g2=noise3((n,m),(3,2.2),4)
    eje=lambda y:np.c_[.9*np.sin(y*.21),y,.6*np.sin(y*.17+1)]; c=eje(y); plie=.5+.5*np.cos(A*7+.5*np.sin(Y*.5)+.5*g); car=ss(np.sin(Y*2.4+.4*np.sin(A*2)),.1,.8)
    def forma(k): r=(1.0+.85*k)*(1-(.52-.44*k)*plie**1.5)+.05*g+.022*g2+.07*car*(.4+.6*k); return np.stack([r*np.cos(A)+c[:,0,None],Y,r*np.sin(A)+c[:,2,None]],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); k=(j+1)%m; F=np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1).reshape(-1,4)
    q=(plie**1.5)[...,None]; col=V(.50,.12,.10)*(1-q)+q*V(.72,.30,.24); vv=np.exp(-(noise3((n,m),(7,3.4),9)/.07)**2)[...,None]*.5; col=col*(1-vv)+vv*V(.42,.03,.05); col=col*(1-.18*car[...,None])+.18*car[...,None]*V(.85,.62,.55)
    tu=mesh('tubo',forma(0),F,mat('tu',attr='Col',bump=((22,.22,'n'),(60,.2,'v')),rough=.26,coat=.8,sss=.18,sssr=(.3,.08,.06),rim=((1,.6,.5),.35,2.2),fog=fg),attrs={'Col':col.reshape(-1,3)})
    gg=np.random.default_rng(4); v0,f0=tube(np.c_[0*np.linspace(0,1,12),np.linspace(-.5,.5,12),0*np.linspace(0,1,12)],np.sin(np.linspace(.05,np.pi-.05,12))*.008,6); est=mesh('aire',v0,f0,mat('ai',(.6,.85,1),emit=lambda N,L,co:(1.7,(.42,.78,1)))); est.location=(0,-99,0)
    E_=[(inst(est.data,(0,-99,0)),gg.uniform(0,6.28),math.sqrt(gg.random())*.78,gg.uniform(0,20),gg.uniform(.8,1.25)) for _ in range(170)]
    area((.1,-4.2,.5),(0,2,0),1.0,130,(1,.90,.82)); L2=area((.9,4.5,.6),(.7,8,0),.8,150,(1,.80,.72)); area((.4,10.5,0),(.3,14,0),.8,150,(.65,.85,1))
    def mover(t,u,toma):
        k=ss(u,.14,.50)*(1+.05*math.sin(t*9)*math.exp(-max(0,u-.5)*5)); setv(tu,forma(k)); R_=(1.0+.85*k)*(.48+.44*k)
        for o,a0,r0,y0,ve in E_:
            y_=-4.5+((y0+t*13*ve)%20); e=eje(np.array([y_,y_+.3])); d=e[1]-e[0]; o.location=(e[0,0]+R_*r0*math.cos(a0+y_*.12),y_,e[0,2]+R_*r0*math.sin(a0+y_*.12)); o.rotation_euler=(math.atan2(d[2],d[1]),0,-math.atan2(d[0],d[1])); q=ss(u,.16,.4)*(.6+ve*.6)*ss(y_,.2,2.4); o.scale=(1,q*1.6+.001,1)

    e=eje(np.array([-3.0,7,-1.2,9])); return mover,{'t1':vista(tuple(e[0]),tuple(e[1]),tuple(e[2]),tuple(e[3]),foco=tuple(eje(np.array([1.5]))[0]),foco2=tuple(eje(np.array([3.5]))[0]),lente=24,f=6)}
