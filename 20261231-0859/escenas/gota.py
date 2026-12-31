from lib import *
from scipy.interpolate import PchipInterpolator
# El cuello de la uva: el hueco se estrecha en un reborde redondo y sigue en un tubo fino. Corte limpio en y=0; el reborde y la gota, enteros.
# t1: la saliva rebosa, se estira y se redondea en la gota, que se sacude. t2: una bolsita de la célula se funde con la pared, se abre y suelta las tijeras.
R0,BU,R1,GAP,TH=1.30,.20,3.05,.12,.075; NR=10; ZW=.42
def mojar(m,zw):
    """Las paredes del hueco bajo el nivel de la saliva se ven turquesa."""
    N,L=nodos(m); M=lambda *x: nodo_mat(N,L,*x); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; p=N.new('ShaderNodeNewGeometry').outputs['Position']; x=N.new('ShaderNodeSeparateXYZ'); L.new(p,x.inputs[0]); l=N.new('ShaderNodeVectorMath'); l.operation='LENGTH'; L.new(p,l.inputs[0])
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(0,.34,.33,1); f=M('MULTIPLY',M('GREATER_THAN',zw,x.outputs[2]),attr(N,'agua')); L.new(mezcla(N,L,M('MULTIPLY',f,.70),ant,e.outputs[0]),s0.inputs[0])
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
    m,N,L,o=nuevo(nombre); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); return m
def suma_luz(m,fac,col):
    N,L=nodos(m); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); L.new(fac,e.inputs[1])
    A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
def liquido(nombre,tinte,bajo,alto,op,borde,fb=1.,pot=2.5,rug=.05,z=None,ref=.10,opb=None):
    """Gelatina o agua: tiñe lo de atrás, cuerpo propio en degradado vertical, borde encendido y reflejo nítido.
    opb = opacidad de la cara trasera: con el color detrás, lo que flota dentro conserva el suyo."""
    m,N,L,o=nuevo(nombre); M=lambda *x: nodo_mat(N,L,*x); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('POWER',lw.outputs['Facing'],pot)
    t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(*tinte,1); e=N.new('ShaderNodeEmission'); x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; z=z or(-1,1); r.inputs[1].default_value=z[0]; r.inputs[2].default_value=z[1]; L.new(x.outputs[2],r.inputs[0]); c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(r.outputs[0],c.inputs[0]); c.inputs[6].default_value=(*bajo,1); c.inputs[7].default_value=(*alto,1); L.new(c.outputs[2],e.inputs[0])
    v=N.new('ShaderNodeMapRange'); L.new(N.new('ShaderNodeNewGeometry').outputs['Backfacing'],v.inputs[0]); v.inputs[3].default_value=op; v.inputs[4].default_value=op if opb is None else opb; a=mezcla(N,L,v.outputs[0],t.outputs[0],e.outputs[0]); b=N.new('ShaderNodeEmission'); b.inputs[0].default_value=(*borde,1); b.inputs[1].default_value=fb; a=mezcla(N,L,M('MULTIPLY',f,.8),a,b.outputs[0])
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug; L.new(mezcla(N,L,M('ADD',ref,M('MULTIPLY',f,.40)),a,g.outputs[0]),o.inputs[0]); return m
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
def torno(pr,n):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
# ---------------------------------------------------------------- la uva cortada, con su cuello y su tubo
def direcciones():
    d=[]
    for n,el,f in((NR,.20,-np.pi/2),(7,.88,.2),(2,1.42,.4),(NR,-.48,0)): d+=[(math.cos(a)*math.cos(el),math.sin(el),math.sin(a)*math.cos(el)) for a in np.arange(n)*2*np.pi/n+f]
    return np.array(d,np.float32)
DI=direcciones()
def celdas(p):
    p=np.asarray(p,np.float32); r=np.linalg.norm(p,axis=-1)+1e-6; c=(p/r[...,None])@DI.T; i=c.argmax(-1); c.sort(-1); return r,i,(np.arccos(np.clip(c[...,-2],-1,1))-np.arccos(np.clip(c[...,-1],-1,1)))*.5*r
def pared(d):
    d=np.asarray(d,float); _,_,e=celdas(d*1.2); return R0-BU*np.sqrt(np.clip(e-GAP/2,0,.30)/.30)
