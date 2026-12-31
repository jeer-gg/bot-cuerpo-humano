from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# Corte limpio en y=0, visto de lado (la persona mira a la izquierda): la miga con su cueva cuelga en la boca y cae entera por el esófago; delante, la tráquea.
# Todo lo del bocado (miga, saliva, collares, tijeras) cuelga de un solo vacío que baja y se encoge: las tijeras no dejan de cortar.
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def plano(nombre,col,fz=1):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); o=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2]); L.new(f,x.inputs[0]); return x.outputs[0]
def color(N,L,f,a,b):
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(f,c.inputs[0]); c.inputs[6].default_value=(*a,1); c.inputs[7].default_value=(*b,1); return c.outputs[2]
# ---- medallón con el perfil (igual que en las demás escenas)
def perfil(h):
    from scipy.ndimage import binary_closing,binary_fill_holes
    p=(h.v0-V(0,-.045,.712))*12; q=p[humano._datos()['f_piel'].astype(int)]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9): s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=3)|(im>0)).astype(float); im[:,:24]=0
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.3),.5),key=len)[::2]/62-V(2,2.4); return (c[:-1] if np.allclose(c[0],c[-1]) else c)*.140+V(-.03,.10)
class Medallon:
    def __init__(s,h,fo,ar,pe,co,ha,pt):
        c=perfil(h); an=np.linspace(0,2*np.pi,61); d=np.c_[np.cos(an[:-1]),np.sin(an[:-1]),0*an[:-1]]; fa=[list(range(60))]; n=len(c)
        s.K=[(mesh('mini_f',d*.34,fa,plano('mf',fo)),0),(mesh('mini_a',*tube(np.c_[.34*np.cos(an),.34*np.sin(an),0*an],.010,8),plano('ma',ar,.9)),.01),(mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',pe,.8),smooth=False),.01),(mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',co,1.)),.015)]
        v,f=ico(3); s.pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',pt,2)); s.ha=mesh('mini_ha',d,fa,plano('mh',ha,1))
        for o in bpy.data.objects:
            if o.name.startswith('mini_'): o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    def poner(s,C,M,D,lente,punto,x=.546,y=.669):
        fr=M-C; fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); hh=D*18/lente; hw=hh*9/16; O=C+fr*D+de*x*hw+ar*y*hh; e=.66*hh/1.286; q=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion()
        for o,z in s.K+[(s.ha,.02),(s.pt,.04)]: o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*z*e; o.scale=(e,)*3
        p=O+(de*punto[0]+ar*punto[1])*e; s.pt.location=p-fr*.04*e; s.ha.location=p-fr*.02*e; s.ha.scale=(.085*e,)*3; s.pt.scale=(e*.85,)*3
