from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# t1: cuello y mandíbula de cristal vistos desde abajo; la orden se reparte por las puntas del nervio, que agarran la glándula.
# t2: de cerca es un racimo de bolas de células con tallo hueco; la última se abre en dos mitades y está vacía por dentro.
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
def suma_luz(m,fac,col):
    """Añade luz propia a un material: fac y col son salidas de nodos (o números)."""
    N,L=nodos(m); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission')
    for k,x in((0,col),(1,fac)):
        if isinstance(x,(tuple,int,float)): e.inputs[k].default_value=(*x,1) if k==0 else x
        else: L.new(x,e.inputs[k])
    A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
def cristal(nombre,op=.75,pot=2.2,fuera=False,z0=-3.3,z1=-2.2,fz=.9,lila=(1,.78,.74),bajo=(.85,.13,.10),brillo=.12,velo=0.,rug=.10):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],pot),op),velo); z=altura(N,L)
    e=N.new('ShaderNodeEmission'); L.new(color(N,L,rampa(N,L,z,z0,z1),bajo,lila),e.inputs[0]); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug; g.inputs[0].default_value=(1,.92,.90,1); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.985,.96,.96,1)
    k=attr(N,'fuera') if fuera else 1.; a=mezcla(N,L,M('MULTIPLY',f,k),tr.outputs[0],e.outputs[0]); b=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),k),a,g.outputs[0])
    L.new(mezcla(N,L,rampa(N,L,z,-4.4,-3.2),N.new('ShaderNodeBsdfTransparent').outputs[0],b),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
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
def lengua():
    h=.014; lo=V(-.34,-.98,-1.72); P=grid(lo,V(.34,.24,-1.0),h); X=P[...,0]; d=cadena(P*V(.74,1,1),[(0,.05,-1.56),(0,-.10,-1.36),(0,-.38,-1.25),(0,-.66,-1.28),(0,-.85,-1.33)],[.13,.17,.155,.12,.065],20); return iso(d+.018*np.exp(-(X/.02)**2)*ss(P[...,2],-1.28,-1.18),lo,h)
def glandula():
    """Glándula de unos 4 cm con lóbulos separados por surcos finos."""
    h=.0060 if not Q else .009; lo=V(-.24,-.32,-.25); P=grid(lo,V(.24,.32,.25),h); F=smin(ball(P,(0,.02,0),(.125,.19,.135)),ball(P,(-.02,-.13,.04),(.08,.12,.075)),.05); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; q=(P-g*F[...,None]).reshape(-1,3)
    r=np.random.default_rng(5); T=0
    for n,an,hon,ab in((46,.013,.018,.009),(420,.0045,.0045,.004)):                       # lóbulos y, dentro, lobulillos
        c=r.normal(size=(n,3)); c/=np.linalg.norm(c,axis=1)[:,None]; d,_=cKDTree(c*[.125,.21,.135]).query(q,k=2,workers=-1); e=(d[:,1]-d[:,0]).reshape(F.shape); s=np.exp(-(e/an)**2); T=T+hon*s-ab*np.sqrt(np.clip(e,0,an*4)/(an*4)); s1=s if n==46 else s1
    F=F+T; v,f=iso(gaussian_filter(F,.5),lo,h); return v,f,samp(s1,v,lo,h)
GL=V(.330,-.235,-1.735); GA=V(.285,-.43,-1.505)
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
        s.K=[(mesh('mini_f',d*.34,fa,plano('mf',(.085,.008,.012))),0),(mesh('mini_a',*tube(np.c_[.34*np.cos(an),.34*np.sin(an),0*an],.010,8),plano('ma',(.98,.56,.50),.9)),.01),(mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.58,.20,.19),.8),smooth=False),.01),(mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',(1.,.84,.80),1.)),.015)]
        v,f=ico(3); s.pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',(1,.95,.92),2)); s.ha=mesh('mini_ha',d,fa,plano('mh',(1,.36,.32),1))
        for o in bpy.data.objects:
            if o.name.startswith('mini_'): o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    def poner(s,C,M,D,lente,punto,x=.546,y=.669):
        fr=M-C; fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); hh=D*18/lente; hw=hh*9/16; O=C+fr*D+de*x*hw+ar*y*hh; e=.66*hh/1.286; q=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion()
        for o,z in s.K+[(s.ha,.02),(s.pt,.04)]: o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*z*e; o.scale=(e,)*3
        p=O+(de*punto[0]+ar*punto[1])*e; s.pt.location=p-fr*.04*e; s.ha.location=p-fr*.02*e; s.ha.scale=(.085*e,)*3; s.pt.scale=(e*.85,)*3; return fr,q

