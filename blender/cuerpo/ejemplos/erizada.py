from lib import *
import lib


def construir():
    reset(**R); world((.14,.16,.20),.5); g=np.random.default_rng(5); fg=((.14,.16,.19),5,12)
    n=560 if not Q else 340; x=np.linspace(-2.4,2.4,n); y=np.linspace(-2.2,5.2,int(n*1.55)); X,Y=np.meshgrid(x,y,indexing='ij'); s=x[1]-x[0]; Ny=len(y); cel=banda(X.shape,.055,s,2); B=.10*np.sin(X*.9)-.05*X**2+.05*noise3(X.shape,.7/s,1)-.014*np.exp(-(cel/.28)**2)+.004*noise3(X.shape,.02/s,3)
    ps=[]
    while len(ps)<150:
        q=V(g.uniform(-2.1,2.1),g.uniform(-1.9,4.9)); 
        if all(np.hypot(*(q-p))>.29 for p in ps): ps.append(q)
    ps=np.array(ps); D,_=cKDTree(ps).query(np.c_[X.ravel(),Y.ravel()]); D=D.reshape(X.shape); G_=np.exp(-(D/.105)**2); base=np.stack([X,Y,B],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(n-1),np.arange(Ny-1),indexing='ij'); rj=(np.exp(-(D/.12)**2)*.5).reshape(-1,1)
    so=mesh('p',base,np.stack([i*Ny+j,(i+1)*Ny+j,(i+1)*Ny+j+1,i*Ny+j+1],-1).reshape(-1,4),mat('p',attr='Col',var=(3,.12),bump=((38,.3,'v'),(90,.2,'n')),rough=.42,coat=.12,sss=.2,sssr=(.08,.035,.02),rim=((1,.6,.45),.2,3),fog=fg),attrs={'Col':PIEL*(1-rj)+rj*V(.70,.25,.18)})
    iz=np.clip(((ps[:,0]-x[0])/s).astype(int),0,n-1),np.clip(((ps[:,1]-y[0])/(y[1]-y[0])).astype(int),0,Ny-1); z0=B[iz]; Ls=g.uniform(.65,1.0,len(ps)); az=g.normal(.5,.25,len(ps)); q=np.linspace(0,1,14); seg=7; pel=[tube(np.c_[q,q*0,q],np.linspace(.013,.0022,14),seg) for _ in range(1)][0]; pf=join([(np.zeros((14*seg,3)),pel[1])]*len(ps))[1]; th=np.arange(seg)*2*np.pi/seg; rr=np.linspace(.014,.0022,14)
    def pelos(e):
        out=[]
        for p,z,L_,a in zip(ps,z0,Ls,az):
            an=(1-e)*1.25+e*.20; cu=(1-e)*.35+.12*e; f_=an+cu*q; d=np.c_[np.cumsum(np.sin(f_))*L_/14,np.cumsum(np.cos(f_))*L_/14]; c=np.c_[p[0]+d[:,0]*math.cos(a),p[1]+d[:,0]*math.sin(a),z-.03+.10*e+d[:,1]]
            out.append((c[:,None]+rr[:,None,None]*np.stack([np.cos(th),np.sin(th),0*th],-1)).reshape(-1,3))
        return np.concatenate(out)
    po=mesh('pe',pelos(0.),pf,mat('pe',(.10,.05,.028),rough=.4,coat=.3,rim=((1,.8,.6),.35,2.4),fog=fg)); luces(.62,cal=(1,.86,.74),con=(.7,.78,1),bor=(1,.7,.5),c=(0,.5,0)); area((-4,1,1.1),(0,.6,0),1.2,210,(1,.80,.62))
    def mover(t,u): e=float(ss(t%2.74,.15,.95)); w=base.copy(); w[:,2]+=(e*.115*G_).ravel(); setv(so,w); setv(po,pelos(e))
    return mover,{'erizar':('la piel de gallina: los poros se levantan y los pelos se ponen de punta',(-1.5,-3.6,1.7),(0,.5,.12),(-.6,-3.2,1.3),(0,.6,.15),4.2,3.8,42,2.2),
        'ras':('los pelos erizándose, vistos a ras de la piel',(-1.7,-2.5,.75),(.1,.7,.3),(-1.1,-2.4,.7),(.15,.8,.3),3.3,3.2,40,2.0)}