# ---- la protagonista: las mismas tijeras y la misma saliva
def media_tijera(h=.016):
    lo=V(-1.12,-.30,-.12); P=grid(lo,V(1.12,.72,.12),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    lomo=.17*np.sqrt(np.clip(1-(np.clip(X,0,1.02)/1.04)**2.4,0,1)); d=np.maximum(np.maximum(-Y-.045-.03*(X<0),Y-lomo+.02),np.maximum(X-1.03,-X-.10))
    esp=.050-.022*ss(X,.1,1)-.030*ss(-Y,-.05,.05)*ss(X,.12,.2); hoja=np.maximum(d,np.abs(Z)-esp); mango=cadena(P,[(.0,.02,0),(-.18,.05,0),(-.36,.13,0),(-.50,.20,0)],[.085,.075,.066,.066],10,.03)
    q=np.sqrt((X+.72)**2*.80+(Y-.31)**2*1.25); an=np.sqrt((q-.235)**2+Z**2)-.068; return iso(gaussian_filter(smin(smin(hoja,mango,.05),an,.05),.6),lo,h)
def tijeras(M,nombre='tij'):
    v,f=media_tijera(); e=bpy.data.objects.new(nombre,None); bpy.context.scene.collection.objects.link(e); a=mesh(nombre+'_a',v+V(0,0,.030),f,M); b=mesh(nombre+'_b',v*V(1,-1,1)-V(0,0,.030),f[:,::-1],M); iv,fi=ico(3); t=mesh(nombre+'_t',iv*V(.075,.075,.115),fi,M)
    for o in(a,b,t): o.parent=e
    def abrir(k): g=.03+.62*k; a.rotation_euler=(0,0,g); b.rotation_euler=(0,0,-g)
    abrir(0); return e,abrir
def oro(luz=.22): return mat('oro',(.80,.42,.045),rough=.20,coat=.6,spec=1,rim=((1,.80,.30),.75,1.5),emit=lambda N,L,c:(luz,(1,.56,.08)))
def agua(nombre,cen=(.0,.60,.58),bor=(.10,1.,.93),velo=.16,op=.80,pot=2.0,fz=.95,brillo=.16):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x); out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    p=M('POWER',lw.outputs['Facing'],pot); e=N.new('ShaderNodeEmission'); L.new(color(N,L,p,cen,bor),e.inputs[0]); e.inputs[1].default_value=fz; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.70,.97,.96,1)
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.07; det=M('SUBTRACT',1,N.new('ShaderNodeNewGeometry').outputs['Backfacing'])
    a=mezcla(N,L,M('MULTIPLY',M('MINIMUM',M('ADD',M('MULTIPLY',p,op),velo),1),M('ADD',.25,M('MULTIPLY',det,.75))),tr.outputs[0],e.outputs[0]); L.new(mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.35,p),brillo),det),a,g.outputs[0]),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def uni(a): a=np.array(a,float); return a/np.linalg.norm(a)
def smax(a,b,k): return -smin(-a,-b,k)
# ---- la miga: burbujas de gas irregulares con paredes finas y una cueva en el centro
EX,CA=V(1.66,1.35,2.02),V(1.02,.95,1.42)
def miga():
    h=.026 if not Q else .038; lo=V(-1.80,-.98,-2.16); P=grid(lo,(1.80,1.46,2.16),h); g=np.random.default_rng(8); c=np.zeros((0,3)); r=np.zeros(0)
    for k in range(6000):
        p=g.uniform((-1.9,-1.1,-2.2),(1.9,1.6,2.2)); q=.085+.20*g.random()**2.2
        if len(c)==0 or (np.linalg.norm(c-p,axis=1)>.82*(q+r)).all(): c=np.vstack([c,p]); r=np.r_[r,q]
    d,i=cKDTree(c).query(P.reshape(-1,3),k=7,workers=-1); w=np.sort(d-r[i],1); d1=w[:,0].reshape(P.shape[:3]); d2=w[:,1].reshape(P.shape[:3]); n1=noise3(d1.shape,.10/h,1); n2=noise3(d1.shape,.035/h,2)
    par=smax((d2-d1)*.5-.026-.010*n1,.085*(n1-1.25),.03)                                               # pared entre dos burbujas y ventanas que las unen
    e=(np.linalg.norm(P/EX,axis=-1)-1)*1.5+.05*n1; q=P-V(0,-.25,0); cu=(np.linalg.norm(q/CA,axis=-1)-1)*1.0+.07*n1
    bo=np.sqrt(((P[...,0]-.10)/.62)**2+((P[...,2]+1.25)/.60)**2)-1+.10*n1; cu=np.minimum(cu,np.maximum(bo*.6,-P[...,1]))   # boquete al fondo: por ahí se ve el tubo
    F=smax(smax(par,e,.03),-cu,.03)+n2*.004; F=np.pad(F,1,constant_values=.05); v,f=iso(F,lo-h,h); m=samp(n1,v,lo,h)[:,None]
    pr=ss(np.linalg.norm((v-V(0,-.25,0))/CA,axis=1),1.0,1.35)[:,None]; pr=pr*ss(v[:,1],-.95,-.80)[:,None]; col=V(.74,.55,.32)*(1+.10*m); return v,f,col*(1-.75*pr)+V(.30,.12,.045)*.75*pr
