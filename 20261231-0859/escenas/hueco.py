from lib import *
from scipy.interpolate import PchipInterpolator
# La uva por dentro, abierta como una casa de muñecas: una sola capa de células en cuña alrededor del hueco.
# t1: el saquito de la base se rasga, el calcio sube por la célula y abre la puerta. t2: cloruro, sodio, agua: el hueco se llena.
R0,BU,R1,GAP,TH,RD=1.62,.27,3.45,.150,.085,.215; RA=R0-BU; NR=10
AGUA=V(.0,.42,.40)
# ---------------------------------------------------------------- nodos
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nodos(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: L.new(f,x.inputs[0])
    return x.outputs[0]
def plano(nombre,col,fz=1):
    m,N,L,o=nuevo(nombre); e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); return m
def suma_luz(m,fac,col):
    N,L=nodos(m); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); L.new(fac,e.inputs[1])
    A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
def liquido(nombre,tinte,cuerpo,op,borde,fb=1.,pot=2.5,rug=.05,bump=None):
    """Agua: tiñe lo de atrás, tiene algo de cuerpo propio, brillo nítido y borde encendido."""
    m,N,L,o=nuevo(nombre); M=lambda *x: nodo_mat(N,L,*x); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('POWER',lw.outputs['Facing'],pot)
    t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*tinte,1); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*cuerpo,1); e.name='CUERPO'; v=N.new('ShaderNodeValue'); v.name='OP'; v.outputs[0].default_value=op
    a=mezcla(N,L,v.outputs[0],t.outputs[0],e.outputs[0]); b=N.new('ShaderNodeEmission'); b.inputs[0].default_value=(*borde,1); b.inputs[1].default_value=fb; a=mezcla(N,L,M('MULTIPLY',f,.8),a,b.outputs[0])
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug
    if bump: n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bump; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],n.inputs[0]); q=N.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.25; q.inputs['Distance'].default_value=.05; L.new(n.outputs[0],q.inputs['Height']); L.new(q.outputs[0],g.inputs['Normal'])
    L.new(mezcla(N,L,M('ADD',.10,M('MULTIPLY',f,.45)),a,g.outputs[0]),o.inputs[0]); return m
def mojar(m):
    """Bajo el nivel del agua (nodo devuelto) las paredes del hueco se ven turquesa; así las canicas de delante conservan su color."""
    N,L=nodos(m); M=lambda *x: nodo_mat(N,L,*x); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; p=N.new('ShaderNodeNewGeometry').outputs['Position']; x=N.new('ShaderNodeSeparateXYZ'); L.new(p,x.inputs[0]); l=N.new('ShaderNodeVectorMath'); l.operation='LENGTH'; L.new(p,l.inputs[0])
    z=N.new('ShaderNodeValue'); z.outputs[0].default_value=-9; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(0,.30,.29,1); f=M('MULTIPLY',M('GREATER_THAN',z.outputs[0],x.outputs[2]),M('LESS_THAN',l.outputs['Value'],R0+.03)); L.new(mezcla(N,L,M('MULTIPLY',f,.82),ant,e.outputs[0]),s0.inputs[0]); return z
# ---------------------------------------------------------------- miniatura fija del perfil
PER=[(223,119),(224,87),(224,55),(220,28),(215,1),(209,-24),(201,-49),(191,-70),(181,-91),(166,-109),(147,-101),(148,-69),(152,-42),(154,-12),(154,19),(156,49),(156,80),(154,109),(149,137),(135,152),(117,139),(95,134),(106,109),(112,84),(114,58),(109,30),(103,4),(94,-18),(78,-34),(65,-52),(57,-76),(55,-105),(58,-134),(66,-161),(65,-183),(33,-183),(2,-183),(-30,-183),(-62,-183),(-87,-177),(-99,-157),(-120,-147),(-152,-147),(-180,-139),(-189,-116),(-200,-96),(-206,-71),(-210,-46),(-218,-24),(-206,-6),(-194,15),(-193,42),(-192,71),(-185,96),(-175,121),(-161,141),(-147,157),(-129,172),(-110,184),(-86,191),(-59,196),(-30,198),(-3,194),(22,188),(45,178),(66,164),(80,166),(89,189),(104,204),(127,213),(155,211),(177,202),(195,189),(208,170),(217,148)]
class Medallon:
    def __init__(s):
        c=np.array(PER)/1000; an=np.linspace(0,2*np.pi,61); d=np.c_[np.cos(an[:-1]),np.sin(an[:-1]),0*an[:-1]]; fa=[list(range(60))]; n=len(c)
        s.K=[(mesh('mini_f',d*.34,fa,plano('mf',(.085,.008,.012))),0),(mesh('mini_a',*tube(np.c_[.34*np.cos(an),.34*np.sin(an),0*an],.010,8),plano('ma',(.98,.56,.50),.9)),.01),(mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.58,.20,.19),.8),smooth=False),.01),(mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',(1.,.84,.80),1.)),.015)]
        v,f=ico(3); s.pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',(1,.95,.92),2)); s.ha=mesh('mini_ha',d,fa,plano('mh',(1,.36,.32),1))
        for o in bpy.data.objects:
            if o.name.startswith('mini_'): o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    def poner(s,C,M,D,lente,punto=(-.063,-.143),x=.546,y=.669):
        fr=M-C; fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); hh=D*18/lente; hw=hh*9/16; O=C+fr*D+de*x*hw+ar*y*hh; e=.66*hh/1.286; q=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion()
        for o,z in s.K+[(s.ha,.02),(s.pt,.04)]: o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*z*e; o.scale=(e,)*3
        p=O+(de*punto[0]+ar*punto[1])*e; s.pt.location=p-fr*.04*e; s.ha.location=p-fr*.02*e; s.ha.scale=(.085*e,)*3; s.pt.scale=(e*.85,)*3
