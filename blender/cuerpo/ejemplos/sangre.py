from lib import *
import lib


def construir():
    s=reset(**R); world((.3,.04,.03),.25); fg=((.42,.03,.018),4,24)
    n,m=420,220; a=np.arange(m)*2*np.pi/m; y=np.linspace(-4,34,n)
    Y,A=np.meshgrid(y,a,indexing='ij'); g=noise3((n,m),(5,7),2); g2=noise3((n,m),(14,2.2),5)
    rr=3.1+.13*g+.10*g2+.18*np.sin(Y*.5+A); cx=.012*np.clip(Y,0,99)**1.8*.35; cz=.6*np.sin(Y*.12)
    v=np.stack([rr*np.cos(A)*.92+cx,Y,rr*np.sin(A)*1.15+cz],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); k=(j+1)%m
    mesh('w',v,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k,i*m+k],-1).reshape(-1,4),mat('w',(.55,.07,.05),var=(1.2,.35),bump=((3,.5,'v'),(18,.25,'n')),rough=.35,coat=.6,rim=((1,.2,.1),.25,2),fog=fg))
    M=mat('r',(.62,.018,.012),var=(2,.18),bump=((26,.05,'n'),),rough=.32,coat=.35,rim=((1,.12,.05),.55,2.6),fog=fg); base=rbcmesh(M); base.location=(0,-99,0)
    # leucocito
    wv,wf=ico(6); d=.09*np.sin(wv@V(11,5,8))*np.sin(wv@V(-6,12,5))+.06*np.sin(wv@V(19,-14,23))+.03*np.sin(wv@V(-37,28,31)); wb=mesh('wb',wv*(1+d)[:,None],wf,mat('wb',(.78,.72,.66),bump=((9,.6,'n'),(30,.3,'n')),rough=.45,coat=.2,rim=((1,.75,.6),.5,2.5),fog=fg)); wb.scale=(1.05,)*3
    g=np.random.default_rng(5); B=[]
    P=[]
    while len(P)<(170):
        q=V(g.uniform(-2.4,2.4),g.uniform(0,30),g.uniform(-3,3))
        if (q[0]/2.35)**2+(q[2]/2.95)**2>1: continue
        if all(np.linalg.norm(q-p)>.98 for p in P[-170:]): P.append(q)
    for q in P: B.append((inst(base.data,q,g.uniform(0,6,3),float(g.uniform(.5,.6))),q,g.uniform(-2.2,2.2,3),g.uniform(0,6,3),g.uniform(.85,1.15)))
    area((-1,-3.2,2),(0,8,0),2,170,(1,.85,.75)); area((1.5,9,2.3),(0,5,-1),1.5,260,(1,.6,.4)); area((.5,18,2.4),(0,12,-1),1.5,500,(1,.5,.3)); area((-1.8,4,-2),(0,6,1),1,120,(1,.4,.3))
    def path(q): yy=max(q[1],0); return (q[0]+.0042*yy**1.8,q[1],q[2]+.6*math.sin(q[1]*.12))
    def mover(t,u):
        for o,q,w,r0,sp in B:
            y=(q[1]-t*6.2*sp+1.6)%30-1.6; near=ss(y,3,-1); q2=V(q[0],y,q[2]); r=math.hypot(q2[0],q2[2])+1e-6
            if r<.95: q2[[0,2]]*=1+near*(.95/r-1)
            o.location=path(q2); o.rotation_euler=r0+w*t
        wb.location=path(V(.75,1.5+(8.5-t*4.6)%26,.75)); wb.rotation_euler=(t*.9,t*.4,0)
    V_={'viaje':('dentro de una arteria: glóbulos rojos que vienen hacia la cámara',(-.1,-2.6,.15),(.25,8,0),(.2,-2.6,.15),(.25,8,0),6.2,6.2,24,1.0),
        'cerca':('glóbulos rojos muy de cerca, dentro de la arteria',(-.6,-1.6,-.5),(.3,5,.3),(-.2,-1.4,-.2),(.3,5,.2),3.4,3.4,40,1.2),
        'lado':('la corriente de sangre vista desde abajo, junto a la pared del vaso',(-.9,-2.8,-1.5),(.5,6,1.1),(.5,-2.8,-1.4),(-.3,6,1.0),4.6,4.6,24,1.2)}
    return mover,V_
