from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# De la nariz de cristal a la gruta rosa carne: una fosa alta y estrecha (tabique liso a un lado, tres cornetes al otro) y, en lo más
# alto, el parche de cilios donde se enganchan los olores. Todo se mide en cm desde el hueso de la cabeza y se multiplica por K.
K_=.64; LEN=24
FON=(.012,.050,.012)
def nl(m): return m.node_tree.nodes,m.node_tree.links
def at_(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: L.new(f,x.inputs[0])
    return x.outputs[0]
def emi(N,c,k=1.,L=None):
    e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[1].default_value=k
    if isinstance(c,tuple): e.inputs[0].default_value=(*c,1)
    else: L.new(c,e.inputs[0])
    return e.outputs[0]
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def plano(n,c,k=1.):
    m,N,L,o=nuevo(n); L.new(emi(N,c,k),o.inputs[0]); return m
def fres(N,L,pot,b=.5):
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=b; return nodo_mat(N,L,'POWER',lw.outputs['Facing'],pot)
def cristal(n,col=(1.,.86,.76),op=.8,pot=2.3,fz=.8,bri=.12,fuera=False):
    m,N,L,o=nuevo(n); f=fres(N,L,pot); tr=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.10
    k=nodo_mat(N,L,'MULTIPLY',f,op); r=nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'ADD',.2,f),bri)
    if fuera: a=at_(N,'fuera'); k=nodo_mat(N,L,'MULTIPLY',k,a); r=nodo_mat(N,L,'MULTIPLY',r,a)
    L.new(mezcla(N,L,r,mezcla(N,L,k,tr.outputs[0],emi(N,col,fz)),g.outputs[0]),o.inputs[0]); return m

# ---------- la fosa
PERF=curve(np.array([(-9.2,-.10),(-9.75,.75),(-9.55,1.7),(-9.1,2.7),(-8.45,3.6),(-7.6,4.18),(-6.7,4.32),(-5.8,4.15),(-4.8,3.5),(-3.9,2.6),(-3.2,1.95),(-2.4,1.5)]),70)
PERF=np.r_[PERF,[(-2.2,.9),(-2.4,-.1),(-3.4,-.22),(-6.,-.20),(-8.2,-.18)]]
def sdpol(Y,Z,p):
    d=np.full(Y.shape,1e9); s=np.ones(Y.shape)
    for i in range(len(p)):
        a,b=p[i],p[i-1]; e=b-a; wy,wz=Y-a[0],Z-a[1]; t=np.clip((wy*e[0]+wz*e[1])/(e@e),0,1); d=np.minimum(d,(wy-e[0]*t)**2+(wz-e[1]*t)**2)
        c1=Z>=a[1]; c2=Z<b[1]; c3=e[0]*wz>e[1]*wy; s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)
