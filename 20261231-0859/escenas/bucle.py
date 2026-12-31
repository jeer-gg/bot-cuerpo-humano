from lib import *
from humano import *
import lib, humano
from mathutils import Euler, Matrix
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot, Slerp
# La mesa del principio, un minuto después. TM = segundo en que la escena alcanza el fotograma 0 de mesa.py: el último cuadro enlaza con el primero.
S=5.0; TM=3.583
CR=(.125,.032,.013)         # castaño rojizo oscuro
class Mujer(Humano):
    def _cuero(self,q,cen,tapa):      # línea del pelo recogido: sien, patilla y nuca
        r=q-self.cab[self.hue.index('head')]; y,z=r[:,1],r[:,2]
        l=np.interp(y,[-.085,-.070,-.057,-.045,-.031,-.012,.012,.030,.10],[.112,.100,.080,.050,.024,.014,.004,-.022,-.034])+.0018*np.sin(y*520)+.0015*np.sin(z*410)
        return ss(z-l,-.003,.006)

# ---------- la mujer: coleta alta, flequillo recto (igual que en la mesa del principio)
def melena(h,color=CR,n_c=11000,n_f=3400,n_k=5200):
    g=np.random.default_rng(11); H0=h.cab[h.hue.index('head')]; fp=np.asarray(h_d()['f_piel']).astype(int); p=h.v0
    cen=H0+V(0,.005,.055); cab=p[:13380]; cab=cab[(cab[:,2]>H0[2]-.045)&(np.linalg.norm(cab-cen,axis=1)<.16)]
    orej=h_d()['m_orejas'][:13380]; q=p[:13380]; ok=(q[:,2]>H0[2]-.045)&(np.linalg.norm(q-cen,axis=1)<.16)&(orej<.1); cab=q[ok]
    dirs=cab-cen; rr=np.linalg.norm(dirs,axis=1); arb=cKDTree(dirs/rr[:,None])
    def radio(u):
        d,i=arb.query(u,k=12); w=np.exp(-(d/.09)**2)+1e-9; return (rr[i]*w).sum(-1)/w.sum(-1)
    c=p[fp].mean(1); w=(h._cuero(c,np.mean(h.ojo,0),None)>.3)&(orej_m(fp)<.1)&(c[:,2]>H0[2]-.03)
    r,n=h._muestrear(fp,w.astype(float)+1e-12,n_c,g)
    lazo=H0+V(0,.066,.140); K=12; t=np.linspace(0,1,K)
    u0=r-cen; u0/=np.linalg.norm(u0,axis=1)[:,None]; u1=(lazo-cen)/np.linalg.norm(lazo-cen); om=np.arccos(np.clip(u0@u1,-1,1))[:,None]
    P=[]; alto=.0035+.0075*g.random(n_c)**1.3
    for k,s in enumerate(t):
        u=(np.sin((1-s)*om)*u0+np.sin(s*om)*u1)/np.sin(om+1e-6); u/=np.linalg.norm(u,axis=1)[:,None]
        P.append(cen+u*(radio(u)+alto*min(1,.35+k/3)+.006*ss(s,.75,1))[:,None])
    A=np.stack(P,1); A[:,-1]=lazo+(A[:,-1]-lazo)*.6
    x=g.uniform(-.066,.066,n_f); corte=H0[2]+.068-3.2*np.clip(np.abs(x)-.036,0,1)**1.6+g.normal(0,.0012,n_f); B=[]
    e0=g.uniform(.95,1.25,n_f)+.0*x; K2=12; vol=.004+.010*g.random(n_f)
    for k,s in enumerate(np.linspace(0,1,K2)):
        zt=(H0[2]+.150)*(1-s**1.15)+corte*s**1.15
        e=np.arcsin(np.clip((zt-cen[2])/.112,-.6,.97)); az=np.clip(x/.090,-.75,.75)*(.55+.45*s)
        u=np.stack([np.sin(az)*np.cos(e)*1.0,-np.cos(az)*np.cos(e),np.sin(e)],-1); q_=cen+u*(radio(u)+vol*(.30+.8*math.sin(math.pi*min(1,s*.95+.08))))[:,None]
        q_[:,2]=q_[:,2]*(1-s)+corte*s; B.append(q_)
    B=np.stack(B,1)
    eje=curve(np.array([(0,.064,.138),(0,.078,.168),(0,.106,.180),(0,.135,.146),(0,.146,.070),(0,.142,-.010),(0,.134,-.085)])+H0,26)
    rad=np.interp(np.linspace(0,1,26),[0,.08,.3,.6,.85,1],[.010,.013,.026,.030,.022,.008]); T=np.gradient(eje,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
    N1=np.cross(T,[1.,0,0]); a=g.uniform(0,2*np.pi,n_k); b=np.sqrt(g.random(n_k)); fin=g.uniform(.80,1.0,n_k); C=[]
    for k in range(26):
        s=k/25*fin; i=s*25; i0=np.minimum(i.astype(int),24); f=(i-i0)[:,None]; e=eje[i0]*(1-f)+eje[i0+1]*f; q1=N1[i0]*(1-f)+N1[i0+1]*f; ra=(rad[i0]*(1-f[:,0])+rad[i0+1]*f[:,0])*b
        tw=a+.9*s+.12*np.sin(s*9+a*3); C.append(e+(ra*np.cos(tw))[:,None]*V(1,0,0)+(ra*np.sin(tw))[:,None]*q1+(.0025*np.sin(s*16+a*5)*s)[:,None]*V(1,.4,0))
    C=np.stack(C,1); piezas=[]; tonos=[]; g2=np.random.default_rng(77); raiz=[]; umb=[]
    def hebras(P,gr):
        m,nn=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.31,.2,.9]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
        af=(gr*(1-.6*np.linspace(0,1,nn)**4))[None,:,None,None]; v=P[:,:,None]+af*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
        b=(np.arange(m)[:,None,None]*nn+np.arange(nn-1)[None,:,None])*3; j=np.arange(3)[None,None]
        piezas.append((v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)))
        tonos.append(np.repeat(np.array(color)*g.uniform(.55,1.9,(m,1)),nn*3,0)); raiz.append(np.repeat(P[:,0],nn*3,0)); umb.append(np.repeat(g2.uniform(.02,.98,m),nn*3))
    hebras(A,.00042); hebras(B,.00036); hebras(C,.00042)
    n0=(2*330+2*270)*15; f0=np.array([q.vertices[:] for q in h.pelo.data.polygons[:(2*330+2*270)*12]]); viejo=h.pelo; h.vpelo0=h.vpelo[:n0]
    c0=np.tile(np.array(color)*.75,(n0,1)); v,f=join([(h.vpelo[:n0],f0)]+piezas); h.vpelo=v; h.pelo=mesh('pelo',v*S,f,h.mpelo,attrs={'Col':np.concatenate([c0]+tonos)}); bpy.data.objects.remove(viejo)
    h.entero=v.copy(); h.raiz=np.concatenate([v[:n0]]+raiz); h.umb=np.concatenate([np.full(n0,9.)]+umb)       # para deshacer el pelo hebra a hebra
    to=[]
    for a in np.linspace(0,2*np.pi,24,endpoint=False): to.append(eje[1]*.6+eje[0]*.4+.0125*(math.cos(a)*V(1,0,0)+math.sin(a)*N1[0]))
    to=np.array(to+to[:2]); return tube(to,.0042,10)
def h_d(): return humano._datos()
def orej_m(fp): return h_d()['m_orejas'][fp].mean(1)
def pega(h,o,v):            # sigue a la cabeza
    i=h.hue.index('head'); setv(o,(v@h.R[i].T+h.t[i]+h.des)*h.s)
def garganta(h,k,sube):
    p=h.v0; q=p-h.cab[h.hue.index('head')]; z0=-.108+sube; m=np.exp(-((q[:,2]-z0)/.011)**2-(q[:,0]/.016)**2)*(q[:,1]<.0)*(np.arange(len(p))<13380)
    d=np.zeros_like(p); d[:,1]=-.0085*k*m; d[:,2]=.004*k*m; h.x['traga']=d.astype(np.float32)

