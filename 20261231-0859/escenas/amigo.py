from lib import *
from humano import *
import humano, inspect, textwrap
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import CubicSpline
# Por encima del hombro de ella: el amigo se inclina sobre la mesa, pinza la corteza y se lleva la porción; los dientes se cierran sobre aire.
S=5.
def nl(m): return m.node_tree.nodes,m.node_tree.links
def at_(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def rango(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: L.new(f,x.inputs[0])
    return x.outputs[0]
def emision(N,c,k=1.,L=None):
    e=N.new('ShaderNodeEmission'); e.inputs[1].default_value=k
    if isinstance(c,tuple): e.inputs[0].default_value=(*c,1)
    else: L.new(c,e.inputs[0])
    return e.outputs[0]
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def giro(pr,n=96):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
def malla(X,Y,Z):
    a,b=X.shape; i,j=np.meshgrid(np.arange(a-1),np.arange(b-1),indexing='ij'); return np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([i*b+j,(i+1)*b+j,(i+1)*b+j+1,i*b+j+1],-1).reshape(-1,4)
# --- pelo recogido en coleta con flequillo (metros, reposo)
def hebras(P,gro):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*3; j=np.arange(3)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)
class Coleta:
    def __init__(s,h,color=(.105,.026,.010),eje=((0,.018,.764),(.0,.046,.790),(-.004,.082,.790),(-.010,.112,.748),(-.014,.122,.690),(-.012,.114,.630),(-.008,.098,.578))):
        g=np.random.default_rng(11); D=humano._datos(); f=D['f_piel'].astype(int); p=h.v0; c=p[f].mean(1); cen=np.mean(h.ojo,0); z=lambda q:h._cuero(q,cen,None)
        w=(z(c)>.02)&(D['m_orejas'][f].mean(1)<.1); r,n=h._muestrear(f,w.astype(float)+1e-12,26000,g); r=r[z(r)>g.uniform(.2,.8,len(r))][:15000]; m=len(r)
        a,b,c_,e=(p[f[:,i]] for i in range(4)); x=np.cross(c_-a,e-b); nv=np.zeros_like(p)
        for i in range(4): np.add.at(nv,f[:,i],x)
        nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9; ar=cKDTree(p[:13380]); T=V(0,.024,.768); capa=(.0015+.0065*g.random(m)**1.3)[:,None]; pt=[]
        for w in np.linspace(0,1,11):
            q=r*(1-w)+(T+(r-T)*.06)*w; q[:,0]+=np.sin(r[:,0]*160)*.002*np.sin(w*np.pi)
            for _ in range(3):
                i=ar.query(q)[1]; d=((q-p[i])*nv[i]).sum(1)[:,None]; q=q+nv[i]*np.clip(capa*min(1,w*5+.12)-d,0,.05)
            pt.append(q)
        A=hebras(np.stack(pt,1),.00042)
        ej=curve(np.array(eje),22); k=5200; an=g.uniform(0,2*np.pi,k); ra=np.sqrt(g.random(k)); wr=np.interp(np.linspace(0,1,22),[0,.08,.35,.7,1],[.014,.014,.026,.024,.006])
        Q_=ej[None]+wr[None,:,None]*ra[:,None,None]*(np.cos(an)[:,None,None]*V(1,.0,.0)+np.sin(an)[:,None,None]*V(0,.8,.5))+(.003*np.sin(np.linspace(0,9,22)[None]+an[:,None]*2))[...,None]*V(1,.4,0)
        Q_=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,Q_)
        for i in range(1,22): Q_[:,i]=np.where((Q_[:,i]==0).all(1)[:,None],Q_[:,i-1]+(0,0,-.0004),Q_[:,i])
        B=hebras(Q_,.00042)
        k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7045-.010*u*u+dj-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00042); v,fa=join([A,B,C]); s.v=v; s.n0=len(A[0]); s.n1=s.n0+len(B[0])
        tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0)
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono}); s.h=h
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s,vuelo=0.):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=s.v.copy(); q=v[s.n0:s.n1]; q[:,1]+=vuelo*ss(q[:,1],.04,.12)*ss(-q[:,2],-.78,-.58); setv(s.o,H(v)); setv(s.g,H(s.gv)); return H
class Mujer(Humano):
    def _tapado(s,f,d): return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.13).all(1)      # deja piel bajo el cuello de la blusa