def ancho(z): return np.interp(z,[-.3,.6,2.,3.4,4.3],[1.95,2.1,1.75,1.35,1.0])
CORN=((1.05,1.,-8.55,-3.0,.17),(2.45,.80,-7.7,-3.6,.14),(3.42,.50,-6.3,-4.3,.10))     # altura, tamaño, desde y, hasta y, grosor
def fosa():
    h=.05 if not Q else .08; lo=V(-.25,-10.9,-4.2); P=grid(lo,V(2.7,-1.,4.9),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    s2=sdpol(Y[0],Z[0],PERF)[None].astype(np.float32); w=ancho(Z).astype(np.float32); sm=lambda a,b,k: -smin(-a,-b,k)
    A=sm(sm(np.broadcast_to(s2,X.shape),X-w,.35),.06-X,.22)
    A=smin(A,cadena(P,[(.92,-10.35,-.75),(.90,-10.05,-.05),(.86,-9.55,.55),(.75,-8.7,1.15)],[.40,.42,.50,.55],14,.05),.25)       # vestíbulo
    A=smin(A,cadena(P,[(.95,-2.9,1.0),(.95,-2.5,.1),(.95,-2.4,-1.6),(.95,-2.5,-4.6)],[.80,.85,.85,.80],14,.05),.35)            # hacia la garganta
    C=None
    for zc,k,y0,y1,gr in CORN:
        zz=zc+.10*np.sin((Y-y0)/(y1-y0)*np.pi); yy=np.clip((Y-(y0+y1)/2)/((y1-y0)/2),-1,1); kk=.12+.88*np.clip(1-np.abs(yy)**3.2,0,1)**.55; u=(X-w)/kk; v=(Z-zz)/kk; d=None
        arco=curve(np.array([(.25,.30),(-.35,.42),(-.90,.30),(-1.14,-.15),(-1.02,-.60),(-.70,-.74)])*k,12)                      # sale de la pared y se enrolla hacia abajo
        for i in range(11):
            a,b=arco[i],arco[i+1]; e=b-a; t=np.clip(((u-a[0])*e[0]+(v-a[1])*e[1])/(e@e),0,1); q=np.sqrt((u-a[0]-t*e[0])**2+(v-a[1]-t*e[1])**2)-gr*(1+.35*math.sin(i/10*3.1)); d=q if d is None else np.minimum(d,q)
        d=d*kk+np.maximum(0,np.maximum(y0-Y,Y-y1)); C=d if C is None else np.minimum(C,d)
    n=noise3(X.shape,.16/h,2); C=C+n*.022
    F=-sm(A,-C,.10); v,f=iso(F,lo,h); g=np.stack([samp(q,v,lo,h) for q in np.gradient(F,h)],-1); g/=np.linalg.norm(g,axis=1)[:,None]+1e-9
    c=v[f].mean(1); f=f[~((c[:,2]<-.42)&(c[:,1]<-8.6))&(c[:,2]>-4.0)]                                                         # el agujero de la nariz y la garganta quedan abiertos
    return v,f,g,samp(C,v,lo,h),samp(n,v,lo,h)

def ico_mini(h):
    """Medallón fijo: el perfil de la cabeza con un punto encendido en la nariz."""
    from scipy.ndimage import binary_closing,binary_fill_holes
    fp=humano._datos()['f_piel'].astype(int); p=(h.v0-V(0,-.045,.712))*12; q=p[fp]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9):
            s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=14)|(im>0)).astype(float); im[:,:24]=0
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.6),.5),key=len)[::3]/62-V(2,2.4)
    if np.allclose(c[0],c[-1]): c=c[:-1]
    c=c*.140+V(-.03,.10); n=len(c); K=[]; an=np.linspace(0,2*np.pi,61)[:-1]; a2=np.linspace(0,2*np.pi,61)
    K.append((mesh('mini_f',np.c_[.34*np.cos(an),.34*np.sin(an),0*an],[list(range(60))],plano('mf',(.010,.040,.008))),0)); K.append((mesh('mini_a',*tube(np.c_[.34*np.cos(a2),.34*np.sin(a2),0*a2],.010,8),plano('ma',(.95,.84,.70),.9)),.01))
    K.append((mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.075,.20,.055),.8),smooth=False),.01)); K.append((mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',(1.,.92,.80),1.)),.015))
    v,f=ico(3); pt=mesh('mini_pt',v*[.040,.040,.02],f,plano('mt',(1,.35,.22),1.6)); K.append((pt,.04)); q=V((-9.6*.12)*.140-.03,((.630-.712)*12+.10+1.6*.12)*.140+.10); return K,pt,q

def pizza():
    """Porción gigante con la punta hacia la nariz: masa, borde, queso que rebosa, salami y albahaca."""
    h=.0125 if not Q else .02; lo=V(-.66,-.80,-.03); P=grid(lo,V(.66,.72,.40),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44; sh=X.shape
    n=noise3(sh,.055/h,3); n2=noise3(sh,.022/h,4); n3=noise3(sh,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05)
    masa=np.maximum(np.maximum(bor+.008*n,R_-L_),np.maximum(Z-.085,-Z+.012*np.clip(n,-1,1))); cor=np.maximum(np.sqrt((R_-L_-.02)**2+((Z-.105)*1.05)**2)-(.115+.018*n3+.008*n),bor-.02)
    q=np.maximum(np.maximum(bor-.030-.022*n3,R_-L_+.05),np.abs(Z-.098-.010*n-.006*n2)-.030); F=smin(masa,cor,.035); pep=None; cs=[(-.13,.13,.115),(.17,.02,.105),(-.02,-.25,.100),(.19,.29,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.134-.34*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    T=smin(F,q,.012); G=np.minimum(T,pep); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,dq,dp=s(F),s(q),s(pep); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.52,.22,.065),(len(v),1)); tost=ss(nn+.6*m3+7*(v[:,2]-.12),.5,2.2)[:,None]*(r>L_-.12)[:,None]; c=c*(1-.78*tost)+V(.12,.032,.010)*.78*tost
    qk=ss(dm-dq,-.004,.006)[:,None]; qc=V(.80,.50,.19)*(1+.10*nn[:,None]); tz=ss(m3+.5*m2,.9,1.7)[:,None]; qc=qc*(1-.6*tz)+V(.52,.17,.035)*.6*tz; c=c*(1-qk)+qc*qk
    c=np.where((dp<np.minimum(dq,dm)-.002)[:,None],V(.42,.026,.014)*(1+.25*np.clip(m2,-1,1.5)[:,None]),c)
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.12),bump=((60,.18,'n'),(22,.12,'n')),rough=.55,coat=.12,spec=.3,emit=lambda N,L,q:(.35,at_(N,'Col','Color'))),attrs={'Col':np.clip(c,0,1)})