# --- el racimo
CR=V(.56,.090,.092); CO=V(.27,.014,.028); CC=V(.70,.27,.21); CN=V(.22,.006,.026)      # célula, base, ápice y núcleo
def direcciones(g=None):
    """Una sola capa: 9 células en el ecuador (el plano de corte), 7 y 3 a cada lado."""
    d=[(math.cos(a),0,math.sin(a)) for a in np.arange(9)*2*np.pi/9+.2]
    for s in(-1,1):
        for n,el,f in((7,.66,.3),(3,1.22,.8)): d+=[(math.cos(a)*math.cos(el),s*math.sin(el),math.sin(a)*math.cos(el)) for a in np.arange(n)*2*np.pi/n+f*s]
    d=np.array(d)
    if g is not None: d=d+g.normal(0,.09,d.shape)
    return (d/np.linalg.norm(d,axis=1)[:,None]).astype(np.float32)
def celdas(p,D):
    r=np.linalg.norm(p,axis=-1)+1e-6; c=(p/r[...,None])@D.T; i=c.argmax(-1); c.sort(-1); return r,i,(np.arccos(np.clip(c[...,-2],-1,1))-np.arccos(np.clip(c[...,-1],-1,1)))*.5*r
def uva(sem):
    """Bola cerrada de radio 1: caras abombadas de cada célula y el núcleo que se adivina en su base."""
    h=.034 if not Q else .05; lo=V(-1.1,-1.1,-1.1); P=grid(lo,-lo,h); D=direcciones(np.random.default_rng(sem)); r,i,e=celdas(P,D); F=r-(.90+.10*np.sqrt(np.clip(e,0,.30)/.30))+.055*np.exp(-(e/.035)**2); v,f=iso(gaussian_filter(F,.5),lo,h); r,i,e=celdas(v.astype(np.float32),D)
    d=np.linalg.norm(v/r[:,None]-D[i],axis=1); b=np.exp(-(e/.055)**2)[:,None]; n=ss(-d,-.24,-.12)[:,None]; c=CR*(1-b)+CO*b; c=c*(1-.55*n)+CN*.55*n; return v,f,c,(1-b[:,0])*(1-.75*n[:,0])
