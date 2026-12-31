from lib import *
from humano import *
import humano
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import CubicSpline
# Rincón de la trattoria: ella sostiene la campana por el pomo, el vapor le envuelve la cara y, con los ojos cerrados, muerde el aire.
# La frente se vuelve cristal y el cerebro violeta da un fogonazo mayor en cada cierre de mandíbula.
S=9.; ALTO=.50; RAD=.68; HP=.052
CIERRES=(.80,1.24,1.70); ZT=-1.98; PL=V(.22,-1.95,ZT); EP=.80      # EP = escala de plato y pizza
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
def vidrio(N,L,borde=(1,.90,.84),fz=.7,op=.6,pot=3.,ref=.5,rug=.04):
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=nodo_mat(N,L,'POWER',lw.outputs['Facing'],pot)
    t=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug
    a=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',f,op),t.outputs[0],emision(N,borde,fz)); return mezcla(N,L,nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'ADD',.12,f),ref),a,g.outputs[0])
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def giro(pr,n=96):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
# --- pelo recogido en coleta con flequillo (metros, reposo)
def hebras(P,gro):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*3; j=np.arange(3)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)
CV,RV=V(0,-.075,.752),V(.100,.085,.078)              # óvalo de la frente que se vuelve cristal (metros, reposo)
class Coleta:
    def __init__(s,h,color=(.105,.026,.010),lado=1):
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
        ej=curve(np.array([(0,.018,.764),(0,.040,.789),(.030,.060,.790),(.072,.066,.752),(.100,.058,.695),(.108,.045,.635),(.100,.030,.578)])*[lado,1,1],22); k=5200; an=g.uniform(0,2*np.pi,k); ra=np.sqrt(g.random(k)); wr=np.interp(np.linspace(0,1,22),[0,.08,.35,.7,1],[.014,.014,.026,.024,.006])
        Q_=ej[None]+wr[None,:,None]*ra[:,None,None]*(np.cos(an)[:,None,None]*V(1,.2,.35)+np.sin(an)[:,None,None]*V(0,1,.2))+(.003*np.sin(np.linspace(0,9,22)[None]+an[:,None]*2))[...,None]*V(1,.4,0)
        Q_=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,Q_)
        for i in range(1,22): Q_[:,i]=np.where((Q_[:,i]==0).all(1)[:,None],Q_[:,i-1]+(0,0,-.0004),Q_[:,i])
        B=hebras(Q_,.00042)
        k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7045-.010*u*u+dj-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00042); n0=len(A[0]); n1=n0+len(B[0])
        v,fa=join([A,B,C]); s.v=v; tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0)
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono}); s.h=h
        # cuánto adelgaza cada hebra cuando la frente es de cristal (quedan unos pocos hilos del flequillo)
        s.ce=np.repeat(v.reshape(-1,3,3).mean(1),3,0); d=np.linalg.norm((s.ce-CV)/RV,axis=1); s.q=ss(d,1.22,.98); s.q[n0:n1]=0; pocas=np.repeat(g.random(k)<.018,36); s.q[n1:]=np.where(pocas,0,np.maximum(s.q[n1:],ss(s.ce[n1:,1],-.05,-.08))); s.col=tono; s.poc=np.r_[np.zeros(n1,bool),pocas]
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s,k=0.):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=s.ce+(s.v-s.ce)*(1-ss(k*1.6-.6*(1-s.q),0,1)*s.q)[:,None] if k>0 else s.v
        setv(s.o,H(v)); setv(s.g,H(s.gv)); return H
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
        b.f0=c('finger3-1')-w; b.f0/=np.linalg.norm(b.f0); n=np.cross(c('finger2-1')-w,c('finger5-1')-w); n/=np.linalg.norm(n); b.n0=n-b.f0*(n@b.f0); b.n0/=np.linalg.norm(b.n0); b.M0=np.stack([b.f0,b.n0,np.cross(b.f0,b.n0)],1)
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
    """Dobla cada dedo hasta que su yema toca su meta (metros, desde el centro del pomo)."""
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
def formas(h):
    p=h.v0; q=p-h.cab[h.hue.index('head')]; ca=(np.arange(len(p))<13380); d=np.zeros_like(p)                 # sonrisa: comisuras arriba y afuera, pómulos
    bz=-.024; g_=np.exp(-((np.abs(q[:,0])-.025)/.011)**2-((q[:,2]-bz)/.012)**2)*(q[:,1]<-.05)*ca; d[:,2]+=.0068*g_; d[:,0]+=np.sign(q[:,0])*.0045*g_; d[:,1]+=.0025*g_
    pm=np.exp(-((np.abs(q[:,0])-.037)/.016)**2-((q[:,2]-.004)/.013)**2)*(q[:,1]<-.04)*ca; d[:,2]+=.0032*pm; d[:,1]-=.0028*pm; h.x['sonrie']=d.astype(np.float32)
    e=np.zeros_like(p); z=q[:,2]-bz; w=np.exp(-(q[:,0]/.021)**2)*(q[:,1]<-.05)*ca; e[:,2]+=.0036*w*ss(z,-.0005,.0015)*ss(z,.026,.006)-.0062*w*ss(-z,.0005,.0025)*ss(-z,.026,.008); h.x['ense']=e.astype(np.float32)      # los labios descubren los dientes
    e=np.zeros_like(p); e[:,0]=.0040*ss(-q[:,2],.018,.045)*ss(-q[:,1],.0,.04)*(q[:,2]>-.075); h.x['ladea']=e.astype(np.float32)   # leve giro lateral de la mandíbula
