from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# Caída por el tronco del cerebro: la orden sale por su costado, pasa junto al oído, dobla y corre por la cara interna de la mandíbula
# de cristal hasta el ganglio y la glándula. La cámara va subida a la bola (curva propia, calculada en mover).
E=12.; DZ=-.082
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def plano(nombre,col,fz=1):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); o=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def rampa(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2]); L.new(f,x.inputs[0]); return x.outputs[0]
def color(N,L,f,a,b):
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(f,c.inputs[0]); c.inputs[6].default_value=(*a,1); c.inputs[7].default_value=(*b,1); return c.outputs[2]
def altura(N,L):
    x=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]); return x.outputs[2]
def cristal(nombre,op=.75,pot=2.2,fuera=False,z0=-3.1,z1=-1.9,fz=.9,lila=(.86,.66,1.),bajo=(.80,.10,.075),brillo=.12,velo=0.,rug=.10):
    """Vidrio soplado: transparente de frente, borde encendido lila arriba y rojo abajo; velo = opacidad mínima."""
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],pot),op),velo); z=altura(N,L)
    e=N.new('ShaderNodeEmission'); L.new(color(N,L,rampa(N,L,z,z0,z1),bajo,lila),e.inputs[0]); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug; g.inputs[0].default_value=(1,.90,.92,1); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.98,.95,.97,1)
    k=attr(N,'fuera') if fuera else 1.; a=mezcla(N,L,M('MULTIPLY',f,k),tr.outputs[0],e.outputs[0]); b=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),k),a,g.outputs[0])
    L.new(mezcla(N,L,rampa(N,L,z,-4.3,-2.9),N.new('ShaderNodeBsdfTransparent').outputs[0],b),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def cabello(M):
    """Pelo de vidrio: casco, flequillo y coleta."""
    g=np.random.default_rng(4); goma=V(0,.98,.44); pz=[]
    for k in range(46):
        a=(k/45-.5)*2*1.28; o=V(.80*math.sin(a),-.83+.62*(1-math.cos(a)),.36-.62*(1-math.cos(a))*.95); c=[]
        for w in np.linspace(0,1,14):
            p=o*(1-w)+goma*w; q=(p-V(0,.0,-.12))/V(.86,1.06,.86); q=q/np.linalg.norm(q)*V(.86,1.06,.86)+V(0,.0,-.12); c.append(q*(1-w**5)+goma*w**5)
        pz.append(tube(curve(c,26),(.011+.007*g.random())*np.r_[np.linspace(.4,1,6),np.ones(14),np.linspace(1,.6,6)],6))
    for k in range(9):
        x=(k/8-.5)*2; a=V(.40*x,-.80+.16*x*x,.42); b=V(.58*x,-1.10+.24*x*x,.16); c=V(.66*x+.03,-1.07+.30*x*x,-.13-.10*x*x); d=V(.70*x+.06,-1.05+.33*x*x,-.32-.16*abs(x)+.05*g.random())
        pz.append(tube(curve([a,b,c,d],22),.078*np.sin(np.linspace(.35,3.0,22))**.7+.004,14))
    for k in range(15):
        an=k*2.399; r=.17*math.sqrt((k+.5)/15); u=V(math.cos(an)*r,math.sin(an)*r*.8,0); L_=[]
        for w,(y,z,e) in zip(np.linspace(0,1,7),((.96,.44,.35),(1.16,.60,.75),(1.40,.50,1.1),(1.56,.10,1.25),(1.58,-.45,1.2),(1.50,-.98,.95),(1.36,-1.46,.35))):
            t=w*2.2; L_.append(V(u[0]*math.cos(t)-u[1]*math.sin(t),(u[0]*math.sin(t)+u[1]*math.cos(t))*.9,.05*math.sin(k*3+w*5))*V(e,e,1)+V(0,y,z))
        pz.append(tube(curve(L_,46),.058*np.sin(np.linspace(.5,3.02,46))**.6+.004,10))
    an=np.linspace(0,2*np.pi,30); pz.append(tube(np.c_[.115*np.cos(an),1.02+.06*np.sin(an),.50+.115*np.sin(an)],.035,10)); return mesh('pelo_vidrio',*join(pz),M)

def cerebro():
    h=.0150 if not Q else .026; lo=V(-.86,-1.06,-2.45); P=grid(lo,V(.86,1.12,.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,-.02,-.02),(.70,.90,.62)); F=-smin(-F,Z+.33,.16); F=smin(F,ball(P,(0,.55,-.10),(.52,.42,.36)),.12)
    for s in(-1,1): F=smin(F,ball(P,(.47*s,-.16,-.33),(.25,.47,.19)),.05)
    F=F+.17*np.exp(-(X/.028)**2)*ss(Z,-.30,-.05); zs=-.20+.36*(Y+.55); F=F+.085*np.exp(-((Z-zs)/.030)**2)*ss(np.abs(X),.34,.5)*ss(Y,-.72,-.55)*(1-ss(Y,.15,.4)); F=gaussian_filter(F,.012/h)
    g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; n=banda(F.shape,.046,h,8); q=(P-g*F[...,None]*.95-lo)/h; n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/.30)**2); F=F+.088*sur-.020*np.clip(np.abs(n),0,1.4)
    cb=smin(ball(P,(.24,.62,-.60),(.30,.28,.19)),ball(P,(-.24,.62,-.60),(.30,.28,.19)),.04); cb=cb+.013*np.abs(np.sin(Z*46+Y*14))
    st=cadena(P,[(0,.10,-.28),(0,.15,-.45),(0,.17,-.64),(0,.23,-.88),(0,.30,-1.3),(0,.36,-2.4)],[.13,.14,.185,.13,.10,.085,.085],24); st=st+.0035*np.sin(np.arctan2(X,Y-.2)*14+Z*3)   # tronco: mesencéfalo, puente abultado, bulbo
    for s in(-1,1): st=smin(st,cone(P,(.10*s,.16,-.635),(.20*s,.40,-.61),.085,.075),.05)                                          # pedúnculos que lo unen al cerebelo
    G=np.minimum(F,np.minimum(cb,st+.0)); v,f=iso(G,lo,h); A=np.stack([samp(k,v,lo,h) for k in(F,cb,st)],1); q=A.argmin(1); a=np.where(q==0,ss(samp(sur,v,lo,h),.15,.85),np.where(q==1,.75*(1-np.abs(np.sin(v[:,2]*46+v[:,1]*14))),.10)); return v,f,a[:,None],q==2

