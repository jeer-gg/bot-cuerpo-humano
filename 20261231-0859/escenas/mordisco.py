from lib import *
from humano import *
import humano, inspect, textwrap
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import CubicSpline
# Entre los dos: ella le arranca la porción, los dedos de él resbalan y los dientes se clavan en la punta sin dejar de mirarlo.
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
        """vuelo: metros que la punta de la coleta se queda atrás y sube con el tirón."""
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=s.v.copy(); q=v[s.n0:s.n1]; k=ss(-q[:,2],-.79,-.60)*ss(q[:,1],.05,.10); q[:,1]+=vuelo*k; q[:,2]+=.75*vuelo*k; setv(s.o,H(v)); setv(s.g,H(s.gv)); return H
def a_muneca(h,q):
    """Metros desde la muñeca hacia el hombro siguiendo el antebrazo (negativo = mano) y ángulo alrededor del brazo. En reposo."""
    W,E=(h.cab[h.hue.index(n)] for n in ('wrist.L','lowerarm01.L')); e=E-W; e/=np.linalg.norm(e); u=np.cross(e,V(0,1,0)); u/=np.linalg.norm(u); w=np.cross(e,u)
    p=np.c_[np.abs(q[:,0]),q[:,1:]]-W; return p@e,np.arctan2(p@w,p@u)
def _blusa_larga():
    """La ropa de Humano con la manga hasta la muñeca, medida sobre el antebrazo."""
    src=textwrap.dedent(inspect.getsource(Humano._ropa)); viejo='np.where(brazo > .35, .62 * np.sqrt(l2) - man, 1.)'; assert viejo in src
    src=src.replace(viejo,'np.where((brazo > .35) | (np.abs(self.v0[:, 0]) > abs(codo[0])), a_muneca(self, self.v0)[0] - .010, 1.)'); ns=dict(humano.__dict__,a_muneca=a_muneca); exec(src,ns); return ns['_ropa']
class Mujer(Humano):
    _ropa=_blusa_larga()
    def _tapado(s,f,d):
        su=a_muneca(s,s.v0)[0]; hom=s.cab[s.hue.index('upperarm01.L')][0]; x=np.abs(s.v0[:,0])
        return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.13).all(1)|((su>.035)&(x>hom+.02))[f].all(1)      # piel bajo el cuello de la blusa; nada de brazo dentro de la manga
