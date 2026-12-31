from lib import *
from humano import *
import humano
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import CubicSpline
# La mesa: ella inclinada hacia la porción que sostiene su propia mano (codo doblado, dedos bajo el borde, pulgar encima), a un palmo y medio de los labios.
S=5.                        # 1 metro = 5 unidades; el hueso de la cabeza está en el origen; ella mira hacia -Y
def h_d(): return humano._datos()
def nl(m): return m.node_tree.nodes,m.node_tree.links
def rango(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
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
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7150-.008*u*u+dj*.6-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00042); v,fa=join([A,B,C]); s.v=v
        tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0)
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono}); s.h=h
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; setv(s.o,H(s.v)); setv(s.g,H(s.gv))
class Mujer(Humano):
    def _tapado(s,f,d): return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.13).all(1)      # deja piel bajo el cuello de la blusa
def cilla():
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); q=[a for a in h.mpelo.node_tree.nodes if a.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28; return h
def formas(h):
    """'mastica' = la mandíbula gira delante de la oreja con los labios sellados; el cráneo no se mueve."""
    p=h.v0; H0=h.cab[h.hue.index('head')]; q=p-H0; piv=V(0,-.012,.008); a=math.radians(13); c,s=math.cos(a),math.sin(a); r=q-piv
    gi=np.stack([r[:,0],r[:,1]*c-r[:,2]*s,r[:,1]*s+r[:,2]*c],-1); ca=np.arange(len(p))<13380; x=np.abs(q[:,0])
    la=np.exp(-(q[:,0]/.034)**4)*ss(-q[:,1],.045,.07); w0=ss(-q[:,2],.004,.056); w1=.36*ss(-q[:,2],-.004,.018)+.64*ss(-q[:,2],.034,.062); m=(w0*(1-la)+w1*la)*ss(-q[:,1],-.012,.030)           # base de la nariz 0, labios un tercio (sellados: los dos bajan juntos), mentón y ángulo de la mandíbula 1
    m*=ss(q[:,2],-.130,-.084)*(q[:,1]<.03)*ca; d=(gi-r)*m[:,None]
    hu=np.exp(-((q[:,1]+.058)/.020)**2-((q[:,2]+.034)/.022)**2)*ss(x,.018,.036)*ca; d[:,0]-=np.sign(q[:,0])*.0030*hu      # al bajar, la mejilla se estira y se hunde: nunca se infla
    h.x['mastica']=d.astype(np.float32)
    # una ceja sube en arco (la del lado de la cámara) y la otra baja: asimetría que se lee a tamaño de móvil
    for nom,sg,up in (('ceja_alta',1,.0085),('ceja_baja',-1,-.0065)):
        o=[o for o in h.ojo if o[0]*sg>0][0]; k=p-(o+V(sg*.004,0,h.ro*1.75+.003)); zz=k[:,2]; m=np.exp(-(k[:,0]/.021)**2)*np.where(zz>0,np.exp(-(zz/.024)**2),np.exp(-(zz/.0105)**2))*(p[:,1]<o[1]+.025)*ca
        d=np.zeros_like(p); d[:,2]=up*m; d[:,1]=.25*abs(up)*m; h.x[nom]=d.astype(np.float32)
def garganta(h,k,sube):
    """Bulto de la garganta: k = tamaño, sube = metros que ha subido."""
    p=h.v0; q=p-h.cab[h.hue.index('head')]; z0=-.112+sube; m=np.exp(-((q[:,2]-z0)/.012)**2-(q[:,0]/.016)**2)*(q[:,1]<.0)*(np.arange(len(p))<13380)
    d=np.zeros_like(p); d[:,1]=-.0085*k*m; d[:,2]=.004*k*m; h.x['traga']=d.astype(np.float32)
# --- brazo por mínimos cuadrados
def aeuler(M): return tuple(math.degrees(x) for x in Matrix(M.tolist()).to_euler('YXZ'))
def eu(*g): return np.array(Euler([math.radians(x) for x in g],'YXZ').to_matrix())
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
            e,w,W=fk(x); return np.concatenate([(w-muneca)*1500,((W-M)*25).ravel(),x*[.12,.12,.12,.10,.25,.25,.35,.35,.35],(e-codo)*30])
        x=least_squares(err,np.zeros(9),max_nfev=80).x; return {**base,'upperarm01'+l:Rot.from_rotvec(x[:3]).as_matrix(),'lowerarm01'+l:Rot.from_rotvec(x[3:6]).as_matrix(),'wrist'+l:Rot.from_rotvec(x[6:9]).as_matrix()},fk(x)
def agarre(b,mu,F,N,metas,codo1,nud1,nud):
    """Dobla cada dedo hasta que su yema toca su meta (metros, ejes de la porción)."""
    h=b.h; F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); W=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; w=h.cab[b.ix('wrist'+b.l)]
    rep=lambda p: w+W.T@(np.array(p,float)-np.array(mu,float)); out={}; r_=lambda v: Rot.from_rotvec(v).as_matrix()
    for d,m in metas.items():
        c=[h.cab[b.ix(f'finger{d}-{k}{b.l}')] for k in (1,2,3)]+[h.cola[b.ix(f'finger{d}-3{b.l}')]]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej); m=rep(m)
        if d==1: ms=lambda x:(r_(x[:3]),r_(x[3:6]),r_(x[6:9])); x0=np.zeros(9); pes=np.r_[[.004]*3,[.012]*6]
        else: ms=lambda x:(r_(b.n0*x[2])@r_(ej*x[0]),r_(ej*x[1]),r_(ej*x[3])); x0=np.array([.1,.8,0.,.6]); pes=np.array([.001,.001,.006,.002])
        def fk(x):
            A,B,C=ms(x); p1=c[0]+A@(c[1]-c[0]); p2=p1+A@B@(c[2]-c[1]); return p1,p2,p2+A@B@C@(c[3]-c[2])
        def err(x):
            p1,p2,p3=fk(x); e=[p3-m,x*pes]
            if d==1: e+=[(p2-rep(codo1))*.8,(p1-rep(nud1))*.4]
            else: e.append((p1-rep(nud[d]))*.6)
            return np.concatenate(e)
        x=least_squares(err,x0,max_nfev=200).x
        if DEP: print('dedo',d,[np.round(np.array(mu)+W@(p-w),3) for p in (c[0],*fk(x))],'meta',np.round(metas[d],3))
        for k,M in enumerate(ms(x)): out[f'finger{d}-{k+1}{b.l}']=M
    return out
