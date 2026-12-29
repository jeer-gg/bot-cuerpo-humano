from lib import *
# La chispa corre por el nervio: cables con funda de mielina; la señal salta de nudo en nudo
def construir():
    reset(**R); world((.03,.012,.05),1); fg=((.045,.014,.075),7,20); g=np.random.default_rng(6); P=[];dist=[];col=[];NU=[]
    cen=lambda y:np.c_[.7*np.sin(y*.33),y,.5*np.sin(y*.27+1)]
    y=np.linspace(-5,20,620); c=cen(y); cab=[(0,0)]+[(r*math.cos(a),r*math.sin(a)) for r,n in((.62,6),(1.22,11)) for a in np.arange(n)*2*np.pi/n+r]
    for k,(ax,az) in enumerate(cab):
        tw=.13*y; x=ax*np.cos(tw)-az*np.sin(tw); z=ax*np.sin(tw)+az*np.cos(tw); fase=g.uniform(0,2.2); s=(y+fase)%2.2; nudo=np.exp(-((s-1.1)/.10)**2)
        r=.255*(1-.60*nudo)*(1+.03*np.sin(y*7+k)); v,f=tube(c+np.c_[x,0*y,z],r,18); P.append((v,f)); dist.append(np.repeat(y,18)+g.uniform(-.5,.5)*(k>0)); col.append(np.repeat(nudo,18))
    v,f=join(P); nu=np.concatenate(col)[:,None]; C=V(.62,.42,.50)*(1-nu)+nu*V(.75,.16,.30)
    M=mat('mie',attr='Col',var=(2.2,.18),bump=((30,.18,'n'),(7,.15,'n')),rough=.30,coat=.6,sss=.15,sssr=(.2,.1,.12),rim=((.75,.45,1),.6,2.3),fog=fg,emit=pulso(9,26,5.0,(1,.62,.14)))
    mesh('nervio',v,f,M,attrs={'Col':C,'dist':np.concatenate(dist)})
    v,f=ico(4); ch=mesh('chispa',v*.17,f,mat('ch',(1,.8,.4),emit=lambda N,L,co:(9,(1,.70,.25)))); luz=area((0,0,0),(0,1,0),.5,130,(1,.66,.25)); luz.data.shape='DISK'
    rayos=[mesh('rayo',np.zeros((60,3)),tube(np.c_[np.arange(10),np.zeros(10),np.zeros(10)],1,6)[1],mat('ra',(1,.8,.4),emit=lambda N,L,co:(6,(1,.72,.3)))) for _ in range(9)]
    area((-3,-4,4),(0,3,0),2,260,(1,.75,.85)); area((3.5,7,3),(0,4,0),2,420,(.45,.45,1)); area((-2,9,-3),(0,6,0),2,220,(1,.3,.55)); D=dust(110,(-4,-4,-4),(4,14,4),.012,(1,.7,.95),1.5)
    def mover(t,u,toma):
        p=-1.0+u*11.5; M.node_tree.nodes['T'].outputs[0].default_value=p; q=cen(np.array([p]))[0]; arr=q+[0,0,1.62]; ch.location=(0,0,-99); luz.location=tuple(q+[0,-.6,1.9])
        for k,o in enumerate(rayos):   # chispazos que saltan alrededor de los cables, siguiendo la señal
            gg=np.random.default_rng(int(t*24)//2*100+k); a=gg.uniform(0,6.28); yy=p+gg.uniform(-.9,.35)+np.linspace(0,gg.uniform(.4,1.0),10); aa=a+np.linspace(0,gg.uniform(-.7,.7),10); rr=1.52+gg.normal(0,.05,10)+.12*np.sin(np.linspace(0,np.pi,10))
            cc=cen(yy); setv(o,tube(cc+np.c_[rr*np.cos(aa),0*aa,rr*np.sin(aa)]+gg.normal(0,.03,(10,3)),np.linspace(.022,.004,10),6)[0])
        drift(D,t)
    A,B=cen(np.array([-3.2,5.6])); return mover,{'t1':vista(tuple(A+[-1.9,-.6,2.3]),tuple(cen(np.array([.6]))[0]),tuple(B+[-1.5,.2,2.2]),tuple(cen(np.array([10.3]))[0]),foco=tuple(cen(np.array([-.6]))[0]+[0,0,1]),foco2=tuple(cen(np.array([9.6]))[0]+[0,0,1]),lente=34,f=2)}