def mandibula():
    """Mandíbula entera: rama, ángulo, cuerpo y mentón, en lámina gruesa de vidrio."""
    h=.0125 if not Q else .02; lo=V(-.70,-1.14,-1.80); P=grid(lo,V(.70,.14,-.70),h); X=np.abs(P[...,0]); q=np.stack([X,P[...,1],P[...,2]],-1).astype(np.float32); d=None
    ej=curve(JAW,34); an=np.interp(np.linspace(0,1,34),np.linspace(0,1,len(JAL)),JAL); gr=np.interp(np.linspace(0,1,34),np.linspace(0,1,len(JAG)),JAG); T=np.gradient(ej,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
    for i in range(33):
        up=np.cross(T[i],V(1,.25,0)*(1-i/33)+V(.35,.9,0)*(i/33)); up/=np.linalg.norm(up); la=np.cross(T[i],up); r=q-ej[i].astype(np.float32); L_=np.linalg.norm(ej[i+1]-ej[i]); u=np.clip(r@T[i],0,L_); w=r-u[...,None]*T[i]; e=np.sqrt((w@la/gr[i])**2+(w@up/an[i])**2+((w@T[i])/gr[i])**2); k=(e-1)*gr[i]; d=k if d is None else smin(d,k,.03)
    return iso(gaussian_filter(d,.8),lo,h)
JAW=[(.590,.02,-.83),(.555,-.01,-1.03),(.495,-.07,-1.31),(.440,-.23,-1.47),(.370,-.48,-1.53),(.265,-.74,-1.575),(.120,-.915,-1.60),(0,-.95,-1.605)]
JAL=[.050,.095,.14,.115,.100,.100,.105,.11]; JAG=[.038,.030,.032,.038,.044,.046,.050,.055]
ARC=lambda k: V(.345*math.sin(k*1.45)/math.sin(1.45),-1.005+.52*(1-math.cos(k*1.45))/(1-math.cos(1.45)),0)
def dientes(z,sg):
    """14 dientes separados; sg=+1 arriba, -1 abajo."""
    v0,f=ico(3); v0=np.sign(v0)*np.abs(v0)**.62; P=[]
    for i in range(14):
        k=(i-6.5)/6.5; p=ARC(k); t=ARC(k+.03)-ARC(k-.03); t/=np.linalg.norm(t); n=V(t[1],-t[0],0); m=abs(k); w=.040+.018*ss(m,.45,.7); pr=.030+.026*ss(m,.35,.7); al=.074-.016*ss(m,.4,.8)
        q=v0*V(w,pr*1.,al); afi=1-.35*ss(v0[:,2]*sg,-.1,1)*(m>.0); cu=1-(.45*(1-ss(m,.3,.6)))*ss(-v0[:,2]*sg,0,1); q[:,0]*=afi; q[:,1]*=afi*cu; q[:,2]+=-sg*.010*(np.cos(v0[:,0]*6)*np.cos(v0[:,1]*6))*ss(-v0[:,2]*sg,.5,.9)*(m>.45); P.append((q[:,:1]*t+q[:,1:2]*n+q[:,2:]*V(0,0,1)+p+V(0,0,z),f))
    return join(P)
def lengua():
    h=.014; lo=V(-.34,-.98,-1.72); P=grid(lo,V(.34,.24,-1.0),h); X=P[...,0]; q=P*V(.74,1,1); d=cadena(q,[(0,.05,-1.56),(0,-.10,-1.36),(0,-.38,-1.25),(0,-.66,-1.28),(0,-.85,-1.33)],[.13,.17,.155,.12,.065],20); d=d+.018*np.exp(-(X/.02)**2)*ss(P[...,2],-1.28,-1.18)+.003*banda(d.shape,.02,h,3); return iso(d,lo,h)
def glandula():
    """Glándula de unos 4 cm con lóbulos separados por surcos finos."""
    h=.0075; lo=V(-.24,-.32,-.25); P=grid(lo,V(.24,.32,.25),h); F=smin(ball(P,(0,.02,0),(.125,.19,.135)),ball(P,(-.02,-.13,.04),(.08,.12,.075)),.05); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6
    r=np.random.default_rng(5); c=r.normal(size=(60,3)); c/=np.linalg.norm(c,axis=1)[:,None]; c=c*[.125,.21,.135]; k=cKDTree(c); q=(P-g*F[...,None]).reshape(-1,3); d,_=k.query(q,k=2,workers=-1); e=(d[:,1]-d[:,0]).reshape(F.shape); s=np.exp(-(e/.013)**2); F=F+.018*s-.009*np.sqrt(np.clip(e,0,.06)/.06); v,f=iso(gaussian_filter(F,.6),lo,h); return v,f,samp(s,v,lo,h)
GL=V(.330,-.235,-1.735); GA=V(.285,-.43,-1.505)      # glándula (bajo la mandíbula, delante del ángulo) y ganglio
RUTA=[(0,.05,-.10),(0,.10,-.30),(0,.13,-.48),(.045,.12,-.60),(.150,.115,-.665),(.30,.09,-.71),(.44,.080,-.76),(.500,.050,-.85),(.485,-.01,-.99),(.440,-.07,-1.13),(.385,-.15,-1.27),(.335,-.27,-1.40),(.300,-.36,-1.475),tuple(GA),(.300,-.41,-1.555),tuple(GL+V(-.01,-.12,.125))]
# --- medallón
def perfil(h):
    from scipy.ndimage import binary_closing,binary_fill_holes
    p=(h.v0-V(0,-.045,.712))*E; q=p[humano._datos()['f_piel'].astype(int)]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9): s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=3)|(im>0)).astype(float); im[:,:24]=0
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.3),.5),key=len)[::2]/62-V(2,2.4); return (c[:-1] if np.allclose(c[0],c[-1]) else c)*.140+V(-.03,.10)
class Medallon:
    def __init__(s,h):
        c=perfil(h); an=np.linspace(0,2*np.pi,61); d=np.c_[np.cos(an[:-1]),np.sin(an[:-1]),0*an[:-1]]; fa=[list(range(60))]; n=len(c)
        s.K=[(mesh('mini_f',d*.34,fa,plano('mf',(.045,.006,.040))),0),(mesh('mini_a',*tube(np.c_[.34*np.cos(an),.34*np.sin(an),0*an],.010,8),plano('ma',(.80,.48,.80),.9)),.01),(mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.42,.20,.46),.8),smooth=False),.01),(mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',(.95,.80,.96),1.)),.015)]
        v,f=ico(3); s.pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',(1,.95,.93),2)); s.ha=mesh('mini_ha',d,fa,plano('mh',(.95,.36,.50),1))
        for o in bpy.data.objects:
            if o.name.startswith('mini_'): o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    def poner(s,C,M,D,lente,punto,x=.546,y=.669):
        fr=M-C; fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); hh=D*18/lente; hw=hh*9/16; O=C+fr*D+de*x*hw+ar*y*hh; e=.66*hh/1.286; q=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion()
        for o,z in s.K+[(s.ha,.02),(s.pt,.04)]: o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*z*e; o.scale=(e,)*3
        p=O+(de*punto[0]+ar*punto[1])*e; s.pt.location=p-fr*.04*e; s.ha.location=p-fr*.02*e; s.ha.scale=(.085*e,)*3; s.pt.scale=(e*.85,)*3; return fr,q