DEP=0
def pizza():
    """Porción en capas: masa, salsa roja, queso marfil; borde curvo tostado en +Y y punta en -Y."""
    h=.0125 if not Q else .02; lo=V(-.66,-.80,-.18); P=grid(lo,V(.66,.66,.34),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44; F_=X.shape
    n=noise3(F_,.055/h,3); n2=noise3(F_,.022/h,4); n3=noise3(F_,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05); al=lambda a,b: np.maximum(a-Z,Z-b)
    masa=-smin(-np.maximum(bor+.007*n,R_-L_),-al(-.005,.070),.03); cor=np.maximum(np.sqrt((R_-L_+.01)**2+((Z-.080)*1.05)**2)-(.080+.014*n3+.008*n),bor-.02); F=smin(masa,cor,.035)
    sal=-smin(-np.maximum(bor-.004-.010*n3,R_-L_+.06),-al(.055,.108+.006*n),.02)
    q=-smin(-np.maximum(bor+.030-.026*n3,R_-L_+.10+.02*n3),-al(.095,.150+.012*n+.006*n2),.03)
    for x,l,rr in((-.96,.13,.74),(-.98,.09,.46),(-.95,.07,.95),(.97,.12,.60),(.96,.09,.88),(0,.07,.05)):
        c=V(math.sin(am*x)*rr,y0+math.cos(am*x)*rr,.125); q=smin(q,cone(P,c,c-V(-.012*np.sign(x),0,l),.030,.022),.035)
    pep=None; cs=[(-.14,.10,.115),(.16,.02,.105),(-.03,-.26,.090),(.10,.27,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.160-.30*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    G=np.minimum(smin(np.minimum(F,sal),q,.008),pep); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,ds,dq,dp=s(F),s(sal),s(q),s(pep); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.56,.29,.11),(len(v),1)); tost=ss(nn+.6*m3+9*(v[:,2]-.10),.2,2.0)[:,None]*ss(r,L_-.16,L_-.05)[:,None]; c=c*(1-.8*tost)+V(.17,.045,.012)*.8*tost
    c=np.where((ds<dm-.002)[:,None],V(.50,.020,.008)*(1+.2*np.clip(m2,-1,1)[:,None]),c); qk=ss(np.minimum(dm,ds)-dq,-.003,.005)[:,None]; qc=V(.84,.64,.36)*(1+.07*nn[:,None]); tz=ss(m3+.5*m2,1.1,1.9)[:,None]; qc=qc*(1-.5*tz)+V(.58,.24,.06)*.5*tz; c=c*(1-qk)+qc*qk
    rd=np.min([np.hypot(v[:,0]-x,v[:,1]-y)/r_ for x,y,r_ in cs],0); c=np.where((dp<np.minimum(np.minimum(dq,dm),ds)-.002)[:,None],V(.42,.026,.014)*(1-.45*ss(rd,.75,1.)[:,None])*(1+.25*np.clip(m2,-1,1.5)[:,None]),c)
    v[:,2]-=.07*ss(-v[:,1],.05,.80)          # la punta cae un poco
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.10),bump=((60,.16,'n'),(22,.12,'n')),rough=.24,coat=.75),attrs={'Col':np.clip(c,0,1)}),v
def vapor(anc,alt,sem,fuerza):
    """Voluta: plano con ruido que sube; blanco suave a contraluz."""
    m,N,L,O=nuevo('vapor'); X=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent'); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.80,.62,1); e.inputs[1].default_value=1.25
    at=N.new('ShaderNodeAttribute'); at.attribute_name='uvw'; mp=N.new('ShaderNodeMapping'); mp.name='MP'; mp.inputs['Scale'].default_value=(1.5,.75,1); L.new(at.outputs['Vector'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=2; n.inputs['Distortion'].default_value=.9; L.new(mp.outputs[0],n.inputs['Vector'])
    a=N.new('ShaderNodeAttribute'); a.attribute_name='alfa'; mu=nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,n.outputs[0],.44,.86),a.outputs['Fac']),fuerza); L.new(mu,X.inputs[0]); L.new(tr.outputs[0],X.inputs[1]); L.new(e.outputs[0],X.inputs[2]); L.new(X.outputs[0],O.inputs[0])
    a,b=np.meshgrid(np.linspace(-1,1,24),np.linspace(0,1,24),indexing='ij'); v,F=malla(.05*np.sin(b*5+sem),a*anc*(.5+.6*b)+.12*anc*np.sin(b*6+sem),b*alt)
    al=(np.clip(1-a**2,0,1)**1.5*ss(b,0,.18)*(1-ss(b,.45,1))).ravel(); q=mesh('vapor',v,F,m,attrs={'alfa':al,'uvw':np.stack([a.ravel()*anc*2+sem*3,b.ravel()*alt,0*a.ravel()],-1)}); q.visible_shadow=False; q.visible_diffuse=False; return q