def arcada(sg):
    """14 dientes y su encía (metros, desde el hueso de la cabeza). sg=+1 arriba, -1 abajo; zc = filo."""
    ax,y0,fo,zc,al=(.0300,-.0475,.0420,-.0272,.0105) if sg>0 else (.0282,-.0460,.0390,-.0208,.0086); th=np.linspace(-1.5,1.5,900); cu=np.c_[ax*np.sin(th),y0-fo*np.cos(th)]; L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cu,axis=0),axis=1))]; mid=L_[-1]/2; iv,fi=ico(4); di=[]
    ws=[.0086,.0066,.0077,.0070,.0068,.0100,.0092] if sg>0 else [.0055,.0060,.0068,.0070,.0072,.0106,.0098]; k_=(L_[-1]/2)/sum(ws); en=lambda s,A: np.array([np.interp(s,L_,A[:,0]),np.interp(s,L_,A[:,1])])
    for sx in(-1,1):
        a=0
        for k,wt in enumerate(ws):
            wt=wt*k_; s=mid+sx*(a+wt/2); a+=wt; p=en(s,cu); tx=en(min(s+.0004,L_[-1]),cu)-en(max(s-.0004,0),cu); tx/=np.linalg.norm(tx); nr=V(tx[1],-tx[0]); u=np.sign(iv)*np.abs(iv)**.55; zz=u[:,2]; bo=ss(zz,-.3,1.); mu=k>3      # zz=+1 es el filo
            lx=u[:,0]*wt*.49*(1-.20*ss(-zz,-.2,1)); ly=u[:,1]*(.0050 if mu else .0036)*(1-(.10 if mu else .62)*bo); lz=zz*al/2*(1.10 if k==2 else .94 if k==1 or mu and sg>0 else .74 if mu else 1)-(.0010*np.exp(-(u[:,1]/.35)**2)*bo if mu else 0)
            di.append((np.stack([p[0]+lx*tx[0]+ly*nr[0],p[1]+lx*tx[1]+ly*nr[1],zc+sg*al/2-sg*lz],-1),fi))
    e=np.linspace(0,L_[-1],70); g=np.array([en(q,cu) for q in e]); ez=.0009*np.abs(np.sin(np.linspace(-7,7,70)*np.pi)); return join(di),tube(np.c_[g,zc+sg*(al*.98)+0*e+sg*ez],.0056,12)