# ---------- cinemática
def aeuler(M): return tuple(math.degrees(x) for x in Matrix(M.tolist()).to_euler('YXZ'))
class Brazo:
    def __init__(b,h,lado='.R',largo=1.27):
        b.h=h; b.l=lado; H=h.hue; ix=H.index; b.ix=ix
        arm=[k+lado for k in ('upperarm01','upperarm02','lowerarm01','lowerarm02')]; man=[i for i,n in enumerate(H) if n.endswith(lado) and ('finger' in n or 'metacarpal' in n or 'wrist' in n)]
        o=h.cab[ix('upperarm01'+lado)].copy(); ej=h.cab[ix('wrist'+lado)]-o; dw=ej*(largo-1); wa=np.zeros(len(h.v0)); wm=wa.copy()
        for k in range(h.wi.shape[1]): wa+=h.w[:,k]*np.isin(h.wi[:,k],[ix(n) for n in arm]); wm+=h.w[:,k]*np.isin(h.wi[:,k],man)
        h.v0+=wa[:,None]*(h.v0-o)*(largo-1)+wm[:,None]*dw
        for X in (h.cab,h.cola):
            for n in arm: X[ix(n)]+=(X[ix(n)]-o)*(largo-1)
            for i in man: X[i]+=dw
        w=h.cab[ix('wrist'+lado)]; c=lambda n: h.cab[ix(n+lado)]
        b.f0=c('finger3-1')-w; b.f0/=np.linalg.norm(b.f0); n=np.cross(c('finger2-1')-w,c('finger5-1')-w)*(1 if lado=='.R' else -1); n/=np.linalg.norm(n); b.n0=n-b.f0*(n@b.f0); b.n0/=np.linalg.norm(b.n0)
        b.M0=np.stack([b.f0,b.n0,np.cross(b.f0,b.n0)],1); b.x=np.zeros(9)
    def cadena(b,loc):
        h=b.h; R={}; t={}; pose={}
        for i,n in enumerate(h.hue):
            pa=h.pad[i]; A,q=(R[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3))
            if n in loc: Rn=A@loc[n]; pose[n]=aeuler(Rn@A.T)
            else: Rn=A
            R[i]=Rn; t[i]=A@h.cab[i]+q-Rn@h.cab[i]
        return pose,R,t
    def resuelve(b,base,muneca,F,N,codo=None,x0=None):
        h=b.h; l=b.l; ix=b.ix; _,R0,t0=b.cadena(base); ch=h.hue.index('head'); des=-(R0[ch]@h.cab[ch]+t0[ch]); F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N)
        M=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; iu,il,iw=(ix(k+l) for k in ('upperarm01','lowerarm01','wrist')); tA=t0[h.pad[iu]]; cu,cl,cw=h.cab[iu],h.cab[il],h.cab[iw]; A=R0[h.pad[iu]]
        hom=A@cu+tA+des
        def fk(x):
            U=A@Rot.from_rotvec(x[:3]).as_matrix(); L=U@Rot.from_rotvec(x[3:6]).as_matrix(); W=L@Rot.from_rotvec(x[6:9]).as_matrix(); e=hom+U@(cl-cu); w=e+L@(cw-cl); return e,w,W
        def err(x):
            e,w,W=fk(x); r=[(w-muneca)*1500,((W-M)*25).ravel(),x*[.12,.12,.12,.10,.25,.25,.35,.35,.35]]
            if codo is not None: r.append((e-codo)*9)
            return np.concatenate(r)
        x=least_squares(err,b.x if x0 is None else x0,max_nfev=60).x; return {**base,'upperarm01'+l:Rot.from_rotvec(x[:3]).as_matrix(),'lowerarm01'+l:Rot.from_rotvec(x[3:6]).as_matrix(),'wrist'+l:Rot.from_rotvec(x[6:9]).as_matrix()},x,fk(x)
    def dedos(b,ang):
        h=b.h; l=b.l; out={}
        for d,(a1,a2,a3,sep) in ang.items():
            c=[h.cab[b.ix(f'finger{d}-{k}{l}')] for k in (1,2,3)]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej)
            for k,a in enumerate((a1,a2,a3)):
                M=Rot.from_rotvec(ej*math.radians(a)).as_matrix()
                if k==0: M=Rot.from_rotvec(b.n0*math.radians(sep)).as_matrix()@M
                out[f'finger{d}-{k+1}{l}']=M
        return out
def agarre(b,mu,F,N,metas,codo1):
    h=b.h; F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); W=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; w=h.cab[b.ix('wrist'+b.l)]
    rep=lambda p: w+W.T@(np.array(p,float)-np.array(mu,float)); out={}; r_=lambda v: Rot.from_rotvec(v).as_matrix()
    for d,m in metas.items():
        c=[h.cab[b.ix(f'finger{d}-{k}{b.l}')] for k in (1,2,3)]+[h.cola[b.ix(f'finger{d}-3{b.l}')]]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej); m=rep(m)
        if d==1:
            ms=lambda x:(r_(x[:3]),r_(x[3:6]),r_(x[6:9])); x0=np.zeros(9); pes=np.r_[[.004]*3,[.012]*6]
        else:
            ms=lambda x:(r_(b.n0*x[2])@r_(ej*x[0]),r_(ej*x[1]),r_(ej*x[1]*.55)); x0=np.array([.6,.6,0.]); pes=np.array([.002,.002,.012])
        def fk(x):
            A,B,C=ms(x); p1=c[0]+A@(c[1]-c[0]); p2=p1+A@B@(c[2]-c[1]); return p1,p2,p2+A@B@C@(c[3]-c[2])
        def err(x):
            p1,p2,p3=fk(x); e=[p3-m,x*pes]
            if d==1: e+= [(p2-rep(codo1))*1.0,(p1-rep((-.040,-.046,.010)))*.5]
            return np.concatenate(e)
        x=least_squares(err,x0,max_nfev=200).x
        for k,M in enumerate(ms(x)): out[f'finger{d}-{k+1}{b.l}']=M
    return out

# ---------- pizza: masa, salsa y queso, ejes: +Y hacia la punta, origen en el centro del borde
LP,WP=.90,.35
def doblar(v,k=1.):
    y=np.clip(v[:,1]/LP,0,1.1); v=v.copy(); v[:,2]-=k*.10*y**2.2; v[:,2]+=k*.10*(np.abs(v[:,0])/WP)**2*(1-ss(y,.0,.35)*.3); return v