def local(k,x,y,r):
    d=V(*DI[k])*V(1,0,1); d/=np.linalg.norm(d); return d*r+np.cross([0,1,0],-d)*x+V(0,y,0)
KH=8; HP=V(*DI[KH]); HP=HP/np.linalg.norm(HP); HM=HP*(R0-BU+TH*.5)                      # célula protagonista y punto de su pared donde se abre la bolsita
def base(d):
    z=np.asarray(d,float)/np.linalg.norm(d); x=np.cross((0,1,0),z); x/=np.linalg.norm(x); return np.stack([x,np.cross(z,x),z],1)
BH=base(-HP); RH=.27                                                                  # eje z local: hacia el hueco
def uva():
    h=.030 if not Q else .055; lo=V(-3.2,-.10,-4.6); P=grid(lo,V(3.2,2.6,3.0),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; r,i,e=celdas(P); mx=lambda a,b,k: -smin(-a,-b,k); rho=np.hypot(X,Y)
    ro=np.interp(Z,[-5.2,-2.0,-1.62,-1.30,-1.10],[.80,.82,.80,.66,.56]); tubo=np.maximum(np.abs(rho-(ro-.065))-.065,Z+1.13); tubo=np.maximum(tubo,-(Z+9)); tubo=tubo-.012*np.sin(Z*9)*ss(-Z,1.9,2.4)*0
    ef=e-GAP/2; ra=np.sqrt(np.clip(ef,0,.30)/.30); C=mx(mx(-ef,r-(R1-.20+.20*np.sqrt(np.clip(ef,0,.7)/.7)),.20),(R0-BU*ra)-r,.09); C=np.where(i==0,.3,C); C=mx(C,np.where(Z<0,(ro+.05)-rho,-9.),.06); F=np.maximum(C,-(C+TH))
    q=P-HM.astype(np.float32); al=q@(-HP).astype(np.float32); la=np.sqrt(np.clip((q*q).sum(-1)-al*al,0,None)); F=np.where(np.abs(al)<.30,np.maximum(F,.30-la),F)
    F=np.minimum(F,tubo); F=np.maximum(F,-Y); v,f=iso(gaussian_filter(F,.45),lo,h); r,i,e=celdas(v); c=samp(C,v,lo,h); tb=samp(tubo,v,lo,h)<np.abs(samp(np.maximum(C,-(C+TH)),v,lo,h))-.005
    den=ss(-c,TH*.45,TH*.8)[:,None]; cor=(ss(-v[:,1],-.022,-.004)*ss(-c,.008,.022)*ss(c,-TH+.002,-TH+.016))[:,None]; n=noise3((60,60,60),2.2,3); m=map_coordinates(n,((v+6)*7).T,order=1,mode='wrap')[:,None]; hon=ss(e,.05,.26)[:,None]
    fuera=V(.32,.026,.030)*(1-hon)+V(.70,.17,.125)*hon; k=ss(r,R0,R1)[:,None]; dentro=V(.62,.135,.095)*(1+.10*m)*(1-k*.40); col=fuera*(1-den)+dentro*den; col=col*(1-cor)+V(.92,.44,.29)*cor; gl=(.06+.36*hon[:,0]*(r<R0+.05))*(1-den[:,0])+den[:,0]*(.30-.15*k[:,0])*(1+.25*m[:,0]); gl=gl*(1-cor[:,0])+.5*cor[:,0]
    g=np.random.default_rng(9); pt=np.stack(np.meshgrid(np.arange(-1,4.4,.36),np.arange(-5,-.8,.33),indexing='ij'),-1); pt[1::2,:,1]+=.16; pt=pt.reshape(-1,2)+g.normal(0,.055,(pt.size//2,2)); dd=cKDTree(pt).query(np.c_[np.arctan2(v[:,1],v[:,0]),v[:,2]],k=2)[0]; ee=(dd[:,1]-dd[:,0]); li=(np.exp(-(ee/.045)**2)*.65)[:,None]; li2=(np.exp(-(dd[:,0]/.075)**2)*.45)[:,None]; ct=V(.70,.20,.105)*(1-li)+V(.36,.045,.035)*li; ct=ct*(1-li2)+V(.36,.03,.05)*li2; s=ss(-v[:,1],-.022,-.004)[:,None]; ct=ct*(1-s)+V(.95,.52,.33)*s; col=np.where(tb[:,None],ct,col); gl=np.where(tb,.12+.30*s[:,0],gl)
    return v,f,np.clip(col,0,1),np.clip(gl,0,1),(1-den[:,0])*(1-cor[:,0])*(~tb)*ss(-r,-(R0+.75),-(R0+.25))
def tijera():
    """Una mitad: hoja con filo, brazo y ojo redondo. Eje en el origen, punta hacia +Y. La otra mitad es su espejo."""
    h=.014 if not Q else .022; lo=V(-.52,-1.02,-.10); P=grid(lo,V(.36,1.10,.10),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; w=.115*np.sqrt(np.clip(1-np.clip(Y,0,2)/1.03,0,1)); ho=np.maximum(np.maximum(np.abs(X-.055+.02*Y)-w-.012,-Y-.10),Y-1.0); ho=np.maximum(ho,np.abs(Z)-.034+.030*np.clip(.02-X,0,1)*0); br=cadena(P,[(.02,.05,0),(-.03,-.12,0),(-.10,-.32,0),(-.20,-.46,0)],[.085,.062,.052,.055],12)
    a=np.hypot(X+.26,(Y+.68)*.86); oj=np.hypot(a-.185,Z)-.058; F=smin(smin(ho,br,.05),oj,.05); F=np.maximum(F,np.abs(Z)-.052); return iso(gaussian_filter(F,.7),lo,h)

def construir():
    reset(**R); world((.34,.10,.075),.45); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=16; g=np.random.default_rng(5)
    m,N,L,o=nuevo('fondo'); x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=-8; r.inputs[2].default_value=6; L.new(x.outputs[2],r.inputs[0]); c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(r.outputs[0],c.inputs[0]); c.inputs[6].default_value=(.30,.035,.032,1); c.inputs[7].default_value=(.80,.30,.20,1); e=N.new('ShaderNodeEmission'); L.new(c.outputs[2],e.inputs[0]); L.new(e.outputs[0],o.inputs[0]); v,f=ico(4); mesh('fondo',v*17,f[:,::-1],m)
    mu=mat('pared',attr='Col',var=(3,.10),bump=((30,.10,'n'),(9,.10,'n')),rough=.22,coat=1,rim=((1,.60,.44),.55,2.3)); suma_luz(mu,attr(nodos(mu)[0],'gl'),(1,.30,.20)); sv,sf,scol,sg,sw=uva(); mesh('uva',sv,sf,mu,attrs={'Col':scol,'gl':sg,'agua':sw})
    # el racimo, desenfocado detrás: bolas hechas de células
    q,fi=ico(6); dd=g.normal(size=(26,3)); dd/=np.linalg.norm(dd,axis=1)[:,None]; c_=np.sort(q@dd.T,axis=1); e_=(np.arccos(np.clip(c_[:,-2],-1,1))-np.arccos(np.clip(c_[:,-1],-1,1)))*.5; q=q*(.86+.14*np.sqrt(np.clip(e_,0,.25)/.25))[:,None]; b=np.exp(-(e_/.05)**2)[:,None]; ml=mat('lejos',attr='Col',rough=.25,coat=1,rim=((1,.60,.46),.8,2.)); suma_luz(ml,attr(nodos(ml)[0],'gl'),(1,.32,.22)); lj=mesh('lejos',q,fi,ml,attrs={'Col':V(.62,.14,.105)*(1-b)+V(.28,.02,.025)*b,'gl':.22*(1-b[:,0])}); lj.location=(0,0,-999)
    for k in range(20): a=k*2.399+.4; inst(lj.data,(math.cos(a)*(2.1+.22*k),4.6+(k%4)*.8,-2.0+math.sin(a)*(2.0+.24*k)),g.uniform(0,6,3),float(g.uniform(1.0,1.5)))
    # núcleos en la base y bolsitas opacas agrupadas en el lado que mira al hueco
    nv,nf=ico(5); w=noise3((40,40,40),2.,8); nn=map_coordinates(w,((nv+1.2)*11).T,order=1,mode='wrap')[:,None]; no=mesh('nucleo',nv*.36,nf,mat('nucleo',attr='Col',rough=.2,coat=1,rim=((1,.42,.50),.8,2.0)),attrs={'Col':V(.24,.012,.050)*(1+.35*np.clip(nn,-1,1))}); no.location=(0,0,-999)
    for k in range(1,NR): inst(no.data,local(k,.0,.50,2.42),(0,k,0))
    mb=mat('bolsita',(.80,.36,.23),var=(7,.12),bump=((16,.10,'n'),),rough=.34,coat=.8,rim=((1,.80,.66),.55,2.2),emit=lambda N,L,c:(.10,(1,.50,.34))); bo=mesh('bolsita',nv*(1+.02*nn),nf,mb); bo.location=(0,0,-999); bl=[]
    for k in range(1,NR):
        puestos=[(HM-HP*0-V(0,0,0)+HP*.40,RH+.04)] if k==KH else []; n=0; it=0
        while n<9 and it<4000:
            it+=1; rr=float(g.uniform(.125,.185)); p=local(k,g.uniform(-.55,.55),g.uniform(.16,.75),g.uniform(1.38,2.0)); r1,i1,e1=celdas(p[None])
            if i1[0]!=k or e1[0]<GAP/2+TH+rr*.98 or r1[0]<R0+TH+rr*.75 or (p[2]<0 and np.hypot(p[0],p[1])<.92+TH+rr) or any(np.linalg.norm(p-a)<(rr+b)*.98 for a,b in puestos): continue
            puestos.append((p,rr)); o=inst(bo.data,p,g.uniform(0,6,3),rr); bl.append((o,p,g.uniform(0,6))); n+=1
    # --- reborde: boca de botella entera, de gelatina melocotón que deja ver el paso
    pr=curve(np.array([(.60,-1.03),(.47,-1.06),(.375,-1.14),(.345,-1.27),(.35,-1.40),(.385,-1.485),(.45,-1.515),(.515,-1.475),(.525,-1.39),(.485,-1.29),(.495,-1.20),(.60,-1.12),(.66,-1.07),(.60,-1.03)]),80); bv,bf=torno(pr,96); col_=mesh('reborde',bv,bf,liquido('reborde',(1,.84,.72),(.98,.46,.26),(.86,.28,.17),.26,(1,.80,.60),1.0,1.5,.08,z=(-1.55,-1.05),ref=.12))
    # --- saliva del hueco: hoja cortada, superficie, y la gota (una sola malla desde el reborde)
    T1,T2=(.0,.30,.31),(.02,.62,.58); mh=liquido('hueco',(.85,1,.99),(.0,.30,.30),(.0,.46,.44),.10,(.4,1,.94),1.,3.,z=(-1.1,.4),ref=.0); mojar(mu,ZW); NT,NS=121,12; tt=np.linspace(-np.pi,np.pi,NT*2-1); dt=np.c_[np.cos(tt),0*tt+.004,np.sin(tt)]; rt=pared(dt)+.03; I,J=np.meshgrid(np.arange(NS-1),np.arange(2*NT-2),indexing='ij'); W=2*NT-1; s=np.linspace(0,1,NS)[:,None]; Xf=dt[:,0]*rt*s; Zf=dt[:,2]*rt*s; ph=np.linspace(0,np.pi,49); rh=np.linspace(0,1.5,80)
    pq=np.stack([np.cos(ph)[:,None]*rh,np.sin(ph)[:,None]*rh+.004,0*ph[:,None]+ZW+0*rh],-1); l=np.linalg.norm(pq,axis=-1); lim=pared((pq/l[...,None]).reshape(-1,3)).reshape(l.shape)+.03; mm=np.maximum.accumulate(l>lim,1); rm=np.where(mm.any(1),rh[mm.argmax(1)],1.4); Zf=np.minimum(Zf,ZW); Xf=np.where(Zf>=ZW-1e-6,np.clip(Xf,-rm[-1],rm[0]),Xf)
    mesh('hoja',np.stack([Xf,0*Xf+.003,Zf],-1).reshape(-1,3),np.stack([I*W+J,I*W+J+1,(I+1)*W+J+1,(I+1)*W+J],-1).reshape(-1,4),mh); sq=np.linspace(0,1,14)[:,None]; I,J=np.meshgrid(np.arange(13),np.arange(48),indexing='ij'); mesh('tapa',np.stack([np.cos(ph)*rm*sq,np.sin(ph)*rm*sq+.003,ZW+0*rm*sq+.012*np.sin(np.cos(ph)*rm*sq*9)],-1).reshape(-1,3),np.stack([I*49+J,I*49+J+1,(I+1)*49+J+1,(I+1)*49+J],-1).reshape(-1,4),mh)
    mg=liquido('gota',(.98,1,.99),(.01,.62,.58),(.0,.20,.23),.03,(.25,.95,.88),1.0,2.4,.03,z=(-2.5,-1.4),ref=.07,opb=.86); NG,NA=120,96; gv,gf=torno(np.c_[np.ones(NG),np.linspace(0,1,NG)],NA); go=mesh('gota',gv,gf,mg); an=np.arange(NA)*2*np.pi/NA
    def gota(t):
        """Perfil: columna por el reborde + cuello + bola. Luego la sacudida."""
        vol=float(ss(t,-.25,.75)); caida=float(np.interp(t,[0,.25,.55,.80,1.0,1.2],[.0,.18,.62,.86,1.0,1.0])); r=.36+.15*vol; es=1+.30*math.exp(-((t-.55)/.20)**2)-.13*math.exp(-((t-.88)/.10)**2)+.05*math.exp(-((t-1.05)/.08)**2)
        hin=float(ss(t,3.0,3.3)); r*=1+.13*hin+.05*math.exp(-max(t-2.93,0)*9)*math.sin(max(t-2.93,0)*38)*(t>2.93); rz=r*es; rx=r/math.sqrt(es); zc=-1.46-.50*caida+.03*(1-es)-.05*hin; zb=zc-rz; z=zb+(-1.02-zb)*(1-np.cos(np.linspace(0,1,NG)*np.pi/2)); w=.35-.17*float(ss(t,.45,1.0))+.06*hin
        bola=rx*np.sqrt(np.clip(1-((z-zc)/rz)**2,0,1)); cu=np.where(z>-1.50,np.interp(z,[-1.50,-1.42,-1.27,-1.14,-1.02],[.375,.345,.335,.36,.44]),w+(.375-w)*np.exp(-((-1.50-z)/.07))); cu=np.where(z<zc,0,cu); k=.05; rho=np.maximum(bola,cu); m=(z>zc)&(z<-1.46); rho=np.where(m,.5*(bola+cu+np.sqrt((bola-cu)**2+k*k*4*np.clip((-1.46-z)/.1,0,1)*np.clip((z-zc)/.1,0,1))),rho); rho[0]=.0005
        sac=float(ss(t,.98,1.06))*math.exp(-max(t-1.42,0)*7); fa=t*2*np.pi*8.0; pe=ss(-z,1.46,1.75)[:,None]; a=an[None]; gi=.55*sac*math.sin(fa)*pe; rr=rho[:,None]*(1+sac*pe*(.085*np.cos(3*a+fa*.5)+.05*np.sin(5*a-fa)*np.sin((z[:,None]-zc)*9))); x=rr*np.cos(a+gi)+.075*sac*math.sin(fa)*pe*((-1.46-z[:,None])/.9); y=rr*np.sin(a+gi); tem=.010*np.sin(z*16+t*24)[:,None]*pe*float(1-ss(t,1.5,2.2)); setv(go,np.stack([x+tem,y,np.repeat(z[:,None],NA,1)],-1).reshape(-1,3)); return zc,r
    # salpicaduras de la sacudida
    ns=34; sa=g.uniform(0,2*np.pi,ns); sz=g.uniform(-.7,.75,ns); st=g.uniform(1.03,1.34,ns); sv_=g.uniform(1.0,2.3,ns); sr=g.uniform(.018,.050,ns); msp=liquido('salpica',(.6,.98,.96),(.02,.66,.62),(.02,.66,.62),.55,(.75,1,.97),1.2,1.8,.04); iv,if_=ico(3); s0=mesh('sal0',iv,if_,msp); s0.location=(0,0,-999); spl=[inst(s0.data,(0,0,-999),sc=float(r)) for r in sr]
    # --- bolsita protagonista: pared + bolsa que se funden, malla nueva en cada cuadro
    hh=.0145 if not Q else .022; l0=V(-.42,-.42,-.86); HG=grid(l0,V(.42,.42,.20),hh); HR=np.hypot(HG[...,0],HG[...,1]); md=mat('dinamica',attr='Col',bump=((16,.10,'n'),),rough=.30,coat=.9,rim=((1,.78,.62),.55,2.2)); suma_luz(md,attr(nodos(md)[0],'gl'),(1,.42,.28)); dina=mesh('dinamica',np.zeros((3,3)),[(0,1,2)],md)
    def bolsa(t):
        s=t-1.708; z0=-float(np.interp(s,[-9,.0,.10,.26,.55,.95,1.6],[.50,.43,.375,.265,.215,.17,.15])); abre=.245*float(ss(s,.24,.50))*(1-.0*s); rs=RH*(1-.10*float(ss(s,.5,1.2))); ap=1-.35*float(ss(s,.60,1.3)); HZ=HG[...,2]
        mem=np.maximum(np.abs(HZ+.10*HR**2)-TH*.5,HR-.365); q=np.sqrt(HR**2+((HZ-z0)/ap)**2)-rs; cas=np.maximum(q,-(q+.050)) if s>.12 else q; k=.012+.075*float(ss(s,.03,.24)); F=smin(mem,cas,k)
        if abre>0: F=-smin(-F,np.maximum(abre-HR,np.where(HZ<z0,-1.,1.)*0-1.)*0+(np.maximum(HR-abre,z0+.02-HZ)),.035)
        v,f=iso(gaussian_filter(F,.6),l0,hh); d=np.sqrt(v[:,0]**2+v[:,1]**2+((v[:,2]-z0)/ap)**2)-rs; den=ss(-d,.018,.036)[:,None]; bol=ss(-(np.abs(v[:,2]+.10*(v[:,0]**2+v[:,1]**2))-TH*.5),-.045,-.004)[:,None]; c=V(.84,.38,.22)*(1-bol)+V(.72,.20,.14)*bol; c=c*(1-den)+V(1,.66,.42)*den; e=.14+.12*bol[:,0]+.45*den[:,0]; w=(HM+v@BH.T); ok=w[:,1]; me=dina.data; me.clear_geometry(); me.from_pydata(w,[],f); me.update(); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
        a=me.attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype(np.float32).ravel()); a=me.attributes.new('gl','FLOAT','POINT'); a.data.foreach_set('value',e.astype(np.float32))
    # --- las tijeritas doradas
    mo=mat('oro',(1.0,.56,.10),rough=.17,coat=.6,rim=((1,.80,.36),.55,2.2),emit=lambda N,L,c:(.36,(1,.40,.012))); next(q for q in nodos(mo)[0] if q.type=='BSDF_PRINCIPLED').inputs['Metallic'].default_value=.85; tv,tf=tijera(); tj=[mesh('tij1',tv+V(0,0,.036),tf,mo),mesh('tij2',tv*V(-1,1,1)-V(0,0,.036),tf[:,::-1],mo)]; q=np.r_[np.c_[.075*np.cos(an[::4]),.075*np.sin(an[::4]),0*an[::4]+.10],[[0,0,.125]]]; to=mesh('tornillo',np.r_[q,q*V(1,1,-1)],np.array([[k,(k+1)%24,24] for k in range(24)]+[[25+(k+1)%24,25+k,49] for k in range(24)]),mo)
    B0=HM+BH@V(0,0,-.24); CAM=PchipInterpolator([1.708,2.02,2.14,2.34,2.55,2.78,2.98,3.2,3.6],np.array([B0,B0,HM+BH@V(0,0,.02),HM+BH@V(.0,-.03,.38),V(-.36,-.10,-.42),V(.0,-.04,-1.05),V(.0,-.03,-1.82),V(.0,-.04,-2.02),V(.0,-.04,-1.99)]))
    def tijeras(t):
        on=t>2.0
        for o in(*tj,to): o.hide_render=not on
        if not on: return
        p=CAM(t); es=.17+.17*float(ss(t,2.08,2.45))+.12*float(ss(t,2.75,3.05)); k=float(ss(t,2.10,3.05)); ab=.10+.50*float(ss(t,2.98,3.08))-.50*float(ss(t,3.11,3.20))+.42*float(ss(t,3.23,3.34)); ab+=.10*math.sin(max(0,min(t,3.0)-2.2)*14)*(t<3.0)
        Rg=np.array(Matrix.Rotation(math.radians(90),3,'X')); ro_=np.array(Matrix.Rotation(.35-(1-k)*5.2+.05*math.sin(t*5),3,'Y'))@np.array(Matrix.Rotation((1-k)*2.0*math.sin(k*5),3,'X'))@np.array(Matrix.Rotation(.25*(1-k),3,'Z'))@Rg
        for o,s in((tj[0],1),(tj[1],-1),(to,0)): o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix((ro_@np.array(Matrix.Rotation(s*ab,3,'Z'))).tolist()).to_quaternion(); o.location=p; o.scale=(es,)*3
    # burbujitas y luces
    for a in((2.6,-5.0,3.2),(0,0,-1.3),2.0,300,(1,.93,.87)),((-3.6,-3.8,-2.6),(0,.2,-1.7),1.6,140,(1,.72,.56)),((-3.8,3.0,3.8),(0,.4,-.8),2,320,(1,.66,.48)),((1.4,-3.0,-4.8),(0,0,-1.6),1.0,60,(1,.86,.76)): area(*a).visible_glossy=a[3]>100
    l=bpy.data.lights.new('p','POINT'); l.color=(1,.90,.80); l.shadow_soft_size=.15; l.energy=9; lu=bpy.data.objects.new('p',l); sc.collection.objects.link(lu); lu.location=(-.2,-.7,-.2); l2=bpy.data.lights.new('p2','POINT'); l2.color=(1,.80,.62); l2.shadow_soft_size=.2; l2.energy=10; lz=bpy.data.objects.new('p2',l2); sc.collection.objects.link(lz); lz.location=(0,.25,-3.0); lu.visible_glossy=lz.visible_glossy=False
    med=Medallon(); D=dust(40,(-1.6,-2.6,-4),(1.6,-.8,1),.005,(1,.84,.72),1.0); vis={}
    c2=PchipInterpolator([1.708,2.1,2.6,3.1,3.5],np.array([(-.15,-4.6,-2.35),(-.15,-4.5,-2.50),(-.15,-4.4,-2.85),(-.25,-4.0,-3.10),(-.27,-3.8,-3.10)])); m2=PchipInterpolator([1.708,2.1,2.6,3.1,3.5],np.array([(-.46,.0,-.98),(-.46,.0,-.98),(-.30,.0,-1.15),(.0,.0,-1.80),(.0,.0,-1.84)]))
    def mover(t,u,toma):
        zc,r=gota(t); bolsa(t); tijeras(t); drift(D,t,(0,0,-.05))
        for k,o in enumerate(spl):
            q=t-st[k]; h_=V(math.cos(sa[k])*math.sqrt(1-sz[k]**2),math.sin(sa[k])*math.sqrt(1-sz[k]**2),sz[k]); p=V(0,0,zc)+h_*(r*.98)+h_*sv_[k]*(1-math.exp(-2.2*max(q,0)))/2.2+V(0,0,-.55*max(q,0)**2); lim_=.66/max(np.hypot(p[0],p[1]),1e-3) if p[1]>-.05 else 1.; p=p*V(min(1,lim_),min(1,lim_),1); o.location=p if 0<q<.75 else (0,0,-999); o.scale=(float(sr[k]*ss(q,0,.05)*(1-.6*ss(q,.45,.75)))+1e-4,)*3
        for o,p,f0 in bl: o.location=p+V(.010*math.sin(t*2.2+f0),0,.010*math.cos(t*1.9+f0))
        if toma=='t1': C=V(.16-.20*u,-5.6+.75*u,-2.05); M=V(.0,0,-1.50-.14*u); le=58; foco=V(0,-.35,-1.8); ff=1.2
        else: C,M=c2(t),m2(t); le=46; foco=M; ff=1.3
        d=float(np.linalg.norm(foco-C)); med.poner(C,M,d*.80,le); vis[toma]=vista(C,M,C,M,foco=foco,lente=le,f=ff)
    mover(1.8,0,'t2'); mover(0,0,'t1'); return mover,vis