# ---------- cámara montada en la voluta: tiempo, posición (cm), rumbo, elevación, balanceo
CAMK=np.array([(-.1,8.2,-14.0,-2.9,69.,14.,0),(.20,7.4,-14.0,-3.3,64.,17.,0),(.50,3.6,-13.4,-3.5,38.,36.,-4),(.76,1.10,-11.75,-2.30,5.,49.,-6),(1.00,.95,-11.05,-1.42,1.,48.,-4),(1.12,.90,-10.30,-.50,0.,45.,-3),
               (1.24,.80,-9.80,.25,-4.,36.,2),(1.40,.66,-9.45,.80,-5.,40.,6),(1.58,.58,-9.20,1.20,-4.,43.,3),(1.78,.55,-9.05,1.42,-3.,44.,-1),(2.1,.54,-8.85,1.66,-2.,45.,-3)])
from scipy.interpolate import PchipInterpolator
_ck=PchipInterpolator(CAMK[:,0],CAMK[:,1:])
def camara(t):
    x=_ck(t); a,e,r=np.radians(x[3:]); fr=V(-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr)
    de,ar=de*math.cos(r)+ar*math.sin(r),ar*math.cos(r)-de*math.sin(r); return x[:3]*K_,fr,de,ar

VIA=curve(np.array([(-.4,-16.4,-4.6),(.7,-13.0,-3.6),(.92,-10.5,-1.0),(.86,-9.6,.45),(.60,-8.7,1.35),(.50,-7.8,2.0),(.52,-7.0,2.9),(.55,-6.75,4.0)]),300)   # del plato al techo
SALE=curve(np.array([(-.4,-16.4,-4.6),(.7,-13.0,-3.6),(.92,-10.5,-1.0),(.86,-9.6,.45),(.55,-8.2,1.2),(.45,-6.2,1.3),(.50,-4.2,1.0),(.9,-2.8,.4),(.95,-2.4,-2.)]),200)                           # las que siguen de largo a la garganta
def en(c,s): s=np.clip(s,0,1)*(len(c)-1); i=np.minimum(s.astype(int),len(c)-2); f=(s-i)[...,None]; return c[i]*(1-f)+c[i+1]*f