LENTE=60
def construir():
    reset(**R); world((.09,.02,.07),.8); bpy.context.scene.cycles.transparent_max_bounces=22
    # fondo que envuelve: berenjena arriba, salmón abajo
    m=plano('fondo',(1,1,1)); N,L=nodos(m); L.new(color(N,L,rampa(N,L,altura(N,L),-9.5,2.5),(.50,.105,.085),(.060,.012,.100)),N['E'].inputs[0]); v,f=ico(4); mesh('fondo',v*13+V(0,0,-1),f[:,::-1],m)
    for a in((4.5,-3.5,4.2),(0,0,-.5),2.0,380,(1,.88,.96)),((1.5,4.2,1.6),(0,.2,-.8),1.5,420,(.90,.55,1.)),((3.4,-2.0,-5.2),(0,-.2,-1.6),2.0,330,(1,.30,.20)),((3.2,2.6,-3.4),(.2,-.2,-1.8),1.2,120,(1,.62,.50)): area(*a).visible_glossy=a[3]>350
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,centro='head',escala=E,rayosx=True,piel=cristal('piel_v',fuera=True,op=.85,pot=2.4)); h.poner({},{},mover=(0,0,DZ))
    if globals().get('DEP'):
        o=[k for k in h.partes if k[0].name.startswith('dientes')]
        for k,us in o: p=np.array([q.co[:] for q in k.data.vertices]); print(k.name,p.min(0).round(2),p.max(0).round(2))
        p=np.array([q.co[:] for q in h.partes[0][0].data.vertices]); print('oreja',h.punto('oreja.L').round(2),'boca',h.punto('boca').round(2))
        for y,z in((0,-.9),(0,-1.2),(-.1,-1.5),(-.1,-1.7),(-.3,-1.8),(-.3,-2.0),(-.5,-1.8),(-.7,-1.9),(-.9,-1.9),(.2,-2.0)): d=np.hypot(p[:,1]-y,p[:,2]-z); i=np.argsort(d)[:24]; print((y,z),'piel x max',p[i,0].max().round(2))
        i=np.abs(p[:,0])<.06; print('linea media',[(round(z,1),p[i&(np.abs(p[:,2]-z)<.05),1].min().round(2)) for z in(-1.3,-1.5,-1.7,-1.9,-2.1,-2.3) if (i&(np.abs(p[:,2]-z)<.05)).any()])
    for o in bpy.data.objects:
        if o.type=='MESH' and (o.name.split('.')[0] in('camiseta','pantalon','zapatos','pelo','dientes_a','dientes_b','lengua')): o.hide_render=True
    h._neutro.iterations=6; h.partes[0][0].data.materials[0]=cristal('piel_v2',fuera=True,op=.80,pot=2.5); me=cristal('ojo_v',op=.60,pot=1.3,lila=(1,.88,.86),brillo=.3)
    for o in h.ojos: o.data.materials[0]=me
    cabello(cristal('pelo_v',op=.55,pot=1.5,brillo=.22,lila=(.86,.58,.95))); med=Medallon(h)
    # cerebro de gelatina; el tronco se aclara hacia salmón al bajar
    v,f,a,tr=cerebro(); col=V(.21,.022,.27)*(1-a)+V(.030,.002,.060)*a; emi=(V(.150,.014,.200)*(1-a)+V(.010,.001,.022)*a); k=(ss(-v[:,2],.45,1.7)*tr)[:,None]; col=col*(1-k)+V(.50,.12,.12)*k; emi=emi*(1-k)+V(.30,.060,.055)*k
    M=mat('gel',attr='Col',var=(4,.16),bump=((30,.05,'n'),),rough=.20,coat=1,rim=((.98,.36,.85),.5,2.2)); N,L=nodos(M); e=N.new('ShaderNodeEmission'); L.new(attr(N,'Luz','Color'),e.inputs[0]); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; A=N.new('ShaderNodeAddShader'); L.new(s0.inputs[0].links[0].from_socket,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); t_=N.new('ShaderNodeBsdfTransparent'); t_.inputs[0].default_value=(.96,.80,.98,1); L.new(mezcla(N,L,attr(N,'vent'),A.outputs[0],t_.outputs[0]),s0.inputs[0]); cer=mesh('cerebro',v,f,M,attrs={'Col':col,'Luz':emi,'vent':np.zeros(len(v))}); atr=np.arange(0,.42,.02)
    # boca de cristal
    mesh('mandibula',*mandibula(),cristal('mand',op=.62,pot=1.7,lila=(1,.80,.86),bajo=(1,.62,.56),z0=-1.9,z1=-1.0,brillo=.12,velo=.035,rug=.2)); md=cristal('diente',op=.70,pot=1.1,lila=(1,.90,.90),bajo=(1,.90,.90),brillo=.30,velo=.10,rug=.08); mesh('dientes_ab',*dientes(-1.345,-1),md); mesh('dientes_ar',*dientes(-1.187,1),md)
    mesh('lengua_v',*lengua(),cristal('len',op=.62,pot=1.2,lila=(.90,.20,.22),bajo=(.90,.20,.22),fz=.75,brillo=.12,velo=.12,rug=.2))
    # nervio, ganglio y glándula (los del otro lado, en reposo)
    c=curve(RUTA,900); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; LT=s[-1]; en=lambda x: np.array([np.interp(x,s,c[:,i]) for i in range(3)]); i0=int(np.searchsorted(c[:,0],.10)); cn=c[i0:]; sn=s[i0:]; dg=np.linalg.norm(cn-GA,axis=1)
    rn=.0165+.012*np.exp(-(sn-sn[0])/.05); nv,nf=tube(cn,rn,14); vs=np.repeat(sn,14); kk=ss(-nv[:,2],.6,1.7)[:,None]; nc=V(.42,.13,.46)*(1-kk)+V(.72,.26,.20)*kk; lz=nc*.32
    mn=mat('nervio',attr='Col',rough=.25,coat=.8,rim=((1,.70,.80),.6,1.8)); N,L=nodos(mn); e=N.new('ShaderNodeEmission'); L.new(attr(N,'Luz','Color'),e.inputs[0]); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; A=N.new('ShaderNodeAddShader'); L.new(s0.inputs[0].links[0].from_socket,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
    ner=mesh('nervio',nv,nf,mn,attrs={'Col':nc,'Luz':lz}); mesh('nervio_d',nv*V(-1,1,1),nf[:,::-1],mn,attrs={'Col':nc,'Luz':lz})
    gv,gf=ico(4); gv=gv*(1+.05*np.sin(gv@V(7,5,6)))[:,None]; gan=mesh('ganglio',gv*[.040,.055,.042],gf,mat('ganglio',(.66,.26,.22),bump=((40,.2,'n'),),rough=.25,coat=1,rim=((1,.72,.66),.7,1.8),emit=lambda N,L,c:(.25,(1,.42,.34)))); gan.location=GA
    # raicillas del ganglio a la glándula
    ra=[tube(curve([GA+V(.0,.01,-.02),GA*.5+(GL+o)*.5+V(.01*k,.02,.0),GL+o],16),np.linspace(.011,.006,16),8) for k,o in enumerate((V(.02,.02,.11),V(.05,-.06,.10),V(-.05,.07,.10),V(-.03,-.12,.07)))]; rv,rf=join(ra); rk=np.tile(V(.72,.26,.20),(len(rv),1)); rai=mesh('raicillas',rv,rf,mn,attrs={'Col':rk,'Luz':rk*.3}); mesh('raicillas_d',rv*V(-1,1,1),rf[:,::-1],mn,attrs={'Col':rk,'Luz':rk*.3})
    qv,qf,qs=glandula(); q=ss(qs,.1,.9)[:,None]; gc=V(.60,.145,.125)*(1-q)+V(.24,.020,.030)*q; mg=mat('gland',attr='Col',var=(9,.15),bump=((55,.15,'n'),),rough=.24,coat=.9,rim=((1,.52,.44),.6,2.0),emit=lambda N,L,c:(.16,(1,.28,.22))); mg.name='gland'; gla=mesh('glandula',qv,qf,mg,attrs={'Col':gc}); gla.location=GL; g2=mesh('glandula_d',qv*V(-1,1,1),qf[:,::-1],mg,attrs={'Col':gc}); g2.location=GL*V(-1,1,1)
    # la orden
    bol=mesh('orden',*ico(4),plano('orden',(1,.96,.95),9)); hm=plano('halo',(1,.80,.84),1.7); N,L=nodos(hm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],le.inputs[0]); q=nodo_mat(N,L,'POWER',nodo_mat(N,L,'MAXIMUM',nodo_mat(N,L,'SUBTRACT',1,le.outputs['Value']),0),2.6); L.new(mezcla(N,L,nodo_mat(N,L,'MULTIPLY',q,.8),N.new('ShaderNodeBsdfTransparent').outputs[0],N['E'].outputs[0]),s0.inputs[0]); an=np.linspace(0,2*np.pi,49)[:-1]; halo=mesh('halo',np.c_[np.cos(an),np.sin(an),0*an],[list(range(48))],hm)
    l=bpy.data.lights.new('p','POINT'); l.color=(1,.84,.86); l.shadow_soft_size=.05; lu=bpy.data.objects.new('p',l); bpy.context.scene.collection.objects.link(lu); D=dust(70,(-2,-2.4,-3),(2.4,2,1),.008,(1,.68,.78),1.0)
    sG=float(s[np.argmin(np.linalg.norm(c-GA,axis=1))]); sE=float(s[np.argmin(np.linalg.norm(c-V(*RUTA[4]),axis=1))]); sO=float(s[np.argmin(np.linalg.norm(c-V(*RUTA[7]),axis=1))]); from scipy.interpolate import PchipInterpolator,CubicSpline
    S=PchipInterpolator([-.2,0,.30,.58,.98,1.08,1.24,2.],[.0,.12,sE,sO,sG-.05,sG,LT,LT]); CK=CubicSpline([-.1,.25,.55,.85,1.33],np.array(CAMK)); vis={}
    def mover(t,u,toma):
        x=float(S(t)); p=en(x); C=CK(t); at=float(S(t-.05)); M=.75*en(at)+.25*en(min(LT,x+.18))+V(*np.array([np.interp(t,[0,.35,.7,1.33],k) for k in MIRA.T])); fr,q=med.poner(C,M,float(np.linalg.norm(M-C))*.80,LENTE,V(p[1],p[2])*.14+V(-.03,.10)); vis['t1']=vista(C,M,C,M,foco=p,lente=LENTE,f=1.8)
        rel=math.exp(-((t-1.09)/.05)**2); fre=float(ss(t,1.18,1.33)); r=.044*(1+.7*rel)*(1+.06*math.sin(t*50)); bol.location=p; bol.scale=(r,)*3; halo.location=p-fr*.06; halo.rotation_mode='QUATERNION'; halo.rotation_quaternion=q; halo.scale=(r*4.4,)*3; lu.location=p+V(.02,0,.0)-fr*.10; lu.data.energy=2.2
        co=np.exp(-np.clip(x-vs,0,9)/.20)*(vs<=x+.02)+.16*(vs<x); ner.data.attributes['Luz'].data.foreach_set('color',np.c_[lz+co[:,None]*V(1.5,.95,1.0),np.ones(len(vs))].astype(np.float32).ravel()); ner.data.update_tag()
        w=np.exp(-(np.linalg.norm(v-p,axis=1)/.17)**2)*tr; est=.35*np.exp(-(np.linalg.norm(v[:,:2]-V(0,.14),axis=1)/.3)**2)*np.exp(-np.clip(v[:,2]-p[2],0,9)/.25)*(v[:,2]>p[2])*tr*float(1-ss(t,.3,.6)); cer.data.attributes['Luz'].data.foreach_set('color',np.c_[emi+(w*1.3+est)[:,None]*V(1.,.62,.95),np.ones(len(v))].astype(np.float32).ravel()); cer.data.update_tag()
        # ventana en el tejido que tapa la bola y el tramo de tronco que acaba de recorrer
        de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); pr=lambda g:(lambda w,k: np.c_[w@de,w@ar]/k[:,None]*np.linalg.norm(p-C))(g-C,(g-C)@fr); T_=np.stack([en(max(.0,x-k)) for k in atr]); d,i=cKDTree(pr(T_)).query(pr(v)); ve=np.exp(-(d/(.17-.10*atr[i]/.42))**4)*((v-C)@fr<((T_-C)@fr)[i]-.01); ve=np.where(tr,np.maximum(ve*.72,1-ss(v[:,2],-2.15,-1.35)),ve*.93);cer.data.attributes['vent'].data.foreach_set('value',ve.astype(np.float32))
        gan.scale=(1+.45*rel,)*3; gla.scale=(1+.04*fre,)*3; drift(D,t)
    mover(0,0,'t1'); return mover,vis
CAMK=[(7.7,-2.6,.15),(5.1,-.8,-.15),(3.3,1.0,-.75),(2.85,1.2,-1.55),(3.2,.20,-2.15)]
MIRA=np.array([(0,-.30,-.48),(0,-.18,-.20),(0,-.22,-.12),(0,-.10,-.02)])