# --- brazo por mínimos cuadrados
def aeuler(M): return tuple(math.degrees(x) for x in Matrix(M.tolist()).to_euler('YXZ'))
class Brazo:
    def __init__(b,h,lado='.R',largo=1.2):
        b.h=h; b.l=lado; H=h.hue; ix=H.index; b.ix=ix; arm=[k+lado for k in ('upperarm01','upperarm02','lowerarm01','lowerarm02')]; man=[i for i,n in enumerate(H) if n.endswith(lado) and ('finger' in n or 'metacarpal' in n or 'wrist' in n)]
        o=h.cab[ix('upperarm01'+lado)].copy(); ej=h.cab[ix('wrist'+lado)]-o; dw=ej*(largo-1); wa=np.zeros(len(h.v0)); wm=wa.copy()
        for k in range(h.wi.shape[1]): wa+=h.w[:,k]*np.isin(h.wi[:,k],[ix(n) for n in arm]); wm+=h.w[:,k]*np.isin(h.wi[:,k],man)
        h.v0+=wa[:,None]*(h.v0-o)*(largo-1)+wm[:,None]*dw
        for X in (h.cab,h.cola):
            for n in arm: X[ix(n)]+=(X[ix(n)]-o)*(largo-1)
            for i in man: X[i]+=dw
        w=h.cab[ix('wrist'+lado)]; c=lambda n: h.cab[ix(n+lado)]
        b.f0=c('finger3-1')-w; b.f0/=np.linalg.norm(b.f0); n=np.cross(c('finger2-1')-w,c('finger5-1')-w); n/=np.linalg.norm(n); n=n if lado=='.R' else -n; b.n0=n-b.f0*(n@b.f0); b.n0/=np.linalg.norm(b.n0); b.M0=np.stack([b.f0,b.n0,np.cross(b.f0,b.n0)],1)
    def cadena(b,loc):
        h=b.h; R_={}; t={}; pose={}
        for i,n in enumerate(h.hue):
            pa=h.pad[i]; A,q=(R_[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3))
            if n in loc: Rn=A@loc[n]; pose[n]=aeuler(Rn@A.T)
            else: Rn=A
            R_[i]=Rn; t[i]=A@h.cab[i]+q-Rn@h.cab[i]
        return pose,R_,t
    def resuelve(b,base,muneca,F,N,codo):
        h=b.h; l=b.l; ix=b.ix; _,R0,t0=b.cadena(base); ch=h.hue.index('head'); des=-(R0[ch]@h.cab[ch]+t0[ch]); F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N)
        M=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; iu,il,iw=(ix(k+l) for k in ('upperarm01','lowerarm01','wrist')); cu,cl,cw=h.cab[iu],h.cab[il],h.cab[iw]; A=R0[h.pad[iu]]; hom=A@cu+t0[h.pad[iu]]+des
        def fk(x):
            U=A@Rot.from_rotvec(x[:3]).as_matrix(); L=U@Rot.from_rotvec(x[3:6]).as_matrix(); W=L@Rot.from_rotvec(x[6:9]).as_matrix(); e=hom+U@(cl-cu); return e,e+L@(cw-cl),W
        def err(x):
            e,w,W=fk(x); return np.concatenate([(w-muneca)*1500,((W-M)*25).ravel(),x*[.12,.12,.12,.10,.25,.25,.35,.35,.35],(e-codo)*9])
        x=least_squares(err,np.zeros(9),max_nfev=80).x; return {**base,'upperarm01'+l:Rot.from_rotvec(x[:3]).as_matrix(),'lowerarm01'+l:Rot.from_rotvec(x[3:6]).as_matrix(),'wrist'+l:Rot.from_rotvec(x[6:9]).as_matrix()},fk(x)
def agarre(b,mu,F,N,metas,codo1,nud1):
    """Dobla cada dedo hasta que su yema toca su meta (metros, desde el punto de pinza)."""
    h=b.h; F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); W=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; w=h.cab[b.ix('wrist'+b.l)]
    rep=lambda p: w+W.T@(np.array(p,float)-np.array(mu,float)); out={}; r_=lambda v: Rot.from_rotvec(v).as_matrix()
    for d,m in metas.items():
        c=[h.cab[b.ix(f'finger{d}-{k}{b.l}')] for k in (1,2,3)]+[h.cola[b.ix(f'finger{d}-3{b.l}')]]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej); m=rep(m)
        if d==1: ms=lambda x:(r_(x[:3]),r_(x[3:6]),r_(x[6:9])); x0=np.zeros(9); pes=np.r_[[.004]*3,[.012]*6]
        else: ms=lambda x:(r_(b.n0*x[2])@r_(ej*x[0]),r_(ej*x[1]),r_(ej*x[1]*.6)); x0=np.array([.6,.6,0.]); pes=np.array([.002,.002,.010])
        def fk(x):
            A,B,C=ms(x); p1=c[0]+A@(c[1]-c[0]); p2=p1+A@B@(c[2]-c[1]); return p1,p2,p2+A@B@C@(c[3]-c[2])
        def err(x):
            p1,p2,p3=fk(x); e=[p3-m,x*pes]
            if d==1: e+=[(p2-rep(codo1))*.8,(p1-rep(nud1))*.4]
            return np.concatenate(e)
        x=least_squares(err,x0,max_nfev=200).x
        for k,M in enumerate(ms(x)): out[f'finger{d}-{k+1}{b.l}']=M
    return out