def lampara(c,esc=1.):
    c=V(*c); v,f=giro([(.10,.42),(.16,.40),(.50,.02),(.515,0),(.50,0),(.15,.37)]); o=mesh('lampara',v*esc,f,mat('tulipa',(.55,.025,.012),rough=.3,coat=.6,rim=((1,.12,.05),.5,2),emit=lambda N,L,c:(.35,(.9,.05,.02)))); o.location=c; bolas('bombilla',[(*c+V(0,0,.05*esc),.13*esc)],mat('bomb',(1,.8,.6),emit=lambda N,L,c:(9,(1,.70,.45))),3); mesh('cable',*tube([c+V(0,0,.4*esc),c+V(0,0,6)],.012,8),mat('cable',(.05,.008,.005)))

LARGO=.215;E=LARGO/1.30                                   # metros que mide la porción
def ejes(tip,rol):
    """Ejes de la porción: +Y local hacia el borde, +Z hacia el queso, girada `rol` grados hacia la cámara (+x)."""
    y=-tip/np.linalg.norm(tip); z=V(math.sin(math.radians(rol)),0,math.cos(math.radians(rol))); z-=y*(z@y); z/=np.linalg.norm(z); return np.stack([np.cross(y,z),y,z],1)
def construir():
    reset(**R); world((.20,.020,.012),.65); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=14; g=np.random.default_rng(5)
    # --- sala: pared tomate con halo, luces lejanas y lámpara baja
    m,N,L,o=nuevo('pared'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],.5,8),x.inputs[0]); x.inputs[6].default_value=(.50,.028,.014,1); x.inputs[7].default_value=(.11,.006,.005,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0])
    AZ=math.radians(24); DE=V(math.sin(AZ),math.cos(AZ),0); FO=V(-math.cos(AZ),math.sin(AZ),0); pa=mesh('pared',[(-24,0,-12),(24,0,-12),(24,0,16),(-24,0,16)],[(0,1,2,3)],m); pa.location=FO*9+V(0,-1.6,0); pa.rotation_euler=(0,0,math.atan2(DE[1],DE[0]))
    for k in range(26):
        c=((1,.42,.22),(1,.66,.44),(1,.20,.12))[k%3]; bolas('luz',[(*(FO*8.4+DE*g.uniform(-7,8)+V(0,-1.6,g.uniform(-1.2,3.6))),g.uniform(.07,.17))],mat('luz',c,emit=lambda N,L,q,c=c:(1.9,c)),3)
    lampara(FO*4.6+DE*-1.5+V(0,-1.0,1.75),1.15)
    # --- mesa con mantel de lino, plato de loza
    zt=-.49*S; tel=mat('mantel',(.52,.020,.012),var=(1.1,.12),bump=((95,.25,'v'),(240,.2,'n')),rough=.85,spec=.2); X,Y=np.meshgrid(np.linspace(-6,2.6,150),np.linspace(-8,-.95,150),indexing='ij'); bo=ss(Y,-1.07,-.95); mesh('mantel',*malla(X,Y,zt+.010*np.sin(X*2.3+np.sin(Y*1.4))-.10*bo**2),tel)
    X,K_=np.meshgrid(np.linspace(-6,2.6,240),np.linspace(0,1,13),indexing='ij'); mesh('caida',*malla(X,-.95+K_*(.05*np.sin(X*7+1)+.03*np.sin(X*17)),zt-.10-1.6*K_),tel)
    PC=V(-.10,-1.66,zt); pe=[(0,.030),(.36,.030),(.42,.045),(.47,.085),(.62,.115),(.665,.125),(.672,.115),(.62,.095),(.46,.05),(.40,.0),(0,.0)]; pe=np.stack([np.interp(np.linspace(0,10,60),np.arange(11),np.array(pe)[:,k]) for k in (0,1)],1); pl=mesh('plato',*giro(pe),mat('loza',(.66,.55,.42),var=(5,.05),rough=.18,coat=.6)); pl.location=PC
    qm=mat('hebra',(.86,.68,.42),rough=.18,coat=.8,sss=.25,sssr=(.09,.055,.02),emit=lambda N,L,c:(.10,(1,.78,.50)))
    lo=V(-.30,-.30,-.03); hh=.011; G=grid(lo,(.30,.30,.16),hh); n=noise3(G.shape[:3],.05/hh,6); q=smin(ball(G,(0,0,0),(.20,.16,.035)),ball(G,(.07,.08,0),(.13,.10,.03)),.03)+n*.007; q=smin(q,cone(G,(0,0,.0),(0,.0,.10),.045,.012),.05); v,f=iso(q,lo,hh); ch=mesh('charco',v,f,qm); BP=PC+V(.08,.20,.035); ch.location=BP
    bolas('migas',[(PC[0]+r_*math.cos(a_),PC[1]+r_*math.sin(a_),zt+.045,z_) for r_,a_,z_ in zip(g.uniform(.2,.40,20),g.uniform(0,6.28,20),g.uniform(.006,.016,20))],mat('miga',(.40,.17,.06),rough=.8),1)
    # --- luces: cálida lateral grande, contraluz para vapor y pelo, relleno en cara y pizza
    area((3.4,-4.2,2.6),(0,-1.4,-.5),1.3,330,(1,.80,.58)); area((-2.6,-3.6,1.9),(0,-1.6,-.7),.9,260,(1,.55,.34)); area((-2.0,2.4,1.9),(0,.1,.1),1.0,300,(1,.46,.28)); area((4.6,-.8,.2),(0,-.7,-.4),2.4,120,(1,.80,.66)); area((.8,-4.0,-1.4),(0,-1.2,-.6),1.2,45,(1,.55,.4))
    # --- ella
    h=cilla(); formas(h); garganta(h,0,0); br=Brazo(h,'.R',1.14); pe=Coleta(h); base={'spine03':eu(3,0,0),'neck01':eu(9,0,0),'head':eu(-10,0,0),'clavicle.R':eu(0,0,12)}
    bpy.data.objects['camiseta'].modifiers['suave'].iterations=24; h.poner(br.cadena(base)[0],{}); BO=h.punto('boca')/S
    # --- porción y agarre: cuatro dedos por debajo que asoman por el canto del borde y el pulgar encima (metros, ejes de la porción)
    piz,pv=pizza(); piz.scale=(E*S,)*3
    arc=lambda x: E*(-.74+math.sqrt(1.15**2-(x/E)**2)); MU,FF,NN=V(.040,.004,-.034),V(-.02,1.,.0),V(-.04,.0,1.)
    met={1:(.030,.066,.0400),**{k:(x,arc(x)+dy,z) for k,x,dy,z in((2,.048,.015,.036),(3,.022,.014,.038),(4,-.004,.015,.036),(5,-.029,.018,.030))}}
    nud={k:(met[k][0],arc(met[k][0])+.027,-.012) for k in(2,3,4,5)}
    dd=agarre(br,MU,FF,NN,met,(.062,.054,.040),(.090,.036,.016),nud)
    GR=mat('grasa',(.62,.10,.015),rough=.04,coat=1,sss=.2,emit=lambda N,L,c:(.10,(1,.25,.04))); gota=[mesh(f'g{k}',*ico(3),GR) for k in range(4)]
    NH=80; SH=12; zz=np.zeros((NH,3)); zz[:,2]=np.linspace(0,1,NH); va,fa=tube(zz,.02,SH); hilo=[mesh(f'hilo{k}',va,fa,qm) for k in (0,1)]
    vap=[vapor(.40,1.9,1.3,.85),vapor(.30,1.6,2.7,.7),vapor(.34,1.7,4.4,.6)]
    for o in vap: o.rotation_euler=(0,0,-AZ)
    DI=V(0,-math.cos(math.radians(52)),-math.sin(math.radians(52))); TR=1.70                    # de los labios a la punta; segundo en que se parte el hilo
    PL=V(0,-.735*E,.015)                                                                       # la punta, en ejes de la porción
    def ped(t):
        dist=.248-.034*ss(t,-.6,4.6)-.012*ss(t,0,1.6); b=math.radians(36+1.2*math.sin(t*1.4)); M=ejes(V(0,math.cos(b),math.sin(b)),34); return BO+DI*dist-M@PL+V(0,0,.010*float(ss(t,0,1.6))),M
    def mover(t,u,toma):
        C,M=ped(t); W=lambda p: (C+M@V(*p))*S; piz.location=C*S; piz.rotation_euler=Matrix(M.tolist()).to_euler()
        lo_,fk=br.resuelve(base,C+M@MU,M@FF,M@NN,V(-.22,-.06,-.50)); ps,_,_=br.cadena({**lo_,**dd}); ps['upperarm01.L']=(2,42,0); ps['lowerarm01.L']=(-6,0,0)
        if DEP: print('muñeca',np.round(C+M@MU,3),np.round(fk[1],3),'codo',np.round(fk[0],3),'boca',np.round(BO,3))
        tr=float(ss(t,.28,.66)*(1-ss(t,.92,1.36))); garganta(h,.6+2.5*tr,.030*tr)
        gol=lambda c,w: math.sin(math.pi*np.clip((t-c)/w+.5,0,1))**2
        ma=gol(2.26,.66)+gol(2.92,.66); so=float(ss(t,3.32,3.62)); pa=math.exp(-((t-3.32)/.07)**2)
        ge={'mastica':ma,'traga':1,'mouth-compression':.30,'eye-left-opened-up':.25+.15*so,'eye-right-opened-up':.25+.15*so,'eyebrows-left-up':.9*so,'ceja_alta':so,'ceja_baja':so,'eyebrows-right-down':.5*so,'cerrar_ojos':min(1,pa)*.95}
        OJ=BO+V(0,.02,.075); hacia=lambda g,d: OJ+V(0,-math.cos(math.radians(g)),-math.sin(math.radians(g)))*d; mir=(hacia(19,.30)*(1-so)+hacia(37,.17)*so)*S          # de la punta de la porción a su propia boca
        h.poner(ps,ge,mirada=mir,mover=(0,0,.0012*math.sin(t*2.2))); pe.poner()
        # --- grasa: se hincha bajo la punta y cae al plato
        for k,o in enumerate(gota):
            q=t-(-.06,.60,1.18,99)[k]; p=W(PL+V(0,-.006,-.010)); r=.040*float(ss(q,-.45,0)); c=max(q,0); z=p[2]-.02-3.0*c*c; o.location=(p[0],p[1],z) if z>zt+.05 and r>.001 else (0,0,-999); r=max(r,1e-4); o.scale=(r,r,r*(1.35+1.4*min(c,.4)))
        # --- hilo: nace bajo la porción, cuelga, se tensa y se parte por el centro
        te=float(ss(t,-.15,1.55)); A=W((-.008,-.60*E,.006)); B=BP+V(0,.0,.09); s_=np.linspace(0,1,NH); D=B-A; roto=t-TR
        pto=lambda s: A+D*s[:,None]+V(0,.55,-.55)*(.36*(1-te)*4*s*(1-s))[:,None]
        fin=.030*(1-te)+.0065; rad=lambda s: fin+.045*np.exp(-s/.07)+.030*np.exp(-(1-s)/.06)
        if roto<0:
            for o,(a,b) in zip(hilo,((0,.5),(1,.5))): s=a+(b-a)*s_; setv(o,tube(pto(s),rad(s),SH)[0])
        else:
            e=1-math.exp(-roto*.85)*(1-.05*math.sin(roto*9))
            for o,a,sg,qf in zip(hilo,(0,1),(1,-1),(.20,.14)):
                L_=.5+(qf-.5)*e-.04*float(ss(roto,0,.03)); s=a+sg*L_*s_; pt=pto(s); on=.10*math.exp(-roto*1.3)*float(ss(roto,0,.08))*s_**1.5*np.sin(s_*8-roto*13); pt=pt+on[:,None]*V(.45,.9,0)
                rr=rad(s)+.007*s_+.010*e*s_+(.012+.016*e)*np.exp(-((s_-.95)/.045)**2); rr=rr*np.sqrt(np.clip((1-s_)/.02,1e-4,1)); setv(o,tube(pt,rr,SH)[0])
        for k,o in enumerate(vap):
            o.data.materials[0].node_tree.nodes['MP'].inputs['Location'].default_value=(.05*t,-.42*t-k,.10*t); o.location=W((.03,(.30,-.05,.05)[k]*E,.03))+FO*(.18+.15*k)+DE*(-.25,.12,-.05)[k]
    def cam(f,me,d,z): f=math.radians(f); me=V(*me); return tuple((me+V(math.cos(f)*d,-math.sin(f)*d,z))*S),tuple(me*S)
    a,b=cam(14,(0,-.232,-.155),.83,.045); c,d=cam(19,(0,-.226,-.140),.75,.04); e,f=cam(21,(0,-.225,-.150),.80,.04); i,j=cam(52,(0,-.217,-.137),.725,.03)
    VI={'t1':vista(a,b,c,d,foco=(.15,-1.1,-.4),lente=35,f=2.2),'t2':vista(e,f,i,j,foco=(.15,-1.1,-.4),foco2=(.15,-.65,-.05),lente=35,f=5)}
    if DEP: VI['t1']=vista(*cam(26,(0,-.46,-.27),.45,.05),lente=50,f=8); VI['t2']=vista(*cam(75,(0,-.46,-.27),.45,.05),lente=50,f=8)
    return mover,VI
