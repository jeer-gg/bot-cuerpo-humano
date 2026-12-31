from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# El conducto de la glándula: primero entero dentro de la mandíbula de cristal (racimo que se contrae, gota que sale) y luego por dentro,
# como un tobogán cubierto. La gota corre por el suelo, la curva la sube a la pared de fuera (lado de los dientes) y al fondo está la salida.
E=12.; DZ=-.082; TC=.40            # TC = segundo en que entramos en el tubo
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
def suma_luz(m,fac,col):
    N,L=nodos(m); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission'); L.new(col,e.inputs[0]); L.new(fac,e.inputs[1]); A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
def cristal(nombre,op=.75,pot=2.2,fuera=False,z0=-3.3,z1=-2.2,fz=.9,lila=(1,.86,.76),bajo=(.90,.30,.14),brillo=.12,velo=0.,rug=.10,zf=(-4.4,-3.2)):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],pot),op),velo); z=altura(N,L)
    e=N.new('ShaderNodeEmission'); L.new(color(N,L,rampa(N,L,z,z0,z1),bajo,lila),e.inputs[0]); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug; g.inputs[0].default_value=(1,.92,.90,1); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.985,.96,.96,1)
    k=attr(N,'fuera') if fuera else 1.; a=mezcla(N,L,M('MULTIPLY',f,k),tr.outputs[0],e.outputs[0]); b=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),k),a,g.outputs[0])
    L.new(mezcla(N,L,rampa(N,L,z,*zf),N.new('ShaderNodeBsdfTransparent').outputs[0],b),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def cabello(M):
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
    return mesh('pelo_vidrio',*join(pz),M)
JAW=[(.590,.02,-.83),(.555,-.01,-1.03),(.495,-.07,-1.31),(.440,-.23,-1.47),(.370,-.48,-1.53),(.265,-.74,-1.575),(.120,-.915,-1.60),(0,-.95,-1.605)]
JAL=[.050,.095,.14,.115,.100,.100,.105,.11]; JAG=[.038,.030,.032,.038,.044,.046,.050,.055]
def mandibula():
    h=.0125 if not Q else .02; lo=V(-.70,-1.14,-1.80); P=grid(lo,V(.70,.14,-.70),h); q=np.stack([np.abs(P[...,0]),P[...,1],P[...,2]],-1).astype(np.float32); d=None
    ej=curve(JAW,34); an=np.interp(np.linspace(0,1,34),np.linspace(0,1,8),JAL); gr=np.interp(np.linspace(0,1,34),np.linspace(0,1,8),JAG); T=np.gradient(ej,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
    for i in range(33):
        up=np.cross(T[i],V(1,.25,0)*(1-i/33)+V(.35,.9,0)*(i/33)); up/=np.linalg.norm(up); la=np.cross(T[i],up); r=q-ej[i].astype(np.float32); u=np.clip(r@T[i],0,np.linalg.norm(ej[i+1]-ej[i])); w=r-u[...,None]*T[i]; e=np.sqrt((w@la/gr[i])**2+(w@up/an[i])**2+((w@T[i])/gr[i])**2); k=(e-1)*gr[i]; d=k if d is None else smin(d,k,.03)
    return iso(gaussian_filter(d,.8),lo,h)
ARC=lambda k: V(.345*math.sin(k*1.45)/math.sin(1.45),-1.005+.52*(1-math.cos(k*1.45))/(1-math.cos(1.45)),0)
def dientes(z,sg):
    """14 dientes separados; sg=+1 arriba, -1 abajo."""
    v0,f=ico(3); v0=np.sign(v0)*np.abs(v0)**.62; P=[]
    for i in range(14):
        k=(i-6.5)/6.5; p=ARC(k); t=ARC(k+.03)-ARC(k-.03); t/=np.linalg.norm(t); n=V(t[1],-t[0],0); m=abs(k); w=.040+.018*ss(m,.45,.7); pr=.030+.026*ss(m,.35,.7); al=.074-.016*ss(m,.4,.8)
        q=v0*V(w,pr,al); afi=1-.35*ss(v0[:,2]*sg,-.1,1); cu=1-(.45*(1-ss(m,.3,.6)))*ss(-v0[:,2]*sg,0,1); q[:,0]*=afi; q[:,1]*=afi*cu; q[:,2]+=-sg*.010*(np.cos(v0[:,0]*6)*np.cos(v0[:,1]*6))*ss(-v0[:,2]*sg,.5,.9)*(m>.45); P.append((q[:,:1]*t+q[:,1:2]*n+q[:,2:]*V(0,0,1)+p+V(0,0,z),f))
    return join(P)
def lengua():
    h=.014; lo=V(-.34,-.98,-1.72); P=grid(lo,V(.34,.24,-1.0),h); X=P[...,0]; d=cadena(P*V(.74,1,1),[(0,.05,-1.56),(0,-.10,-1.36),(0,-.38,-1.25),(0,-.66,-1.28),(0,-.85,-1.33)],[.13,.17,.155,.12,.065],20); return iso(d+.018*np.exp(-(X/.02)**2)*ss(P[...,2],-1.28,-1.18),lo,h)
def glandula():
    h=.0075; lo=V(-.24,-.32,-.25); P=grid(lo,V(.24,.32,.25),h); F=smin(ball(P,(0,.02,0),(.125,.19,.135)),ball(P,(-.02,-.13,.04),(.08,.12,.075)),.05); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6
    r=np.random.default_rng(5); c=r.normal(size=(60,3)); c/=np.linalg.norm(c,axis=1)[:,None]; k=cKDTree(c*[.125,.21,.135]); d,_=k.query((P-g*F[...,None]).reshape(-1,3),k=2,workers=-1); e=(d[:,1]-d[:,0]).reshape(F.shape); s=np.exp(-(e/.013)**2); F=F+.018*s-.009*np.sqrt(np.clip(e,0,.06)/.06); v,f=iso(gaussian_filter(F,.6),lo,h); return v,f,samp(s,v,lo,h)
GL=V(.330,-.235,-1.735)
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
    """Miniatura fija del perfil con un punto encendido: dónde estamos."""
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
# ---- piezas del protagonista
def media_tijera(h=.016):
    """Media tijera (punta en +X, tornillo en el origen, anilla atrás a +Y)."""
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
    """Saliva turquesa: deja ver lo que lleva dentro, con el borde encendido y brillo mojado."""
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x); out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    p=M('POWER',lw.outputs['Facing'],pot); e=N.new('ShaderNodeEmission'); L.new(color(N,L,p,cen,bor),e.inputs[0]); e.inputs[1].default_value=fz; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.70,.97,.96,1)
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.07; det=M('SUBTRACT',1,N.new('ShaderNodeNewGeometry').outputs['Backfacing'])
    a=mezcla(N,L,M('MULTIPLY',M('MINIMUM',M('ADD',M('MULTIPLY',p,op),velo),1),M('ADD',.25,M('MULTIPLY',det,.75))),tr.outputs[0],e.outputs[0]); L.new(mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.35,p),brillo),det),a,g.outputs[0]),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def orienta(o,x,z):
    x=V(*x)/np.linalg.norm(x); z=V(*z)-x*(V(*z)@x); z/=np.linalg.norm(z); y=np.cross(z,x); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix(np.stack([x,y,z],1).tolist()).to_quaternion()