def lengua_boca(n=(44,40)):
    """Dorso de la lengua en reposo, con surco central, sobre el suelo de la boca y detrás de los dientes de abajo."""
    c=curve(np.array([(0,-.018,-.036),(0,-.040,-.0275),(0,-.058,-.0242),(0,-.070,-.0238),(0,-.0790,-.0255)]),n[0]); s=np.linspace(0,1,n[0]); pun=np.sqrt(np.clip(1-((s-.62)/.38).clip(0)**2.3,.0009,1)); th=np.arange(n[1])*2*np.pi/n[1]; x=np.sign(np.cos(th))*np.abs(np.cos(th))**.8; z=np.sin(th); v=np.repeat(c[:,None],n[1],1); v[...,0]+=.0205*pun[:,None]*x[None]
    v[...,2]+=(.0070*pun**.7)[:,None]*z[None]-(.0026*np.exp(-(x/.15)**2)*(z>0)*z)[None]*(pun*ss(s,1,.7))[:,None]; i,j=np.meshgrid(np.arange(n[0]-1),np.arange(n[1]),indexing='ij'); k=(j+1)%n[1]; return v.reshape(-1,3),np.stack([i*n[1]+j,i*n[1]+k,(i+1)*n[1]+k,(i+1)*n[1]+j],-1).reshape(-1,4)
def corteza():
    """Corteza cerebral en metros, reposo: por encima de las cejas y detrás de la frente."""
    h=.0145 if not Q else .026; lo=V(-.86,-1.06,-.75); P=grid(lo,V(.86,1.12,.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,-.02,-.02),(.70,.90,.62)); F=-smin(-F,Z+.33,.16); F=smin(F,ball(P,(0,.55,-.10),(.52,.42,.36)),.12)
    for s in(-1,1): F=smin(F,ball(P,(.47*s,-.16,-.33),(.25,.47,.19)),.05)
    F=F+.17*np.exp(-(X/.028)**2)*ss(Z,-.30,-.05); zs=-.20+.36*(Y+.55); F=F+.085*np.exp(-((Z-zs)/.030)**2)*ss(np.abs(X),.34,.5)*ss(Y,-.72,-.55)*(1-ss(Y,.15,.4))
    F=gaussian_filter(F,.012/h); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; n=banda(F.shape,.046,h,8); q=(P-g*F[...,None]*.95-lo)/h
    n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/.30)**2); F=F+.088*sur-.020*np.clip(np.abs(n),0,1.4); v,f=iso(F,lo,h); return v,f,ss(samp(sur,v,lo,h),.15,.85)[:,None]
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
def domo(r): return ALTO*np.clip(1-(np.asarray(r)/RAD)**2.6,0,1)**.5
def cam_en(u):
    a=math.radians(20+32*u); d=5.8-.95*u; return V(d*math.sin(a),-d*math.cos(a),.80+.02*u),V(-.36+.16*u,-.62-.33*u,-.44+.12*u)