def pliegues(h):
    """Manga de blusa: puño ceñido, frunces que nacen de él y arrugas de tela que cruzan el brazo y se aprietan en el codo."""
    o,B=next(k for k in h.partes if k[0].name.startswith('camiseta')); q=np.asarray(B@h.v0); s,a=a_muneca(h,q); hom=h.cab[h.hue.index('upperarm01.L')][0]; x=np.abs(q[:,0]); a=a+np.sign(q[:,0])*.7
    br=ss(x,hom+.0,hom+.05); LA=np.linalg.norm(h.cab[h.hue.index('wrist.L')]-h.cab[h.hue.index('lowerarm01.L')]); P=.046
    puno=.0012+.0022*np.exp(-((s-.013)/.003)**2)+.0016*np.exp(-((s-P+.003)/.003)**2); vuelo=.0015+.0065*ss(s,P,P+.022)*(1-.5*ss(s,.12,.30))
    fr=.0030*np.cos(a*9+1.2*np.sin(a*2))*ss(s,P,P+.010)*np.exp(-np.maximum(s-P,0)/.045)
    f=s+.016*np.sin(a+1.1)+.009*np.sin(a*2+s*31)+.004*np.sin(a*3-s*50); on=(.5+.5*np.sin(f*2*np.pi/.031))**2.4; mo=.35+.65*(.5+.5*np.sin(a+s*43+.8)); co=1+.7*np.exp(-((s-LA)/.05)**2)
    cr=.0085*on*mo*co*ss(s,P+.012,P+.055); d=np.where(s<P,puno,vuelo+fr+cr)*br; g=o.vertex_groups.new(name='manga'); esc=.04
    for i in np.where(d>1e-5)[0]: g.add([int(i)],float(np.clip(d[i]/esc,0,1)),'REPLACE')
    k=o.modifiers.new('manga','DISPLACE'); k.vertex_group='manga'; k.strength=esc*h.s; k.mid_level=0; o.modifiers.move(len(o.modifiers)-1,1)
    g=o.vertex_groups.new(name='cenir'); ce=br*(.0105*ss(s,P+.012,P-.002)+.005*ss(s,P-.002,P+.012))/.02      # quita el grosor de fábrica: el puño abraza la muñeca
    for i in np.where(ce>1e-4)[0]: g.add([int(i)],float(np.clip(ce[i],0,1)),'REPLACE')
    k=o.modifiers.new('cenir','DISPLACE'); k.vertex_group='cenir'; k.strength=-.02*h.s; k.mid_level=0; o.modifiers.move(len(o.modifiers)-1,2)
    at=o.data.attributes.new('tela','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.c_[s*42+np.sin(a+1)*.7,np.cos(a)*.9,np.sin(a)*.9].astype(np.float32).ravel()); at=o.data.attributes.new('br','FLOAT','POINT'); at.data.foreach_set('value',(br*ss(s,P-.004,P+.006)).astype(np.float32))
    N,L=nl(o.data.materials[0]); Pr=[k for k in N if k.type=='BSDF_PRINCIPLED'][0]; n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=3; n.inputs['Distortion'].default_value=.6; L.new(at_(N,'tela','Vector'),n.inputs['Vector']); b=N.new('ShaderNodeBump'); L.new(at_(N,'br'),b.inputs['Strength']); b.inputs['Distance'].default_value=.007*h.s; L.new(n.outputs[0],b.inputs['Height']); L.new(Pr.inputs['Normal'].links[0].from_socket,b.inputs['Normal']); L.new(b.outputs[0],Pr.inputs['Normal'])      # arrugas finas de algodón
def piel_mano(h):
    """Mano de piel: nudillos y yemas más rojos, moteado, poro grueso y rayas de flexión en las articulaciones."""
    o,us=h.partes[0]; q=h.v0[us]; s,_=a_muneca(h,q); ma=ss(-s,-.05,.0)*(np.abs(q[:,0])>h.cab[h.hue.index('lowerarm01.L')][0]); at=o.data.attributes['Col'].data; c=np.empty(len(us)*4,np.float32); at.foreach_get('color',c); c=c.reshape(-1,4); r=np.zeros(len(us)); art=[]
    for l in ('.L','.R'):
        for d in (2,3,4,5):
            for k,w in ((1,.011),(2,.008),(3,.006)):
                j=h.hue.index(f'finger{d}-{k}{l}'); p=h.cab[j]; r=np.maximum(r,np.exp(-(np.linalg.norm(q-p,axis=1)/(w*1.25))**2)); e=h.cola[j]-p
                if l=='.L' and k>1: art.append((p,e/np.linalg.norm(e)))
            p=h.cola[h.hue.index(f'finger{d}-3{l}')]; r=np.maximum(r,.7*np.exp(-(np.linalg.norm(q-p,axis=1)/.011)**2))
    c[:,:3]*=1+(r*ma)[:,None]*np.array([.0,-.42,-.42]); at.foreach_set('color',c.ravel()); m=o.data.attributes.new('mano','FLOAT','POINT'); m.data.foreach_set('value',ma.astype(np.float32))
    N,L=nl(o.data.materials[0]); P=[k for k in N if k.type=='BSDF_PRINCIPLED'][0]; po=at_(N,'pos0','Vector'); mk=at_(N,'mano')
    def op(t,a,b=None):
        n=N.new('ShaderNodeMath'); n.operation=t
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    def ru(e,d=4,t='ShaderNodeTexNoise'):
        n=N.new(t); n.inputs['Scale'].default_value=e; L.new(po,n.inputs['Vector'])
        if t.endswith('Noise'): n.inputs['Detail'].default_value=d
        return n.outputs[0]
    ray=None
    for p,e in art:      # rayas de flexión
        v=N.new('ShaderNodeVectorMath'); v.operation='SUBTRACT'; L.new(po,v.inputs[0]); v.inputs[1].default_value=tuple(p); dt=N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L.new(v.outputs[0],dt.inputs[0]); dt.inputs[1].default_value=tuple(e); le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(v.outputs[0],le.inputs[0])
        y=op('MULTIPLY',op('COSINE',op('MULTIPLY',dt.outputs['Value'],2*math.pi/.0030)),op('MULTIPLY',rango(N,L,op('ABSOLUTE',dt.outputs['Value']),.002,.0055,1,0),rango(N,L,le.outputs['Value'],.010,.015,1,0))); ray=y if ray is None else op('ADD',ray,y)
    ba=P.inputs['Base Color'].links[0].from_socket; tono=op('ADD',rango(N,L,ru(110,6),.36,.64,.62,1.12),op('MULTIPLY',ray,-.22)); tono=op('ADD',1,op('MULTIPLY',mk,op('SUBTRACT',tono,1))); v=N.new('ShaderNodeVectorMath'); v.operation='SCALE'; L.new(ba,v.inputs[0]); L.new(tono,v.inputs['Scale']); L.new(v.outputs[0],P.inputs['Base Color'])
    pr=P.inputs['Normal'].links[0].from_socket
    for al,f,di in ((ru(420,0,'ShaderNodeTexVoronoi'),.7,.0012),(ru(130,6),.65,.0035),(op('MULTIPLY',ray,-1),.8,.0012)):
        b=N.new('ShaderNodeBump'); L.new(op('MULTIPLY',mk,f),b.inputs['Strength']); b.inputs['Distance'].default_value=di*h.s; L.new(al,b.inputs['Height']); L.new(pr,b.inputs['Normal']); pr=b.outputs[0]
    L.new(pr,P.inputs['Normal']); L.new(pr,P.inputs['Coat Normal']); ro=P.inputs['Roughness'].links[0].from_socket; L.new(op('ADD',ro,op('MULTIPLY',mk,.12)),P.inputs['Roughness'])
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
    p=h.v0; q=p-h.cab[h.hue.index('head')]; ca=(np.arange(len(p))<13380); bz=p[humano._datos()['m_labios']>.5][:,2].mean()-h.cab[h.hue.index('head')][2]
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
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.12),bump=((60,.18,'n'),(22,.12,'n')),rough=.30,coat=.55),attrs={'Col':np.clip(c,0,1)}),v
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
def lampara(c,esc=1.):
    c=V(*c); v,f=giro([(.10,.42),(.16,.40),(.50,.02),(.515,0),(.50,0),(.15,.37)]); o=mesh('lampara',v*esc,f,mat('tulipa',(.55,.025,.012),rough=.3,coat=.6,rim=((1,.12,.05),.5,2),emit=lambda N,L,c:(.35,(.9,.05,.02)))); o.location=c; bolas('bombilla',[(*c+V(0,0,.05*esc),.13*esc)],mat('bomb',(1,.8,.6),emit=lambda N,L,c:(9,(1,.70,.45))),3); mesh('cable',*tube([c+V(0,0,.4*esc),c+V(0,0,6)],.012,8),mat('cable',(.05,.008,.005)))