def porcion():
    h=.0085 if not Q else .012; lo=V(-.46,-.14,-.12); P=grid(lo,(.46,LP+.10,.19),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; n1=noise3(X.shape,.045/h,1); n2=noise3(X.shape,.018/h,2); n3=noise3(X.shape[:2],.05/h,5)[...,None]
    n4=noise3(X.shape[:2],.028/h,9)[...,None]
    al=math.atan2(WP,LP); lat=(np.abs(X)-WP*(1-Y/LP))*math.cos(al)
    def losa(e,z0,z1,r):
        d=np.maximum(lat-e,Y-(LP-.05)); d=-smin(-d,Y+.03,.03); q=np.maximum(z0-Z,Z-z1); return -smin(-d,-q,r)
    masa=losa(.0,-.022,.020,.022)+n1*.0035+n2*.0018
    th=np.linspace(-.352,.352,15); arco=np.stack([LP*np.sin(th),LP-LP*np.cos(th)-.012,.022+0*th],-1); d=None
    for i in range(14):
        q=cone(P,arco[i],arco[i+1],.062+.006*math.sin(i*2.1),.062+.006*math.sin((i+1)*2.1)); d=q if d is None else smin(d,q,.015)
    masa=smin(masa,d+n1*.008+n2*.003,.035); v,f=iso(masa,lo,h); V0=[v]
    tos=np.clip(.5+.55*samp(n1,v,lo,h)+.9*ss(v[:,2],.03,.085)-.1,0,1)*ss(-v[:,1],-.16,.02); quem=np.clip(samp(n1,v,lo,h)-1.05,0,1)*ss(v[:,2],.03,.07)*ss(-v[:,1],-.12,.0)
    col=V(.62,.40,.20)*(1-tos[:,None])+tos[:,None]*V(.46,.165,.040); col=col*(1-quem[:,None])+quem[:,None]*V(.06,.022,.010); col=col*(1-.45*ss(-v[:,2],.0,.03)[:,None])
    m=mat('masa',attr='Col',var=(9,.18),bump=((26,.35,'n'),(90,.25,'n')),rough=.62,spec=.3,sss=.1,sssr=(.05,.02,.01)); M=mesh('masa',doblar(v),f,m,attrs={'Col':col})
    sal=np.maximum(losa(-.006+n3*.006,.010,.036,.012)+n2*.003,.062-Y+n3*.010); v,f=iso(sal,lo,h); V0.append(v); ms_=mat('salsa',(.42,.022,.008),var=(16,.35),bump=((30,.4,'n'),),rough=.22,coat=.6,sss=.05); mesh_s=mesh('salsa',doblar(v),f,ms_)
    hue=np.maximum(n4-1.15,0)*.05*ss(LP-.12-Y,0,.15); q=losa(-.016+n3*.011,.028,.054,.022); q=np.maximum(q,.085-Y+n3*.020)+hue-n3*.005+n2*.0022
    for x0,y0,l in ((.25,.24,.045),(.165,.47,.065),(-.2,.36,.05)): q=smin(q,cone(P,(x0*.95,y0,.035),(x0*1.10,y0+.01,.02-l),.026,.017),.03)
    v,f=iso(q,lo,h); V0.append(v); t1=np.clip(samp(np.broadcast_to(n4,X.shape),v,lo,h)*.6+samp(n1,v,lo,h)*.7-.85,0,1)*ss(v[:,2],.04,.055)
    t1=np.clip(t1*1.8,0,1); fon=np.clip(samp(n1,v,lo,h)*.25+.4,0,1)[:,None]; col=V(.74,.54,.30)*(1-fon)+V(.76,.62,.42)*fon; col=col*(1-.85*t1[:,None])+.85*t1[:,None]*V(.34,.09,.02)
    mesh_q=mesh('queso',doblar(v),f,queso(),attrs={'Col':col}); return [M,mesh_s,mesh_q],V0,(m,ms_)
def queso():
    return mat('queso',(.80,.655,.44),attr='Col',var=(7,.10),bump=((11,.25,'n'),(45,.12,'n')),rough=.20,coat=.75,sss=.30,sssr=(.09,.055,.02))
def entera(mm,ms_):
    """La pizza a la que le falta una cuña: mismo radio, borde y grosor que la porción; centro en el origen, hueco hacia -Y."""
    h=.0115 if not Q else .016; lo=V(-1.04,-1.04,-.09); P=grid(lo,(1.04,1.04,.15),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; n1=noise3(X.shape,.045/h,21); n2=noise3(X.shape,.018/h,22); n3=noise3(X.shape[:2],.05/h,25)[...,None]; n4=noise3(X.shape[:2],.028/h,29)[...,None]
    r=np.hypot(X,Y); th=np.arctan2(X,-Y); hu=(math.radians(22.6)-np.abs(th)); hue=np.where(np.abs(th)<1.5,np.sin(np.clip(hu,-1.5,1.5))*r,-r)             # >0 dentro del hueco
    cor=np.abs(np.sin((th-math.pi/8)*4))/4*r; cor=np.where(np.abs(th)>.5,cor,1.)                                       # cortes entre porciones
    def losa(e,z0,z1,k,re): d=np.maximum(np.maximum(r-re,hue-e),.010-cor-e*.5); q=np.maximum(z0-Z,Z-z1); return -smin(-d,-q,k)
    masa=losa(0,-.022,.020,.022,LP)+n1*.0035+n2*.0018; bo=np.maximum(np.sqrt((r-LP+.012)**2+(Z-.022)**2)-.062,hue)+n1*.008+n2*.003; masa=smin(masa,np.maximum(bo,.008-cor),.035); out=[]
    v,f=iso(masa,lo,h); rv=np.hypot(v[:,0],v[:,1]); a=samp(n1,v,lo,h); tos=np.clip(.5+.55*a+.9*ss(v[:,2],.03,.085)-.1,0,1)*ss(rv,.74,.92); qu=np.clip(a-1.05,0,1)*ss(v[:,2],.03,.07)*ss(rv,.8,.9); col=V(.62,.40,.20)*(1-tos[:,None])+tos[:,None]*V(.46,.165,.040); col=col*(1-qu[:,None])+qu[:,None]*V(.06,.022,.010); out.append(mesh('masa_e',v,f,mm,attrs={'Col':col}))
    v,f=iso(np.maximum(losa(-.006+n3*.006,.010,.036,.012,LP-.07)+n2*.003,-1),lo,h); out.append(mesh('salsa_e',v,f,ms_))
    q=losa(-.016+n3*.011,.028,.054,.022,LP-.10+n3*.02)+np.maximum(n4-1.15,0)*.05-n3*.005+n2*.0022; v,f=iso(q,lo,h); a=samp(n1,v,lo,h); t1=np.clip((samp(np.broadcast_to(n4,X.shape),v,lo,h)*.6+a*.7-.85)*1.8,0,1)[:,None]*ss(v[:,2],.04,.055)[:,None]; fo=np.clip(a*.25+.4,0,1)[:,None]; col=(V(.74,.54,.30)*(1-fo)+V(.76,.62,.42)*fo)*(1-.85*t1)+.85*t1*V(.34,.09,.02); out.append(mesh('queso_e',v,f,queso(),attrs={'Col':col}))
    return out
def giro(ro,pi): return np.array(Matrix.Rotation(ro,3,'Y')@Matrix.Rotation(pi,3,'X'))
def vapor(o,anc,alt,sem,fuerza=.5):
    m=bpy.data.materials.new('vapor'); m.use_nodes=True; T=m.node_tree; N,L=T.nodes,T.links; N.clear(); O=N.new('ShaderNodeOutputMaterial'); X=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent'); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.90,.82,1); e.inputs[1].default_value=.85
    at=N.new('ShaderNodeAttribute'); at.attribute_name='uvw'; mp=N.new('ShaderNodeMapping'); mp.name='MP'; mp.inputs['Scale'].default_value=(1.5,.75,1); L.new(at.outputs['Vector'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.5; n.inputs['Detail'].default_value=2; n.inputs['Distortion'].default_value=.9; L.new(mp.outputs[0],n.inputs['Vector'])
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.44; r.inputs[2].default_value=.86; L.new(n.outputs[0],r.inputs[0]); a=N.new('ShaderNodeAttribute'); a.attribute_name='alfa'; mu=nodo_mat(N,L,'MULTIPLY',r.outputs[0],a.outputs['Fac']); mu=nodo_mat(N,L,'MULTIPLY',mu,fuerza)
    L.new(mu,X.inputs[0]); L.new(tr.outputs[0],X.inputs[1]); L.new(e.outputs[0],X.inputs[2]); L.new(X.outputs[0],O.inputs[0])
    k=24; a,b=np.meshgrid(np.linspace(-1,1,k),np.linspace(0,1,k),indexing='ij'); v=np.stack([0*a+.05*np.sin(b*5+sem),a*anc*(.5+.6*b)+.12*anc*np.sin(b*6+sem),b*alt],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(k-1),np.arange(k-1),indexing='ij'); F=np.stack([i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1],-1).reshape(-1,4)
    al=(np.clip(1-a**2,0,1)**1.5*ss(b,0,.18)*(1-ss(b,.45,1))).ravel(); q=mesh('vapor',v,F,m,attrs={'alfa':al,'uvw':np.stack([a.ravel()*anc*2+sem*3,b.ravel()*alt,0*a.ravel()],-1)}); q.location=o; q.visible_shadow=False; q.visible_diffuse=False; m['s']=sem; return q

# ---------- cabeza de cristal y figurita violeta (el mismo vidrio y la misma figurita del comedor del cerebro)
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def rampa(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2]); L.new(f,x.inputs[0]); return x.outputs[0]
def vidrio(N,L,op,pot,brillo,fuera=None):
    """Transparente de frente, borde lila encendido y un brillo suave."""
    M=lambda *x: nodo_mat(N,L,*x); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('POWER',lw.outputs['Facing'],pot); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(.72,.46,1,1); e.inputs[1].default_value=.95; g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.97,.94,.99,1)
    x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); d=M('SQRT',M('ADD',M('POWER',M('DIVIDE',M('ADD',x.outputs[1],.03),.43),2.),M('POWER',M('DIVIDE',M('SUBTRACT',x.outputs[2],.44),.31),2.)))
    k=M('MAXIMUM',rampa(N,L,d,.70,1.08,.10,1.),M('LESS_THAN',x.outputs[0],0.)); k=M('MULTIPLY',k,fuera) if fuera is not None else k; a=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',f,op),k),tr.outputs[0],e.outputs[0]); return mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),k),a,g.outputs[0])
def hacer_vidrio(m,masc,op=.80,pot=2.4,brillo=.10,fuera=False,solo=False):
    """Añade al material el mando RX (0 normal, 1 cristal); masc(N,L) limita dónde."""
    N,L=nodos(m); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; v=N.new('ShaderNodeValue'); v.name='RX'; v.outputs[0].default_value=0; ant=N.new('ShaderNodeBsdfTransparent').outputs[0] if solo else s0.inputs[0].links[0].from_socket
    k=nodo_mat(N,L,'MULTIPLY',v.outputs[0],masc(N,L)) if masc else v.outputs[0]; L.new(mezcla(N,L,k,ant,vidrio(N,L,op,pot,brillo,attr(N,'fuera') if fuera else None)),s0.inputs[0]); return v.outputs[0]
def cabellera(h):
    """Casco tallado, flequillo recto y coleta alta, en metros y en reposo."""
    H=h.cab[h.hue.index('head')]; hh=.0026 if not Q else .004; lo=H+V(-.10,-.13,-.12); P=grid(lo,H+V(.10,.21,.215),hh); q=P-H; X,Y,Z=q[...,0],q[...,1],q[...,2]
    p=h.v0[:13380]; o=h_d()['m_orejas'][:13380]<.1; pr=p-H; ok=o&(pr[:,2]>-.06)&(np.abs(pr[:,0])<.1); ar=cKDTree(pr[ok]); fp=h_d()['f_piel'].astype(int); nv=np.zeros_like(h.v0); a,b,c,e=(h.v0[fp[:,i]] for i in range(4)); x=np.cross(c-a,e-b)
    for i in range(4): np.add.at(nv,fp[:,i],x)
    nv=(nv/(np.linalg.norm(nv,axis=1)[:,None]+1e-9))[:13380][ok]; Pq=q.reshape(-1,3); d,i=ar.query(Pq,k=6,workers=-1); w=1/(d+.002); D=((Pq[:,None]-pr[ok][i])*nv[i]).sum(-1); D=((D*w).sum(1)/w.sum(1)).reshape(X.shape)
    lin=np.interp(Y,[-.085,-.070,-.057,-.045,-.031,-.012,.012,.030,.10],[.112,.100,.080,.050,.024,.014,.004,-.022,-.034]); az=np.arctan2(X,Z-.05)
    F=np.maximum(D-.0085-.0016*np.sin(az*34),(lin-Z)*.8); F=np.maximum(F,-(D+.02))
    fl=np.maximum(np.abs(D-.011-.0018*np.sin(X*620))-.0115,np.maximum(.061+3.2*np.clip(np.abs(X)-.036,0,1)**1.6-Z,np.maximum(np.abs(X)-.066,Y+.030))); fl=np.maximum(fl,Z-.150)
    T=cadena(q,[(0,.050,.130),(0,.078,.168),(0,.106,.180),(0,.135,.146),(0,.146,.070),(0,.142,-.010),(0,.134,-.085)],[.013,.014,.026,.034,.036,.026,.008],26); T=T-.0022*np.sin(np.arctan2(X,Y-.13)*9+Z*14)*ss(Y,.09,.12)
    g=np.hypot(np.hypot(X,(Y-.066)*.8+(Z-.152)*.6)-.015,(Z-.152)*.8-(Y-.066)*.6)-.0055; F=np.minimum(smin(smin(F,fl,.003),T,.006),g); return iso(gaussian_filter(F,.6),lo,hh)
LV,WV,PE=.30,.112,.78
def porcion_v(mordida):
    h=.0036 if not Q else .006; lo=V(-.15,-.05,-.035); P=grid(lo,V(.15,LV+.03,.065),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; n=noise3(X.shape,.013/h,1); n2=noise3(X.shape,.006/h,2); al=math.atan2(WV,LV); lat=(np.abs(X)-WV*(1-Y/LV))*math.cos(al)
    F=np.maximum(np.maximum(lat,-Y),np.abs(Z)-.009)+.0009*n; F=smin(F,cone(P,(-WV+.01,0,.006),(WV-.01,0,.006),.021,.021)+.0026*n,.012); qs=np.maximum(np.maximum(lat+.006+.003*n,.026-Y),np.abs(Z-.012-.0012*n)-.007)
    for x0,y0,l in((.084,.07,.020),(.055,.15,.028),(.028,.22,.022)): qs=smin(qs,cone(P,(x0*.95,y0,.010),(x0*1.08,y0,.004-l),.0085,.005),.010)
    G=smin(F,qs,.004)
    if mordida:
        b=ball(P,(0,LV-.012,.0),.062)
        for k in range(7): a=(k/6-.5)*2.3; b=np.minimum(b,ball(P,(.058*math.sin(a),LV-.012-.058*math.cos(a),0),.012))
        G=np.maximum(G,-b)
    v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); c=np.where((s(qs)<s(F))[:,None],V(.62,.34,.82),V(.26,.06,.38)*(1+.25*np.clip(s(n),-1,1.5))[:,None])
    if mordida: c=np.where((s(b)<.004)[:,None],V(.80,.60,.95),c)
    y=np.clip(v[:,1]/LV,0,1); v[:,2]-=.020*y**2.2; return v,f,np.clip(c,0,1)
def pliega(F,lo,h,s,amp,sem,anc=.30):
    G=gaussian_filter(F,.6); g=np.stack(np.gradient(G,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; P=np.stack(np.meshgrid(*[np.arange(k,dtype=np.float32) for k in F.shape],indexing='ij'),-1)
    n=banda(F.shape,s,h,sem); q=P-g*(F[...,None]*.95/h); n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/anc)**2); return F+amp*sur-.22*amp*np.clip(np.abs(n),0,1.4),sur
def nido():
    """Media cáscara de cerebro abierta hacia la cámara: fondo plegado y un antepecho del que asoma la figurita."""
    h=.020 if not Q else .03; lo=V(-.86,-1.06,-.86); P=grid(lo,V(.86,1.02,.76),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; F=ball(P,(0,-.02,-.02),(.70,.92,.62)); F=-smin(-F,Z+.52,.16); F,sur=pliega(F,lo,h,.050,.085,8)
    C=ball(P,(.10,-.02,.04),(.66,.80,.53)); C=-smin(-C,Z+.34,.08); C=smin(C,np.maximum(np.maximum(-.02-X,-.34-Z),(np.hypot(Y/.84,(Z-.04)/.60)-1)*.6),.04); C,s2=pliega(C,lo,h,.055,-.045,5); G=np.maximum(F,-C); v,f=iso(G,lo,h); en=samp(-C,v,lo,h)>samp(F,v,lo,h)-.004
    a=np.where(en,ss(samp(s2,v,lo,h),.15,.9),ss(samp(sur,v,lo,h),.15,.85))[:,None]; c=V(.21,.022,.27)*(1-a)+V(.030,.002,.060)*a; return v,f,c*np.where(en,.30,.8)[:,None]
SF=1.32; TBV=1.36

def construir():
    s=reset(**R); world((.10,.012,.008),.55); s.cycles.transparent_max_bounces=14
    h=Mujer(genero=0,edad=.30,rasgos=(.72,.10,.18),tono=(.40,.205,.115),pelo='rapado',color_pelo=CR,iris=(.15,.06,.02),ropa=(.66,.54,.40),centro='head',escala=S)
    lazo=melena(h); goma=mesh('goma',lazo[0]*S,lazo[1],mat('goma',(.22,.01,.01),rough=.6)); garganta(h,0,0); br=Brazo(h); bl=Brazo(h,'.L',1.0)
    # --- cabeza de cristal: la misma piel con un mando
    zn=h.cab[h.hue.index('head')][2]-.075
    def cab_(N,L): x=N.new('ShaderNodeSeparateXYZ'); L.new(attr(N,'pos0','Vector'),x.inputs[0]); return rampa(N,L,x.outputs[2],zn-.02,zn+.03)
    RX=[hacer_vidrio(h.partes[0][0].data.materials[0],cab_,fuera=True),hacer_vidrio(h.ojos[0].data.materials[0],lambda N,L: nodo_mat(N,L,'SUBTRACT',1.,attr(N,'iris')),op=.5,pot=1.4,brillo=.3)]
    for o in h.ojos: at=o.data.attributes.new('iris','FLOAT','POINT'); at.data.foreach_set('value',ss(-h.vo[:,1]/np.linalg.norm(h.vo,axis=1),.865,.885).astype(np.float32))
    mv=bpy.data.materials.new('pelo_v'); mv.use_nodes=True; RX.append(hacer_vidrio(mv,None,op=.42,pot=3.2,brillo=.10,solo=True)); mv.cycles.emission_sampling='NONE'; cv,cf=cabellera(h); casco=mesh('casco',cv*S,cf,mv); casco.visible_shadow=False
    # --- mesa
    zt=-.40*S; g=np.random.default_rng(4)
    tel=mat('mantel',(.50,.026,.014),var=(1.5,.18),rough=.85,spec=.15); T=tel.node_tree; N,L=T.nodes,T.links; P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); co=N.new('ShaderNodeTexCoord').outputs['Object']; pr=None
    for ax in ('X','Y'):
        w=N.new('ShaderNodeTexWave'); w.bands_direction=ax; w.inputs['Scale'].default_value=11; w.inputs['Distortion'].default_value=.9; w.inputs['Detail'].default_value=2; w.inputs['Detail Scale'].default_value=3; L.new(co,w.inputs[0]); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.55; b.inputs['Distance'].default_value=.02; L.new(w.outputs[1],b.inputs['Height'])
        if pr: L.new(pr,b.inputs['Normal'])
        pr=b.outputs[0]
    L.new(pr,P.inputs['Normal'])
    X,Y=np.meshgrid(np.linspace(-3.4,2.6,160),np.linspace(-6,-.62,150),indexing='ij'); ar=noise3(X.shape,9,3)*.012; Z=zt+ar*ss(np.hypot(X-.1,Y+2.1),.8,1.4); i,j=np.meshgrid(np.arange(159),np.arange(149),indexing='ij'); F=np.stack([i*150+j,(i+1)*150+j,(i+1)*150+j+1,i*150+j+1],-1).reshape(-1,4)
    bor=ss(Y,-.72,-.62); Z=Z-.10*bor**2; vt=np.stack([X,Y,Z],-1).reshape(-1,3); mesh('mantel',vt,F,tel)
    xs=np.linspace(-3.4,2.6,300); fal=[np.stack([xs,-.62+.05*k/12*np.sin(xs*7+1)+.03*np.sin(xs*17)*k/12,np.full(300,zt-.10-1.6*(k/12))],-1) for k in range(13)]; i,j=np.meshgrid(np.arange(12),np.arange(299),indexing='ij'); mesh('caida',np.concatenate(fal),np.stack([i*300+j,i*300+j+1,(i+1)*300+j+1,(i+1)*300+j],-1).reshape(-1,4),tel)
    ys=np.linspace(-6,-.64,220); fal=[np.stack([2.6+.03*np.sin(ys*9)*k/8,ys,np.interp(ys,np.linspace(-6,-.62,150),Z[-1])-1.6*(k/8)],-1) for k in range(9)]; i,j=np.meshgrid(np.arange(8),np.arange(219),indexing='ij'); mesh('caida2',np.concatenate(fal),np.stack([i*220+j,i*220+j+1,(i+1)*220+j+1,(i+1)*220+j],-1).reshape(-1,4)[:,::-1],tel)
    PC=V(.12,-2.12,zt); pe=np.array([(0,.030),(.36,.030),(.42,.045),(.47,.085),(.62,.115),(.665,.125),(.672,.115),(.62,.095),(.46,.05),(.40,.0),(0,.0)]); a=np.arange(96)*2*np.pi/96; pe=np.stack([np.interp(np.linspace(0,10,60),np.arange(11),pe[:,k]) for k in (0,1)],1)
    v=np.stack([pe[:,0,None]*np.cos(a),pe[:,0,None]*np.sin(a),np.repeat(pe[:,1,None],96,1)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(59),np.arange(96),indexing='ij'); k=(j+1)%96
    pl=mesh('plato',v,np.stack([i*96+j,(i+1)*96+j,(i+1)*96+k,i*96+k],-1).reshape(-1,4)[:,::-1],mat('loza',(.66,.55,.42),var=(5,.05),rough=.18,coat=.6)); pl.location=PC
    lo=V(-.26,-.26,-.03); hh=.011; G=grid(lo,(.26,.26,.16),hh); n=noise3(G.shape[:3],.05/hh,6); q=smin(ball(G,(0,0,0),(.17,.13,.035)),ball(G,(.05,.07,0),(.11,.09,.03)),.03)+n*.006; q=smin(q,cone(G,(0,0,.0),(0,.01,.10),.045,.012),.05); v,f=iso(q,lo,hh)
    char=mesh('charco',v,f,queso(),attrs={'Col':np.tile(V(.80,.655,.44),(len(v),1))}); BP=PC+V(.06,-.12,.035); char.location=BP
    mig=[(PC[0]+r_*math.cos(a_),PC[1]+r_*math.sin(a_),zt+.045,z_) for r_,a_,z_ in zip(g.uniform(.1,.36,26),g.uniform(0,6.28,26),g.uniform(.006,.016,26))]; bolas('migas',mig,mat('miga',(.40,.17,.06),rough=.8),1)
    # --- porción, gotas de grasa e hilo
    piz,VP,mats=porcion(); GR=mat('grasa',(.55,.055,.012),rough=.05,coat=1,sss=.2); gota=[mesh(f'g{k}',*ico(3),GR) for k in range(3)]
    mh=queso(); NH=70; SH=12; zz=np.zeros((NH,3)); zz[:,2]=np.linspace(0,1,NH); va,fa=tube(zz,.02,SH); hilo=[mesh(f'hilo{k}',va,fa,mh,attrs={'Col':np.tile(V(.82,.68,.47),(len(va),1))}) for k in (0,1)]
    # --- la pizza entera sin su cuña, sobre una tabla redonda; queda fuera del encuadre final
    YA=math.radians(-120); CP=V(.55,-3.80,zt+.11); d0=V(math.sin(YA),-math.cos(YA),0); eP=bpy.data.objects.new('ent',None); bpy.context.scene.collection.objects.link(eP); eP.location=CP; eP.rotation_euler=(0,0,YA); ent=entera(*mats)
    a=np.arange(96)*2*np.pi/96; pf=[(0,-.05),(.93,-.05),(1.0,-.06),(1.01,-.085),(1.0,-.11),(0,-.11)]; q=np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),0*a+z],-1) for r,z in pf]); i,j=np.meshgrid(np.arange(5),np.arange(96),indexing='ij'); k=(j+1)%96; ent.append(mesh('tabla',q,np.stack([i*96+j,i*96+k,(i+1)*96+k,(i+1)*96+j],-1).reshape(-1,4)[:,::-1],mat('tabla',(.20,.070,.025),var=(3,.3),bump=((9,.2,'n'),),rough=.45,coat=.3)))
    for o in ent: o.parent=eP
    HB=[]; g3=np.random.default_rng(2)
    for (x,y),tr_ in zip([(-.20,.30),(.21,.26),(-.10,.56),(.12,.52),(.0,.80),(.28,.14)],(.62,.56,.80,.72,.92,.50)): HB.append(([mesh('hb',va,fa,mh,attrs={'Col':np.tile(V(.82,.68,.47),(len(va),1))}) for _ in(0,1)],V(x,y,.03),V(x*1.22,y-LP,.035),tr_))
    # --- fondo
    par=mat('pared',(.34,.022,.012),var=(.5,.35),rough=.9); mesh('pared',[(-7,-14,-6),(-7,12,-6),(-7,12,9),(-7,-14,9)],[(0,1,2,3)],par,False)
    # pared del fondo de la sala: solo se ve en t1, cuando la cámara mira desde el otro lado de la mesa
    fondo2=[mesh('pared2',[(-7,9,-6),(9,9,-6),(9,9,9),(-7,9,9)],[(0,1,2,3)],par,False),bolas('velas2',[(g3.uniform(-6.5,3),8.7,g3.uniform(-1.6,1.9),g3.uniform(.05,.12)) for _ in range(26)],mat('velas2',(1,.5,.3),emit=lambda N,L,c:(4.5,(1,.42,.22))),2)]; lf2=area((2.2,-4.6,1.9),(0,-.3,-.1),1.0,0,(1,.84,.68)); lf2.visible_glossy=False
    mad=mat('madera',(.10,.022,.010),rough=.5,coat=.3); vv=[]; P=[]
    for y0,z0,r0,st in ((-3.6,1.7,.55,1),(1.5,2.2,.6,1),(-1.3,2.9,.35,1),(5.2,1.9,.6,1),(8.0,2.6,.5,1)):
        a=np.arange(48)*2*np.pi/48; q=np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),0*a+z],-1) for r,z in ((r0*.35,r0*.8),(r0,0))]); k=np.arange(48); sh=mesh('pant',q,np.stack([k,(k+1)%48,(k+1)%48+48,k+48],-1),mat('pant',(.5,.03,.015),emit=lambda N,L,c:(1.1,(.9,.07,.03)))); sh.location=(-6,y0,z0)
        bolas('foco',[(-6,y0,z0+.02,r0*.42)],mat('foco',(1,.7,.5),emit=lambda N,L,c:(5,(1,.62,.36))),3)
    for k in range(26): P.append((-6.3+g.uniform(-.3,.3),g.uniform(-7,4),g.uniform(-1.6,1.0),g.uniform(.05,.11)))
    for k in range(16): P.append((-6.3+g3.uniform(-.3,.3),g3.uniform(4.2,11),g3.uniform(-1.8,1.4),g3.uniform(.05,.12)))
    bolas('velas',P,mat('velas',(1,.5,.3),emit=lambda N,L,c:(4.5,(1,.42,.22))),2)
    for y0 in (-5.2,-2.0,-1.5,.9,2.6): vv.append(tube([(-5.6,y0,-2.4),(-5.6,y0,-.9),(-5.6,y0,-.55),(-5.6,y0,-.1)],[.2,.2,.07,.07],14))
    v,f=join(vv); mesh('botellas',v,f,mat('botella',(.10,.012,.02),rough=.15,coat=.6))
    a=np.arange(96)*2*np.pi/96; pf=[(.10,.42),(.16,.40),(.50,.02),(.515,0),(.50,0),(.15,.37)]; q=np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),0*a+z],-1) for r,z in pf]); i,j=np.meshgrid(np.arange(5),np.arange(96),indexing='ij'); k=(j+1)%96
    LA=V(-1.5,-1.75,1.50); la=mesh('lampara',q,np.stack([i*96+j,(i+1)*96+j,(i+1)*96+k,i*96+k],-1).reshape(-1,4),mat('tulipa',(.55,.025,.012),rough=.3,coat=.6,rim=((1,.12,.05),.5,2),emit=lambda N,L,c:(.35,(.9,.05,.02)))); la.location=LA
    bolas('bombilla',[(*LA+V(0,0,.05),.13)],mat('bomb',(1,.8,.6),emit=lambda N,L,c:(9,(1,.70,.45))),3); v,f=tube([LA+V(0,0,.4),LA+V(0,0,4)],.012,8); mesh('cable',v,f,mad)
    area((1.9,-3.3,2.2),(0,-.7,0),1.3,135,(1,.82,.64)); area((-2.4,-1.9,1.7),(0,-1.0,-.2),.9,170,(1,.58,.36)); area((-2.2,1.9,1.4),(0,.2,.2),1.0,190,(1,.42,.26)); area((3.6,-.6,.1),(0,-.6,-.2),2.4,55,(1,.80,.66)); area((.6,-3.4,-1.2),(0,-.4,-.1),1.2,26,(1,.55,.4))
    vap=[vapor((-.35,-2.2,-.25),.42,1.7,1.3,.75),vapor((-.10,-1.75,-.2),.30,1.4,2.7,.55)]; vpz=vapor(CP+V(-.2,0,.1),.55,1.5,4.1,.6); vpz.rotation_euler=(0,0,-.75)
    base0={'clavicle.R':Rot.from_euler('z',17,degrees=True).as_matrix()}
    MU,FF,NN=(-.080,-.037,-.042),(.98,.02,.0),(0,.72,.69)
    dd=agarre(br,MU,FF,NN,{1:(.006,.012,.029),2:(.066,.018,-.030),3:(.080,.002,-.044),4:(.066,-.004,-.066),5:(.044,-.006,-.082)},(-.014,-.020,.034))
    bpy.data.objects['camiseta'].modifiers['suave'].iterations=20
    # --- mancha en la comisura izquierda (la que ve la cámara) y servilleta en la mano izquierda
    H0=h.cab[h.hue.index('head')]; lb=h.v0[:13380][h_d()['m_labios'][:13380]>.5]; cm=lb[lb[:,0].argmax()]; sk=h.v0[:13380]; mp=cm+V(.0055,.0,-.0045); d_,ii=cKDTree(sk).query(mp,k=8); cs=sk[ii].mean(0); nn_=np.linalg.svd(sk[ii]-cs)[2][2]; nn_=nn_*np.sign(nn_@V(.6,-.8,0)); mp=mp-nn_*((mp-cs)@nn_); t1_=np.cross(nn_,[0,0,1.]); t1_/=np.linalg.norm(t1_); t2_=np.cross(t1_,nn_)
    iv,fi=ico(4); an=np.arctan2(iv[:,1],iv[:,0]); rm=1+.22*np.sin(an*3+1)+.12*np.sin(an*5); mv0=(iv[:,:1]*t1_*.0062+iv[:,1:2]*t2_*.0085)*rm[:,None]+iv[:,2:]*nn_*.0016; man=mesh('mancha',mv0,fi,mat('tomate',(.50,.020,.006),var=(20,.3),rough=.12,coat=1)); man.visible_shadow=False
    lo=V(-.50,-.50,-.50); G=grid(lo,(.5,.5,.5),.022); n=banda(G.shape[:3],.085,.022,4); n2=noise3(G.shape[:3],4,6); F=ball(G,(0,0,0),(.17,.12,.22))+.05*n2; F=F+.055*np.exp(-(n/.30)**2)-.02; vs,fs=iso(F,lo,.022); ser=mesh('servilleta',vs,fs,mat('servilleta',(.70,.62,.52),bump=((60,.2,'n'),),rough=.9,spec=.15,sss=.1,sssr=(.05,.04,.03)))
    dl=bl.dedos({1:(20,25,20,0),2:(38,45,25,0),3:(45,48,28,0),4:(50,52,30,0),5:(55,55,30,0)}); eul=lambda *a: np.array(Euler([math.radians(x) for x in a],'YXZ').to_matrix()); _,Rb,_=bl.cadena(base0); Ap=Rb[h.pad[h.hue.index('upperarm01.L')]]; reg={'upperarm01.L':Ap.T@eul(2,42,0)@Ap}; Au=Ap@reg['upperarm01.L']; reg['lowerarm01.L']=Au.T@eul(-6,0,0)@Au; reg['wrist.L']=np.eye(3)
    mez=lambda A,B,k: Slerp([0,1],Rot.from_matrix(np.stack([A,B])))(float(k)).as_matrix(); cmr=cm-H0
    # --- figurita violeta y su nido
    CE=bpy.data.objects.new('dentro',None); bpy.context.scene.collection.objects.link(CE); CE.scale=(S/12,)*3; CE.location=(0,0,.084*S)
    vn,fn,cn=nido(); nid=mesh('nido',vn,fn,mat('gel',attr='Col',var=(4,.14),bump=((30,.05,'n'),),rough=.22,coat=.5,rim=((.80,.22,.95),.16,2.6),emit=lambda N,L,c:(.035,(.45,.06,.60))),attrs={'Col':cn})
    vio=mat('maciza',(.40,.17,.66),var=(9,.10),bump=((60,.10,'n'),),rough=.34,coat=.7,rim=((.90,.50,1),.45,2.),emit=lambda N,L,c:(.22,(.42,.14,.70))); ropa=mat('maciza_r',(.20,.06,.44),bump=((60,.12,'n'),),rough=.40,coat=.5,rim=((.80,.35,1),.35,2.2),emit=lambda N,L,c:(.14,(.24,.05,.46))); pel=mat('maciza_p',(.105,.018,.21),rough=.28,coat=.9,rim=((.85,.35,1),.45,2.2))
    n0=set(bpy.data.objects); w=Humano(genero=0,edad=.12,tono='trigueno',pelo='rapado',centro='head',escala=SF,ropa=(.2,.05,.4)); BR=Brazo(w,'.R',1.); BL=Brazo(w,'.L',1.); fig=[]
    for o in [o for o in bpy.data.objects if o not in n0 and o.type=='MESH']:
        n=o.name.split('.')[0]
        if n in('pelo','lengua','pantalon','zapatos'): o.hide_render=True; continue
        o.data.materials[0]=ropa if n=='camiseta' else vio; fig.append(o)
        if n=='piel':                                            # de cintura para abajo no hay figurita: asoma del nido
            im=[i for i,b in enumerate(w.hue) if any(q in b for q in('leg','foot','toe'))]; at=o.data.attributes.new('pie','FLOAT','POINT'); at.data.foreach_set('value',(w.w*np.isin(w.wi,im)).sum(1)[w.partes[0][1]].astype(np.float32))
            mp_=vio.copy(); N,L=nodos(mp_); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; L.new(mezcla(N,L,nodo_mat(N,L,'GREATER_THAN',attr(N,'pie'),.02),s0.inputs[0].links[0].from_socket,N.new('ShaderNodeBsdfTransparent').outputs[0]),s0.inputs[0]); o.data.materials[0]=mp_
    N,L=nodos(ropa); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); L.new(mezcla(N,L,nodo_mat(N,L,'LESS_THAN',x.outputs[2],.245),s0.inputs[0].links[0].from_socket,N.new('ShaderNodeBsdfTransparent').outputs[0]),s0.inputs[0])      # el busto acaba en el antepecho
    pv,pfv=cabellera(w); peV=mesh('peinado',pv,pfv,pel); fig.append(peV)
    pzv=[mesh('pizza_v%d'%k,q[0]*SF*PE,q[1],mat('pz%d'%k,attr='Col',bump=((130,.15,'n'),),rough=.30,coat=.8,rim=((.95,.55,1),.35,2.2),emit=lambda N,L,c:(.16,(.55,.25,.75))),attrs={'Col':q[2]}) for k,q in enumerate((porcion_v(0),porcion_v(1)))]
    MV,FV,NV=V(-.150,-.052,-.030),V(.93,.32,.05),V(.10,.10,.95); MT={1:(-.055,.018,.030),2:(-.018,.040,-.018),3:(-.020,.018,-.022),4:(-.030,-.002,-.022),5:(-.046,-.018,-.018)}; es=lambda p:V(-p[0],p[1],p[2]); PU=(-.085,-.010,.036)
    dR=agarre(BR,MV,FV,NV,MT,PU); dL=agarre(BL,es(MV),es(FV),es(NV),{k:es(p) for k,p in MT.items()},es(PU)); w.poner({},{}); boc0=w.punto('boca')/SF; OF=V(.10,.16,.13)
    g4=np.random.default_rng(9); NM=26; mo=mesh('miga_v',iv*(1+.3*np.sin(iv@V(5,3,4)))[:,None],fi,mat('miga_v',(.55,.32,.80),emit=lambda N,L,c:(.45,(.75,.45,1)))); mo.location=(0,0,-999); mgv=[inst(mo.data,(0,0,0)) for _ in range(NM)]; ve=np.stack([g4.uniform(-.1,.35,NM),g4.uniform(-.75,-.05,NM),g4.uniform(-.45,.25,NM)],1); tam=g4.uniform(.007,.017,NM)
    for o in [nid,*fig,*pzv,*mgv]: o.parent=CE
    dentro=[nid,*fig,*pzv,*mgv]; ll=bpy.data.lights.new('violeta','POINT'); ll.color=(.62,.25,1); ll.shadow_soft_size=.08; lu=bpy.data.objects.new('violeta',ll); bpy.context.scene.collection.objects.link(lu); lu.location=(.62,-.35,.78); lf=area((2.6,-1.0,1.8),(0,0,.4),.5,0,(.80,.60,1)); lf.visible_glossy=False
    def ped(t): return V(.115-.02*ss(t,0,4),-.468+.034*ss(t,-.8,5.0)+.014*ss(t,-.2,1.8),-.050+.004*math.sin(t*1.7))
    # la porción dentro de su hueco, con el borde ya levantado
    TH=math.radians(-19); MG=np.array(Matrix.Rotation(YA,3,'Z')@Matrix.Rotation(TH,3,'X')); CG=(CP+V(0,0,.03)-MG@V(0,LP,0))/S; vis={}
    def tubo_roto(par,A,B,sag,fin,roto,fr=16):
        s_=np.linspace(0,1,NH); D=B-A; pto=lambda s: A+D*s[:,None]-V(0,0,1)*(sag*4*s*(1-s))[:,None]; rad=lambda s: fin+.022*np.exp(-s/.06)+.022*np.exp(-(1-s)/.06); e=1-math.exp(-max(roto,0)*5)
        for o,a_,sg in zip(par,(0,1),(1,-1)):
            L_=.5*(1-.94*e); s=a_+sg*L_*s_; pt=pto(s); pt[:,2]-=.10*e*s_**2; pt+=(.03*(roto>0)*math.exp(-max(roto,0)*3)*s_*np.sin(s_*6-roto*fr))[:,None]*V(.6,.6,0); r=rad(s)*(1+.8*e)*(np.sqrt(np.clip((1-s_)/.05,1e-4,1)) if roto>0 else 1); setv(o,tube(pt,r,SH)[0])
    def mover(t,u,toma):
        tt=t; t=t-TM; dos=toma=='t2'                        # t = tiempo de la mesa del principio (negativo hasta el final)
        # --- cristal: aparece antes de acercar la porción y se apaga hasta volver a la piel
        k=float(ss(tt,.90,1.16)*(1-ss(tt,1.72,2.40)))
        for r in RX: r.default_value=k
        h.vpelo=np.where((h.umb<k)[:,None],h.raiz,h.entero) if k>0 else h.entero; casco.hide_render=k<.01; ll.energy=5*k*(1+1.2*math.exp(-abs(tt-TBV)*9)); lf.data.energy=26*k
        for o in dentro: o.hide_render=k<.02
        for o in h.partes:
            if o[0].name.startswith(('dientes','lengua')): o[0].hide_render=k>.02
        # --- porción
        q=float(ss(tt,.10,1.14)); C1=ped(t); ro=math.radians(43); pi=math.radians(6+1.0*math.sin(t*1.3)); M1=np.array(Matrix.Rotation(math.radians(13),3,'Z'))@giro(ro,pi)
        if q<1:
            M=mez(MG,M1,ss(q,.12,1)); e1=1-(1-q)**1.0; C=CG*(1-e1)+C1*e1+V(-.05,-.02,.085)*math.sin(math.pi*e1)
        else: M,C=M1,C1
        db=float(ss(tt,.12,.70))
        for o,v_ in zip(piz,VP):
            setv(o,doblar(v_,db))      # siempre: cada máquina puede dibujar solo unos cuadros
            o.rotation_euler=Matrix(M.tolist()).to_euler(); o.location=C*S
        W=lambda p,k=1.: (C*S+M@doblar(np.array([p],float),k)[0])
        mu=C+M@V(*MU); lo_,x,_=br.resuelve(base0,mu,M@V(*FF),M@V(*NN),codo=V(-.20,-.20,-.42))
        if globals().get('DEP'): print('t',round(tt,2),'muñeca',np.round(mu,3),np.round(_[1],3))
        # --- mano izquierda: limpia la comisura y baja al regazo
        loc={**lo_,**dd}
        if tt<1.0:
            su=float(ss(tt,-.05,.20)); fro=math.sin(max(0,min(tt-.20,.24))/.24*2*math.pi)*(tt<.44); toca=cmr+V(.010,-.022,-.010)+V(.02,-.035,-.050)*(1-su)+V(.004,0,.007)*fro; Fm,Nm=V(-.42,.30,.86),V(-.45,.80,-.35); Fu=Fm/np.linalg.norm(Fm); mw=toca-Fu*.105-V(-.2,.9,-.2)*.030
            ll_,_,fk_=bl.resuelve(base0,mw,Fm,Nm,codo=V(.27,-.16,-.42)); b_=float(ss(tt,.46,.98)); A_={k_:mez(ll_[k_],reg[k_],b_) for k_ in reg}; loc.update(A_); loc.update({k_:mez(m_,np.eye(3),b_) for k_,m_ in dl.items()}); pose,_,_=br.cadena(loc)
        else: pose,_,_=br.cadena(loc); pose['upperarm01.L']=(2,42,0); pose['lowerarm01.L']=(-6,0,0)
        tr=ss(t,-1.05,-.67)*(1-ss(t,-.52,-.15)); garganta(h,.55+.6*tr,.026*tr)
        pa=math.exp(-((tt-.30)/.055)**2)+math.exp(-((tt-2.62)/.06)**2); ge={'traga':1,'mouth-compression':.30,'eye-left-opened-up':.05,'eye-right-opened-up':.05,'cerrar_ojos':.95*min(1,pa)}
        punta=W((0,LP,.03)); jo=float(ss(tt,.02,.22)); mir=punta*jo+V(1.6,-6,.2)*(1-jo); h.poner(pose,ge,mirada=mir,mover=(0,0,.0012*math.sin(t*2.2))); pega(h,goma,lazo[0])
        if k>.01: pega(h,casco,cv)
        lim=1-float(ss(tt,.24,.42)); man.hide_render=lim<.02; pega(h,man,mp+mv0*max(lim,.02))
        ser.hide_render=dos or tt>.98
        if tt<1.0:
            i=h.hue.index('finger2-3.L'); j=h.hue.index('finger3-3.L'); pt=(h.punto('finger2-3.L',True)+h.punto('finger3-3.L',True)+h.punto('finger1-3.L',True))/3; Rw=h.R[h.hue.index('wrist.L')]@bl.M0; ser.location=pt+Rw@V(.10,.02,0); ser.rotation_euler=Matrix(Rw.tolist()).to_euler(); ser.scale=(.80,)*3
        # --- gotas de grasa
        for k_,o in enumerate(gota):
            t0=(.12,1.02,2.6)[k_]; z_=t-t0; y0=(LP-.07,LP*.72,LP-.07)[k_]; p=W(((0,.105,0)[k_],y0,-.02)); r=.024*ss(z_,-.5,0); c=max(z_,0); z=p[2]-.02-2.6*c*c; o.location=(p[0],p[1],z) if z>zt+.03 else (0,0,-999); o.scale=(r,r,r*(1.25+1.2*min(c,.4))) if r>0 else (1e-4,)*3
        # --- hilos que unen la porción con su hueco, hasta que se parten
        for par,a_,b_,tr_ in HB:
            A=W(a_,db); B=CP+np.array(Matrix.Rotation(YA,3,'Z'))@b_; l=np.linalg.norm(B-A); ro_=tt-tr_
            for o in par: o.hide_render=dos or ro_>.75
            if not dos and ro_<=.75: tubo_roto(par,A,B,.10*math.exp(-l*1.2)*l,.020/(1+2.2*l),ro_)
        # --- hilo que cae hasta el plato y queda tenso (el del primer fotograma)
        cae=float(ss(tt,.78,1.28))**1.6; A=W((.10,LP*.66,-.005)); B=A+(BP+V(0,.01,.09)-A)*cae; s_=np.linspace(0,1,NH); D=B-A
        def pto(s): return A+D*s[:,None]+V(0,.0,-1)*(cae*.34*4*s*(1-s)*(1-.45*ss(t,0,1.7)))[:,None]+V(0,1,0)*(cae*.13*4*s*(1-s)*(1-ss(t,0,1.7)*.5))[:,None]
        fin=.0125*(1-.72*ss(t,0,1.75)); rad=lambda s: fin+.030*np.exp(-s/.045)+.012*np.exp(-s/.16)+.024*np.exp(-(1-s)/.05)+.010*np.exp(-(1-s)/.16)
        for o,(a,b) in zip(hilo,((0,.5),(1,.5))): s=a+(b-a)*s_; o.hide_render=cae<.02; setv(o,tube(pto(s),rad(s),SH)[0]) if cae>.02 else None
        c_=float(ss(tt,1.18,1.60)); char.scale=(max(c_,.01),)*3; char.hide_render=c_<.02
        for k_,o in enumerate(vap+[vpz]):
            mp_=o.data.materials[0].node_tree.nodes['MP'].inputs['Location']; mp_.default_value=(.05*t,-.34*t-k_,.10*t)
            if k_<2: o.location=(C[0]*S-.35,C[1]*S+.25+.45*k_,C[2]*S-.05); o.hide_render=q<.35
            else: o.hide_render=dos
        for o in ent: o.hide_render=dos
        # --- la figurita acerca su pizza y muerde; la boca de la mujer sigue cerrada
        if k>=.02:
            z=tt-TBV; ac=float(ss(tt,.85,TBV-.03)); ab=float(ss(tt,1.02,TBV-.10)*(1-ss(tt,TBV-.03,TBV+.06))); ma=math.sin(max(0,z-.10)*17)**2*(z>.10); bo=boc0+V(0,.012,-.004); fi_=bo-V(0,LV*PE-.024,-.012); K=(bo+V(0,-.42,-.10))*(1-ac)+fi_*ac+V(0,-.075,-.035)*float(ss(z,.06,.26))*(z>0)
            MP=np.array(Matrix.Rotation(math.radians(24),3,'Y')@Matrix.Rotation(math.radians(-4-8*(1-ac)),3,'X')); xR,_,_=BR.resuelve({},K+MP@MV,MP@FV,MP@NV,V(-.27,-.12,-.42)); xL,_,_=BL.resuelve({},K+MP@es(MV),MP@es(FV),MP@es(NV),V(.27,-.12,-.42)); po,_,_=BR.cadena({**xR,**xL,**dR,**dL}); po['head']=(7*math.exp(-(z/.09)**2),0,0)
            w.poner(po,{'mouth-open':1.2*ab+.35*ma,'cerrar_ojos':.55*float(ss(z,-.05,.05)),'sonrisa':.5*float(ss(z,.12,.3))}); i=w.hue.index('head'); setv(peV,(pv@w.R[i].T+w.t[i]+w.des)*SF)
            for o in fig: o.location=OF
            for k_,o in enumerate(pzv): o.location=OF+K*SF if k_==(z>0) else (0,0,-99); o.rotation_euler=Matrix(MP.tolist()).to_euler()
            for k_,o in enumerate(mgv): p=OF+(bo+V(0,-.03,0))*SF+ve[k_]*(1-math.exp(-max(z,0)*4))/4*2.2-V(0,0,.55*max(z,0)**2); e=tam[k_]*float(ss(z,0,.04)*(1-ss(z,.35,.75))); o.location=p; o.scale=(max(e,1e-5),)*3
        # --- cámara
        for o in fondo2: o.hide_render=dos
        if dos: vis['t2']=T2; lf2.data.energy=0
        else:
            c=float(ss(u,-.12,1.05)); a_=math.radians(17)*(1-c)+math.radians(76)*c; d_=7.4*(1-c)+3.05*c+1.9*math.sin(math.pi*c); lf2.data.energy=75*(1-c); M_=V(-.10,-1.75,-.92)*(1-c)+V(0,-.13,.27)*c+V(0,-.34,.05)*math.sin(math.pi*c); C_=M_+V(d_*math.sin(a_),-d_*math.cos(a_),(2.05*(1-c)+.42*c)); fo=V(.1,-.9,-.3)*(1-c)+V(.15,-.1,.35)*c; vis['t1']=vista(C_,M_,C_,M_,foco=fo,lente=50,f=2.4*(1-c)+1.6*c)
    T2=vista((6.25,-1.12,-.10),(0,-1.065,-.40),(6.0,-1.10,-.10),(0,-1.06,-.38),foco=(.15,-1.0,-.1),lente=35,f=1.0); vis['t2']=T2; mover(0,0,'t1'); return mover,vis