# ---- conducto visto por fuera: sale de la glándula, dobla sobre el borde posterior del músculo y va adelante y algo arriba
DUC=[(.315,-.20,-1.665),(.310,-.10,-1.600),(.300,-.055,-1.525),(.280,-.12,-1.472),(.250,-.30,-1.462),(.205,-.50,-1.450),(.135,-.70,-1.432),(.070,-.82,-1.412),(.040,-.862,-1.385)]
# ---- tubo por dentro: s = distancia recorrida
SF=25.; NS=900; S_=np.linspace(-6,SF,NS)
YAW=.62-1.30*ss(S_,4.5,14.5); PIT=.10-.16*ss(S_,2,9)+.17*ss(S_,11,17)
TT=np.stack([np.sin(YAW)*np.cos(PIT),-np.cos(YAW)*np.cos(PIT),np.sin(PIT)],1); CC=np.cumsum(TT,0)*(S_[1]-S_[0]); CC-=CC[int(6/(SF+6)*NS)]
LL=np.cross([0,0,1.],TT); LL/=np.linalg.norm(LL,axis=1)[:,None]; UU=np.cross(TT,LL)      # izquierda (lado de los dientes) y arriba
def en(A,s): return np.stack([np.interp(s,S_,A[:,k]) for k in range(3)],-1)
def radio(s): return (1-.62*ss(s,20.5,24.6))
def anillo(s): return np.abs(np.sin(s*np.pi/.92))**.55
def FI(s): return 1.62*ss(s,6.0,10.6)*(1-ss(s,11.6,15.6))-.22*np.exp(-((s-16.6)/.9)**2)      # cuánto sube por la pared (0 = suelo)
def pared(s,fi,d=0):
    """Punto de la pared en s, ángulo fi desde el suelo hacia los dientes, separado d hacia dentro."""
    r=(radio(s)-d)[...,None]; return en(CC,s)+r*(np.sin(fi)[...,None]*en(LL,s)-np.cos(fi)[...,None]*en(UU,s))