def construir():
    reset(**R); world(FON,1.); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=20; g=np.random.default_rng(8)
    # fondo albahaca con un halo
    m,N,L,o=nuevo('fondo'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=1; r.inputs[2].default_value=15; L.new(le.outputs['Value'],r.inputs[0])
    x=N.new('ShaderNodeMix'); fmx=x; x.data_type='RGBA'; L.new(r.outputs[0],x.inputs[0]); x.inputs[6].default_value=(.050,.150,.028,1); x.inputs[7].default_value=(.008,.032,.008,1); L.new(emi(N,x.outputs[2],1.,L),o.inputs[0])
    fo=mesh('fondo',[(-90,0,-90),(90,0,-90),(90,0,90),(-90,0,90)],[(0,1,2,3)],m); fo.location=(-14,5,0); fo.rotation_euler=(0,0,math.radians(60))
    # cabeza de cristal
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,ropa=None,centro='head',escala=100*K_,piel=cristal('piel_v',fuera=True)); h.poner({},{})
    piel=h.partes[0][0]; us=h.partes[0][1]; p=(h.v0[us]-h.cab[h.hue.index('head')])*100; d=np.linalg.norm((p*[0,1,1]+np.abs(p)*[1,0,0]-V(.93,-10.05,.02))*[1.15,.85,.9],axis=1); fu=np.zeros(len(us),np.float32); piel.data.attributes['fuera'].data.foreach_get('value',fu); piel.data.attributes['fuera'].data.foreach_set('value',(fu*ss(d,.34,.44)).astype(np.float32))
    for q in h.partes[1:]: q[0].hide_render=True
    h.pelo.hide_render=True; mo=cristal('ojo_v',op=.6,pot=1.3)
    for q in h.ojos: q.data.materials[0]=mo
    piel.visible_shadow=False
    # la gruta
    v,f,nor,dc,rel=fosa(); n=len(v); parche=ss(v[:,2],3.92,4.08)*(1-ss(np.hypot((v[:,1]+6.85)/.74,(v[:,0]-.50)/.50),.72,1.05))*ss(-nor[:,2],.2,.55)
    esc=ss(dc,.10,-.0)                                                                                    # 1 en los cornetes
    hueco=np.clip(ss(v[:,0],.95,1.8),0,1); borde=esc*(1-ss(v[:,0],.75,1.35)); cal=np.exp(-np.linalg.norm(v-V(.9,-10.2,-.3),axis=1)/1.25); fondo_=ss(v[:,1],-5.6,-2.6)
    col=V(.36,.055,.042)*(1-esc[:,None])+V(.52,.105,.075)*esc[:,None]; col=col*(1-.72*(hueco*(1-.35*esc))[:,None])*(1-.55*fondo_[:,None])*(1+.10*rel[:,None]); col=col*(1-parche[:,None])+V(.42,.075,.050)*parche[:,None]
    luz=V(.120,.014,.010)*(1-.6*hueco[:,None])+V(.250,.040,.026)*borde[:,None]; luz=luz*(1-.85*fondo_[:,None])+V(.85,.22,.06)*(cal*.30)[:,None]+V(.10,.018,.012)*parche[:,None]
    m,N,L,o=nuevo('gelatina'); P=N.new('ShaderNodeBsdfPrincipled'); L.new(at_(N,'Col','Color'),P.inputs['Base Color']); P.inputs['Roughness'].default_value=.24; P.inputs['Coat Weight'].default_value=.8; P.inputs['Coat Roughness'].default_value=.07
    P.inputs['Subsurface Weight'].default_value=0; co=N.new('ShaderNodeTexCoord').outputs['Object']; pr=None
    for s_,st in((9,.10),(3.2,.16)):
        t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=s_; t.inputs['Detail'].default_value=4; L.new(co,t.inputs['Vector']); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=st; b.inputs['Distance'].default_value=.10; L.new(t.outputs[0],b.inputs['Height'])
        if pr: L.new(pr,b.inputs['Normal'])
        pr=b.outputs[0]
    L.new(pr,P.inputs['Normal']); ad=N.new('ShaderNodeAddShader'); L.new(P.outputs[0],ad.inputs[0]); L.new(emi(N,at_(N,'Luz','Color'),1.,L),ad.inputs[1])
    a2=N.new('ShaderNodeAddShader'); L.new(ad.outputs[0],a2.inputs[0]); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.40,.28,1); L.new(nodo_mat(N,L,'MULTIPLY',fres(N,L,2.6),.20),e.inputs[1]); L.new(e.outputs[0],a2.inputs[1])
    tr=N.new('ShaderNodeBsdfTransparent'); den=mezcla(N,L,at_(N,'vent'),a2.outputs[0],tr.outputs[0])
    # vista desde fuera (cara trasera): vidrio verde con los pliegues dibujados por el borde
    t2=N.new('ShaderNodeBsdfTransparent'); t2.inputs[0].default_value=(1.,.78,.72,1); fue=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',fres(N,L,1.5),.75),t2.outputs[0],emi(N,(1.,.30,.20),.75))
    ge=N.new('ShaderNodeNewGeometry'); L.new(mezcla(N,L,ge.outputs['Backfacing'],den,fue),o.inputs[0])
    techo=ss(v[:,2],3.2,3.9)*ss(-nor[:,2],-.1,.35)*ss(-v[:,1],5.0,5.8); cav=mesh('gruta',v*K_,f,m,attrs={'Col':np.clip(col,0,1),'Luz':luz,'vent':techo*.66}); cav.visible_shadow=False
    otra=mesh('otra',v*[-K_,K_,K_],f[:,::-1],m,attrs={'Col':np.clip(col,0,1),'Luz':luz,'vent':np.full(n,.8)}); otra.visible_shadow=False
    an=np.linspace(0,2*np.pi,50); aro=V(.92,-10.16,-.42)+np.c_[.44*np.cos(an),.47*np.sin(an),.06*np.cos(an)]; ma=mat('aro',(.60,.20,.13),rough=.15,coat=1,emit=lambda N,L,c:(.40,(1.,.52,.36)))
    aros=[mesh('aro',*tube(aro*[s_,1,1]*K_,.062*K_,14),ma) for s_ in(1,-1)]
    # techo: hueso con agujeritos, fibras que lo cruzan y bulbo
    hh=.04; lo=V(-.15,-8.3,4.1); P_=grid(lo,V(1.5,-5.3,5.0),hh); X,Y,Z=P_[...,0],P_[...,1],P_[...,2]; zt=np.interp(Y,PERF[:70,0],PERF[:70,1]).astype(np.float32); F=np.maximum(np.maximum(np.abs(Z-zt-.24)-.07,.55*(np.sqrt(((X-.55)/.95)**2+((Y+6.8)/1.42)**2)-1)),-.1-X); ag=[]
    for i in range(3):
        for j in range(7): ag.append((.24+.32*i+.06*(j%2)+g.uniform(-.04,.04),-7.75+.32*j+g.uniform(-.04,.04)))
    for a,b in ag: F=np.maximum(F,-(np.sqrt((X-a)**2+(Y-b)**2)-.085))
    m,N,L,o=nuevo('hueso'); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,nodo_mat(N,L,'ADD',.12,nodo_mat(N,L,'MULTIPLY',fres(N,L,1.6),.38)),tr.outputs[0],emi(N,(.85,.62,.46),.7)),o.inputs[0])
    vb,fb=iso(F,lo,hh); mesh('hueso',vb*K_,fb,m).visible_shadow=False
    # cilios: penachos finísimos y cortos, solo en el parche
    cand=np.where(parche>g.uniform(.15,.85,n))[0]; ntu=520 if not Q else 300; idx=g.choice(cand,ntu,replace=True); nc=9; nc_s=8; raiz=np.repeat(v[idx]+g.normal(0,.018,(ntu,3))*[1,1,0],nc,0); nrm=np.repeat(nor[idx],nc,0); mm=len(raiz)
    fan=g.normal(0,1,(mm,3)); fan-=nrm*(fan*nrm).sum(1)[:,None]; fan*=.45; lar=g.uniform(.09,.17,mm)*(.45+.55*np.repeat(ss(parche[idx],.2,.9),nc)); fas=raiz@V(5.,4.,3.)+g.uniform(0,.8,mm); s_=np.linspace(0,1,nc_s); u_=np.cross(nrm,[.3,.9,.2]); u_/=np.linalg.norm(u_,axis=1)[:,None]; w_=np.cross(nrm,u_)
    def cilios(t,golpe):
        """golpe = [(centro, segundos desde que encajó)]"""
        am=np.full(mm,.05)
        am=am[:,None]*s_[None]**1.6*np.sin(t*7+fas[:,None]-s_[None]*2.2); ot=.03*s_[None]**1.6*np.cos(t*5+fas[:,None]*1.7)
        for c,q in golpe:
            if q>0: k=np.exp(-(np.linalg.norm(raiz-c,axis=1)/.26)**2)*math.exp(-q*3.2)*.17; am=am+k[:,None]*s_[None]**1.3*np.sin(q*58-s_[None]*2.)
        c=raiz[:,None]+nrm[:,None]*(lar[:,None]*s_[None])[...,None]*.95+fan[:,None]*(lar[:,None]*s_[None]**1.5)[...,None]+u_[:,None]*am[...,None]+w_[:,None]*ot[...,None]-V(0,0,1)*(.03*s_[None]**2)[...,None]
        a=np.arange(4)*np.pi/2; gr=(.0036*(1-.55*s_**2))[None,:,None,None]
        return (c[:,:,None]+gr*(np.cos(a)[None,None,:,None]*u_[:,None,None]+np.sin(a)[None,None,:,None]*w_[:,None,None])).reshape(-1,3)
    b=(np.arange(mm)[:,None,None]*nc_s+np.arange(nc_s-1)[None,:,None])*4; j=np.arange(4)[None,None]; fc=np.stack([b+j,b+(j+1)%4,b+4+(j+1)%4,b+4+j],-1).reshape(-1,4)
    cc=np.repeat(np.linspace(0,1,nc_s)[None],mm,0).ravel().repeat(4)[:,None]; ccol=V(.26,.050,.034)*(1-cc)+V(.50,.20,.145)*cc
    mc,N,L,o=nuevo('cilio'); di=N.new('ShaderNodeBsdfTranslucent'); L.new(at_(N,'Col','Color'),di.inputs[0]); ad=N.new('ShaderNodeAddShader'); L.new(di.outputs[0],ad.inputs[0]); L.new(emi(N,at_(N,'Col','Color'),.42,L),ad.inputs[1]); L.new(mezcla(N,L,at_(N,'op'),N.new('ShaderNodeBsdfTransparent').outputs[0],ad.outputs[0]),o.inputs[0])
    cil=mesh('cilios',cilios(0,[])*K_,fc,mc,attrs={'Col':np.tile(ccol,1),'op':(.60-.28*cc[:,0])}); cil.visible_shadow=False
    # película de moco: sigue la pared a la altura de las puntas, casi invisible, solo brilla
    fm=f[(parche[f]>.10).all(1)]; us_,inv=np.unique(fm,return_inverse=True); fm=inv.reshape(fm.shape); vm=v[us_]+nor[us_]*(.135*ss(parche[us_],.10,.6)+.006*np.sin(v[us_,1]*21+3*np.sin(v[us_,0]*17)))[:,None]
    m,N,L,o=nuevo('moco'); gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.09; gl.inputs[0].default_value=(1,.92,.86,1); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(1,.95,.92,1); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=7; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],t.inputs['Vector']); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.08; L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],gl.inputs['Normal'])
    L.new(mezcla(N,L,nodo_mat(N,L,'ADD',.07,nodo_mat(N,L,'MULTIPLY',fres(N,L,2.2),.45)),tr.outputs[0],gl.outputs[0]),o.inputs[0]); mesh('moco',vm*K_,fm,m).visible_shadow=False
    gi_=np.array([(2.48,.15,0),(2.30,-.45,0),(2.65,.50,0)]); pie=np.repeat(raiz,nc_s*4,0)
    # moléculas de olor: anillo de seis carbonos con una cadena corta (blancos) y dos oxígenos (tomate), unidos por varillas
    vi,fi=ico(3); ro=mat('olor_r',(.62,.030,.014),rough=.16,coat=1,rim=((1,.30,.16),.6,2.2),emit=lambda N,L,c:(.55,(.85,.045,.015))); bl=mat('olor_b',(.80,.74,.64),rough=.2,coat=.8,emit=lambda N,L,c:(.40,(.95,.86,.72)))
    an6=np.radians(np.arange(6)*60+30); CB=[V(1.75*math.cos(a),1.75*math.sin(a),0) for a in an6]+[V(0,-3.45,0),V(1.45,-4.30,.35)]; OX=[V(-1.45,-4.30,-.2),V(3.0,1.75,0)]; en_=[(CB[i],CB[(i+1)%6]) for i in range(6)]+[(CB[4],CB[6]),(CB[6],CB[7]),(CB[6],OX[0]),(CB[0],OX[1])]
    cm=V(.3,-.9,0); ro_=mesh('rojo',*join([(vi*.98+p-cm,fi) for p in OX]),ro); bl_=mesh('blanco',*join([(vi*.80+p-cm,fi) for p in CB]+[(tv,np.r_[tf[:,:3],tf[:,[0,2,3]]]) for tv,tf in (tube(np.linspace(a-cm,b_-cm,4),.27,8) for a,b_ in en_)]),bl)
    for q in(ro_,bl_): q.location=(0,0,-999)
    NM=11; NP=3; mol=[(inst(ro_.data,(0,0,-99)),inst(bl_.data,(0,0,-99))) for _ in range(NM)]; gi=g.uniform(0,6.28,(NM,3)); ra=g.uniform(.1,1,NM); fa=g.uniform(0,6.28,NM)
    tac=v[cand]; meta=[]                                                                                # solo unas pocas encajan, y bien repartidas
    for k in range(NP):
        q=V((.52,.26,.78)[k],(-6.95,-7.25,-6.55)[k],4.2); i=np.argmin(np.linalg.norm(tac-q,axis=1)); meta.append(v[cand[i]]+nor[cand[i]]*.27)
    lleg=np.array([1.50,1.70,1.90]); tam=np.where(np.arange(NM)<NP,.043,g.uniform(.036,.046,NM))
    # fibras: del parche, por un agujero del hueso, hacia arriba
    fib=[]
    NF=4                                                                                                # de cada molécula, cuatro fibras: cada una por su agujero del hueso
    for k in range(NP):
        q=meta[k]
        for a in sorted(ag,key=lambda c:math.hypot(c[0]-q[0],c[1]-q[1]))[:NF]:
            z=float(np.interp(a[1],PERF[:70,0],PERF[:70,1])); dx,dy=a[0]-.5,a[1]+6.85; fib.append(curve([q+V(0,0,.24),(a[0],a[1],z+.10),(a[0],a[1],z+.38),(.5+dx*.75,-6.85+dy*.7,z+.95),(.5+dx*.34,-6.95+dy*.30,z+1.75),(.5+dx*.24,-7.45+dy*.2,z+2.8),(.5+dx*.24,-10.2+dy*.2,z+4.6)],60))
    mf,N,L,o=nuevo('fibra'); L.new(emi(N,at_(N,'Col','Color'),1.,L),o.inputs[0]); fv=[tube(c*K_,.019*K_,8) for c in fib]; va,fa_=join(fv); fibr=mesh('fibras',va,fa_,mf,attrs={'Col':np.zeros((len(va),3))}); ss_=np.tile(np.repeat(np.linspace(0,1,60),8),NP*NF); kk=np.repeat(np.arange(NP),480*NF)
    pul=[mesh('pulso',ico(3)[0],ico(3)[1],plano('pu',(.72,1.,.42),2.2)) for _ in range(NP)]
    # vapor: nubecillas que miran a la cámara
    m,N,L,o=nuevo('vapor'); oi=N.new('ShaderNodeObjectInfo'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); no=N.new('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=1.7; no.inputs['Detail'].default_value=3; no.inputs['Distortion'].default_value=1.2; L.new(co,no.inputs['Vector']); L.new(nodo_mat(N,L,'MULTIPLY',oi.outputs['Random'],50),no.inputs['W'])
    def rg(x,a,b):
        r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=a; r.inputs[2].default_value=b; L.new(x,r.inputs[0]); return r.outputs[0]
    al=nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rg(le.outputs['Value'],1,.05),rg(no.outputs[0],.36,.68)),oi.outputs['Alpha']); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,tr.outputs[0],emi(N,(1,.93,.80),.95)),o.inputs[0])
    qd=mesh('nube',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m); qd.location=(0,0,-999); NN=52; nub=[inst(qd.data,(0,0,-99)) for _ in range(NN)]; nf=g.uniform(0,6.28,NN); nr=np.sqrt(g.random(NN))
    piz=pizza(); piz.scale=(2.5,)*3; piz.location=V(-1.0,-13.9,-4.7)*K_; piz.rotation_euler=(math.radians(-14),math.radians(-74),math.radians(172))
    # luces
    c0=V(0,-9,1)*K_; area(V(9,-18,10)*K_,c0,3,420,(1,.93,.80)); area(V(-9,2,9)*K_,c0,3,500,(1,.84,.74)); area(V(3,-19,-1)*K_,V(1.5,-17,-7)*K_,3,160,(1,.75,.5)); lin=area(V(.9,-10.6,-1.2)*K_,V(.7,-8,1.4)*K_,.6,26,(1,.58,.30)); lin.visible_glossy=False
    lt=area(V(.5,-6.8,5.6)*K_,V(.5,-6.8,3)*K_,1.2,26,(1,.86,.70)); lc=area((0,0,0),(0,1,0),.25,3.5,(1,.97,.86)); pad=bpy.data.objects.new('voluta',None); sc.collection.objects.link(pad); pad.rotation_mode='QUATERNION'; foco=bpy.data.objects.new('foco',None); sc.collection.objects.link(foco)
    MK,mpt,mq=ico_mini(h)
    def mover(t,u,toma):
        C,fr,de,ar=camara(t); K=sc.camera
        if K:                                                                                            # la cámara de la toma está quieta mirando a +Y y viaja montada en `pad`
            K.parent=pad; K.data.dof.focus_object=foco
        G=np.stack([de,fr,ar],1); pad.location=C; pad.rotation_quaternion=Matrix(G.tolist()).to_quaternion()
        foco.location=C+fr*float(np.interp(t,[0,.5,.76,1.0,1.3,1.6,2.],[5.8,3.2,1.5,1.0,1.6,2.2,2.0])); lc.location=C-fr*.05+ar*.10+de*.05; lc.rotation_mode='QUATERNION'; lc.rotation_quaternion=Vector(fr).to_track_quat('-Z','Y'); lc.data.energy=3.5*float(ss(t,.8,1.1))
        k=float(ss(t,.80,1.10)); fmx.inputs[6].default_value=(*(V(.050,.150,.028)*(1-k)+V(.20,.022,.016)*k),1); fmx.inputs[7].default_value=(*(V(*FON)*(1-k)+V(.06,.006,.005)*k),1); sc.world.node_tree.nodes['Background'].inputs[0].default_value=fmx.inputs[7].default_value         # albahaca fuera, carne dentro
        dentro=t>1.10; piel.hide_render=dentro; otra.hide_render=dentro
        for q in aros: q.hide_render=t>1.13
        for q in h.ojos: q.hide_render=dentro
        # moléculas
        gol=[]
        for k,(a,b) in enumerate(mol):
            r=tam[k]
            if k<NP:
                x=(t-lleg[k])/1.15+1; q=en(VIA,np.array(min(1,x)**.9 if x>0 else 0.)); w=float(ss(x,.72,1.)); hel=(1-w)*V(.24*math.cos(fa[k]+x*13),.28*math.sin(fa[k]+x*13),.24*math.cos(fa[k]*2+x*11)); q=(q+hel)*(1-w)+meta[k]*w
                z=t-lleg[k]
                if z>0: q=meta[k]+V(.05*math.sin(z*50),.02*math.cos(z*43),.045*math.sin(z*37))*math.exp(-z*5); gol.append((meta[k],z))
                gg=gi_[k]+V(1,.7,.4)*(4*min(0,z))
            else:
                x=((fa[k]/6.28+t*(.42+.16*ra[k]))%1); q=en(SALE,np.array(x)); amp=float(ss(x,.0,.2)); reb=abs(math.sin(x*15+fa[k]))
                q=q+V((.34*reb-.17)*(.6+.4*amp),.30*math.sin(fa[k]*3+x*9),(.25+1.0*ra[k]*float(ss(x,.55,.68)*(1-ss(x,.78,.92))))*math.sin(fa[k]*2+x*10)); gg=gi[k]+V(3,2,4)*x*3; r=r*float(ss(x,0,.05)*(1-ss(x,.9,1)))
            dd=np.linalg.norm(q*K_-C); r=r*float(ss(dd,.25,.95))*(1+1.5*(1-float(ss(q[1],-12.6,-10.6))));
            for o in(a,b): o.location=q*K_; o.rotation_euler=gg; o.scale=(max(1e-4,r*K_),)*3
        setv(cil,cilios(t,gol)*K_); br=np.zeros(len(pie))                                                  # el pelillo que recibe la molécula se enciende
        for c,z in gol: br=np.maximum(br,np.exp(-(np.linalg.norm(pie-c,axis=1)/.32)**4)*float(ss(z,0,.08)))
        cil.data.attributes['Col'].data.foreach_set('color',np.c_[ccol*(1+.4*br[:,None])+br[:,None]*V(.55,.42,.30)*cc,np.ones(len(cc))].astype(np.float32).ravel()); cil.data.update_tag()
        # fibras: se encienden desde la molécula que acaba de encajar
        av=np.array([1.7*float(ss(t-lleg[k],.05,.62)) for k in range(NP)]); on=ss(av[kk]-ss_,-.02,.10); fr_=np.exp(-((ss_-av[kk])/.07)**2)*(av[kk]>.01)
        fibr.data.attributes['Col'].data.foreach_set('color',np.c_[V(.34,.17,.12)*(1-on[:,None])+on[:,None]*V(.46,1.50,.14)+fr_[:,None]*V(1.,1.6,.6),np.ones(len(ss_))].astype(np.float32).ravel()); fibr.data.update_tag()
        for k,o in enumerate(pul):
            a=av[k]; o.location=en(fib[k*NF],np.array(min(1,a)))*K_; o.scale=(.034*K_*float(ss(a,.0,.08)*(1-ss(a,.95,1.05)))+1e-4,)*3
        # vapor
        for k,o in enumerate(nub):
            x=(k*.618+t*.62)%1; c=VIA if k%3 else SALE; q=en(c,np.array(x)); fuera=1-float(ss(x,.18,.42)); rr=nr[k]*(.95*fuera+.26*(1-fuera)); w=nf[k]+x*14; q=q+V(rr*math.cos(w),.35*rr*math.sin(w*.7),rr*math.sin(w))
            q=q*K_; d=C-q; dd=np.linalg.norm(d); o.location=q; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector(d).to_track_quat('Z','Y'); o.scale=((1.25*fuera+.42*(1-fuera))*K_*(.7+.5*ra[k%NM]),)*3; o.color=(1,1,1,(.62*fuera+.20*(1-fuera))*math.sin(math.pi*x)**.5*float(ss(dd,.3,.9)))
        # medallón
        O=C+fr*.30+de*.056+ar*.150; H=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion(); s=.0932
        for o,dz in MK: o.rotation_mode='QUATERNION'; o.rotation_quaternion=H; o.location=O-fr*dz*s; o.scale=(s,)*3
        k=1+.25*math.sin(t*9); mpt.location=O+(de*mq[0]+ar*mq[1])*s-fr*.04*s; mpt.scale=(s*k,)*3
    return mover,{'t1':vista((0,0,0),(0,1,0),lente=LEN,f=9)}