def eu(*g): return np.array(Euler([math.radians(x) for x in g],'YXZ').to_matrix())
class Pinza:
    """Agarre en ejes F (hacia donde van los dedos), N (hacia donde mira la palma) y U (lado del pulgar), desde el punto de pinza."""
    def __init__(s,b,metas,mu,codo1,nud1):
        h=b.h; w=h.cab[b.ix('wrist'+b.l)]; t=h.cab[b.ix('finger1-2'+b.l)]-w; s.sg=np.sign(t@np.cross(b.f0,b.n0)) or 1; s.mu=V(*mu); e=lambda p:V(p[0],p[1],p[2]*s.sg)
        s.d=agarre(b,e(mu),(1,0,0),(0,1,0),{k:e(v) for k,v in metas.items()},e(codo1),e(nud1))
    def muneca(s,F,N):
        F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); return s.mu[0]*F+s.mu[1]*N+s.mu[2]*s.sg*np.cross(F,N)
def entre(a,b,k): return {n:Rot.from_rotvec(Rot.from_matrix(a[n]).as_rotvec()*(1-k)+Rot.from_matrix(b[n]).as_rotvec()*k).as_matrix() for n in a}
def formas(h):
    p=h.v0; q=p-h.cab[h.hue.index('head')]; ca=(np.arange(len(p))<13380); d=np.zeros_like(p)                 # sonrisa: comisuras arriba y afuera, pómulos
    bz=p[humano._datos()['m_labios']>.5][:,2].mean()-h.cab[h.hue.index('head')][2]; g_=np.exp(-((np.abs(q[:,0])-.025)/.011)**2-((q[:,2]-bz)/.012)**2)*(q[:,1]<-.05)*ca; d[:,2]+=.0068*g_; d[:,0]+=np.sign(q[:,0])*.0045*g_; d[:,1]+=.0025*g_
    pm=np.exp(-((np.abs(q[:,0])-.037)/.016)**2-((q[:,2]-bz-.028)/.013)**2)*(q[:,1]<-.04)*ca; d[:,2]+=.0032*pm; d[:,1]-=.0028*pm; h.x['sonrie']=d.astype(np.float32)
    e=np.zeros_like(p); z=q[:,2]-bz; w=np.exp(-(q[:,0]/.020)**2)*(q[:,1]<-.05)*ca; e[:,2]+=.0070*w*ss(z,-.0005,.0015)*ss(z,.026,.006)-.0062*w*ss(-z,.0005,.0025)*ss(-z,.026,.008); e[:,1]-=.0012*w*np.exp(-(z/.012)**2); h.x['ense']=e.astype(np.float32)      # los labios descubren los dientes