# ---------------------------------------------------------------- la bola de células
def direcciones():
    """10 células en el plano de corte (una justo abajo), 7 detrás y 3 al fondo."""
    d=[]
    for n,el,f in((NR,.205,-np.pi/2),(7,.86,.2),(2,1.42,.4),(NR,-.48,0)): d+=[(math.cos(a)*math.cos(el),math.sin(el),math.sin(a)*math.cos(el)) for a in np.arange(n)*2*np.pi/n+f]
    return np.array(d,np.float32)
DI=direcciones(); ND=NR+9
def celdas(p):
    p=np.asarray(p,np.float32); r=np.linalg.norm(p,axis=-1)+1e-6; c=(p/r[...,None])@DI.T; i=c.argmax(-1); c.sort(-1); return r,i,(np.arccos(np.clip(c[...,-2],-1,1))-np.arccos(np.clip(c[...,-1],-1,1)))*.5*r
def pared(d):
    """Radio de la pared del hueco en cada dirección: cojín sobre la célula, surco en la rendija."""
    d=np.asarray(d,float); _,_,e=celdas(d*1.4); return R0-BU*np.sqrt(np.clip(e-GAP/2,0,.36)/.36)
def base(d,ref=(0,1,0)):
    z=np.asarray(d,float)/np.linalg.norm(d); x=np.cross(ref,z); x/=np.linalg.norm(x); return np.stack([x,np.cross(z,x),z],1)
def sala():
    h=.034 if not Q else .055; lo=V(-3.6,-.10,-3.6); P=grid(lo,V(3.6,3.6,3.6),h); r,i,e=celdas(P); mx=lambda a,b,k: -smin(-a,-b,k)
    ef=e-GAP/2; ra=np.sqrt(np.clip(ef,0,.36)/.36); C=mx(mx(-ef,r-(R1-.20+.20*np.sqrt(np.clip(ef,0,.7)/.7)),.22),(R0-BU*ra)-r,.10); F=np.maximum(C,-(C+TH))
    ax=(P*DI[i]).sum(-1); rho=np.sqrt(np.clip(r*r-ax*ax,0,None)); F=np.where((r<R0+.45)&(i<ND),np.maximum(F,RD-rho),F); F=np.maximum(F,-P[...,1]-.0)
    v,f=iso(gaussian_filter(F,.45),lo,h); r,i,e=celdas(v); c=samp(C,v,lo,h); den=ss(-c,TH*.45,TH*.8)[:,None]; cor=(ss(-v[:,1],-.022,-.004)*ss(-c,.008,.022)*ss(c,-TH+.002,-TH+.016))[:,None]; g=np.random.default_rng(1)
    n=noise3((60,60,60),2.2,3); m=map_coordinates(n,((v+4)*7).T,order=1,mode='wrap')[:,None]; hon=ss(e,.06,.30)[:,None]
    fuera=V(.30,.022,.030)*(1-hon)+V(.66,.135,.115)*hon; dentro=V(.64,.125,.100)*(1+.10*m); k=ss(r,RA,R1)[:,None]; dentro=dentro*(1-k*.45)
    col=fuera*(1-den)+dentro*den; col=col*(1-cor)+V(.88,.34,.26)*cor; gl=(.05+.40*hon[:,0]*(r<R0+.05))*(1-den[:,0])+den[:,0]*(.27-.14*k[:,0])*(1+.25*m[:,0]); gl=gl*(1-cor[:,0])+.55*cor[:,0]
    return v,f,np.clip(col,0,1),np.clip(gl,0,1)