# ---- los collares
RB,SP=.088,.196
def collar(pts):
    p=curve(pts,400); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=int(s[-1]//SP); q=np.linspace((s[-1]-n*SP)/2,(s[-1]+n*SP)/2,n+1); return np.stack([np.interp(q,s,p[:,k]) for k in range(3)],1)
CORTES=[.56,.86,1.16,1.60,1.95]
EJES=[(.28,-.10,1),(-.45,-.05,1),(.55,-.05,1),(-.30,-.1,1),(.30,-.1,1)]
class Collares:
    def __init__(s):
        g=np.random.default_rng(12); s.C=[]; s.en=[]; s.J=[]; s.D=[]
        cuerdas=[[(-1.12,.02,.52),(-.5,-.22,.30),(.05,-.30,.24),(.6,-.2,.34),(1.12,.05,.62)],[(-1.10,.05,-.10),(-.5,-.15,-.32),(0,-.22,-.40),(.6,-.12,-.30),(1.12,.05,-.02)],[(-1.02,.0,.86),(-.4,-.22,.92),(.1,-.25,.86),(.6,-.15,.98),(1.0,.05,1.12)],[(-1.05,.10,.10),(-.5,.08,-.06),(.05,.06,-.12),(.6,.10,-.04),(1.05,.12,.14)],[(-1.0,.20,.74),(-.5,.12,.60),(.05,.08,.54),(.6,.12,.62),(1.0,.20,.80)]]
        ramas={0:(9,(.30,-.10,-.40)),2:(4,(-.22,-.08,-.36)),3:(8,(.22,.05,-.38))}; tz=[]; n=0
        for k,c in enumerate(cuerdas):
            p=collar(c); m=len(p); mid=m//2; s.J.append((p[mid-1]+p[mid])/2); s.D.append(uni(p[mid]-p[mid-1])); T=CORTES[k]; ids=list(range(n,n+m)); s.C+=list(p); n+=m
            for a in (ids[mid:],ids[:mid][::-1]):
                j=0; q=0
                while j<len(a):
                    l=int(g.choice([2,3,3,2])); l=len(a)-j if len(a)-j-l<2 else l; tz.append((a[j:j+l],T+.035*q,k)); j+=l; q+=1
            for i in range(m-1): s.en.append((ids[i],ids[i+1]))
            if k in ramas:                                      # ramificación
                i,d=ramas[k]; u=uni(d); b=[p[i]+u*SP*(j+1)+V(.02*j*j,0,0) for j in range(3)]; s.C+=b; nb=list(range(n,n+3)); n+=3; s.en+=[(ids[i],nb[0]),(nb[0],nb[1]),(nb[1],nb[2])]; tz.append((nb,T+.06,k))
        # guirnaldas del fondo, enteras, pegadas a la miga (rectas y ramificadas)
        for c in ([(-.92,.20,-.42),(0,.40,-.52),(.92,.20,-.34)],):
            p=collar(c); m=len(p); ids=list(range(n,n+m)); s.C+=list(p); n+=m; s.en+=[(ids[i],ids[i+1]) for i in range(m-1)]; i=m//2+1; b=[p[i]+uni((.1,-.1,-1))*SP*(j+1) for j in range(3)]; s.C+=b; nb=list(range(n,n+3)); n+=3; s.en+=[(ids[i],nb[0]),(nb[0],nb[1]),(nb[1],nb[2])]; tz.append((ids+nb,99,-1))
        s.C=np.array(s.C); s.pz=tz; s.meta=[]; s.eje=[]; s.vu=[]
        for ids,t0,b in tz:                                     # cada trozo vuela a un hueco libre
            c=s.C[ids].mean(0); mejor=None
            for _ in range(900):
                p=g.uniform((-.86,-.62,-1.15),(.86,.42,1.20))
                if np.linalg.norm((p-V(0,-.22,0))/V(.80,.66,1.10))>1 or (abs(p[0])<.32 and p[1]<.12): continue
                if any(np.linalg.norm(p-z)<.33 for z in s.meta): continue
                k=abs(np.linalg.norm(p-c)-.42)
                if mejor is None or k<mejor[0]: mejor=(k,p)
            s.meta.append(mejor[1] if mejor is not None and t0<50 else c); s.eje.append(uni(g.normal(size=3))); s.vu.append(g.uniform(1.2,3.0))
        s.en=np.array(s.en); iv,s.f=ico(3); s.iv=iv*RB; n=len(s.C); nv=len(iv)
        s.o=mesh('cuentas',(s.C[:,None]+s.iv[None]).reshape(-1,3),(s.f[None]+np.arange(n)[:,None,None]*nv).reshape(-1,3),mat('cuenta',(.86,.84,.80),rough=.16,coat=1,rim=((1,.97,.92),.22,3),emit=lambda N,L,c:(.30,(1,.95,.86))))
        s.a=np.arange(8)*2*np.pi/8; m=len(s.en); b=np.arange(m)[:,None]*8; j=np.arange(8)[None]; s.l=mesh('uniones',np.zeros((m*16,3)),np.stack([b+j,b+(j+1)%8,b+8*m+(j+1)%8,b+8*m+j],-1).reshape(-1,4),mat('union',(.74,.62,.44),rough=.3,coat=.5))
    def poner(s,t):
        X=s.C.copy(); tem=float(ss(t,.18,.35)); X[:,2]+=.030*tem*np.sin(X[:,0]*3+t*17)*(1-np.abs(X[:,0]).clip(0,1.1)/1.1); X[:,0]+=.012*tem*np.sin(X[:,2]*5+t*13)
        for q,(ids,t0,b) in enumerate(s.pz):
            z=t-t0
            if z<=0: continue
            k=1-math.exp(-z*4.2); c=X[ids].mean(0); G=np.array(Matrix.Rotation(s.vu[q]*k+.5*z,3,Vector(s.eje[q].tolist()))); X[ids]=(X[ids]-c)@G.T+c+(s.meta[q]-c)*k+V(.03*math.sin(t*5+q),.02*math.cos(t*4+q),.16*math.sin(math.pi*min(1,z*2.2))*(1-k)+.03*math.sin(t*6+q*2))
        setv(s.o,(X[:,None]+s.iv[None]).reshape(-1,3)); A,B=X[s.en[:,0]],X[s.en[:,1]]; d=B-A; L_=np.linalg.norm(d,axis=1)[:,None]; d=d/L_; roto=L_[:,0]>SP*1.22; u=np.cross(d,[.31,.52,.79]); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(d,u); r=np.where(roto,0,.036)[:,None,None]
        an=r*(np.cos(s.a)[None,:,None]*u[:,None]+np.sin(s.a)[None,:,None]*w[:,None]); setv(s.l,np.concatenate([A[:,None]+an,np.where(roto[:,None],A,B)[:,None]+an],0).reshape(-1,3))
# ---- muela de cuatro cúspides
def muela():
    h=.030; lo=V(-.72,-.72,-1.25); P=grid(lo,(.72,.72,.50),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; an=1-.16*ss(-Z,.0,.9); F=caja(P/np.stack([an,an,1+0*an],-1),(0,0,-.45),(.55,.52,.62),.26)
    for x in(-.27,.27):
        for y in(-.25,.25): F=smin(F,ball(P,(x,y,.06),(.25,.25,.24)),.07)
    F=F+.045*np.exp(-(np.abs(X)/.045)**2)*ss(Z,.0,.2)+.045*np.exp(-(np.abs(Y)/.045)**2)*ss(Z,.0,.2); return iso(F,lo,h)
# ---- esófago (y garganta) en corte: tubo blando que se aprieta por encima del bocado
class Tubo:
    def __init__(s,x0,z0,z1,nz,ng,gr,pal,rad,mt,nombre,pl=9):
        s.x0=x0; s.gr=gr; s.rad=rad; s.z=np.linspace(z0,z1,nz); s.fi=np.linspace(-np.pi/2,np.pi/2,ng); s.nz=nz; s.ng=ng; s.pl=pl; s.k=np.linspace(0,1,6)[1:]; s.nc=ng+10; s.no=noise3((nz,ng),(5,5),3); s.n2=noise3((nz,ng),(14,3),4)
        i,j=np.meshgrid(np.arange(nz-1),np.arange(s.nc-1),indexing='ij'); f=np.stack([i*s.nc+j,(i+1)*s.nc+j,(i+1)*s.nc+j+1,i*s.nc+j+1],-1).reshape(-1,4); s.o=mesh(nombre,s.vert(0),f,mt,attrs=dict(Col=pal(s).reshape(-1,3)))
    def vert(s,*a):
        r=s.rad(s.z,*a)[:,None]; F=s.fi[None]; p=(1+.055*np.sin(F*s.pl*2+.8*s.n2)+.012*s.no) if s.pl else 1+.01*s.no; q=r*p; x=q*np.sin(F); y=q*np.cos(F); Z=np.repeat(s.z[:,None],s.ng,1); iz=x[:,:1]-s.gr*s.k[None,::-1]; de=x[:,-1:]+s.gr*s.k[None]; zz=np.repeat(s.z[:,None],5,1); yy=.02*np.sin(zz*9)
        return np.stack([np.c_[iz,x,de]+s.x0,np.c_[yy,y,yy],np.c_[zz,Z,zz]],-1).reshape(-1,3)
def zboc(t): k=np.clip((t-1.30)/.95,0,1.2); return -6.6*float(k**1.55)-.12*float(ss(t,1.18,1.34))
def esc(t): return 1-.42*float(ss(t,1.28,1.72))
def r_eso(z,t=0):
    zb=zboc(t); base=1.02+1.9*ss(z,-2.9,-1.4); d=z-zb; en=float(ss(t,1.42,1.72)); on=np.exp(-((d-1.72)/.55)**2)+.35*np.exp(-((d-3.6)/.6)**2); r=base*(1-.80*en*np.clip(on,0,1)); r=r*(1-.22*ss(-d,1.2,2.2)*ss(-z,2.4,3.2)*(1-.3*np.sin(z*4+t*6))); return np.maximum(r,.16)
def construir():
    reset(**R); world((.12,.022,.022),.7); bpy.context.scene.cycles.transparent_max_bounces=14; fg=((.10,.008,.014),9,20)
    h=Humano(genero=0,edad=.12,pelo=None,centro='head',escala=12); med=Medallon(h,(.075,.004,.010),(.92,.42,.38),(.50,.10,.10),(1.,.78,.72),(.0,.85,.82),(.75,1,.98))
    for o in list(bpy.data.objects):
        if not o.name.startswith('mini_'): bpy.data.objects.remove(o)
    B=bpy.data.objects.new('bocado',None); bpy.context.scene.collection.objects.link(B)
    v,f,c=miga(); mg=mesh('miga',v,f,mat('miga',attr='Col',var=(5,.12),bump=((30,.22,'n'),(80,.10,'n')),rough=.30,coat=.75,sss=.15,sssr=(.10,.06,.03),rim=((1,.80,.55),.16,2.4)),attrs=dict(Col=c)); mg.parent=B
    co=Collares(); co.o.parent=B; co.l.parent=B; tj,abrir=tijeras(oro(.24)); tj.parent=B
    # paredes: garganta granate y tráquea con sus anillos de cartílago
    def pe(s):
        k=ss(np.sin(s.fi[None]*s.pl*2+.8*s.n2),-1,.6)[...,None]; inn=V(.17,.006,.018)*(1-k)+V(.40,.020,.040)*k; c=np.array([(.62,.13,.13),(.40,.035,.045),(.50,.07,.075),(.34,.028,.036),(.46,.075,.08)]); a=np.repeat(c[None,::-1],s.nz,0); return np.concatenate([a,inn,a[:,::-1]],1)
    mw=mat('eso',attr='Col',var=(3,.15),bump=((14,.25,'n'),(45,.12,'n')),rough=.22,coat=.9,rim=((1,.22,.20),.18,2.6),fog=fg,emit=lambda N,L,c:(.05,(1,.05,.07))); eso=Tubo(0,3.6,-13,520,150,.30,pe,r_eso,mw,'eso')
    ani=lambda z: ss(np.cos(z*2*np.pi/.46),.0,.45)
    def pt(s):
        a=ani(s.z)[:,None,None]; inn=V(.26,.030,.035)*(1-a)+V(.36,.085,.075)*a; e=V(.40,.06,.065)*(1-a)+V(.66,.50,.42)*a; return np.concatenate([np.repeat(e,5,1),np.repeat(inn,s.ng,1),np.repeat(e,5,1)],1)
    Tubo(-2.12,-3.15,-13,400,60,.17,pt,lambda z,*a: .50-.035*ani(z),mw,'tra',pl=0)
    lo=V(-3.2,-.5,-3.5); P=grid(lo,(-1.1,.9,-2.3),.04); vv,ff=iso(cadena(P,[(-2.75,.1,-3.12),(-2.3,.1,-2.95),(-1.75,.1,-2.95),(-1.42,.1,-3.08)],[.20,.17,.13,.09],14,.04),lo,.04); mesh('epi',vv,ff,mat('epi',(.52,.13,.11),rough=.22,coat=.9,rim=((1,.4,.35),.2,2.4),fog=fg))
    # lengua que empuja desde delante y arriba
    lo=V(-1.5,-1.0,-1.2); P=grid(lo,(1.5,1.0,1.2),.045); n=noise3(P.shape[:3],2.2,5); vv,ff=iso(ball(P,(0,0,0),(1.35,.85,1.0))+.05*np.exp(-(P[...,1]/.10)**2)*(P[...,2]<0)-.014*n,lo,.045); le=mesh('lengua',vv,ff,mat('lengua',(.50,.075,.080),bump=((26,.6,'v'),),rough=.25,coat=.8,sss=.2,sssr=(.1,.03,.02),rim=((1,.4,.35),.2,2.4)))
    # muelas en primer término
    mu,mf=muela(); md=mat('esmalte',(.72,.62,.48),var=(3,.08),rough=.10,coat=1,sss=.25,sssr=(.08,.06,.04),rim=((1,.85,.72),.30,2.2)); me=mat('encia',(.50,.075,.080),rough=.2,coat=.9,bump=((20,.15,'n'),)); DI=[]
    for sg in(1,-1):
        for x in(-1.16,0,1.16): DI.append((mesh('muela',mu*V(1,1,-sg),mf if sg<0 else mf[:,::-1],md),x,sg))
        g_=grid(V(-2.3,-.8,-.5),(2.3,.8,.5),.06); vv,ff=iso(caja(g_,(0,0,0),(2.2,.66,.36),.30)-.05*np.cos(g_[...,0]*2*np.pi/1.16),V(-2.3,-.8,-.5),.06); DI.append((mesh('encia',vv,ff,me),0,sg*3))
    # la saliva: volumen recalculado en cada cuadro, y gotas al vuelo
    ho=.050 if not Q else .065; lw=V(-1.46,-1.02,-1.72); PW=grid(lw,(1.46,.92,1.62),ho); WX,WY,WZ=PW[...,0],PW[...,1],PW[...,2]; vaso=(np.linalg.norm((PW-V(0,-.12,0))/V(1.32,.86,1.58),axis=-1)-1)*.9; nw=noise3(WX.shape,3.2,9)
    ola=mesh('ola',*ico(2),agua('ola',cen=(0,.46,.50),velo=.26,op=1.1,pot=1.7,fz=1.05,brillo=.32)); ola.parent=B; g=np.random.default_rng(21); iv,fi=ico(2); NG=90; J,DD=co.J,co.D
    G0=np.c_[g.uniform(.30,1.0,NG),g.uniform(-.8,.3,NG),g.uniform(.1,.6,NG)]; GV=np.c_[g.normal(-.5,1.1,NG),g.normal(-.25,.5,NG),g.uniform(.6,3.0,NG)]; GT=g.uniform(.10,.50,NG); GR=g.uniform(.012,.050,NG)
    for k in range(5): i=slice(60+k*6,66+k*6); GT[i]=CORTES[k]; G0[i]=J[k]; GV[i]=g.normal(0,1.0,(6,3))+V(0,-.5,.5); GR[i]*=.6      # salpicón de cada tijeretazo
    got=mesh('gotas',np.zeros((NG*len(iv),3)),(fi[None]+np.arange(NG)[:,None,None]*len(iv)).reshape(-1,3),agua('gotas',cen=(0,.50,.52),velo=.45,op=1.,pot=1.6,fz=1.1,brillo=.4)); got.parent=B
    def cresta(t): return -1.05+3.4*t,1.02*math.exp(-max(0,t-.42)*5.5)*float(ss(t,-.35,.05))
    def saliva(t):
        x,A=cresta(t); niv=-1.5+.85*float(ss(t,-.1,.55)); sl=math.exp(-max(0,t-.5)*1.6); H=niv+A*np.exp(-((WX-x)/np.where(WX<x,.62,.34))**2)+(.12*np.sin(WX*2.3+t*9)+.05*np.sin(WX*5-t*13+WY*3))*sl*float(ss(t,.35,.6))+.022*np.sin(WX*8+t*8)*np.cos(WY*7-t*6)+.10*float(ss(t,1.3,1.6))*np.sin(WX*3.2-t*15); F=(WZ-H)*.72
        if A>.12:                                               # labio que rompe y su hueco
            zc=niv+A; F=smin(F,ball(PW*V(1,.6,1),(x+.26,-.06,zc-.05),(.27,.7,.12*min(1,A*1.4)+.02)),.12); F=smax(F,-ball(PW*V(1,.4,1),(x+.50,0,zc-.42*A-.05),(.34,.9,.27*A+.02)),.08)
        return iso(smax(F+.022*nw*sl,vaso,.10),lw,ho)
    TI=.70                                                      # escala de las tijeras
    def pose(k): a=uni(EJES[k]); d=DD[k]; a=uni(a-d*(a@d)*.8); e=uni(d*.86+V(0,-.50,0)); e=uni(e-a*(e@a)); return a,np.cross(a,e),J[k]-a*.60*TI
    PO=[pose(k) for k in range(5)]
    L=[area((-2.6,-4.2,3.0),(0,0,0),1.5,170,(1,.88,.72)),area((2.6,-3.0,-.6),(0,0,0),1.4,60,(1,.55,.45)),area((.4,2.3,.9),(0,0,0),1.2,60,(1,.35,.28)),area((1.6,-2.4,3.4),(0,.2,0),.9,90,(1,.94,.86))]; L0=[V(*o.location) for o in L]
    l4=area((-1.2,-9.5,2.4),(0,-5.6,0),1.0,60,(1,.86,.72)); D=dust(26,(-1,-3.0,-1.5),(1,-.9,1.6),.008,(1,.75,.5),.7); vis=dict()
    def mover(t,u,toma):
        zb,e=zboc(t),esc(t); fa=float(ss(t,1.3,1.6)); B.location=(.05*math.sin(t*9)*fa,0,zb); B.scale=(e*(1-.06*fa),e*(1-.06*fa),e*(1+.05*fa)); B.rotation_euler=(0,.10*math.sin((t-1.3)*6)*fa,0)
        co.poner(t); v,f=saliva(t); m=ola.data; m.clear_geometry(); m.from_pydata(v,[],f); m.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); m.update()
        s=(t-GT)[:,None]; r=GR*ss(s[:,0],0,.05)*(1-ss(s[:,0],.45,.75)); p=G0+GV*s+V(0,0,-2.6)*s*s; r=r*(p[:,2]>-.8); setv(got,(p[:,None]+iv[None]*r[:,None,None]).reshape(-1,3))
        # tijeras: surfean la cresta, se plantan en la unión y cortan una y otra vez
        x,A=cresta(t); a0=uni((.75,-.1,.80)); n0=uni(np.cross(a0,uni((-.6,-.55,.6)))); S0=(a0,n0,V(min(x-.05,.1),-.50,-1.5+.85*float(ss(t,-.1,.55))+A+.22))
        k0=sum(t>T+.05 for T in CORTES)
        if k0==0: X0,X1,w=S0,PO[0],float(ss(t,.24,.47))
        elif k0<5: X0,X1,w=PO[k0-1],PO[k0],float(ss(t,CORTES[k0-1]+.05,CORTES[k0]-.10))
        else: X0=X1=PO[4]; w=0.
        a,n,p=[X0[i]*(1-w)+X1[i]*w for i in range(3)]; p=p-V(0,.22,0)*math.sin(math.pi*w)*(k0>0)-a*.10*math.sin(math.pi*w); a=uni(a); n=uni(n-a*(n@a)); y=np.cross(n,a); tj.rotation_mode='QUATERNION'; tj.rotation_quaternion=Matrix(np.stack([a,y,n],1).tolist()).to_quaternion(); tj.location=p; tj.scale=(TI,)*3
        ab=min(1-float(ss(t-T,-.085,0))*(1-float(ss(t-T,.05,.17))) for T in CORTES); abrir(.02+1.12*ab)
        setv(eso.o,eso.vert(t)); em=float(ss(t,1.16,1.50)); le.location=(-2.9+1.75*em,.1,2.6-.9*em+.18*zb); le.rotation_euler=(0,.5,0); le.hide_render=t<.9
        for o,x_,sg in DI:
            z=(.80-.30*float(ss(t,.02,.36)))*np.sign(sg); o.location=(0,-5.6,z+np.sign(sg)*1.02) if abs(sg)==3 else (x_,-5.6+.04*abs(x_),z); o.hide_render=t>.62
        for o,q in zip(L,L0): o.location=q+V(0,0,zb)
        l4.data.energy=230 if t<.62 else 0
        k=float(ss(t,.0,.50)); y=-10.7*(1-k)-4.75*k+.45*float(ss(t,.45,1.25)); q=float(ss(t,1.26,1.75)); y=y*(1-q)-6.1*q; cz=zb+.10*k+.24*float(ss(t,.88,1.10))*(1-q)-.35*q*(1-float(ss(t,1.6,2.2))); C=V(.25*float(ss(t,.4,1.2))*(1-q)-.38*q,y-.35*q,cz+.10*k); M=V(-.34*q,0,cz-.05*(1-q)+.15*q); le_=62*(1-k)+50*k
        fo=V(*B.location)+p*e; dF=float(np.linalg.norm(fo-C)); D_=min(.72*dF,max(.35,-6.5-y) if t<.40 else 99); km=float(ss(t,1.35,2.2)); pm=(V(-.80,-1.05)*(1-km)+V(-.02,-1.85)*km)*.14+V(-.03,.10); med.poner(C,M,D_,le_,pm); vis[toma]=vista(C,M,C,M,foco=fo,lente=le_,f=1.5+18*float(ss(t,.06,.18)*(1-ss(t,.38,.46)))); drift(D,t)
    mover(0,0,'t1'); return mover,vis