def construir():
    reset(**R); world((.20,.075,.035),.8); bpy.context.scene.cycles.transparent_max_bounces=20
    m=plano('fondo',(1,1,1)); N,L=nodos(m); L.new(color(N,L,rampa(N,L,altura(N,L),-8,8),(.30,.070,.025),(.60,.19,.075)),N['E'].inputs[0]); v,f=ico(4); mesh('fondo',v*42+V(0,0,-1),f[:,::-1],m)
    # -------------------------------- A: mandíbula de cristal
    n0=set(bpy.data.objects)
    for a in((4.0,-4.5,2.2),(0,0,-1.0),2.0,330,(1,.92,.84)),((-2.2,3.4,.6),(0,.2,-1.2),1.5,420,(1,.66,.46)),((1.2,-2.6,-3.9),(.3,-.2,-1.7),1.2,70,(1,.84,.72)): area(*a).visible_glossy=a[3]>300
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,centro='head',escala=E,rayosx=True,piel=cristal('piel_v',fuera=True)); h.poner({'neck01':(-4,0,0),'head':(-3,0,0)},{},mover=(0,0,DZ))
    for o in list(bpy.data.objects):
        if o.type=='MESH' and (o.name.split('.')[0] in('camiseta','pantalon','zapatos','pelo','lengua','dientes_a','dientes_b')): bpy.data.objects.remove(o)
    h._neutro.iterations=6; h.partes[0][0].data.materials[0]=cristal('piel_v2',fuera=True,op=.88,pot=2.3,brillo=.0); me=cristal('ojo_v',op=.60,pot=1.3,brillo=.3)
    for o in h.ojos: o.data.materials[0]=me
    cabello(cristal('pelo_v',op=.5,pot=1.5,brillo=.22)); mesh('mandibula',*mandibula(),cristal('mand',op=.60,pot=1.6,bajo=(1,.86,.76),brillo=.02,velo=.04,rug=.3))
    md=cristal('diente',op=.75,pot=1.1,lila=(1,.95,.88),bajo=(1,.95,.88),brillo=.30,velo=.12,rug=.08); mesh('dientes_ab',*dientes(-1.345,-1),md); mesh('dientes_ar',*dientes(-1.187,1),md)
    mesh('lengua_v',*lengua(),cristal('len',op=.50,pot=1.2,lila=(.85,.20,.13),bajo=(.85,.20,.13),fz=.75,brillo=.02,velo=.09,rug=.3))
    qv,qf,qs=glandula(); q=ss(qs,.1,.9)[:,None]; mg=mat('gland',attr='Col',rough=.24,coat=.9,rim=((1,.56,.48),.6,2.0),emit=lambda N,L,c:(.12,(1,.22,.17))); gc=V(.62,.125,.105)*(1-q)+V(.22,.012,.02)*q; gla=mesh('glandula',qv,qf,mg,attrs={'Col':gc})
    cd=curve(DUC,120); mesh('conducto',*tube(cd,np.r_[np.linspace(.034,.026,20),np.full(88,.026),np.linspace(.026,.012,12)],14),cristal('cond',op=.95,pot=.9,lila=(1,.62,.36),bajo=(1,.62,.36),fz=1.15,brillo=.25,velo=.30,rug=.1))
    MA=agua('aguaA',velo=.7,fz=1.35); gA=mesh('gotaA',*ico(3),MA); est=mesh('estela',tube(cd,.016,10)[0],tube(cd,.016,10)[1],MA); estb=tube(cd,.016,10)[0].reshape(120,10,3)
    A=[o for o in bpy.data.objects if o not in n0]
    # -------------------------------- B: dentro del tobogán
    n1=set(bpy.data.objects); nu=120; a=np.arange(nu)*2*np.pi/nu; s=np.repeat(S_,nu); fi=np.tile(a,NS); an=anillo(s); d=.085*(1-an)+.012*np.sin(fi*3+s*1.3)
    pv=pared(s,fi,d); i,j=np.meshgrid(np.arange(NS-1),np.arange(nu),indexing='ij'); k=(j+1)%nu; pf=np.stack([i*nu+j,(i+1)*nu+j,(i+1)*nu+k,i*nu+k],-1).reshape(-1,4)
    ven=np.exp(-((fi-2.15)/.80)**2); ju=np.exp(-(an/.45)**2); al=.985-.74*ven*(1-.75*ju)       # la pared se afina arriba y hacia los dientes, sin abrirse nunca
    gr=ss(s,17,24.5)[:,None]; col=V(.80,.285,.150)*(1-ju[:,None]*.85)+V(.50,.055,.022)*ju[:,None]*.85; col=col*(1-gr*.85)+V(.42,.018,.030)*gr*.85
    m=mat('tubo',attr='Col',var=(1.3,.12),bump=((9,.05,'n'),),rough=.13,coat=1,spec=.7); N,L=nodos(m); luz=(.10+.62*np.exp(-((fi-1.75)/.85)**2))*(1-.75*ju)*(1-.8*ss(s,16,24)); suma_luz(m,attr(N,'luz'),attr(N,'Col','Color'))
    o0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=o0.inputs[0].links[0].from_socket; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(1,.80,.66,1); L.new(mezcla(N,L,attr(N,'al'),tr.outputs[0],ant),o0.inputs[0])
    mesh('tubo',pv,pf,m,attrs={'Col':col,'al':al,'luz':luz})
    # dientes de cristal como edificios, por fuera y más arriba
    v0,f0=ico(4); v0=np.sign(v0)*np.abs(v0)**.60; gd=cristal('gig',op=.95,pot=1.2,lila=(1,.97,.90),bajo=(1,.80,.62),z0=-3,z1=1,fz=1.25,brillo=.35,velo=.20,rug=.06,zf=(-9,-8)); dz=[]
    for s0 in np.arange(-1.5,26,2.75):
        c,l,t=(en(X_,np.array([s0]))[0] for X_ in(CC,LL,TT)); q=v0*V(1.25,1.05,1.75); q[:,2]+=.25*np.cos(v0[:,0]*5)*np.cos(v0[:,1]*5)*ss(v0[:,2],.5,.9); q[:,:2]*=(1-.16*ss(-v0[:,2],-.3,1))[:,None]; dz.append((q[:,:1]*t*V(1,1,0)+q[:,1:2]*l+q[:,2:]*V(0,0,1)+c+l*2.6+V(0,0,.85),f0))
    mesh('gigantes',*join(dz),gd)
    # salida: orificio con la luz granate de la boca
    e_=CC[-1]; T_=TT[-1]; an_=np.linspace(0,2*np.pi,65)[:-1]; mesh('salida',e_-T_*.05+.6*(np.cos(an_)[:,None]*LL[-1]+np.sin(an_)[:,None]*UU[-1]),[list(range(64))],plano('salida',(.62,.004,.022),1.4),False)
    area(tuple(e_-T_*.5),tuple(e_-T_*6),.6,14,(1,.05,.10))
    gv,gf=ico(5); go=mesh('gota',gv,gf,agua('aguaB',cen=(.0,.50,.52),velo=.15,op=1.25,pot=1.8,fz=1.05,brillo=.24)); tj,abrir=tijeras(oro(.62))
    nx,ny=90,17; i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij'); film=mesh('film',np.zeros((nx*ny,3)),np.stack([i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1],-1).reshape(-1,4),agua('film',cen=(0,.26,.29),velo=.62,op=.6,pot=1.6,fz=.95,brillo=.42)); film.visible_shadow=False
    g=np.random.default_rng(6); sv,sf=ico(2); sm=mesh('salp',sv,sf,agua('aguaS',velo=.6,fz=1.1)); sm.location=(0,0,-999); sal=[(inst(sm.data,(0,0,-99)),g.uniform(4,17),g.uniform(-.55,.55),g.uniform(.012,.042),g.uniform(.05,.5)) for _ in range(70)]
    lu=bpy.data.lights.new('p','AREA'); lu.size=.9; lu.energy=34; lu.color=(1,.86,.72); lo=bpy.data.objects.new('p',lu); bpy.context.scene.collection.objects.link(lo); lv=bpy.data.lights.new('p2','POINT'); lv.shadow_soft_size=.25; lv.energy=26; lv.color=(1,.78,.55); l2=bpy.data.objects.new('p2',lv); bpy.context.scene.collection.objects.link(l2)
    B=[o for o in bpy.data.objects if o not in n1]
    med=Medallon(h,(.13,.030,.012),(1,.66,.44),(.66,.26,.14),(1.,.88,.78),(.0,.85,.82),(.75,1,.98))
    vis={}; rol=bpy.data.objects.new('rol',None); bpy.context.scene.collection.objects.link(rol); un=lambda A_,s_: en(A_,np.array([s_]))[0]
    for o in bpy.data.objects:
        if o.name.startswith('mini_'): o.parent=rol
    def mover(t,u,toma):
        uno=t<TC; ro=0.
        for o in A: o.hide_render=not uno
        for o in B: o.hide_render=uno
        if uno:
            k=float(np.clip(t/TC,0,1)); z=k**2.6; C=V(.1,-.34,-1.20)*(1-z)+V(*cd[14])*z+V(7.2,-3.1,-.35)*(1-z)+V(1.0,-.05,.18)*z; M=V(.1,-.34,-1.20)*(1-z)+V(*cd[16])*z; le=84
            w=float(ss(t,.0,.13)); e=1-.13*w+.10*float(ss(t,.13,.26)); gla.scale=(e,e,e); gla.location=GL
            p=float(np.clip((t+.02)/TC,0,1)); ip=4+16*p**1.3; q=V(*[np.interp(ip,np.arange(120),cd[:,c]) for c in range(3)]); gA.location=q; r=.066+.010*math.sin(p*9); gA.scale=(r,)*3; w=(np.arange(120)<ip)[:,None,None]; setv(est,(cd[:,None]+(estb-cd[:,None])*(1.0*w+.001)).reshape(-1,3)); foco=q; f=1.6; pu=V(-.235,-1.735)
        else:
            y=(t-TC)/(1.333-TC); sd=4.6+13.6*y; fi_=float(FI(sd)); T=un(TT,sd); l=un(LL,sd); up=un(UU,sd); D=math.sin(fi_)*l-math.cos(fi_)*up; Bn=np.cross(T,D); ap=math.sin(math.pi*np.clip(fi_/1.62,0,1)/2)**2     # D = hacia la pared; ap = cuánto la aplasta la curva
            x,b,n=.50*(1+.18*ap),.43*(1+.26*ap),.40*(1-.30*ap); w=gv; at=np.clip(-w[:,0],0,1); xx=w[:,0]*x*(1+.75*at**2); es=1-.45*at**2; bb=w[:,1]*b*es; nn=np.where(w[:,2]>0,w[:,2]*n*.72,w[:,2]*n*1.15)*es; nn=nn+(.030*np.sin(w[:,0]*5-t*34)+.022*np.sin(w[:,1]*6+t*27))*w[:,2]; cen=.975-n*.72; P0=un(CC,sd)
            s_=sd+xx; DD=math.sin(fi_)*en(LL,s_)-math.cos(fi_)*en(UU,s_); BB=np.cross(en(TT,s_),DD); setv(go,en(CC,s_)+DD*(cen+nn)[:,None]+BB*bb[:,None])
            G=P0+D*(cen-.03); inc=-.55*ap+.10*math.sin(t*22); no=-D*math.cos(inc)+Bn*math.sin(inc); orienta(tj,T*.80-D*.42,no*.80-T*.60); tj.location=G-T*.03; tj.scale=(.47,)*3; abrir(.42+.16*math.sin(t*15))
            q=np.linspace(sd-7,sd-.25,nx); aw=np.linspace(-1,1,ny); an_=(.40+.10*np.sin(q*2.3)+.05*np.sin(q*5.1+t*20))*(1-.35*ss(q,sd-1.4,sd-.2)); SS=np.repeat(q,ny); W=np.tile(aw,nx); setv(film,pared(SS,np.repeat(FI(q),ny)+np.repeat(an_,ny)*W,.02+(.035+.055*np.sqrt(1-W**2))*(1+.25*np.sin(SS*7-t*30))*np.sqrt(np.clip(1-W**4,0,1))))
            for o,s0,f1,r,al_ in sal:
                e=sd-s0; q=min(1,max(e,0)/2.2); p=pared(np.array([s0+min(e,2.5)*.35]),np.array([float(FI(s0))+f1*(1+.8*q)]),.03+al_*4*q*(1-q))[0]; o.location=p if e>-.1 else (0,0,-99); o.scale=(r*1.25,)*3
            sc=sd-2.75+.35*y; ro=.36*fi_; l_=un(LL,sc); u_=un(UU,sc); C=un(CC,sc)+u_*(.30-.10*ap)-l_*.34*math.sin(fi_); M=(P0+D*cen)*.62+un(CC,sd+1.1)*.38-up*.16; le=31
            lo.location=C-un(TT,sc)*.35+u_*.35; lo.rotation_mode='QUATERNION'; lo.rotation_quaternion=Vector(M-C).to_track_quat('-Z','Y'); l2.location=un(CC,sd+2.6)+un(UU,sd+2.6)*.45; foco=G; f=1.2; k=np.clip((sd-4)/21,0,1); pu=V(-.235,-1.66)*(1-k)+V(-.86,-1.40)*k
        med.poner(C,M,1.25 if not uno else float(np.linalg.norm(M-C))*.80,le,pu*.14+V(-.03,.10)); vis['t1']=vista(C,M,C,M,foco=foco,lente=le,f=f)
        K=bpy.context.scene.camera; ej=Vector(M-C).normalized(); rol.matrix_world=Matrix.Translation(Vector(C))@Matrix.Rotation(ro,4,ej)@Matrix.Translation(Vector(-C))   # cámara y medallón se inclinan con el peralte
        if K and K.parent is not rol: K.parent=rol
    mover(0,0,'t1'); return mover,vis