def pizza():
    h=.0125 if not Q else .02; lo=V(-.66,-.80,-.03); P=grid(lo,V(.66,.72,.40),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44; F_=X.shape
    n=noise3(F_,.055/h,3); n2=noise3(F_,.022/h,4); n3=noise3(F_,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05)
    masa=np.maximum(np.maximum(bor+.008*n,R_-L_),np.maximum(Z-.085,-Z+.012*np.clip(n,-1,1))); cor=np.maximum(np.sqrt((R_-L_-.02)**2+((Z-.105)*1.05)**2)-(.115+.018*n3+.008*n),bor-.02)
    q=np.maximum(np.maximum(bor-.030-.022*n3,R_-L_+.05),np.abs(Z-.098-.010*n-.006*n2)-.030)
    for x,l in((-.93,.10),(-.38,.075),(.32,.09),(.80,.12),(.02,.05)):
        r=.28+.75*abs(x); s=np.sign(x) if abs(x)>.1 else 0; c=V(math.sin(am*s*1.03)*r,y0+math.cos(am*s*1.03)*r-(0 if s else .25),.09); q=smin(q,cone(P,c,c-V(0,.01,l*.75),.036,.026),.03)
    F=smin(masa,cor,.035); pep=None; cs=[(-.13,.13,.115),(.17,.02,.105),(-.02,-.25,.100),(.19,.29,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.134-.34*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    hoja=None
    for x,y,g_,l in((.03,.12,.6,.10),(-.16,-.06,2.5,.085),(.05,-.10,-.7,.075)):
        a=(X-x)*math.cos(g_)+(Y-y)*math.sin(g_); b=-(X-x)*math.sin(g_)+(Y-y)*math.cos(g_); e=np.maximum(np.sqrt((a/l)**2+(b/(l*.5))**2)-1,-1)*l*.5; k=np.maximum(np.abs(Z-.158-.30*np.abs(b)-.05*np.cos(a*16))-.010,e); hoja=k if hoja is None else np.minimum(hoja,k)
    T=smin(F,q,.012); G=np.minimum(np.minimum(T,pep),hoja); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,dq,dp,dh=s(F),s(q),s(pep),s(hoja); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.52,.22,.065),(len(v),1)); tost=ss(nn+.6*m3+7*(v[:,2]-.12),.5,2.2)[:,None]*(r>L_-.12)[:,None]; c=c*(1-.78*tost)+V(.12,.032,.010)*.78*tost
    qk=ss(dm-dq,-.004,.006)[:,None]; qc=V(.80,.50,.19)*(1+.10*nn[:,None]); tz=ss(m3+.5*m2,.9,1.7)[:,None]; qc=qc*(1-.6*tz)+V(.52,.17,.035)*.6*tz; sa=ss(-m3+.4*nn,.9,1.5)[:,None]; qc=qc*(1-.8*sa)+V(.50,.035,.012)*.8*sa; c=c*(1-qk)+qc*qk
    pk=(dp<np.minimum(dq,dm)-.002)[:,None]; rd=np.min([np.hypot(v[:,0]-x,v[:,1]-y)/r_ for x,y,r_ in cs],0); c=np.where(pk,V(.40,.026,.014)*(1-.45*ss(rd,.75,1.)[:,None])*(1+.25*np.clip(m2,-1,1.5)[:,None]),c); c=np.where((dh<np.minimum(np.minimum(dq,dm),dp)-.002)[:,None],V(.045,.15,.018)*(1+.2*nn[:,None]),c)
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.12),bump=((60,.18,'n'),(22,.12,'n')),rough=.30,coat=.55),attrs={'Col':np.clip(c,0,1)})
# ---------- el amigo: jersey gris de manga larga y barba corta
def _manga_larga():
    """La misma ropa de Humano, pero la manga llega a la muñeca."""
    src=textwrap.dedent(inspect.getsource(Humano._ropa)); viejo='.62 * np.sqrt(l2) - man'; assert viejo in src
    W='self.cab[self.hue.index("wrist.L")]'; src=src.replace(viejo,f'((np.abs({W})*[1,0,0]+{W}*[0,1,1]-np.abs(hom)*[1,0,0]-hom*[0,1,1])@eje/np.sqrt(l2)+.012)-man'); ns=dict(humano.__dict__); exec(src,ns); return ns['_ropa']
class Amigo(Humano):
    _ropa=_manga_larga()
def barba(h,color=(.020,.011,.007),n=15000):
    """Barba corta: base pintada en la piel y pelos que siguen los gestos."""
    D=humano._datos(); g=np.random.default_rng(21); p=h.v0; f=D['f_piel'].astype(int); lab=D['m_labios']>.5; LC=p[lab].mean(0); ore=D['m_orejas']>.5; E=p[ore&(p[:,0]>0)].mean(0); lz=np.ptp(p[lab][:,2])/2; lx=np.abs(p[lab][:,0]).max()
    def zona(q):
        x=np.abs(q[:,0]); y=(q[:,1]-LC[1])/(E[1]-LC[1]); z=q[:,2]-LC[2]
        alto=np.interp(y,[0,.12,.30,.55,.80,.93,1.02],[.016,.012,.006,.010,.030,.060,.062])+.0015*np.sin(q[:,1]*420)+.001*np.sin(q[:,0]*510)
        bajo=np.interp(y,[0,.4,.75,1.02],[-.066,-.060,-.036,-.008]); m=ss(alto-z,-.002,.004)*ss(z-bajo,-.004,.006)*ss(1.0-y,-.0,.07)
        return m*ss(np.sqrt((q[:,0]/(lx*1.10))**2+(z/(lz*1.12))**2),.98,1.10)*(q[:,1]<E[1]-.008)
    pi,us=h.partes[0]; at=pi.data.attributes['Col'].data; c=np.empty(len(us)*4,np.float32); at.foreach_get('color',c); c=c.reshape(-1,4); m=(zona(p[us])*(D['m_orejas'][us]<.1)*(D['m_boca'][us]<.1))[:,None]; c[:,:3]=c[:,:3]*(1-.62*m)+.62*m*np.array(color); at.foreach_set('color',c.ravel())
    ce=p[f].mean(1); w=zona(ce)*(D['m_orejas'][f].mean(1)<.1)*(D['m_boca'][f].mean(1)<.1); r,nn=h._muestrear(f,w+1e-12,n,g); ok=zona(r)>g.uniform(.1,.7,n); r,nn=r[ok],nn[ok]; k=len(r)
    d=np.c_[r[:,0]*2.5,np.full(k,-.10),np.full(k,-1.)]+g.normal(0,.28,(k,3)); d-=nn*(d*nn).sum(1)[:,None]; d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    v,fa=h._hebra(r,nn*.55,d*.8,g.uniform(.0045,.0095,k),.00026,g); o=mesh('barba',v,fa,h.mpelo,attrs={'Col':np.repeat(np.array(color)*g.uniform(.6,2.4,(k,1)),15,0)}); ce_=cKDTree(p[:13380]).query(r)[1]
    def poner(ge):
        dv=np.zeros((k,3))
        for a,x in ge.items():
            for b,y in humano.GESTOS.get(a,{a:1}).items(): dv+=min(1.2,x*y)*h.x[b][ce_]
        i=h.hue.index('head'); setv(o,((v+np.repeat(dv,15,0))@h.R[i].T+h.t[i]+h.des)*h.s)
    return o,poner