def mitad(lado):
    """Media bola: lado=1 la de atrás (y>0), -1 la de delante. Corte limpio: pared de células en cuña, núcleo en la base, hueco central."""
    h=.021 if not Q else .035; lo=V(-1.1,-.08,-1.1); P=grid(lo,V(1.1,1.1,1.1),h); D=direcciones(); r,i,e=celdas(P,D); Y=P[...,1]; F=r-(.90+.10*np.sqrt(np.clip(e,0,.30)/.30))+.055*np.exp(-(e/.035)**2)
    lum=.235-.035*np.exp(-(e/.03)**2)*0+.045*np.exp(-(e/.035)**2); F=np.maximum(F,lum-r); F=np.maximum(F,-(Y-.030*np.exp(-(e/.020)**2)*ss(r,.24,.32)+.016*np.sqrt(np.clip(e,0,.12)/.12))); nuc=None
    for k in range(9): b=np.linalg.norm(P-D[k]*.735,axis=-1)-.108; nuc=b if nuc is None else np.minimum(nuc,b)
    F=np.minimum(F,np.maximum(nuc,-Y-.040)); v,f=iso(gaussian_filter(F,.45),lo,h); vf=v.astype(np.float32); r,i,e=celdas(vf,D); cor=(v[:,1]<.030)&(r<.93); luz_=np.zeros(len(v))
    d=np.linalg.norm(v/r[:,None]-D[i],axis=1); b=np.exp(-(e/.055)**2)[:,None]; n=ss(-d,-.24,-.12)[:,None]; c=CR*(1-b)+CO*b; c=c*(1-.55*n)+CN*.55*n; luz_=(1-b[:,0])*(1-.75*n[:,0])
    k=ss(r,.30,.86)[:,None]; g=np.random.default_rng(2); gr=[]                          # gránulos claros cerca del hueco
    for q in range(9):
        t=np.cross(D[q],[0,1,0]); gr+=[D[q]*(.31+.27*a)+t*(.02+.085*a)*s for a,s in zip(g.random(16),g.uniform(-1,1,16))]
    dg=cKDTree(np.array(gr)).query(v*[1,0,1])[0]; cc=(CC*(1-k)+V(.60,.120,.115)*k); m=ss(-dg,-.026,-.014)[:,None]*(r<.62)[:,None]; cc=cc*(1-m)+V(.93,.66,.52)*m; b=np.exp(-(e/.018)**2)[:,None]; cc=cc*(1-b)+V(.34,.022,.040)*b
    nn=np.min([np.linalg.norm(v-D[q]*.735,axis=1) for q in range(9)],0); m=ss(-nn,-.128,-.112)[:,None]; cc=cc*(1-m)+CN*m; nu=np.min([np.linalg.norm(v*[1,0,1]-D[q]*.735-V(.02,0,.03),axis=1) for q in range(9)],0); m=ss(-nu,-.040,-.024)[:,None]; cc=cc*(1-m)+V(.62,.09,.11)*m
    c=np.where(cor[:,None],cc,c); luz_=np.where(cor,.42*(1-.8*ss(-nn,-.128,-.112)),luz_); den=(r<.33)&(v[:,1]>.012); c=np.where(den[:,None],V(.20,.014,.024),c); luz_=np.where(den,.03,luz_)
    if lado<0: v=v*V(1,-1,1); f=f[:,::-1]
    return v,f,np.clip(c,0,1),luz_
RU=.64; UL=V(0,-.30,-1.30)                                                           # la última uva
EJE=[(-.62,-1.35,2.95),(-.55,-.85,2.98),(-.34,-.25,2.72),(-.10,.08,2.15),(.10,.14,1.30),(.04,.10,.45),(-.04,.0,-.25),(0,-.10,-.80)]
def racimo():
    """Sitios de las bolas alrededor del tallo, apretadas sin atravesarse, y el árbol hueco de conductos."""
    g=np.random.default_rng(21); c=curve(EJE,60); n=27; k=np.linspace(29,54,n).astype(int); a=np.arange(n)*2.399+.5; R_=g.uniform(.40,.50,n); p=c[k]+np.c_[np.cos(a),np.sin(a)*.95,g.uniform(-.25,.1,n)]*g.uniform(.72,.95,n)[:,None]
    for _ in range(120):
        d=p[:,None]-p[None]; l=np.linalg.norm(d,axis=2)+np.eye(n)*9; m=np.clip((R_[:,None]+R_[None])*.97-l,0,9); p=p+(d/l[...,None]*m[...,None]).sum(1)*.28
        q=p-UL; l=np.linalg.norm(q,axis=1); p=p+q/l[:,None]*np.clip(R_+RU*1.02-l,0,9)[:,None]*.6; e=c[k]-p; l=np.linalg.norm(e,axis=1); p=p+e/l[:,None]*np.clip(l-.80,-.3,9)[:,None]*.10; p[:,1]=np.where((p[:,2]<-.35)&(p[:,1]<-.1),p[:,1]+.03,p[:,1])
    h=.030 if not Q else .045; lo=V(-1.5,-1.32,-1.1); P=grid(lo,V(1.5,1.4,3.35),h); re=np.interp(np.linspace(0,1,34),[0,.3,1],[.27,.235,.10]); F=None; H=None; ce=curve(EJE,34)
    for i in range(33):
        q=cone(P,ce[i],ce[i+1],re[i],re[i+1]); F=q if F is None else smin(F,q,.03); q=cone(P,ce[i],ce[i+1],re[i]*.66,re[i+1]*.6); H=q if H is None else np.minimum(H,q)
    for i in range(n):
        s=c[k[i]-3]; m=(s+p[i])/2+V(0,0,.05); r=p[i]-(p[i]-m)/np.linalg.norm(p[i]-m)*R_[i]*.80
        for A,B,r1,r2 in((s,m,.075,.062),(m,r,.062,.085)):
            a0=np.floor((np.minimum(A,B)-.25-lo)/h).astype(int).clip(0); a1=np.ceil((np.maximum(A,B)+.25-lo)/h).astype(int); S=tuple(slice(x,y) for x,y in zip(a0,a1)); F[S]=smin(F[S],cone(P[S],A,B,r1,r2),.06)
    F=np.maximum(F,-H); F=F+.006*banda(F.shape,.05,h,3); v,f=iso(F,lo,h); return p,R_,k,v,f,samp(H,v,lo,h)

