from lib import *
import lib


def construir():
    reset(**R); world((.10,.03,.02),.8); fg=((.20,.055,.03),4.5,14); g=np.random.default_rng(9)
    n,m=300,360; y=np.linspace(-4,9,n); A=np.arange(m)*2*np.pi/m; Y,T=np.meshgrid(y,A,indexing='ij'); nz=noise3((n,m),(16,5),1); n2=noise3((n,m),(4,3),2); pl=np.abs(np.sin(T*7+.6*np.sin(Y*1.1)+nz*.55)); rr=(2.45-.05*(Y-2)**2*.35)-.42*(1-pl)**1.4*.9-.20*pl**3+.03*n2; rr=np.maximum(rr,.25)*np.sqrt(np.clip(1-(np.clip(Y-4.5,0,9)/4.45)**2,0.0001,1))
    v=np.stack([rr*np.cos(T),Y,rr*np.sin(T)*1.05],-1).reshape(-1,3); k=(ss(pl,.1,.8)).reshape(-1,1); i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); q=(j+1)%m
    pa=mesh('pa',v,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+q,i*m+q],-1).reshape(-1,4)[:, ::-1],mat('pa',attr='Col',var=(3,.25),bump=((9,.45,'v'),(30,.3,'n')),rough=.28,coat=.8,rim=((1,.45,.3),.3,2.4),fog=fg),attrs={'Col':V(.78,.30,.22)*(1-k)+k*V(.52,.10,.08)})
    ny,nx=170,150; x=np.linspace(-2.6,2.6,nx); yy=np.linspace(-4,8,ny); Xx,Yy=np.meshgrid(x,yy,indexing='ij'); base=np.stack([Xx,Yy,np.full_like(Xx,-1.05)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij')
    ac=mesh('ac',base,np.stack([i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1],-1).reshape(-1,4),mat('ac',(.52,.44,.05),var=(1.6,.35),bump=((7,.12,'n'),),rough=.07,coat=1,rim=((.9,.85,.2),.25,2),fog=fg))
    mb=mat('bu',(.75,.68,.20),rough=.05,coat=1,rim=((1,.95,.45),.9,2),fog=fg); bb=mesh('bu',*ico(4),mb); bb.location=(0,0,-999); BU=[(inst(bb.data,(0,0,0)),g.uniform(-1.7,1.7),g.uniform(-1.2,5),g.uniform(0,1),g.uniform(.04,.15),g.uniform(.7,1.5)) for _ in range(75)]
    CO=[]
    for c,k in(((.80,.52,.24),4),((.35,.52,.12),3),((.70,.16,.08),3)):
        w,f=ico(4); w=w*(1+.16*np.sin(w@V(4,3,5))+.08*np.sin(w@V(-9,8,6)))[:,None]*V(1,.8,.7); m_=mesh('co',w,f,mat('co',c,var=(4,.3),bump=((9,.7,'n'),(26,.4,'n')),rough=.4,coat=.5,rim=((1,.8,.5),.35,2.4),fog=fg)); m_.location=(0,0,-999)
        for _ in range(k): CO.append((inst(m_.data,(0,0,0),sc=float(g.uniform(.2,.36))),g.uniform(-1.4,1.4),g.uniform(-.4,4.2),g.uniform(0,6)))
    area((-.8,-2.6,1.7),(0,2,-.6),1.6,230,(1,.88,.75)); area((1.0,3.2,1.8),(0,2,-1),1.6,300,(1,.62,.40)); area((-1.2,5.6,1.2),(0,3,-1),1.3,210,(1,.8,.35))
    def mover(t,u):
        z=.06*np.sin(Xx*2.3+t*3)+.05*np.sin(Yy*2.0-t*2.5+Xx)+.02*np.sin(Xx*6+Yy*5+t*5); w=base.copy(); w[:,2]+=z.ravel(); setv(ac,w); c=1-.07*(.5+.5*np.sin(v[:,1]*1.2-t*2.6)); vv=v.copy(); vv[:,0]*=c; vv[:,2]=np.where(v[:,2]>-1.2,v[:,2]*c,v[:,2]); setv(pa,vv)
        for o,x_,y_,f,r,vel in BU: s=(f+t*vel)%1; o.location=(x_,y_,-1.10+.10*s); k=r*(.3+.7*s)*(1 if s<.94 else .01); o.scale=(k,k,k*.8)
        for o,x_,y_,f in CO: o.location=(x_+.06*math.sin(t+f),y_,-1.05+.06*math.sin(t*2.2+f)); o.rotation_euler=(f+.2*math.sin(t*1.5+f),f*2,f+t*.25)
    return mover,{'interior':('dentro del estómago: el ácido burbujea y deshace trozos de comida',(-.3,-3.2,.55),(.05,2.0,-.45),(.2,-2.5,.35),(.05,2.0,-.45),4.0,3.6,30,1.8),
        'acido':('el ácido del estómago burbujeando sobre la comida, muy de cerca',(-.8,-1.9,-.25),(.2,1.0,-.95),(-.2,-1.6,-.3),(.2,1.0,-.95),2.6,2.3,40,1.8)}