def dentro_celda(k,n,g,mar=.10):
    """Puntos al azar dentro de la célula k (sin tocar paredes ni núcleo)."""
    out=[]
    while len(out)<n:
        q=g.uniform(-3.4,3.4,(60000,3)); q[:,1]=np.abs(q[:,1])*.5+.06; r,i,e=celdas(q); q=q[(i==k)&(e>GAP/2+TH+mar)&(r>R0-.02)&(r<R1-.30)&(np.linalg.norm(q-NU[k],axis=1)>.47)]; out+=list(q)
    return np.array(out[:n])
# saquito plegado: láminas en zigzag y una bolsa arriba con una costura que se rasga. Ejes: x ancho, y hondo, z hacia el hueco
SC=V(0,-.02,.155); SM=V(0,.80,.60); SN=V(0,-.60,.80)
def saco():
    h=.0125 if not Q else .02; lo=V(-.62,-.36,-.46); P=grid(lo,V(.62,.36,.40),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; w=np.stack([X+.03*np.sin(Y*11+Z*5),Z+.10*X*X+.020*np.sin(X*8+Y*6)],-1); pt=[]; zs=np.linspace(-.36,.02,5)
    for j,z in enumerate(zs):
        s=1 if j%2 else -1; a=np.linspace(-1,1,14)*s*(.44+.03*(j%3)); pt+=[(x,z) for x in a]
        if j<4: pt+=[(s*(.44+.03*(j%3)+.045*math.sin(q)),z+.0475-.0475*math.cos(q)) for q in np.linspace(.4,2.7,5)]
    pt=curve(np.array(pt),420); d,_=cKDTree(pt).query(w.reshape(-1,2),workers=-1); d=d.reshape(X.shape); lam=-smin(-(d-.031),-(np.abs(Y+.02*np.sin(X*9))-.27+.05*np.abs(X)),.03)
    q=P-SC; bol_=ball(P,SC,(.40,.25,.150)); bol_=bol_+.012*np.sin(X*14+2*np.sin(Y*9)); F=smin(lam,bol_,.03); F=np.maximum(F,-(bol_+.035))
    u=q@SM.astype(np.float32); n=q@SN.astype(np.float32); F=np.maximum(F,np.minimum(.013-np.abs(u-.012*np.sin(X*40)),n)*1.) if False else np.maximum(F,-np.maximum(np.maximum(np.abs(u-.010*np.sin(X*42))-.011,-n),np.abs(X)-.29))
    v,f=iso(gaussian_filter(F,.4),lo,h); d2=samp(d,v,lo,h); q=v-SC; en=ss(-samp(bol_,v,lo,h),.012,.028)[:,None]; t=ss(v[:,2],-.4,.25)[:,None]; c=(V(.42,.030,.085)*(1-t)+V(.62,.085,.150)*t)*(1-en)+V(1,.80,.76)*en; return v,f,c,np.clip(.12+.9*en[:,0],0,1)
ZN=2.78                                                                             # radio al que están los núcleos
BA=[base(-DI[k]*1.0) if False else base(-V(*DI[k])) for k in range(NR)]
def local(k,x,y,r):
    """Punto de la célula k: x a lo ancho, y hondo, r distancia al centro del hueco."""
    d=V(*DI[k]); ex=np.cross([0,1,0],-d); ex/=np.linalg.norm(ex); return d/np.hypot(d[0],d[2])*V(1,0,1)*r+ex*x+V(0,y,0)
NU=[local(k,.50,.52,2.52) for k in range(NR)]; SA=[local(k,-.17,.42,2.98) for k in range(NR)]

def construir():
    reset(**R); world((.30,.080,.075),.55); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=14; g=np.random.default_rng(5)
    # fondo salmón a contraluz con otras uvas desenfocadas
    m,N,L,o=nuevo('fondo'); x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=-7; r.inputs[2].default_value=7; L.new(x.outputs[2],r.inputs[0]); c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(r.outputs[0],c.inputs[0]); c.inputs[6].default_value=(.24,.022,.030,1); c.inputs[7].default_value=(.74,.24,.18,1); e=N.new('ShaderNodeEmission'); L.new(c.outputs[2],e.inputs[0]); L.new(e.outputs[0],o.inputs[0]); v,f=ico(4); mesh('fondo',v*17,f[:,::-1],m)
    mu=mat('pared',attr='Col',var=(3,.10),bump=((30,.10,'n'),(9,.10,'n')),rough=.22,coat=1,sss=.0,rim=((1,.55,.45),.55,2.3)); suma_luz(mu,attr(nodos(mu)[0],'gl'),(1,.27,.20)); sv,sf,scol,sg=sala(); mesh('sala',sv,sf,mu,attrs={'Col':scol,'gl':sg})
    lej=ico(4); lm=mat('lejos',(.60,.13,.11),bump=((2.2,.6,'v'),),rough=.4,coat=.3,rim=((1,.45,.36),.6,2.)); lo=mesh('lejos',*lej,lm); lo.location=(0,0,-999)
    for k in range(16): a=k*2.399; inst(lo.data,(math.cos(a)*(4.6+.25*k),4.5+(k%4),math.sin(a)*(5.2+.25*k)),g.uniform(0,6,3),float(g.uniform(1.4,2.2)))
    # núcleos y saquitos
    nv,nf=ico(5); w=noise3((40,40,40),2.,8); nn=map_coordinates(w,((nv+1.2)*11).T,order=1,mode='wrap')[:,None]; nc=V(.24,.012,.050)*(1+.35*np.clip(nn,-1,1)); mn=mat('nucleo',attr='Col',bump=((9,.25,'n'),),rough=.2,coat=1,rim=((1,.42,.50),.8,2.0)); no=mesh('nucleo',nv*.40,nf,mn,attrs={'Col':nc}); no.location=(0,0,-999)
    for k in range(NR): inst(no.data,NU[k],(0,-k*2*np.pi/NR,0))
    ms=mat('saco',attr='Col',bump=((40,.15,'n'),),rough=.2,coat=1,rim=((1,.62,.66),.75,1.9)); suma_luz(ms,attr(nodos(ms)[0],'gl'),(1,.45,.45)); av,af,ac,ag=saco(); sac=mesh('saco',av,af,ms,attrs={'Col':ac,'gl':ag}); s2=mesh('saco2',av,af,ms,attrs={'Col':ac,'gl':ag}); s2.location=(0,0,-999); qa=av-SC; ua,na=qa@SM,qa@SN
    lab=np.clip(1-(qa[:,0]/.30)**2,0,1)*ss(na,-.02,.09)*np.exp(-(ua/.16)**2)*np.where(ua>.010*np.sin(av[:,0]*42),1,-1)
    for k in range(NR):
        d=-V(*DI[k])*V(1,0,1); d/=np.linalg.norm(d); ex=np.cross([0,1,0],d); q=Matrix(np.stack([ex,V(0,1,0),d],1).tolist()).to_quaternion(); o=sac if k==0 else inst(s2.data,(0,0,0)); o.location=SA[k]; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q
    # puertas: aro y dos hojas de media luna con bisagra
    ma=mat('aro',(.92,.50,.42),rough=.2,coat=1,rim=((1,.85,.78),.7,2.0),emit=lambda N,L,c:(.22,(1,.50,.40))); mh=mat('hoja',(.60,.095,.105),rough=.2,coat=1,rim=((1,.72,.66),.9,1.7),bump=((14,.15,'n'),)); an=np.linspace(0,2*np.pi,57); aro=mesh('aro',*tube(np.c_[np.cos(an)*RD,np.sin(an)*RD,0*an],.046,12),ma); aro.location=(0,0,-999); hojas=[]
    a=np.linspace(-np.pi/2,np.pi/2,25); hx=[];nr_=8
    for zz in(.022,-.022):
        for q in np.linspace(0,1,nr_): hx.append(np.c_[RD*.97*np.cos(a)*q+0*a,RD*.97*np.sin(a)*(1),0*a+zz*(1-.7*q**6)+.035*np.sin(np.pi*q)*np.cos(a)*(1 if zz>0 else .2)])
    hv=np.concatenate(hx); I,J=np.meshgrid(np.arange(nr_-1),np.arange(24),indexing='ij'); q0=np.stack([I*25+J,(I+1)*25+J,(I+1)*25+J+1,I*25+J+1],-1).reshape(-1,4); hf=np.concatenate([q0,q0[:,::-1]+nr_*25,np.array([[j,j+1,nr_*25+j+1,nr_*25+j] for j in range(24)]),np.array([[(nr_-1)*25+j+1,(nr_-1)*25+j,(2*nr_-1)*25+j,(2*nr_-1)*25+j+1] for j in range(24)])]); hv=hv-V(RD,0,0); ho=mesh('hoja',hv,hf,mh); ho.location=(0,0,-999)
    for k in range(ND):
        d=-V(*DI[k]); B=base(d); p=V(*DI[k])*(RA+.03); inst(aro.data,p,Matrix(B.tolist()).to_euler()); H=[]
        for s in(1,-1): Bs=B@np.diag([s,s,1.]); o=inst(ho.data,p,None); o.rotation_mode='QUATERNION'; H.append((o,Bs,p+Bs@V(RD,0,.0)))
        hojas.append(H)
    # calcio: chispas perla dentro de cada célula
    pe=mat('perla',(.92,.86,.82),rough=.12,coat=1,rim=((1,.97,.95),1.3,1.5),emit=lambda N,L,c:(.75,(1,.93,.90))); Nc=[1700]+[170]*(NR-1); cel=np.repeat(np.arange(NR),Nc); tar=np.concatenate([dentro_celda(k,n,g,.03) for k,n in enumerate(Nc)]); n=len(tar); ori=np.array([V(*(np.array(sac.matrix_basis)[:3,:3]@V(0,0,0))) for _ in range(1)]); ini=np.zeros((n,3))
    for k in range(NR):
        d=-V(*DI[k])*V(1,0,1); d/=np.linalg.norm(d); ex=np.cross([0,1,0],d); B=np.stack([ex,V(0,1,0),d],1); s=cel==k; ini[s]=SA[k]+(SC+V(1,1,1)*np.c_[g.uniform(-.24,.24,s.sum()),g.uniform(-.08,.08,s.sum()),g.uniform(-.05,.05,s.sum())])@B.T
    s=np.where(cel==0)[0]; pu=g.random(len(s))<.40; q=s[pu]; tar[q]=local(0,0,0,1)*0+np.c_[g.normal(0,.13,len(q)),g.normal(.24,.09,len(q)).clip(.07),-g.uniform(R0-.13,R0+.55,len(q))]    # muchas golpean la puerta
    dc=np.where(cel==0,g.beta(1.1,1.6,n)*.62-.10,.25+g.random(n)*.7); rc=np.where(cel==0,g.uniform(.007,.0165,n),g.uniform(.012,.021,n)); fa=g.uniform(0,6.28,(n,3)); pv,pf=ico(2); cal=mesh('calcio',np.zeros((n*len(pv),3)),(pf[None]+np.arange(n)[:,None,None]*len(pv)).reshape(-1,3),pe)
    # sal: cloruro verde pálido por las puertas, sodio lila por las rendijas
    bv,bf=ico(3); canica=lambda nom,c,b: mat(nom,c,rough=.10,coat=1,rim=(b,.75,2.0),emit=lambda N,L,o:(.16,c)); K=230; mk=lambda nom,mt: mesh(nom,np.zeros((K*len(bv),3)),(bf[None]+np.arange(K)[:,None,None]*len(bv)).reshape(-1,3),mt)
    cl=mk('cloruro',canica('cloruro',(.30,.58,.16),(.85,1,.70))); na_=mk('sodio',canica('sodio',(.36,.20,.72),(.86,.76,1)))
    kd=np.r_[np.zeros(26,int),g.permutation(np.resize(np.r_[np.arange(NR),np.arange(NR),np.arange(ND)],K-26))]; t0=np.r_[np.linspace(.90,1.9,26),1.0+1.55*g.random(K-26)]; DK=DI[kd].astype(float); lat=g.normal(0,1,(K,3)); lat-=(lat*DK).sum(1)[:,None]*DK; lat/=np.linalg.norm(lat,axis=1)[:,None]; la=np.sqrt(g.random(K))[:,None]
    pA=DK*(R0+.62+.25*g.random((K,1)))+lat*la*.20; pA[:,1]=np.maximum(pA[:,1],.10); pB=DK*(RA+.02)+lat*la*(RD-.085); pB[:,1]=np.maximum(pB[:,1],.07)
    q=g.normal(size=(K*4,3)); q/=np.linalg.norm(q,axis=1)[:,None]; q*=1.02*g.random((K*4,1))**(1/3); q[:,1]=np.abs(q[:,1]); q=q[q[:,1]>.12]; el=[]
    for i in range(K): j=np.argmin(((q-DK[i]*.55)**2).sum(1)+g.random(len(q))*.9); el.append(q[j]); q=np.delete(q,j,0)
    pC=np.array(el); pD=pC*V(1.12,1.0,1); pD[:,2]=-.18-.92*np.sqrt(np.clip(1-(np.hypot(pC[:,0],pC[:,1])/1.18)**2,0,1))*g.random(K); rk=g.uniform(.046,.062,K); fk=g.uniform(0,6.28,(K,3))
    am=-np.pi/2+(np.arange(NR)+.5)*2*np.pi/NR; ad=[]
    for i in range(K):                                                                    # rendija más cercana a su cloruro
        if g.random()<.78: a=am[np.argmin(np.abs(np.angle(np.exp(1j*(am-math.atan2(pC[i,2],pC[i,0])))))+g.random(NR)*1.6)]; y=g.uniform(.045,.20); ad.append(V(math.cos(a)*math.cos(y),math.sin(y),math.sin(a)*math.cos(y)))
        else:
            u=V(*DI[g.integers(NR,ND)]); o_=DI@u; o_[o_>.999]=-9; ad.append((u+DI[np.argmax(o_)])/np.linalg.norm(u+DI[np.argmax(o_)]))
    ad=np.array(ad); ta=np.maximum(t0+.45,1.65+1.35*g.random(K)); par=g.normal(size=(K,3)); par[:,1]*=.4; par/=np.linalg.norm(par,axis=1)[:,None]
    def esferas(o,p,r): setv(o,(p[:,None]+bv[None]*np.asarray(r)[:,None,None]).reshape(-1,3))
    def cloruro(t):
        s=(t-t0)[:,None]; w=np.clip(s/.30,0,1)**1.5; p=pA*(1-w)+pB*w; y=np.maximum(s-.30,0); e=1-np.exp(-2.6*y); vu=pC*(1-ss(t,3.7,5.7))+pD*ss(t,3.7,5.7); q=pB*(1-e)+vu*e+(pB-pA)*.16*np.exp(-3*y)*np.minimum(y*4,1); q=q+.045*np.sin(fk+t*V(1.7,1.3,1.5))*np.minimum(y,1); p=np.where(s<.30,p,q); p[:,1]=np.maximum(p[:,1],.075); return p,rk*ss(t,t0-.02,t0+.12)
    def sodio(t,pc):
        s=(t-ta)[:,None]; w=np.clip(s/.95,0,1); rr=(R1+.35)*(1-w)+1.12*w; p=ad*rr; b=ss(s,.80,1.55); q=pc+par*(rk*1.95)[:,None]; p=p*(1-b)+q*b; p[:,1]=np.maximum(p[:,1],.065); return p,rk*.98*ss(t,ta-.02,ta+.15)
    # agua: perlas que sudan las paredes, corren hacia abajo y forman el charco
    clara=liquido('clara',(.97,.99,1),(1,.93,.90),.07,(1,.97,.95),1.25,1.5,.04); W=520; wv,wf=ico(3); per=mesh('sudor',np.zeros((W*len(wv),3)),(wf[None]+np.arange(W)[:,None,None]*len(wv)).reshape(-1,3),clara); th=g.uniform(0,2*np.pi,W); el_=np.arcsin(g.uniform(.05,.97,W)); dw=np.c_[np.cos(th)*np.cos(el_),np.sin(el_),np.sin(th)*np.cos(el_)]; q=g.random(W)<.24; dw[q]=ad[g.integers(0,K,q.sum())]; tb=3.05+2.6*g.random(W)**1.2; rw=g.uniform(.045,.120,W)
    q=(1-np.max(dw@DI[:ND].T.astype(float),axis=1)); mal=q<.022; dw[mal]=dw[mal]+g.normal(0,.35,(mal.sum(),3)); dw[:,1]=np.maximum(dw[:,1],.05); dw/=np.linalg.norm(dw,axis=1)[:,None]
    def sudor(t,zw):
        s=np.maximum(t-tb,0); gr=ss(s,0,.55); c=np.maximum(s-.40,0); am_=np.arccos(np.clip(-dw[:,2],-1,1)); hz=dw*V(1,1,0); hz/=np.linalg.norm(hz,axis=1)[:,None]+1e-9; a=am_*np.exp(-.75*c**1.7); d=hz*np.sin(a)[:,None]; d[:,2]=-np.cos(a); d[:,1]=np.maximum(d[:,1],.03); d/=np.linalg.norm(d,axis=1)[:,None]; r=pared(d); p=d*(r-.35*rw*gr)[:,None]
        tg=np.c_[d[:,0]*-d[:,2],d[:,1]*-d[:,2],d[:,2]*-d[:,2]]*-1+V(0,0,-1)*0; tg=V(0,0,-1)-d*(-d[:,2])[:,None]; tg/=np.linalg.norm(tg,axis=1)[:,None]+1e-6; es=1+np.clip(c*1.6,0,1.3)*(a>.25); rad=rw*gr*(p[:,2]>zw-.03); q=wv[None]*rad[:,None,None]; k=(q*tg[:,None]).sum(-1,keepdims=True); u=(q*d[:,None]).sum(-1,keepdims=True); q=q+tg[:,None]*k*(es-1)[:,None,None]-d[:,None]*u*.35; return (p[:,None]+q).reshape(-1,3)
    mf=liquido('charco',(.80,1,.99),(.0,.34,.33),.36,(.35,1,.93),1.0,3.,.05); mt_=liquido('espejo',(.50,.97,.94),(.0,.62,.57),.55,(.65,1,.96),1.1,2.2,.06,bump=3.5); ml=liquido('menisco',(.6,1,.97),(.35,.98,.90),.55,(.85,1,.98),1.2,1.6)
    NT,NS=121,14; tt=np.linspace(-np.pi,0,NT); dt=np.c_[np.cos(tt),0*tt+.004,np.sin(tt)]; rt=pared(dt)+.035; fl=np.stack([dt[:,0]*rt,dt[:,2]*rt],1); I,J=np.meshgrid(np.arange(NS-1),np.arange(NT-1),indexing='ij'); ff=np.stack([I*NT+J,I*NT+J+1,(I+1)*NT+J+1,(I+1)*NT+J],-1).reshape(-1,4); frente=mesh('frente',np.zeros((NT*NS,3)),ff,mf); NP,NQ=61,30; ph=np.linspace(0,np.pi,NP); I,J=np.meshgrid(np.arange(NQ-1),np.arange(NP-1),indexing='ij'); ft=np.stack([I*NP+J,I*NP+J+1,(I+1)*NP+J+1,(I+1)*NP+J],-1).reshape(-1,4); tapa=mesh('tapa',np.zeros((NP*NQ,3)),ft,mt_); tv0,tf0=tube(np.c_[np.arange(NP),0*np.arange(NP),0*np.arange(NP)],.02,8); men=mesh('menisco',tv0,tf0,ml); tv1,tf1=tube(np.c_[np.arange(40),0*np.arange(40),0*np.arange(40)],.02,8); men2=mesh('menisco2',tv1,tf1,ml)
    zs_=[mojar(q) for q in(mu,ma,mh)]
    class Z_: pass
    class _S:
        def __setattr__(s,k,x):
            for n in zs_: n.outputs[0].default_value=x
    Z_.outputs=[_S()]
    rh=np.linspace(0,1.7,70)
    def charco(t):
        zw=float(np.interp(t,[3.7,4.25,4.9,5.5,6.1],[-1.60,-1.25,-.84,-.42,-.10])); on=t>3.75; Z_.outputs[0].default_value=zw if on else -9;
        for o in(frente,tapa,men,men2): o.hide_render=not on
        if not on: return -9.
        pq=np.stack([np.cos(ph)[:,None]*rh,np.sin(ph)[:,None]*rh+.004,0*ph[:,None]+zw+0*rh],-1); l=np.linalg.norm(pq,axis=-1); lim=pared((pq/l[...,None]).reshape(-1,3)).reshape(l.shape)+.03; m=np.maximum.accumulate(l>lim,1); rm=np.where(m.any(1),rh[m.argmax(1)],1.7)
        ola=lambda x,y: .020*np.sin(x*7+t*7)*np.sin(y*6+t*5)+.012*np.sin(x*13-t*9+y*9); s=np.linspace(0,1,NQ)[:,None]; x=np.cos(ph)*rm*s; y=np.sin(ph)*rm*s; setv(tapa,np.stack([x,y+.004,zw+ola(x,y)],-1).reshape(-1,3)); setv(men,tube(np.c_[np.cos(ph)*rm,np.sin(ph)*rm+.004,zw+ola(np.cos(ph)*rm,np.sin(ph)*rm)+.004],.020,8)[0])
        xa,xb=-rm[-1],rm[0]; xx=np.linspace(xa,xb,40); setv(men2,tube(np.c_[xx,0*xx+.004,zw+ola(xx,0*xx)],.013,8)[0]); s=np.linspace(0,1,NS)[:,None]; X=fl[:,0]*s; Z=fl[:,1]*s; X=np.clip(X,xa,xb); Z=np.minimum(Z,zw+ola(X,0*X)); setv(frente,np.stack([X,0*X+.002,Z],-1).reshape(-1,3)); k=float(ss(t,3.3,4.6))
        for mm,o0 in((mf,.30),(mt_,.55)): mm.node_tree.nodes['OP'].outputs[0].default_value=.08+(o0-.08)*k
        return zw
    # luces
    for a in((2.4,-5.5,4.6),(0,.4,-.6),2.2,330,(1,.93,.87)),((-3.4,-4.2,-1.0),(0,.4,-1.4),1.8,130,(1,.70,.60)),((0,-.5,1.05),(0,.6,-1.4),.9,26,(1,.86,.78)),((-4.5,2.5,4.5),(0,0,0),2,300,(1,.62,.50)): area(*a)
    l=bpy.data.lights.new('p','POINT'); l.color=(1,.90,.84); l.shadow_soft_size=.12; lu=bpy.data.objects.new('p',l); sc.collection.objects.link(lu)
    med=Medallon(); D=dust(50,(-2,-2.6,-3.2),(2,-.2,2.4),.006,(1,.82,.74),1.0); vis={}
    T1=[0,.35,.75,1.05,1.21]; c1=PchipInterpolator(T1,np.array([(-.10,-3.9,-2.25),(-.12,-3.7,-2.35),(-.10,-2.9,-2.45),(.04,-1.75,-2.72),(.06,-1.35,-2.74)])); m1=PchipInterpolator(T1,np.array([(.0,.30,-2.72),(.0,.30,-2.55),(.0,.28,-1.95),(.0,.26,-1.56),(.0,.26,-1.46)]))
    T2=[1.2,1.55,2.2,3.0,3.7,4.6,5.5,6.15]; c2=PchipInterpolator(T2,np.array([(.40,-2.1,-.25),(.50,-2.6,.05),(1.25,-5.2,.7),(1.6,-6.4,.8),(.9,-6.0,.6),(-.5,-4.4,.25),(-.85,-3.2,.02),(-.8,-2.7,-.02)])); m2=PchipInterpolator(T2,np.array([(.0,.25,-1.22),(.0,.25,-1.0),(.0,.3,-.35),(.0,.3,-.22),(.0,.3,-.35),(.0,.4,-.45),(.0,.5,-.30),(.0,.5,-.18)]))
    def mover(t,u,toma):
        uno=toma=='t1'
        if uno: C,M=c1(t),m1(t); le=60; foco=M; ff=1.5
        else: C,M=c2(t),m2(t); le=34; foco=M; ff=.8
        d=float(np.linalg.norm(foco-C)); med.poner(C,M,d*.82,le); vis[toma]=vista(C,M,C,M,foco=foco,lente=le,f=ff); drift(D,t,(0,0,.08))
        ab=float(ss(t,-.02,.26)); e=.105*ab+.012*math.sin(t*17)*ab*math.exp(-t*2); setv(sac,av+(lab*e)[:,None]*SM+(np.abs(lab)*e*.45)[:,None]*SN); sac.scale=(1+.10*math.exp(-((t-.03)/.10)**2),)*3
        s=np.maximum(t-dc,0); k=1-np.exp(-(s/.26)**1.6); p=ini+(tar-ini)*k[:,None]; p=p+(np.sin(fa+t*4+p*5)*.05)*(np.sin(np.pi*k)[:,None]+.25*k[:,None]); p[:,1]=np.maximum(p[:,1],.05); vi=rc*np.where(t>dc,1,.6)*(1+.35*np.sin(fa[:,0]+t*14)); setv(cal,(p[:,None]+pv[None]*vi[:,None,None]).reshape(-1,3))
        for i,H in enumerate(hojas):
            t1=.66 if i==0 else 1.05+.09*((i*7)%10); y=t-t1; w=float(ss(y,0,.24)); w=w+.10*math.exp(-max(y-.2,0)*5)*math.sin(max(y-.2,0)*20)*(y>.2); w+=.03*math.sin(t*60)*(-.16<y<0)
            for o,Bs,hin in H:
                a=max(0,w)*2.05; Rr=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]); o.location=hin; o.rotation_quaternion=Matrix((Bs@Rr).tolist()).to_quaternion()
        cl.hide_render=na_.hide_render=per.hide_render=False; pc,r=cloruro(t); dis=1-.42*float(ss(t,4.2,5.9)); esferas(cl,pc,r*dis); pn,r=sodio(t,pc); esferas(na_,pn,r*dis); zw=charco(t)
        if t>3.0: setv(per,sudor(t,zw))
        else: per.hide_render=True
        lu.location=(-.17,-.45,-2.55) if uno else (0,-.9,.2); l.energy=(10*ab+4) if uno else 14
    mover(1.3,0,'t2'); mover(0,0,'t1'); return mover,vis