LE={'t1':80,'t2':100}
def construir():
    reset(**R); world((.13,.035,.035),.8); bpy.context.scene.cycles.transparent_max_bounces=20; A=[]; B=[]
    m=plano('fondo',(1,1,1)); N,L=nodos(m); L.new(color(N,L,rampa(N,L,altura(N,L),-7,6),(.150,.012,.022),(.46,.090,.085)),N['E'].inputs[0]); v,f=ico(4); mesh('fondo',v*14+V(0,0,-1),f[:,::-1],m)
    # ------------------------------------------------ t1: cabeza de cristal
    n0=set(bpy.data.objects)
    for a in((4.0,-4.5,2.2),(0,0,-1.0),2.0,330,(1,.92,.86)),((-2.2,3.4,.6),(0,.2,-1.2),1.5,420,(1,.60,.55)),((2.6,1.4,-3.6),(.3,-.2,-1.7),1.0,130,(1,.55,.48)),((1.2,-2.6,-3.9),(.3,-.2,-1.7),1.2,70,(1,.84,.78)): area(*a).visible_glossy=a[3]>300
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,centro='head',escala=E,rayosx=True,piel=cristal('piel_v',fuera=True)); h.poner({'neck01':(-4,0,0),'head':(-3,0,0)},{},mover=(0,0,DZ)); med0=set(bpy.data.objects)
    for o in list(bpy.data.objects):
        if o.type=='MESH' and (o.name.split('.')[0] in('camiseta','pantalon','zapatos','pelo','lengua','dientes_a','dientes_b')): bpy.data.objects.remove(o)
    h._neutro.iterations=6; h.partes[0][0].data.materials[0]=cristal('piel_v2',fuera=True,op=.88,pot=2.3,brillo=.0); me=cristal('ojo_v',op=.60,pot=1.3,brillo=.3)
    for o in h.ojos: o.data.materials[0]=me
    cabello(cristal('pelo_v',op=.5,pot=1.5,brillo=.22)); mesh('mandibula',*mandibula(),cristal('mand',op=.66,pot=1.6,lila=(1,.86,.80),bajo=(1,.86,.80),brillo=.02,velo=.05,rug=.3)); mesh('lengua_v',*lengua(),cristal('len',op=.55,pot=1.2,lila=(.90,.22,.20),bajo=(.90,.22,.20),fz=.75,brillo=.02,velo=.10,rug=.3))
    qv,qf,qs=glandula(); q=ss(qs,.1,.9)[:,None]; mg=mat('gland',attr='Col',var=(9,.15),bump=((70,.12,'n'),),rough=.24,coat=.9,rim=((1,.56,.48),.6,2.0)); N,L=nodos(mg); ke=N.new('ShaderNodeValue'); ke.name='K'; suma_luz(mg,nodo_mat(N,L,'MULTIPLY',ke.outputs[0],attr(N,'gl')),(1,.17,.17)); gl_=(1-.85*q[:,0]); gc=V(.60,.120,.115)*(1-q)+V(.22,.012,.025)*q
    gla=mesh('glandula',qv,qf,mg,attrs={'Col':gc,'gl':gl_}); g2=mesh('glandula_d',qv*V(-1,1,1),qf[:,::-1],mg,attrs={'Col':gc,'gl':gl_}); gla.location=GL; g2.location=GL*V(-1,1,1)
    # nervio, ganglio y cinco puntas que agarran la glándula como una mano
    mn=mat('nervio',(.78,.42,.30),rough=.25,coat=.8,rim=((1,.80,.70),.6,1.8)); suma_luz(mn,attr(nodos(mn)[0],'lz'),(1,.80,.72)); cn=curve([(.500,.050,-.85),(.485,-.01,-.99),(.440,-.07,-1.13),(.385,-.15,-1.27),(.335,-.27,-1.40),(.300,-.36,-1.475),tuple(GA)],160); ner=mesh('nervio',*tube(cn,.0165,12),mn,attrs={'lz':np.zeros(160*12)}); mesh('nervio_d',tube(cn,.0165,12)[0]*V(-1,1,1),tube(cn,.0165,12)[1][:,::-1],mn,attrs={'lz':np.zeros(160*12)})
    gv,gf=ico(4); gan=mesh('ganglio',gv*(1+.05*np.sin(gv@V(7,5,6)))[:,None]*[.038,.050,.040],gf,mat('ganglio',(.70,.30,.22),rough=.25,coat=1,rim=((1,.76,.66),.7,1.8),emit=lambda N,L,c:(.2,(1,.45,.36)))); gan.location=GA; arg=cKDTree(qv); ded=[]
    for a in(-1.15,-.45,.25,.95,1.75):                                                    # cada dedo baja pegado a la superficie de la glándula
        w=np.linspace(0,1,9); pt=[]
        for u in w: th=.25+1.55*u; x=V(math.sin(th)*math.cos(a*(.5+.6*u)),-.55+1.0*u*math.sin(a+.5)*.9+.35*u,math.cos(th))*V(.17,.20,.19); i=arg.query(x)[1]; z=qv[i]; pt.append(GL+z*(1+.012/np.linalg.norm(z)))
        pt=np.r_[[GA],pt[1:]]; c=np.stack([np.interp(np.linspace(0,1,60),w,pt[:,j]) for j in range(3)],1); c=np.stack([gaussian_filter(np.pad(c[:,j],8,'edge'),3)[8:-8] for j in range(3)],1); ded.append(c)
    rad=np.linspace(.0165,.0085,60)+.007*np.exp(-((np.arange(60)-59)/2.5)**2); dv,df=join([tube(c,rad,10) for c in ded]); dd=mesh('dedos',dv,df,mn,attrs={'lz':np.zeros(len(dv))}); ud=np.tile(np.repeat(np.linspace(0,1,60),10),5)
    B_=plano('orden',(1,.96,.92),8); iv,fi=ico(3); bol=[mesh('orden%d'%k,iv,fi,B_) for k in range(6)]; l=bpy.data.lights.new('p','POINT'); l.color=(1,.80,.72); l.shadow_soft_size=.04; lu=bpy.data.objects.new('p',l); bpy.context.scene.collection.objects.link(lu)
    hm=plano('halo',(1,.80,.74),1.6); N,L=nodos(hm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],le.inputs[0]); q=nodo_mat(N,L,'POWER',nodo_mat(N,L,'MAXIMUM',nodo_mat(N,L,'SUBTRACT',1,le.outputs['Value']),0),2.6); L.new(mezcla(N,L,nodo_mat(N,L,'MULTIPLY',q,.75),N.new('ShaderNodeBsdfTransparent').outputs[0],N['E'].outputs[0]),s0.inputs[0]); an=np.linspace(0,2*np.pi,49)[:-1]; ha0=mesh('halo',np.c_[np.cos(an),np.sin(an),0*an],[list(range(48))],hm); hal=[ha0]+[inst(ha0.data,(0,0,-99)) for _ in range(5)]
    A=[o for o in bpy.data.objects if o not in n0]
    # ------------------------------------------------ t2: el racimo
    n1=set(bpy.data.objects); eje=bpy.data.objects.new('gira',None); bpy.context.scene.collection.objects.link(eje); PV=V(-.35,-.2,3.3); eje.location=PV
    mu=mat('uva',attr='Col',var=(3,.10),bump=((26,.10,'n'),),rough=.20,coat=1,sss=.35,sssr=(.30,.085,.07),rim=((1,.56,.46),.75,2.0)); N,L=nodos(mu); oi=N.new('ShaderNodeObjectInfo'); suma_luz(mu,nodo_mat(N,L,'MULTIPLY',attr(N,'gl'),oi.outputs['Alpha']),(1,.30,.235))
    P,RR,kk,tv,tf,th=racimo(); var=[uva(s) for s in(1,2,3)]; mv=[mesh('uva%d'%k,q[0],q[1],mu,attrs={'Col':q[2],'gl':q[3]}) for k,q in enumerate(var)]; uv=[]; g=np.random.default_rng(8)
    for o in mv: o.location=(0,0,-999)
    for k in range(len(P)): o=inst(mv[k%3].data,P[k]-PV,g.uniform(0,6.28,3),float(RR[k])); o.parent=eje; uv.append(o)
    q=ss(-th,-.02,.0)[:,None]; mt=mat('tallo',attr='Col',var=(5,.12),bump=((16,.22,'v'),(60,.08,'n')),rough=.26,coat=.8,sss=.3,sssr=(.2,.08,.06),rim=((1,.62,.54),.28,2.4),emit=lambda N,L,c:(.05,(1,.40,.33))); ta=mesh('tallo',tv-PV,tf,mt,attrs={'Col':V(.66,.24,.20)*(1-q)+V(.10,.004,.012)*q}); ta.parent=eje
    mi=[]
    for s in(1,-1): x=mitad(s); o=mesh('mitad%d'%s,x[0]*RU,x[1],mu,attrs={'Col':x[2],'gl':x[3]}); o.parent=eje; mi.append(o)
    rabo=mesh('rabo',*tube(curve([(-.02,-.03,-.45),(0,-.10,-.66),(0,-.16,-.76)],14),np.linspace(.085,.11,14),16),mt,attrs={'Col':np.tile(V(.66,.24,.20),(14*16,1))}); rabo.data.transform(Matrix.Translation(Vector(-PV))); rabo.parent=eje
    far=[]                                                                                 # otros racimos, desenfocados al fondo
    for k in range(28): o=inst(mv[k%3].data,(g.uniform(-3.6,3.6),g.uniform(4.0,7.5),g.uniform(-4.5,4.5)),g.uniform(0,6.28,3),float(g.uniform(.5,.75))); o.color=(1,1,1,.10); far.append(o)
    for a in((2.6,-4.2,3.0),(0,0,.4),1.6,210,(1,.93,.88)),((-2.6,2.6,2.2),(0,0,.3),1.6,420,(1,.66,.56)),((2.8,2.4,-1.8),(0,0,-.6),1.4,330,(1,.50,.42)),((-1.6,-4.4,-1.6),(0,-.3,-1.2),1.4,70,(1,.80,.74)): area(*a)
    B=[o for o in bpy.data.objects if o not in n1]; med=Medallon(h); D=dust(60,(-2,-2.4,-3),(2.2,1,2.8),.007,(1,.78,.70),1.0); vis={}; n=len(P); hp=V(0,0,-RU*.98); from scipy.interpolate import PchipInterpolator
    CB=PchipInterpolator([1.08,1.45,2.35,2.75,3.6],np.array([(-2.4,-11.0,4.6),(-1.6,-10.6,3.6),(1.1,-9.2,.5),(.95,-8.6,.35),(.55,-7.9,.30)])); MB=PchipInterpolator([1.08,1.45,2.35,2.75,3.6],np.array([(-.16,-.3,2.25),(-.08,-.2,1.60),(.0,-.3,-.95),(-.10,-.3,-1.42),(-.20,-.35,-1.72)]))
    def mover(t,u,toma):
        uno=toma=='t1'
        for o in A: o.hide_render=not uno
        for o in B: o.hide_render=uno
        if uno:
            k=float(ss(t,-.12,.92)); k=k**1.15; di0,di1=V(8.8,-4.4,-1.6),V(2.35,-1.75,-.85); C=(V(0,-.12,-1.05)+di0)*(1-k)+(GL+di1)*k; M=V(0,-.12,-1.05)*(1-k)+(GL+V(-.02,-.04,.03))*k; foco=GL
        else: C=V(*CB(t)); M=V(*MB(t)); foco=V(-.45,-1.2,2.9)*(1-float(ss(t,1.25,1.7)))+(UL+V(0,-RU*.8*(1-float(ss(t,2.5,2.9))),0))*float(ss(t,1.25,1.7))
        fr,q=med.poner(C,M,float(np.linalg.norm(M-C))*(.80 if uno else .81),LE[toma],V(-.235,-1.735)*.14+V(-.03,.10)); vis[toma]=vista(C,M,C,M,foco=foco,lente=LE[toma],f=1.4 if uno else .42); drift(D,t,(0,0,.08))
        if uno:
            s=float(ss(t,-.25,.30)); w=float(ss(t,.28,.74)); x=np.linspace(0,1,160); z=np.exp(-np.clip(s-x,0,9)/.22)*(x<=s+.01)*(1-.6*w); ner.data.attributes['lz'].data.foreach_set('value',np.repeat(z*1.2,12).astype(np.float32)); ner.data.update_tag()
            z=np.exp(-np.clip(w-ud,0,9)/.5)*(ud<=w+.01)*(w>0)*1.1; dd.data.attributes['lz'].data.foreach_set('value',z.astype(np.float32)); dd.data.update_tag(); p0=cn[int(s*159)]; ps=[p0]+[c[int(w*59)] for c in ded]
            for i,(b,ha,p) in enumerate(zip(bol,hal,ps)): r=(.036*(1-float(ss(w,0,.12))) if i==0 else .019*float(ss(w,.0,.1))*(1-.35*float(ss(t,.8,1.05)))); r=max(r,1e-4); b.location=p; b.scale=(r,)*3; ha.location=V(*p)-fr*.03; ha.scale=(r*4.2,)*3; ha.rotation_mode='QUATERNION'; ha.rotation_quaternion=q
            y=t-.72; res=math.exp(-max(y,0)*5)*math.sin(max(y,0)*26)*(y>0); lu.location=V(*np.mean(ps[1:],0))-fr*.2 if w>.02 else V(*p0)-fr*.1; l.energy=1.6+1.2*w; ke.outputs[0].default_value=.10+.10*w+.40*float(ss(y,0,.18)); gan.scale=(1+.5*math.exp(-((t-.29)/.06)**2),)*3
            for o,sg in((gla,1),(g2,-1)): e=1+.055*float(ss(y,0,.15))+.10*res; o.scale=(e,e*(1-.05*res),e); o.location=GL*V(sg,1,1)+V(0,0,.030*res)
        else:
            z=t-1.08; eje.rotation_euler=(.030*math.sin(z*3.1+.4),.055*math.sin(z*3.6),.05*math.sin(z*2.2))
            for k,o in enumerate(uv):
                y=z-.10-1.15*(kk[k]-24)/30-.03*(k%4); on=float(ss(y,0,.22)); e=RR[k]*(1+.05*on+.13*math.exp(-max(y,0)*4.5)*math.sin(max(y,0)*13)*(y>0)); o.scale=(e,)*3; o.color=(1,1,1,.13+.17*on+.42*on*math.exp(-max(y-.12,0)*3.5))
            y=z-1.12; on=float(ss(y,0,.2)); e=1+.06*on*(1-float(ss(z,1.9,2.4)))*1.0+.10*math.exp(-max(y,0)*5)*math.sin(max(y,0)*14)*(y>0); ab=float(ss(z,1.38,2.12)); ab=ab+.05*math.sin(max(0,z-2.0)*9)*math.exp(-max(0,z-2.0)*5)*(z>2.0)
            c=UL-PV; at,de_=mi; at.location=c; at.rotation_euler=(-.10*ab,0,.10*ab); de_.rotation_euler=(1.95*ab,0,.0); Rm=np.array(Matrix.Rotation(1.95*ab,3,'X')); de_.location=c+(hp-Rm@hp)*e+V(0,-.03,-.02)*ab
            for o in mi: o.scale=(e,)*3; o.color=(1,1,1,.13+.15*on+.35*on*math.exp(-max(y-.12,0)*3.5))
    mover(1.1,0,'t2'); mover(0,0,'t1'); return mover,vis