def tejido(h):
    """Canalé de punto en el jersey, pegado a la posición en reposo para que no resbale."""
    o,B=next(k for k in h.partes if k[0].name.startswith('camiseta')); a=o.data.attributes.new('pos0','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(B@h.v0).astype(np.float32).ravel())
    N,L=nl(o.data.materials[0]); P=[k for k in N if k.type=='BSDF_PRINCIPLED'][0]; w=N.new('ShaderNodeTexWave'); w.bands_direction='X'; w.inputs['Scale'].default_value=38; w.inputs['Distortion'].default_value=1.2; w.inputs['Detail'].default_value=1; L.new(at_(N,'pos0','Vector'),w.inputs[0])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.55; b.inputs['Distance'].default_value=.012; L.new(w.outputs[1],b.inputs['Height']); L.new(P.inputs['Normal'].links[0].from_socket,b.inputs['Normal']); L.new(b.outputs[0],P.inputs['Normal'])
# ---------- vapor: cintas finas que salen de la porción y se quedan por donde pasó
NV=44
def cinta(n):
    m,N,L,o=nuevo('vapor'); al=nodo_mat(N,L,'MULTIPLY',rango(N,L,at_(N,'canto'),1,0),at_(N,'fuerza')); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,tr.outputs[0],emision(N,(1,.86,.78),1.)),o.inputs[0]); r=[]
    for k in range(n):
        a,b=np.meshgrid(np.arange(NV),np.linspace(-1,1,7),indexing='ij'); q=mesh('cinta',*malla(a*.01,b*.01,a*0.),m); x=q.data.attributes.new('canto','FLOAT','POINT'); x.data.foreach_set('value',np.abs(b).ravel().astype(np.float32)); q.data.attributes.new('fuerza','FLOAT','POINT')
        q.visible_shadow=False; q.visible_diffuse=False; q.visible_glossy=False; r.append(q)
    return r
def mantel(x0,x1,y0,y1,z,nx=170):
    tel=mat('mantel',(.46,.018,.011),var=(1.1,.12),bump=((95,.25,'v'),(240,.2,'n')),rough=.85,spec=.2); X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,nx),indexing='ij'); a=np.maximum(np.abs(Y-(y0+y1)/2)-(y1-y0)/2+.12,0)/.12; Z=z+.010*np.sin(X*2.3+np.sin(Y*1.4))-.10*a**2; mesh('mantel',*malla(X,Y,Z),tel)
    for yb,sg in((y1,1),(y0,-1)):
        X,K=np.meshgrid(np.linspace(x0,x1,300),np.linspace(0,1,13),indexing='ij'); mesh('caida',*malla(X,yb+sg*K*(.05*np.sin(X*7+1)+.03*np.sin(X*17)),z-.10-1.7*K),tel)
def plato(c,esc=.8):
    pr=np.array([(0,.05),(.98,.05),(1.03,.055),(1.10,.075),(1.17,.105),(1.20,.115),(1.205,.10),(1.10,.03),(.8,.0)]); q=np.linspace(0,1,70); s=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; s/=s[-1]; v,f=giro(np.c_[np.interp(q,s,pr[:,0]),np.interp(q,s,pr[:,1])]); rr=np.hypot(v[:,0],v[:,1]); co=np.where(((rr>1.125)&(rr<1.150))[:,None],V(.28,.015,.015),V(.66,.58,.47)); pl=mesh('plato',v*esc,f,mat('loza',attr='Col',rough=.16,coat=.7),attrs={'Col':co}); pl.location=c; return pl
def silla(c,ang,m):
    """Silla de trattoria: respaldo de travesaños curvos."""
    ps=[]
    for sx in(-1,1): ps.append(tube(curve([(sx*.95,.10,-1.9),(sx*.95,0,0),(sx*1.0,.12,1.3),(sx*1.02,.30,2.2)],20),.075,10))
    for z in(.75,1.35,1.95): ps.append(tube(curve([(-1.0,.03+.10*z*.9,z),(0,.22+.10*z*.9,z+.05),(1.0,.03+.10*z*.9,z)],16),np.full(16,.10),10))
    ps.append(tube([(-1.02,-.9,0),(1.02,-.9,0)],.11,10)); ps.append(tube([(-1.02,-.05,0),(1.02,-.05,0)],.11,10)); v,f=join(ps); o=mesh('silla',v,f,m); o.location=c; o.rotation_euler=(0,0,ang); return o