def construir():
    reset(**R); world((.16,.018,.012),.55); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=26; g=np.random.default_rng(5)
    # --- rincón: pared tomate y ventana empañada con luces de la calle
    a0=math.radians(48); dirb=V(-math.sin(a0),math.cos(a0),0); FO=bpy.data.objects.new('rincon',None); sc.collection.objects.link(FO); FO.location=dirb*6.2; FO.rotation_euler=(0,0,a0)
    def cuelga(o): o.parent=FO; return o
    m,N,L,o=nuevo('pared'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],1,8),x.inputs[0]); x.inputs[6].default_value=(.40,.022,.014,1); x.inputs[7].default_value=(.12,.006,.006,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0]); cuelga(mesh('pared',[(-16,0,-9),(16,0,-9),(16,0,14),(-16,0,14)],[(0,1,2,3)],m))
    m,N,L,o=nuevo('vaho'); co=N.new('ShaderNodeTexCoord').outputs['Object']; mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(3.2,1,.22); L.new(co,mp.inputs[0]); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=2.2; L.new(mp.outputs[0],n1.inputs['Vector']); n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=.55; L.new(co,n2.inputs['Vector'])
    f_=nodo_mat(N,L,'MULTIPLY',rango(N,L,n2.outputs[0],.3,.7,.35,1),rango(N,L,n1.outputs[0],.38,.50,.45,1)); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(f_,x.inputs[0]); x.inputs[6].default_value=(.055,.018,.030,1); x.inputs[7].default_value=(.42,.19,.15,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0])
    vx=-1.3; cuelga(mesh('ventana',[(vx-2.3,-.05,-.9),(vx+2.3,-.05,-.9),(vx+2.3,-.05,4.6),(vx-2.3,-.05,4.6)],[(0,1,2,3)],m)); mad=mat('marco',(.16,.018,.010),rough=.45,coat=.3)
    for c,b in(((vx,-.2,-1.0),(2.6,.25,.16)),((vx-2.35,-.15,1.8),(.14,.16,2.9)),((vx+2.35,-.15,1.8),(.14,.16,2.9)),((vx,-.12,1.8),(.08,.10,2.9)),((vx,-.12,2.1),(2.4,.10,.08))):
        bpy.ops.mesh.primitive_cube_add(); q=bpy.context.object; q.location=c; q.scale=b; q.data.materials.append(mad); cuelga(q)
    for k in range(15): c=((1,.42,.22),(1,.66,.44),(1,.20,.12))[k%3]; cuelga(bolas('luz',[(vx+g.uniform(-2,2),-.12,g.uniform(-.4,3.9),g.uniform(.07,.20))],mat('luz',c,emit=lambda N,L,q,c=c:(1.7,c)),3))
    # --- mesa y plato
    tel=mat('mantel',(.36,.010,.007),var=(1.1,.10),bump=((95,.25,'v'),(240,.2,'n')),rough=.85,spec=.2); nx=120; X,Y=np.meshgrid(np.linspace(-7,7,nx),np.linspace(-9,-.95,nx),indexing='ij'); Z=ZT+.010*np.sin(X*2.3+np.sin(Y*1.4)); i,j=np.meshgrid(np.arange(nx-1),np.arange(nx-1),indexing='ij'); mesh('mantel',np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([i*nx+j,(i+1)*nx+j,(i+1)*nx+j+1,i*nx+j+1],-1).reshape(-1,4),tel)
    pr=np.array([(0,.05),(.98,.05),(1.03,.055),(1.10,.075),(1.17,.105),(1.20,.115),(1.205,.10),(1.10,.03),(.8,.0)]); q=np.linspace(0,1,70); s=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; s/=s[-1]; v,f=giro(np.c_[np.interp(q,s,pr[:,0]),np.interp(q,s,pr[:,1])]); rr=np.hypot(v[:,0],v[:,1]); v[:,:2]*=.93; c=np.where(((rr>1.125)&(rr<1.150))[:,None],V(.28,.015,.015),V(.66,.58,.47)); pl=mesh('plato',v,f,mat('loza',attr='Col',rough=.16,coat=.7),attrs={'Col':c}); pl.location=PL; pl.scale=(EP,)*3
    piz=pizza(); piz.scale=(EP,)*3; piz.location=PL+V(0,0,.052*EP); piz.rotation_euler=(0,0,math.radians(150))
    # --- campana
    r=np.unique(np.r_[np.linspace(0,RAD*.93,40),RAD*np.sin(np.linspace(1.2,np.pi/2,24)),RAD*.9999]); pf=np.r_[np.c_[r,domo(r)],[[RAD,.0]]]; m,N,L,o=nuevo('vidrio'); L.new(vidrio(N,L,fz=.85,op=.72,pot=2.6,ref=.55),o.inputs[0]); lab=tube(np.c_[RAD*np.cos(np.linspace(0,2*np.pi,130)),RAD*np.sin(np.linspace(0,2*np.pi,130)),0*np.arange(130)+.022],.022,10)
    camp=mesh('campana',*join([giro(pf,128),lab]),m); th=np.linspace(.45,np.pi,26); HK=ALTO+.185; m2,N,L,o=nuevo('pomo'); L.new(vidrio(N,L,fz=.95,op=.85,pot=1.5,ref=.8),o.inputs[0]); pom=mesh('pomo',*giro(np.r_[[(.13,ALTO-.012),(.075,ALTO+.03),(.062,ALTO+.065)],np.c_[.128*np.sin(th),HK-.128*np.cos(th)]],48),m2)
    # --- vapor
    m,N,L,o=nuevo('vapor'); oi=N.new('ShaderNodeObjectInfo'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); no=N.new('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=1.5; no.inputs['Detail'].default_value=3; no.inputs['Distortion'].default_value=1.3; L.new(co,no.inputs['Vector']); L.new(nodo_mat(N,L,'MULTIPLY',oi.outputs['Random'],50),no.inputs['W'])
    al=nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,le.outputs['Value'],1,.05),rango(N,L,no.outputs[0],.38,.70)),oi.outputs['Alpha']); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,tr.outputs[0],emision(N,(1,.88,.80),.95)),o.inputs[0]); qd=mesh('nube',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m); qd.location=(0,0,-999)
    NN=56; nub=[inst(qd.data,(0,0,-99)) for _ in range(NN)]
    for q in nub: q.visible_shadow=False; q.visible_diffuse=False; q.visible_glossy=False
    fa=(np.arange(NN)*.618)%1; gi=g.uniform(0,6.28,NN); ra=np.sqrt(g.random(NN))
    P0=PL+V(0,0,.12); rutas=[]
    for k in range(NN): s=1 if k%2 else -1; b=.62+.30*ra[k]; rutas.append(curve([P0+V(s*.25,.1,0),(s*.38,-1.72,-1.25),(s*b,-1.32,-.45),(s*(b+.18),-.85,.35),(s*(b+.10),-.35,1.15),(s*.6,.05,2.0)],50))      # nubes que rodean la cara
    # cintas continuas de vapor: dos entran por los agujeros de la nariz y seis suben por las mejillas y la frente
    m,N,L,o=nuevo('cinta'); av=N.new('ShaderNodeVectorMath'); av.operation='ADD'; L.new(at_(N,'uvw','Vector'),av.inputs[0]); cb=N.new('ShaderNodeCombineXYZ'); tv=N.new('ShaderNodeValue'); tv.name='TV'; L.new(tv.outputs[0],cb.inputs[0]); L.new(cb.outputs[0],av.inputs[1]); no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.6; no.inputs['Detail'].default_value=3; no.inputs['Distortion'].default_value=.9; L.new(av.outputs[0],no.inputs['Vector'])
    al=nodo_mat(N,L,'MULTIPLY',at_(N,'v'),rango(N,L,no.outputs[0],.30,.66,.22,1)); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,tr.outputs[0],emision(N,(1,.90,.83),1.)),o.inputs[0]); mcin=m; ns_,na_=70,9; NC=8
    ii,jj=np.meshgrid(np.arange(ns_-1),np.arange(na_-1),indexing='ij'); cf_=np.concatenate([np.stack([ii*na_+jj,(ii+1)*na_+jj,(ii+1)*na_+jj+1,ii*na_+jj+1],-1).reshape(-1,4)+q*ns_*na_ for q in range(NC)]); sw,aw=np.linspace(0,1,ns_),np.linspace(-1,1,na_); cuv_=np.concatenate([np.stack([np.repeat(sw*4,na_),np.tile(aw*.55,ns_),np.full(ns_*na_,q*3.7)],-1) for q in range(NC)])
    cin=mesh('cintas',np.zeros((NC*ns_*na_,3)),cf_,mcin,attrs={'v':np.zeros(NC*ns_*na_)}); q=cin.data.attributes.new('uvw','FLOAT_VECTOR','POINT'); q.data.foreach_set('vector',cuv_.astype(np.float32).ravel()); cin.visible_shadow=False; cin.visible_diffuse=False; cin.visible_glossy=False
    def cintas(t,C,nar):
        vs,al_=[],[]
        for q in range(NC):
            if q<2:
                n_=nar[q]; s=1 if n_[0]>0 else -1; iz=V(-.81,-.59,0); c=curve([P0+V(s*.14,.05,0),P0+V(-.16+s*.12,-.02,.55),n_+iz*.72+V(s*.09,0,-.78),n_+iz*.52+V(s*.07,0,-.36),n_+iz*.20+V(s*.02,0,-.10),n_+V(0,.03,.03)],ns_); wd=.026+.105*np.sin(np.pi*np.clip(sw*.93+.05,0,1))*(1-sw**3); a=.92*ss(sw,0,.10); am=.05*np.sin(np.pi*sw)      # llegan por un lado: la boca queda despejada
            else:
                s=1 if q%2 else -1; b=(.60,.86,.36)[(q-2)//2]; y=(0,.12,-.10)[(q-2)//2]; c=curve([P0+V(s*b*.4,.1,0),(s*b*.7,-1.70+y,-1.25),(s*b*1.02,-1.36+y,-.45),(s*b*1.12,-1.06+y,.30),(s*b*1.02,-.72+y,1.05),(s*b*.7,-.30,1.95)],ns_); wd=.07+.15*sw; a=(.09 if s>0 else .38)*ss(sw,0,.12)*(1-ss(sw,.62,1))*(1 if q<6 else .0)*(1-.5*ss(sw,.3,.5)*(s>0)); am=.10*sw
            c=c+am[:,None]*np.stack([np.sin(sw*9-t*4+q*1.7),.4*np.sin(sw*7-t*3+q),0*sw],-1); T_=np.gradient(c,axis=0); l=np.cross(T_,C-c); l/=np.linalg.norm(l,axis=1)[:,None]+1e-9
            vs.append((c[:,None]+aw[None,:,None]*wd[:,None,None]*l[:,None]).reshape(-1,3)); al_.append((a[:,None]*(1-aw[None]**2)**1.4).ravel())
        setv(cin,np.concatenate(vs)); cin.data.attributes['v'].data.foreach_set('value',np.concatenate(al_).astype(np.float32)); mcin.node_tree.nodes['TV'].outputs[0].default_value=-t*2.6
    # --- luces
    area((3.4,-4.6,3.2),(0,-.4,.4),1.8,250,(1,.84,.68)); area((-3.4,1.6,2.2),(0,-.2,.5),1.2,420,(1,.55,.36)); area((.6,2.8,3.4),(0,0,.9),1.2,170,(1,.60,.42)); area((-1.8,-4.8,.2),(-.2,-1.,0),1.8,60,(1,.62,.48)); area((-.5,-2.6,3.6),(-.5,-2.3,-1.9),1.,70,(1,.78,.58))
    lv=area((.15,-1.65,1.75),(0,-.75,.55),.7,0,(.55,.18,1.)); lv.visible_glossy=False
    # --- ella
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); br=Brazo(h); formas(h); pe=Coleta(h,lado=1); q=[k for k in h.mpelo.node_tree.nodes if k.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28
    pm=h.partes[0][0].data.materials[0]; N,L=nl(pm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket
    su=N.new('ShaderNodeVectorMath'); su.operation='SUBTRACT'; L.new(at_(N,'pos0','Vector'),su.inputs[0]); su.inputs[1].default_value=CV; dv=N.new('ShaderNodeVectorMath'); dv.operation='DIVIDE'; L.new(su.outputs[0],dv.inputs[0]); dv.inputs[1].default_value=RV; ln=N.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; L.new(dv.outputs[0],ln.inputs[0]); dd=ln.outputs['Value']
    kv=N.new('ShaderNodeValue'); kv.name='VID'; fl=N.new('ShaderNodeValue'); fl.name='FLA'; ma=nodo_mat(N,L,'MULTIPLY',rango(N,L,dd,1.02,.97),kv.outputs[0]); aro=nodo_mat(N,L,'MULTIPLY',rango(N,L,dd,.86,.98),.42)
    vi=vidrio(N,L,borde=(.86,.68,1.),fz=.75,op=.55,pot=3.2,ref=.09,rug=.06); vi=mezcla(N,L,aro,vi,emision(N,(.62,.30,.95),.6)); tr=N.new('ShaderNodeBsdfTransparent'); ge=N.new('ShaderNodeNewGeometry'); vi=mezcla(N,L,ge.outputs['Backfacing'],vi,tr.outputs[0])
    hal=N.new('ShaderNodeEmission'); hal.inputs[0].default_value=(.42,.05,.85,1); L.new(nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,dd,1.28,1.0),fl.outputs[0]),.16),hal.inputs[1]); ad=N.new('ShaderNodeAddShader'); L.new(ant,ad.inputs[0]); L.new(hal.outputs[0],ad.inputs[1]); L.new(mezcla(N,L,ma,ad.outputs[0],vi),s0.inputs[0])      # la piel de alrededor se tiñe de violeta
    # --- cerebro detrás de la frente
    HR=h.cab[h.hue.index('head')].copy(); cv,cf,sur=corteza(); cv=cv/12+HR+V(0,0,.082); M=mat('gel',attr='Col',var=(4,.16),rough=.20,coat=1,rim=((.95,.30,.95),.45,2.2)); N,L=nl(M); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(emision(N,at_(N,'Luz','Color'),1.,L),A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
    col=V(.20,.020,.27)*(1-sur)+V(.030,.002,.060)*sur; cer=mesh('cerebro',cv,cf,M,attrs={'Col':col,'Luz':col*0}); foc=np.linalg.norm((cv-HR-V(.035,-.060,.092))*[1,.8,1],axis=1)
    vi_,fi=ico(5); vi_=vi_.astype(float); ok=((vi_[fi].mean(1)*V(.085,.112,.072)+V(0,-.03,.742)-CV)/RV); ok=(np.linalg.norm(ok,axis=1)>1.0)&(vi_[fi].mean(1)[:,2]<.1); m,N,L,o=nuevo('craneo'); L.new(emision(N,(.040,.006,.070),1.),o.inputs[0]); cu=mesh('cuenca',vi_,fi[ok],m); cuv=vi_*V(.074,.086,.055)+V(0,-.040,.733)
    # --- mano en el pomo
    base={'clavicle.R':Rot.from_euler('z',12,degrees=True).as_matrix()}; FF,NN_=V(.46,-.74,-.46),V(.20,-.40,-.90); FFu=FF/np.linalg.norm(FF); MU=-FFu*.098+V(-.004,.006,.030)
    dd_=agarre(br,MU,FF,NN_,{1:(.019,.010,-.004),2:(.012,-.018,-.004),3:(-.004,-.021,-.006),4:(-.017,-.013,-.007),5:(-.021,.002,-.007)},(.028,.030,.012),(.018,.052,.030))
    p_=h.v0[:13380]; q=np.where((np.abs(p_[:,0])<.004)&(p_[:,2]>HR[2]-.03)&(p_[:,2]<HR[2]+.045))[0]; pt=p_[q[np.argmin(p_[q][:,1])]]; NAR=np.array([pt+V(s*.0068,.0110,-.0085) for s in(-1,1)])      # los dos agujeros de la nariz
    # --- boca por dentro: dos arcadas, encías, lengua rosada y fondo rojo oscuro (vacía)
    for o_,_ in h.partes:
        if o_.name.startswith(('dientes','lengua')): o_.hide_render=True
    IJ=h.hue.index('jaw'); esm=mat('esmalte',(.78,.70,.57),rough=.16,coat=.7,emit=lambda N,L,c:(.16,(1,.84,.66))); enc=mat('encia',(.46,.075,.075),rough=.25,coat=.6,emit=lambda N,L,c:(.10,(.75,.12,.11))); (dav,daf),(gav,gaf)=arcada(1); (dbv,dbf),(gbv,gbf)=arcada(-1); lgv,lgf=lengua_boca()
    boca=[(mesh('dien_a',dav,daf,esm),dav+HR,0),(mesh('enc_a',gav,gaf,enc),gav+HR,0),(mesh('dien_b',dbv,dbf,esm),dbv+HR,1),(mesh('enc_b',gbv,gbf,enc),gbv+HR,1),(mesh('leng',lgv,lgf,mat('leng',(.50,.070,.075),bump=((90,.35,'v'),),rough=.42,coat=.25,emit=lambda N,L,c:(.10,(.80,.12,.12)))),lgv+HR,1)]
    lb=bpy.data.objects.new('luz_boca',bpy.data.lights.new('luz_boca','POINT')); lb.data.shadow_soft_size=.06; lb.data.color=(1,.62,.50); sc.collection.objects.link(lb)
    CJ=(CIERRES[0]-.22,CIERRES[1]-.22,CIERRES[2]-.24)
    def mover(t,u,toma):
        C,_=cam_en(u)
        # campana: ya está en el aire y sube un poco más, abierta hacia ella
        su_=float(ss(t,-.25,.75)); KP=V(-.70,-1.66,-.55+.55*su_+.012*math.sin(t*2.6)); T=np.array(Matrix.Rotation(math.radians(3+7*su_),3,'X')@Matrix.Rotation(math.radians(-4-8*su_),3,'Y')); lo_=KP-T@V(0,0,HK)
        for q in(camp,pom): q.location=lo_; q.rotation_euler=Matrix(T.tolist()).to_euler()
        # cara: huele, cierra los ojos, sonríe y muerde
        ce=float(ss(t,.16,.42)); ab=sum(float(ss(t,a-.20,a+.02)*(1-ss(t,b-.13,b))) for a,b in zip(CJ,CIERRES)); cl=sum(math.exp(-((t-b-.04)/.07)**2) for b in CIERRES); so=float(ss(t,.25,.60))
        ge_={'cerrar_ojos':ce,'eye-left-opened-up':.25*(1-ce),'eye-right-opened-up':.25*(1-ce),'eyebrows-left-up':.45*so,'eyebrows-right-up':.45*so,'sonrie':1.18*so*(1-.55*ab),'ense':ab,'mouth-compression':.25*cl,'eyebrows-left-inner-up':.25*ab,'eyebrows-right-inner-up':.25*ab}
        mv=V(0,0,.0010*math.sin(t*3)); pose={'neck01':(5,0,0),'head':(-9,0,11)}; bb={**base,**{k:np.array(Euler([math.radians(x) for x in e],'YXZ').to_matrix()) for k,e in pose.items()}}
        bb['head']=bb['head']; mu=KP/S-mv+MU; loc,sol=br.resuelve(bb,mu,FF,NN_,V(-.29,-.10,-.24)); ps,_,_=br.cadena({**loc,**dd_}); ps['upperarm01.L']=(0,40,0); ps['lowerarm01.L']=(-50,0,0); ps['jaw']=(24*ab,0,2.2*ab*math.sin(t*7.2))      # la mandíbula gira delante de la oreja; el cráneo no se mueve
        h.poner(ps,ge_,mirada=(-.3,-9*(1),-4.),mover=tuple(mv)); k=float(ss(t,.34,.74)); H=pe.poner(k); HJ=lambda p:(p@h.R[IJ].T+h.t[IJ]+h.des)*h.s
        for o_,v_,j_ in boca: setv(o_,(HJ if j_ else H)(v_))
        lb.location=H(HR+V(.012,-.108,-.034)); lb.data.energy=.9*ab; pm.node_tree.nodes['VID'].outputs[0].default_value=k
        # fogonazos: cada cierre más fuerte y deja el cerebro más encendido
        ba=.10+sum(x*float(ss(t,b-.03,b+.03)) for x,b in zip((.12,.24,.75),CIERRES)); pk=sum(x*math.exp(-max(0,t-b)*q)*float(ss(t,b-.05,b+.01)) for x,b,q in zip((.7,1.2,2.4),CIERRES,(5.5,5.,2.6))); I=ba+pk
        on=.55+.45*np.exp(-(foc/(.035+.045*I))**2); lu=(V(.36,.012,.62)*(1-.93*sur)+V(.03,.0,.08)*sur)*(on*I*.62)[:,None]; lu+=np.exp(-(foc/.05)**2)[:,None]*V(.75,.16,.70)*(1-.9*sur)*pk*.30
        cer.data.attributes['Luz'].data.foreach_set('color',np.c_[lu,np.ones(len(cv))].astype(np.float32).ravel()); setv(cer,H(cv)); setv(cu,H(cuv)); cer.hide_render=cu.hide_render=k<.02
        pm.node_tree.nodes['FLA'].outputs[0].default_value=k*min(1.6,I); lv.data.energy=26*k*I
        # vapor
        cintas(t,C,H(NAR))
        for i,o in enumerate(nub):
            na=False; x=(fa[i]+t*(.60 if na else .46))%1; c=rutas[i]; j=x*49; a=int(min(48,j)); q=c[a]*(1-j+a)+c[a+1]*(j-a); w=gi[i]+x*7; am=(.05*(1-x) if na else .12+.12*ra[i]); q=q+V(am*math.cos(w),am*.7*math.sin(w*1.3),.5*am*math.sin(w))
            d=C-q; o.location=q; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector(d).to_track_quat('Z','Y'); e=(.24*(1-x)+.040) if na else (.30+.34*x)*(.7+.5*ra[i]); o.scale=(e,)*3
            o.color=(1,1,1,(.07 if i%2 else .17)*math.sin(math.pi*min(1,x*1.0))**.6*(1. if na else (.16+.84*float(ss(-(q@V(math.sin(.75),-math.cos(.75),0)),-.9,.1)))*(1.35 if q[2]>-.5 else .9)))
    c0,m0=cam_en(0); c1,m1=cam_en(1)
    return mover,{'t1':vista(tuple(c0),tuple(m0),tuple(c1),tuple(m1),foco=(.15,-.95,.35),lente=35,f=1.6)}