def cilla():
    """La protagonista, igual que en las demás escenas."""
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); q=[a for a in h.mpelo.node_tree.nodes if a.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28; pliegues(h); piel_mano(h); return h
def el():
    h=Amigo(genero=1,edad=.42,peso=.15,musculo=.35,rasgos=(.35,.35,.30),tono='moreno',pelo='corto',color_pelo=(.016,.010,.007),iris=(.07,.03,.012),ropa=(.17,.17,.175),centro='head',escala=S); tejido(h); return h
# ---------- la escena. Ella mira hacia -Y; la cámara está a su izquierda, casi de perfil
A_=math.radians(74); VD=V(-math.sin(A_),math.cos(A_),0); RD=V(math.cos(A_),math.sin(A_),0); CA=V(0,-1,0)      # hacia dentro / derecha del cuadro / hacia dónde mira ella
HA=-RD*.62+VD*.29+V(0,0,.09); FA=RD*.90-VD*.42; GI=math.atan2(FA[0],-FA[1])                                  # cabeza del amigo y su giro
T0,T1,TB=.12,.58,.66                                                                                          # suelta / llega a la boca / muerde
def construir():
    reset(**R); world((.20,.020,.012),.6); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=12; g=np.random.default_rng(5); ls=lambda a,b,c: V(0,0,c)+RD*a+VD*b; ang=math.atan2(RD[1],RD[0])
    # --- sala
    m,N,L,o=nuevo('pared'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],.5,7),x.inputs[0]); x.inputs[6].default_value=(.60,.034,.016,1); x.inputs[7].default_value=(.13,.007,.005,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0]); pa=mesh('pared',[(-16,0,-9),(16,0,-9),(16,0,14),(-16,0,14)],[(0,1,2,3)],m); pa.location=ls(-1.0,8,.6); pa.rotation_euler=(0,0,ang)
    for k in range(16):
        c=((1,.42,.22),(1,.66,.44),(1,.20,.12))[k%3]; bolas('luz',[(*ls(g.uniform(-4.5,2.6),7.6,g.uniform(-.6,3.4)),g.uniform(.07,.17))],mat('luz',c,emit=lambda N,L,q,c=c:(1.9,c)),3)
    lampara(ls(.35,4.2,1.75),1.05)
    tel=mat('mantel',(.50,.020,.012),var=(1.1,.12),bump=((95,.25,'v'),(240,.2,'n')),rough=.85,spec=.2); X,Y=np.meshgrid(np.linspace(-9,-.55,170),np.linspace(-2.6,.62,120),indexing='ij'); a=np.maximum(np.maximum(X+.67,0),np.maximum(Y-.50,0))/.12; zt=-.40*S; q=mesh('mantel',*malla(X,Y,zt+.010*np.sin(X*2.3+np.sin(Y*1.4))-.10*np.clip(a,0,1)**2),tel); q.rotation_euler=(0,0,ang)
    K_,Y=np.meshgrid(np.linspace(0,1,13),np.linspace(-2.6,.62,200),indexing='ij'); q=mesh('caida',*malla(-.55+K_*(.05*np.sin(Y*7+1)+.03*np.sin(Y*17)),Y,zt-.10-1.7*K_),tel); q.rotation_euler=(0,0,ang)
    # --- luces: una lateral dura y cálida, contraluz y relleno
    area(ls(-2.6,-3.0,1.5),ls(-.3,0,-.2),.45,215,(1,.74,.48)); area(ls(1.6,2.4,2.0),ls(.2,0,.2),.9,300,(1,.48,.28)); area(ls(1.2,-4.0,1.0),ls(-.2,0,-.2),2.2,95,(1,.76,.60)); area(ls(-4.0,3.4,2.4),ls(-2.3,1.3,.1),.9,210,(1,.55,.34)); area(ls(-1.4,.0,2.9),ls(-2.2,1.2,-.1),.8,60,(1,.72,.50))
    # --- personas
    h=cilla(); br=Brazo(h,'.L'); formas(h); pe=Coleta(h); am=el(); ba=Brazo(am,'.R',1.10); bo,barb=barba(am); Rz=np.array(Matrix.Rotation(GI,3,'Z')); loc=lambda p: Rz.T@(V(*p)-HA)
    for o in [a for a,_ in am.partes]+am.ojos+[am.pelo,bo]: o.location=HA*S; o.rotation_euler=(0,0,GI)
    for o,_ in h.partes:
        if o.name.startswith('dientes'): o.location=(CA*.0075+V(0,0,-.0060 if o.name.startswith('dientes_a') else .0035))*S; o.data.materials[0]=mat('esmalte',(.80,.74,.62),rough=.18,coat=.7,emit=lambda N,L,c:(.30,(1,.86,.68)))
    # --- porción
    piz,v=pizza(); ES=.185/1.30*S; q=ss(v[:,1],-.74,-.2); v=v.copy(); v[:,2]=v[:,2]*(.55+.45*q)-.05*(1-q)**2; setv(piz,v); piz.scale=(ES,)*3; CO,PU=.44*ES/S,-.735*ES/S; DEN=.024; YB=(PU+DEN-.009)*S/ES       # YB: por dónde se clavan los incisivos
    pH=Pinza(br,{1:(.004,.017,.012),2:(.016,-.017,.016),3:(.020,-.018,-.004),4:(.014,-.018,-.024),5:(.000,-.016,-.042)},(-.122,-.030,-.010),(-.028,.020,.022),(-.064,.006,.034))
    pE=Pinza(ba,{1:(.006,.019,.006),2:(.014,-.017,.006),3:(.020,-.050,-.022),4:(.004,-.050,-.046),5:(-.016,-.044,-.068)},(-.128,-.040,-.008),(-.026,.022,.016),(-.062,.004,.030))
    pA=Pinza(ba,{1:(-.030,.012,.078),2:(.040,-.024,.046),3:(.052,-.030,.008),4:(.040,-.028,-.032),5:(.010,-.018,-.070)},(-.128,-.040,-.008),(-.052,.004,.056),(-.080,-.008,.034))      # mano abierta: cinco dedos separados
    bh={'spine03':eu(16,0,0),'spine01':eu(6,0,0),'neck01':eu(8,0,0),'head':eu(-20,0,0)}; bam={'spine03':eu(8,0,0),'head':eu(-6,0,0),'clavicle.R':eu(0,0,10)}
    h.poner(br.cadena(bh)[0],{'mouth-open':1.12}); BO=h.punto('boca')/S
    # --- servilleta de tela por los aires, en el hueco entre los dos
    ser=mat('servilleta',(.70,.58,.44),bump=((130,.25,'n'),),rough=.9,sss=.1); U,W_=np.meshgrid(np.linspace(-1,1,60),np.linspace(-1,1,60),indexing='ij'); sv=mesh('servilleta',*malla(U,W_,0*U),ser); w=sv.modifiers.new('g','SOLIDIFY'); w.thickness=.012; w.offset=0
    # --- migas tostadas
    iv,fi=ico(2); mm=mat('miga',(.50,.20,.055),var=(6,.45),bump=((9,.6,'n'),),rough=.6,coat=.2); mb=mat('miga2',(.22,.07,.02),var=(6,.4),bump=((9,.6,'n'),),rough=.6); tipos=[mesh('miga',iv*(1+.28*np.sin(iv[:,[1,2,0]]*3.1+k*2)+.15*np.sin(iv[:,[2,0,1]]*7+k))*V(1,.75,.6),fi,(mm,mb)[k%2]) for k in range(4)]
    for o in tipos: o.location=(0,0,-999)
    NM=110; mig=[inst(tipos[k%4].data,(0,0,-999)) for k in range(NM)]; vm=[];
    for k in range(NM): a=g.uniform(-1.3,1.3); b=g.uniform(-.5,1.1); s=g.uniform(.25,1.25); vm.append((-VD*math.cos(a)*math.cos(b)*1.15-RD*abs(math.sin(a))*.8-RD*.35+V(0,0,math.sin(b)*.95+.10))*s)
    rm=g.uniform(.0014,.0046,NM)*g.uniform(.6,1.3,NM); gi=g.uniform(-14,14,(NM,3)); ini=g.uniform(-1,1,(NM,3)); ret=g.uniform(0,.05,NM)
    def cabeza(t): return RD*(.085*(1-float(ss(t,.10,.60))))+V(0,0,-.012*math.sin(math.pi*float(ss(t,.62,1.0))))+CA*.010*math.sin(math.pi*float(ss(t,.60,.80)))
    def porcion_en(t):
        """Centro y ejes: sale de la mano de él, traza un arco y acaba con la punta entre los dientes."""
        k=float(np.clip((t-T0)/(T1-T0),0,1)); k=1-(1-k)**1.7*(1+.2*k); tir=math.sin(min(t,T0)/T0*math.pi*2)*.004 if t<T0 else 0; fin=BO-V(0,0,.0175)+CA*(-PU-DEN)
        C=fin+CA*.135*(1-k)+V(0,0,-.012*(1-k)+.030*math.sin(math.pi*k))-CA*tir+(cabeza(t)-cabeza(T1))*float(ss(t,T1-.05,T1)); ro=math.radians(-24-10*math.sin(math.pi*k)); pi=math.radians(-3+13*math.sin(math.pi*k)-4*float(ss(t,TB,TB+.1)))
        ZZ=V(0,0,1)*math.cos(ro)+VD*math.sin(ro); ZZ-=CA*(ZZ@CA); ZZ/=np.linalg.norm(ZZ); return C,np.stack([np.cross(CA,ZZ),CA,ZZ],1)@np.array(Matrix.Rotation(pi,3,'X')),k
    C0,M0,_=porcion_en(0); ld=1 if (M0@V(1,0,0))@VD>0 else -1; C1,M1,_=porcion_en(T1); BOR=V(ld*.022,CO+.014,.105*ES/S); P0=C0+M0@BOR; P1=C1+M1@BOR-RD*.115+VD*.01+V(0,0,.012)      # pinza al empezar / hueco donde queda la mano vacía
    def mover(t,u,toma):
        C,M,k=porcion_en(t); W=lambda p: C+M@V(*p); hd=cabeza(t); mor=float(ss(t,T1+.01,TB+.02)); d=ss(np.abs(v[:,1]-YB),.075,.0)*mor
        # los incisivos hunden queso y masa; el labio de la mordida se abomba un poco
        q=v.copy(); me=.055; q[:,2]=me+(q[:,2]-me)*(1-.62*d)+.020*mor*np.exp(-((v[:,1]-YB-.12)/.05)**2)*(v[:,2]>.06); setv(piz,q); piz.location=C*S; piz.rotation_euler=Matrix(M.tolist()).to_euler()
        # --- ella: abre, se lanza y cierra la mandíbula
        ab=.55+.60*float(ss(t,.02,.34))-.72*mor; ge={'mouth-open':ab,'ense':1.2,'eyebrows-left-down':.75,'eyebrows-right-down':.75,'eye-left-opened-up':.35,'eye-right-opened-up':.35,'nose-compression':.35*mor}
        PH=W((-ld*.056,CO-.010,.10*ES/S))-hd; FF=VD*.80-CA*.35+V(0,0,.42); NN=-CA*.80-V(0,0,.62); lo_,_=br.resuelve(bh,PH+pH.muneca(FF,NN),FF,NN,V(.24,-.12,-.40)); ps,_,_=br.cadena({**lo_,**pH.d}); ps['upperarm01.R']=(-8,-42,0); ps['lowerarm01.R']=(-40,0,0)
        h.poner(ps,ge,mirada=tuple((-RD*.70+VD*.0+V(0,0,.05))*S),mover=tuple(hd)); pe.poner(.055*float(ss(t,.12,.45))*(1-.5*float(ss(t,.7,1.))))
        # --- él: la pinza aguanta el primer tirón, resbala y se queda vacía
        re=float(ss(t,T0-.03,T0+.12)); at=float(ss(t,T0+.10,.60)); gr=float(ss(t,T0,.44)); PP=P0*(1-at)+P1*at; FF=RD*.93-VD*.10*(1-gr)+V(0,0,.10+.12*gr); rl=math.radians(100)*gr; NN=-V(0,0,1)*math.cos(rl)+VD*math.sin(rl)-VD*.25*(1-gr); F_,N_=Rz.T@FF,Rz.T@NN
        lo_,_=ba.resuelve(bam,loc(PP)+pE.muneca(F_,N_),F_,N_,loc(HA+RD*(.02+.05*at)-VD*.26-V(0,0,.50))); ps,_,_=ba.cadena({**lo_,**entre(pE.d,pA.d,re)}); ps['upperarm01.L']=(-4,54,0); ps['lowerarm01.L']=(-18,0,0)
        gs={'eyebrows-left-up':.3+.7*at,'eyebrows-right-up':.3+.7*at,'eye-left-opened-up':.9*at,'eye-right-opened-up':.9*at,'mouth-open':.42*at,'eyebrows-left-inner-up':.5*at,'eyebrows-right-inner-up':.5*at}; am.poner(ps,gs,mirada=tuple(loc(BO+V(0,0,.03))*S)); barb(gs)
        # --- servilleta: gira despacio y ondula
        fa=t*3.4; b=.070*S; pu=.10*np.sin(U*3.2+W_*1.4+fa*1.3)+.14*np.sin(W_*2.6-U*1.1-fa)+.05*np.sin(U*6.5-W_*2.5+fa*2)*(.4+.6*np.abs(U)); cu=.42*(U**2)-.30*(W_*U); P_=np.stack([U*(1-.16*W_**2),W_*(1-.20*U**2),pu+cu],-1).reshape(-1,3)*b; setv(sv,P_); sv.location=ls(-.235,.13,.205+.05*t-.10*t*t)*S; sv.rotation_euler=(1.05+.9*t,.35-.5*t,ang+.6+.8*t)
        # --- migas: saltan en el instante de la mordida, hacia la lente
        bp=BO+hd+CA*.004-VD*.012-V(0,0,.010)
        for i,o in enumerate(mig):
            e=t-TB-ret[i]
            if e<=0: o.location=(0,0,-999); continue
            o.location=(bp+vm[i]*(.62*(1-math.exp(-e*2.6))/1.0)-V(0,0,1.1)*e*e*.55)*S; o.rotation_euler=tuple(ini[i]*3+gi[i]*e); o.scale=(float(rm[i]*S),)*3
    c0,m0=ls(-.365,-1.22,.10),ls(-.355,0,-.050); c1,m1=ls(-.285,-1.10,.050),ls(-.275,0,-.060)
    return mover,{'t1':vista(tuple(c0*S),tuple(m0*S),tuple(c1*S),tuple(m1*S),foco=tuple(ls(-.24,-.02,-.03)*S),foco2=tuple(ls(-.10,-.02,-.03)*S),lente=35,f=1.6)}