def lampara(c,esc=1.):
    c=V(*c); v,f=giro([(.10,.42),(.16,.40),(.50,.02),(.515,0),(.50,0),(.15,.37)]); o=mesh('lampara',v*esc,f,mat('tulipa',(.55,.025,.012),rough=.3,coat=.6,rim=((1,.12,.05),.5,2),emit=lambda N,L,c:(.35,(.9,.05,.02)))); o.location=c; bolas('bombilla',[(*c+V(0,0,.05*esc),.13*esc)],mat('bomb',(1,.8,.6),emit=lambda N,L,c:(9,(1,.70,.45))),3); mesh('cable',*tube([c+V(0,0,.4*esc),c+V(0,0,6)],.012,8),mat('cable',(.05,.008,.005)))
def cilla():
    """La protagonista, igual que en las demás escenas."""
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); q=[a for a in h.mpelo.node_tree.nodes if a.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28; return h
def el():
    h=Amigo(genero=1,edad=.42,peso=.15,musculo=.35,rasgos=(.35,.35,.30),tono='moreno',pelo='corto',color_pelo=(.016,.010,.007),iris=(.07,.03,.012),ropa=(.17,.17,.175),centro='head',escala=S); tejido(h); return h
# ---------- la escena
YC=-56.                                                    # giro de la cabeza de ella (grados): el perfil queda limpio desde detrás de su hombro
AZ=math.radians(33); VD=V(math.cos(AZ),-math.sin(AZ),0); RD=V(-math.sin(AZ),-math.cos(AZ),0)      # hacia dentro del cuadro / hacia la derecha del cuadro
CA=V(math.sin(math.radians(YC)),-math.cos(math.radians(YC)),0)                                       # hacia dónde mira ella
HA=RD*.54+VD*.30+V(0,0,.150); GI=math.pi+math.radians(-6)                                            # cabeza del amigo y su giro
TP=.46                                                     # empieza a tirar
def construir():
    reset(**R); world((.16,.018,.012),.6); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=48; g=np.random.default_rng(5); ZT=-.40*S
    ls=lambda a,b,c: V(0,0,c)+RD*a+VD*b
    # --- sala
    m,N,L,o=nuevo('pared'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],.5,8),x.inputs[0]); x.inputs[6].default_value=(.36,.018,.011,1); x.inputs[7].default_value=(.06,.004,.004,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0])
    pa=mesh('pared',[(-16,0,-9),(16,0,-9),(16,0,14),(-16,0,14)],[(0,1,2,3)],m); pa.location=VD*9+V(0,0,1.0); pa.rotation_euler=(0,0,math.atan2(-RD[1],-RD[0])); mad=mat('nogal',(.13,.026,.012),var=(3,.3),rough=.4,coat=.3)
    for k in range(18):
        c=((1,.42,.22),(1,.66,.44),(1,.20,.12))[k%3]; bolas('luz',[(*ls(g.uniform(-3.2,3.2),8.6,g.uniform(-.3,3.6)),g.uniform(.07,.16))],mat('luz',c,emit=lambda N,L,q,c=c:(1.8,c)),3)
    lampara(ls(-.55,3.0,2.05),1.0); lampara(ls(1.9,6.4,2.6),.9)
    mantel(-6,8,-3.05,-1.15,ZT); plato((.30,-1.95,ZT),.62); silla(ls(1.0,4.4,-1.75),-1.0,mad)           # la silla vacía de al lado
    ser=mat('servilleta',(.66,.56,.44),bump=((120,.2,'n'),),rough=.9)
    for c,a in((V(-.75,-1.75,ZT+.03),.5),(V(1.4,-1.6,ZT+.03),-.4)):
        X,Y=np.meshgrid(np.linspace(-.42,.42,30),np.linspace(-.42,.42,30),indexing='ij'); q=mesh('serv',*malla(X,Y,.035+.05*np.clip(X+Y,0,1)+.02*np.sin(X*9+Y*4)),ser); q.location=c; q.rotation_euler=(0,0,a); w=q.modifiers.new('g','SOLIDIFY'); w.thickness=.03
    # --- luces
    area(ls(1.4,-4.2,2.6),ls(.6,0,-.1),1.8,300,(1,.84,.68)); area(ls(-2.6,2.6,2.4),ls(0,0,.1),1.2,330,(1,.50,.32)); area(ls(3.2,4.0,2.8),ls(1.6,1.6,.2),1.2,300,(1,.62,.42)); area(ls(.2,-.2,3.6),ls(1.5,1.4,-.2),1.2,120,(1,.72,.50)); area(ls(.8,-3.0,-1.6),ls(.6,0,-.2),1.8,40,(1,.62,.48))
    # --- personas
    h=cilla(); br=Brazo(h); formas(h); pe=Coleta(h); am=el(); ba=Brazo(am,'.L',1.12); formas(am); bo,barb=barba(am)
    Rz=np.array(Matrix.Rotation(GI,3,'Z')); deel=[a for a,_ in am.partes]+am.ojos+[am.pelo,bo]
    for o in deel: o.rotation_euler=(0,0,GI)
    # --- porción: la punta se afina y cae un poco
    piz=pizza(); ES=.205/1.30*S; v=np.empty(len(piz.data.vertices)*3,np.float32); piz.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); q=ss(v[:,1],-.74,-.2); v[:,2]=v[:,2]*(.55+.45*q)-.05*(1-q)**2; setv(piz,v); piz.scale=(ES,)*3
    CO,PU=.44*ES/S,-.735*ES/S                                    # corteza y punta en metros, sobre el eje Y de la porción
    # --- agarres
    pE=Pinza(ba,{1:(.006,.019,.006),2:(.014,-.017,.006),3:(.020,-.050,-.022),4:(.004,-.050,-.046),5:(-.016,-.044,-.068)},(-.128,-.040,-.008),(-.026,.022,.016),(-.062,.004,.030))
    pA=Pinza(ba,{1:(-.004,.045,.012),2:(.024,-.034,.002),3:(.012,-.040,-.026),4:(-.004,-.034,-.048),5:(-.020,-.022,-.066)},(-.128,-.040,-.008),(-.030,.038,.022),(-.062,.010,.032))
    pH=Pinza(br,{1:(.004,.017,.012),2:(.016,-.017,.016),3:(.020,-.018,-.004),4:(.014,-.018,-.024),5:(.000,-.016,-.042)},(-.122,-.030,-.010),(-.028,.020,.022),(-.064,.006,.034))
    bh={'spine03':eu(6,0,0),'neck01':eu(0,0,YC*.45),'head':eu(-6,0,YC*.55)}
    bam={'spine03':eu(12,0,0),'spine01':eu(6,0,0),'neck01':eu(4,0,0),'head':eu(-14,0,10),'clavicle.L':eu(0,0,-14)}
    for o,_ in h.partes:                                       # los dientes, un poco más asomados y claros para que se lean desde aquí
        if o.name.startswith('dientes'): o.location=(CA*.0065+V(0,0,-.0035 if o.name.startswith('dientes_a') else .0035))*S; o.data.materials[0]=mat('esmalte',(.80,.74,.62),rough=.18,coat=.7,emit=lambda N,L,c:(.30,(1,.86,.68)))
    nb=cinta(5); CAM=ls(1.33,-7.25,.50); MI=ls(1.33,0,-.40)
    hq=mat('hilo',(.86,.62,.30),rough=.25,coat=.6,emit=lambda N,L,c:(.25,(1,.72,.38))); hv,hf=tube(np.c_[np.linspace(0,1,26),np.zeros(26),np.zeros(26)],.01,8); hilos=[mesh('hilo',hv,hf,hq) for _ in range(3)]
    h.poner(br.cadena(bh)[0],{'mouth-open':1.12}); BO=h.punto('boca')/S
    def porcion_en(t):
        """Centro (m) y ejes de la porción."""
        k=.86*float(ss(t,TP,1.12))+.14*float(ss(t,.8,2.2)); C=BO-V(0,0,.015)+CA*(-PU-.017); C=C+(RD*.185+VD*.05+V(0,0,.005))*k+V(0,0,.02)*math.sin(math.pi*k)
        ro=math.radians(20+10*k); pi=math.radians(-4+4*k); ZZ=V(0,0,1)*math.cos(ro)-VD*math.sin(ro); ZZ-=CA*(ZZ@CA); ZZ/=np.linalg.norm(ZZ); M=np.stack([np.cross(CA,ZZ),CA,ZZ],1)@np.array(Matrix.Rotation(pi,3,'X')); return C,M,k
    def mover(t,u,toma):
        # --- ella
        ab=1.12-1.12*float(ss(t,.69,.82))+.75*float(ss(t,.95,1.22)); sor=float(ss(t,.74,1.05)); ge={'mouth-open':ab,'eye-left-opened-up':.2+.9*sor,'eye-right-opened-up':.2+.9*sor,'eyebrows-left-up':.2+.8*sor,'eyebrows-right-up':.2+.8*sor,'ense':1.15-.45*float(ss(t,.98,1.2))}
        C,M,k=porcion_en(t); W=lambda p: C+M@V(*p); CR_=W((0,CO,.105*ES/S)); C0,M0,_=porcion_en(0); ld=1 if (M0@V(1,0,0))@VD>0 else -1
        PH=C0+M0@V(-ld*.062,CO-.008,.10*ES/S); so=float(ss(t,TP+.05,TP+.30)); PH=PH-V(0,0,.060)*so-CA*.045*so          # ella sujeta la esquina de la corteza que da a la cámara
        FF=VD*.80-CA*.35+V(0,0,.42); NN=-CA*.80-V(0,0,.62); lo_,_=br.resuelve(bh,PH+pH.muneca(FF,NN),FF,NN,V(-.17,-.10,-.44)); ps,_,_=br.cadena({**lo_,**pH.d}); ps['upperarm01.L']=(-10,42,0); ps['lowerarm01.L']=(-40,0,0)
        h.poner(ps,ge,mirada=tuple((CR_ if t>.35 else W((0,PU+.05,.02)))*S),mover=(0,0,.0008*math.sin(t*3))); pe.poner()
        piz.location=C*S; piz.rotation_euler=Matrix(M.tolist()).to_euler()
        # --- él: entra, pinza el borde y se la lleva
        H_=HA+(RD*.035+VD*.02)*k; lc=lambda p: Rz.T@(V(*p)-H_)
        for o in deel: o.location=H_*S
        en=float(ss(t,-.25,.26)); ci=float(ss(t,.24,.36)); PP=W((ld*.022,CO+.014,.105*ES/S)); FF=-RD*.93-VD*.10+V(0,0,.10); NN=-V(0,0,.90)-VD*.30-RD*.1; PP=PP+(RD*.16+V(0,0,.02))*(1-en)
        F_,N_=Rz.T@FF,Rz.T@NN; lo_,_=ba.resuelve(bam,lc(PP)+pE.muneca(F_,N_),F_,N_,lc(H_+RD*.14-VD*.30-V(0,0,.50))); ps,_,_=ba.cadena({**lo_,**entre(pA.d,pE.d,ci)}); ps['upperarm01.R']=(-4,-54,0); ps['lowerarm01.R']=(-18,0,0)
        gs={'sonrie':.7+.7*float(ss(t,.4,.8)),'eyebrows-left-up':.7*float(ss(t,.6,.9)),'sonrisa':.25+.45*float(ss(t,.4,.8)),'eye-left-slit':.25,'eye-right-slit':.25}; q=float(ss(t,.75,.95)); am.poner(ps,gs,mirada=tuple(lc(CR_*(1-q)+(BO+V(0,0,.05))*q)*S)); barb(gs)
        # --- hilos de queso entre su boca y la punta de la porción
        pt=W((0,PU+.006,.012)); lb=BO+CA*.004-V(0,0,.012+.010*min(ab,1)); q=np.linspace(0,1,26); D_=np.linalg.norm(pt-lb)
        for i,o in enumerate(hilos):
            a=lb+VD*(i-1)*.007; b=pt+M@V((i-1)*.010,.006*abs(i-1),0); c=a[None]*(1-q)[:,None]+b[None]*q[:,None]; c[:,2]-=(.10+.10*i)*D_*(1-.35*math.sin(3*t+i))*4*q*(1-q)*(1 if i<2 else .6); r_=(.0009+.0034*np.abs(2*q-1)**5+.0006*np.sin(q*17+i)**2)*(1. if i==0 else .7)
            v_,_=tube(c*S,r_*S*(1 if k>.02 else .02),8); setv(o,v_)
        # --- vapor: hilo fino por el camino de la porción, siempre bajo la barbilla de él
        ed=np.linspace(0,.95,NV)
        for i,o in enumerate(nb):
            pp=[]
            for e in ed:
                c,mm,_=porcion_en(t-e); pp.append(c+mm@V(.030*math.sin(i*2.4),-.03+.045*math.cos(i*1.9),.034)+V(0,0,.062*e**.8)+(VD*math.sin(e*7+i*2-t*1.5)+RD*math.cos(e*9+i*3-t*2))*.010*e**.6)
            pp=np.array(pp); w=np.cross(np.gradient(pp,axis=0),CAM/S-pp); w/=np.linalg.norm(w,axis=1)[:,None]+1e-9; an=(.0022+.0085*ed)*(1+.4*np.sin(ed*12+i*2)); setv(o,((pp[:,None]+w[:,None]*(an[:,None]*np.linspace(-1,1,7)[None])[...,None])*S).reshape(-1,3))
            fz=.34*ss(ed,0,.10)*ss(-ed,-.95,-.25)*(.65+.35*np.sin(ed*15+i*1.7)); o.data.attributes['fuerza'].data.foreach_set('value',np.repeat(fz,7).astype(np.float32)); o.data.update()
        # --- la cámara llega y frena en seco
        ca=sc.camera
        if ca: x=t/.30; ca.data.shift_x=.10*(1-x)**3 if x<1 else .004*math.exp(-(t-.3)*14)*math.sin((t-.3)*50)
    return mover,{'t1':vista(tuple(CAM),tuple(MI),foco=tuple(ls(.8,0,-.1)),lente=35,f=2.4)}
