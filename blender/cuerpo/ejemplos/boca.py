from lib import *
import lib


def construir():
    reset(**R); world((.10,.05,.05),.7); g=np.random.default_rng(2); fg=((.06,.010,.012),4.2,8)
    h=.021 if not Q else .034; lo=V(-1.6,-1.2,-1.75); P=grid(lo,V(1.6,2.6,1.75),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    # labios y paladar: un hueco dentro de un bloque
    ab=np.sqrt((X/1.13)**2+(np.where(Z>0,Z/.92,Z/.98))**2)-1; arco=.42*X**2; hueco=ab*.9+.10*np.clip(Y,0,3)*.0; prof=Y-2.1; cav=smin(np.maximum(ab*.95-.10*ss(Y,.0,.5),prof),ball(P,(0,2.0,-.15),(.55,.8,.62)),.1)
    lab=np.sqrt(((np.abs(ab)*.95-.04))**2+((Y+.42-arco)*.95)**2)-.205-.05*np.exp(-((Z+.98)/.35)**2)-.03*np.exp(-((np.abs(X)-.28)/.2)**2)*(Z>0); lab=lab+.010*np.abs(np.sin(np.arctan2(Z,X)*46+3*np.sin(X*7)))*1.0
    cara=np.maximum(-(Y+.34-arco),-cav); cara=smin(cara,lab,.07); cara=cara+noise3(X.shape,.08/h,2)*.004; v,f=iso(cara,lo,h); L_=ss(.06-samp(lab,v,lo,h),0,.05)[:,None]; de=ss(v[:,1]-.42*v[:,0]**2,-.24,-.05)[:,None]; col=PIEL*(1-L_)+L_*V(.62,.17,.15); col=col*(1-de)+de*V(.48,.085,.075)
    mesh('la',v,f,mat('la',attr='Col',var=(4,.15),bump=((45,.25,'v'),(90,.15,'n')),rough=.34,coat=.45,sss=.12,sssr=(.08,.03,.02),rim=((1,.5,.45),.18,3),fog=fg),attrs={'Col':col})
    T_=None;E_=None
    for sg in(1,-1):
        es=[(.115,.0),(.105,1),(.115,2),(.125,3),(.13,4),(.16,5),(.165,6)]; x_=0; an=0.
        pos=[]; s_=0
        for w_,k in es: s_+=w_; pos.append((s_,w_,k)); s_+=w_
        t=np.linspace(0,1.62,400); cx=.80*np.sin(np.clip(t,0,1.57)); cy=1.25*(1-np.cos(np.clip(t,0,1.57)))-.16; dl=np.r_[0,np.cumsum(np.hypot(np.diff(cx),np.diff(cy)))]
        for lado in(-1,1):
            for s0,w_,k in pos:
                w=w_*(1 if sg>0 else .88); t0=np.interp(max(.05,s0*(1 if sg>0 else .93)-.012),dl,t); x0,y0=.80*(1 if sg>0 else .95)*math.sin(t0)*lado,1.25*(1-math.cos(t0))-(.16 if sg>0 else .08); tx=V(math.cos(t0)*.8*lado,1.25*math.sin(t0)); tx/=np.linalg.norm(tx); al=.205 if k<3 else .17; zc=sg*(.62-(.05 if k==2 else 0)-.02*k*(k>3)); q=P-np.asarray((x0,y0,zc),np.float32); lx=q[...,0]*tx[0]+q[...,1]*tx[1]; ly=-q[...,0]*tx[1]+q[...,1]*tx[0]; lz=q[...,2]*-sg; M_=np.abs(q).max(-1)<.55
                if not M_.any(): continue
                gz=lz[M_]; an_=w*.93*(1-.16*ss(-gz,.0,.3))*(1-(.35*ss(gz,.08,.26) if k==2 else 0)); gr=.085*(1-.42*ss(gz,-.05,.25)) if k<3 else .135+.02*(k>4); a_=np.abs(lx[M_])-an_+.055; b_=np.abs(ly[M_])-gr+.05; c_=np.abs(gz)-al+.05; d=np.sqrt(np.maximum(a_,0)**2+np.maximum(b_,0)**2+np.maximum(c_,0)**2)+np.minimum(np.maximum(np.maximum(a_,b_),c_),0)-.05
                if k>2: d=d+.030*ss(gz,al-.09,al)*(np.exp(-(lx[M_]/.03)**2)+np.exp(-(ly[M_]/.03)**2))*.9
                if T_ is None: T_=np.full(X.shape,3.,np.float32); E_=T_.copy()
                T_[M_]=np.minimum(T_[M_],d); r_=np.sqrt(lx[M_]**2*.75+ly[M_]**2*.9+((gz+al+.02)*1.05)**2)-.165-.02*(k>2); E_[M_]=smin(E_[M_],r_,.07)
    mesh('di',*iso(T_,lo,h),mat('di',(.86,.80,.68),var=(3,.08),bump=((9,.06,'n'),),rough=.16,coat=.8,sss=.25,sssr=(.05,.045,.035),rim=((1,.95,.85),.15,3),fog=fg)); E_=E_+noise3(X.shape,.05/h,5)*.004; mesh('en',*iso(np.maximum(E_,-(T_+.004)),lo,h),mat('en',(.70,.20,.19),bump=((40,.25,'v'),),rough=.25,coat=.8,sss=.15,sssr=(.05,.02,.02),rim=((1,.5,.5),.2,3),fog=fg))
    # lengua con papilas
    n=(200,300) if not Q else (120,180); u_=np.linspace(-1,1,n[0]); w_=np.linspace(0,1,n[1]); U,W=np.meshgrid(u_,w_,indexing='ij'); an=.56*np.sqrt(np.clip(1-(1-np.clip(W/.28,0,1))**2,0,1))*(1+.12*W); tx=U*an; ty=-.12+W*2.2; top=-.40+.30*np.sin(np.clip(W*1.25,0,1.6))-.20*np.abs(U)**3-.055*np.exp(-(U/.09)**2)*ss(W,.05,.3); 
    sup=np.stack([tx,ty,top],-1); inf=np.stack([tx*.96,ty+.03,top-.26*np.sqrt(np.clip(1-np.abs(U)**4,0,1))*np.clip(W/.12,0,1)**.5],-1)[:,::-1]; an_=np.concatenate([sup,inf],1); m=an_.shape[1]; i,j=np.meshgrid(np.arange(n[0]-1),np.arange(m-1),indexing='ij'); lv=an_.reshape(-1,3)
    ml=mat('le',(.66,.20,.18),var=(3,.2),bump=((34,.45,'v'),(70,.2,'n')),rough=.30,coat=.7,sss=.15,sssr=(.06,.02,.02),rim=((1,.5,.45),.25,2.6),fog=fg); lo_=mesh('le',lv,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1],-1).reshape(-1,4),ml)
    np_=2600 if not Q else 1300; a=g.uniform(-.93,.93,np_); b=g.uniform(.02,.8,np_); fi=np.clip(((a+1)/2*(n[0]-1)).astype(int),0,n[0]-1),np.clip((b*(n[1]-1)).astype(int),0,n[1]-1); pp=sup[fi]; gd=g.random(np_)<.07; rp=np.where(gd,g.uniform(.020,.027,np_),g.uniform(.009,.014,np_))
    pq=np.c_[pp,rp]; g1=bolas('p1',pq[~gd],mat('p1',(.74,.36,.33),rough=.35,coat=.6,rim=((1,.6,.55),.3,2.4),fog=fg),2); g2=bolas('p2',pq[gd],mat('p2',(.80,.16,.15),rough=.25,coat=.8,rim=((1,.4,.4),.3,2.4),fog=fg),3); base=[(o,np.array([w.co[:] for w in o.data.vertices])) for o in(lo_,g1,g2)]
    uv=cadena(grid(V(-.3,1.5,-.1),V(.3,2.1,.9),.02),[(0,1.85,.85),(0,1.80,.45),(0,1.76,.15)],[.13,.09,.10],8); mesh('uv',*iso(uv,V(-.3,1.5,-.1),.02),mat('uv',(.62,.14,.13),rough=.25,coat=.8,rim=((1,.4,.4),.3,2.5)))
    mesh('fo',[(-1.5,2.35,-1.7),(1.5,2.35,-1.7),(1.5,2.35,1.7),(-1.5,2.35,1.7)],[(0,1,2,3)],mat('fo',(.10,.008,.010),rough=.8,fog=fg),False)
    area((-1.5,-3.4,1.9),(0,.2,-.1),1.4,190,(1,.94,.88)); area((1.9,-3.0,-.4),(0,.2,0),1.4,90,(.8,.88,1)); area((0,-1.6,.15),(0,1,-.2),.5,22,(1,.85,.8)); area((0,-3,-2.6),(0,0,0),1.4,40,(1,.7,.6))
    def mover(t,u):
        for o,b_ in base:
            w=b_.copy(); k=(1-ss(b_[:,1],-.1,1.4)); w[:,2]+=k*.075*np.sin(t*2.4); w[:,0]+=k*.03*np.sin(t*1.7); setv(o,w)
    return mover,{'abierta':('una boca abierta: labios, dientes, lengua y garganta',orb(-.28,4.9,.2),(0,0,-.02),orb(.1,4.0,.08),(0,.1,-.02),4.7,3.8,50,4),
        'lengua':('la lengua muy de cerca, con las papilas del gusto',(-.35,-1.9,.42),(0,.55,-.22),(.05,-1.55,.32),(0,.65,-.22),2.0,1.75,42,2.4),
        'dientes':('los dientes muy de cerca, en la encía',(-1.0,-2.3,-.05),(-.1,-.1,.55),(-.2,-2.2,.0),(.05,-.1,.55),2.3,2.2,48,2.6)}
