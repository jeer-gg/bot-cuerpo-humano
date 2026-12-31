from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# Cabeza de cristal de perfil (mira a la izquierda) con el cerebro de gelatina berenjena. El hilo marfil del ojo va por la base hasta
# el lóbulo occipital; el verde de la nariz llega al bulbo olfatorio y sigue a la cara interna del temporal.
E=12.; T1=2.21; TOQUE=1.0
CAM=((10.9,-2.1,-3.5),(0,.12,-.50),(6.9,-1.0,-1.75),(0,.0,-.16))
FON=(.055,.012,.085)
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def cristal(nombre,op=.75,pot=2.2,fuera=False,z0=-2.6,z1=-1.1,fz=.9,lila=(.80,.62,1.),brillo=.10):
    """Vidrio soplado: transparente de frente, borde encendido lila arriba y rojo de la mesa en el cuello."""
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    f=M('POWER',lw.outputs['Facing'],pot); ge=N.new('ShaderNodeNewGeometry'); xyz=N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'],xyz.inputs[0])
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=z0; r.inputs[2].default_value=z1; L.new(xyz.outputs[2],r.inputs[0])
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(r.outputs[0],c.inputs[0]); c.inputs[6].default_value=(.62,.022,.020,1); c.inputs[7].default_value=(*lila,1)
    e=N.new('ShaderNodeEmission'); L.new(c.outputs[2],e.inputs[0]); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12; g.inputs[0].default_value=(1,.92,1,1)
    tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.975,.96,.99,1)
    a=N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY',f,op) if not fuera else M('MULTIPLY',M('MULTIPLY',f,op),attr(N,'fuera')),a.inputs[0]); L.new(tr.outputs[0],a.inputs[1]); L.new(e.outputs[0],a.inputs[2])
    b=N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY',M('ADD',.25,f),brillo) if not fuera else M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),attr(N,'fuera')),b.inputs[0]); L.new(a.outputs[0],b.inputs[1]); L.new(g.outputs[0],b.inputs[2])
    # abajo se deshace en la penumbra
    d=N.new('ShaderNodeMapRange'); d.interpolation_type='SMOOTHSTEP'; d.inputs[1].default_value=-4.3; d.inputs[2].default_value=-2.7; L.new(xyz.outputs[2],d.inputs[0])
    z=N.new('ShaderNodeMixShader'); t2=N.new('ShaderNodeBsdfTransparent'); L.new(d.outputs[0],z.inputs[0]); L.new(t2.outputs[0],z.inputs[1]); L.new(b.outputs[0],z.inputs[2]); L.new(z.outputs[0],out.inputs[0])
    m.cycles.emission_sampling='NONE'; return m
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def plano(nombre,col,fz=1):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); o=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m

def cerebro():
    h=.0145 if not Q else .026; lo=V(-.86,-1.06,-1.5); P=grid(lo,V(.86,1.12,.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,-.02,-.02),(.70,.90,.62)); F=-smin(-F,Z+.33,.16)                       # hemisferios con la base plana
    F=smin(F,ball(P,(0,.55,-.10),(.52,.42,.36)),.12)                                   # occipital
    for s in(-1,1): F=smin(F,ball(P,(.47*s,-.16,-.33),(.25,.47,.19)),.05)              # temporales
    F=F+.17*np.exp(-(X/.028)**2)*ss(Z,-.30,-.05)                                       # surco entre las dos mitades
    zs=-.20+.36*(Y+.55); F=F+.085*np.exp(-((Z-zs)/.030)**2)*ss(np.abs(X),.34,.5)*ss(Y,-.72,-.55)*(1-ss(Y,.15,.4))   # cisura lateral
    F=gaussian_filter(F,.012/h); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6
    n=banda(F.shape,.046,h,8); q=(P-g*F[...,None]*.95-lo)/h                             # cada punto lee el surco al pie de su normal
    n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/.30)**2)
    F=F+.088*sur-.020*np.clip(np.abs(n),0,1.4)
    cb=smin(ball(P,(.24,.60,-.60),(.30,.28,.19)),ball(P,(-.24,.60,-.60),(.30,.28,.19)),.04); cb=cb+.013*np.abs(np.sin(Z*46+Y*14))
    st=cadena(P,[(0,.12,-.30),(0,.20,-.58),(0,.27,-.85),(0,.31,-1.6)],[.12,.15,.10,.075],14)
    B=smin(cb,st,.05); G=np.minimum(F,B); v,f=iso(G,lo,h); d=samp(F,v,lo,h)<samp(B,v,lo,h); a=ss(samp(sur,v,lo,h),.15,.85)*d
    a=np.where(d,a,np.where(samp(cb,v,lo,h)<samp(st,v,lo,h),.75*(1-np.abs(np.sin(v[:,2]*46+v[:,1]*14))),.15)); nor=np.stack([samp(k,v,lo,h) for k in np.gradient(G)],-1); nor/=np.linalg.norm(nor,axis=1)[:,None]+1e-9
    return v,f,a[:,None],nor

def cabello(M):
    """Pelo de vidrio: mechones que van de la frente a la goma, flequillo y coleta."""
    g=np.random.default_rng(4); goma=V(0,.98,.44); pz=[]
    for k in range(46):                         # casco: hebras finas pegadas al cráneo
        a=(k/45-.5)*2*1.28; o=V(.80*math.sin(a),-.83+.62*(1-math.cos(a)),.36-.62*(1-math.cos(a))*.95)
        c=[]
        for w in np.linspace(0,1,14):
            p=o*(1-w)+goma*w; q=(p-V(0,.0,-.12))/V(.86,1.06,.86); q=q/np.linalg.norm(q)*V(.86,1.06,.86)+V(0,.0,-.12); c.append(q*(1-w**5)+goma*w**5)
        pz.append(tube(curve(c,26),(.011+.007*g.random())*np.r_[np.linspace(.4,1,6),np.ones(14),np.linspace(1,.6,6)],6))
    for k in range(9):                          # flequillo: gajos anchos que caen sobre la frente
        x=(k/8-.5)*2; a=V(.40*x,-.80+.16*x*x,.42); b=V(.58*x,-1.10+.24*x*x,.16); c=V(.66*x+.03,-1.07+.30*x*x,-.13-.10*x*x); d=V(.70*x+.06,-1.05+.33*x*x,-.32-.16*abs(x)+.05*g.random())
        pz.append(tube(curve([a,b,c,d],22),.078*np.sin(np.linspace(.35,3.0,22))**.7+.004,14))
    for k in range(15):                         # coleta: madeja que sube, arquea y cae hasta la nuca
        an=k*2.399; r=.17*math.sqrt((k+.5)/15); u=V(math.cos(an)*r,math.sin(an)*r*.8,0); L_=[]
        for w,(y,z,e) in zip(np.linspace(0,1,7),((.96,.44,.35),(1.16,.60,.75),(1.40,.50,1.1),(1.56,.10,1.25),(1.58,-.45,1.2),(1.50,-.98,.95),(1.36,-1.46,.35))):
            t=w*2.2; L_.append(V(u[0]*math.cos(t)-u[1]*math.sin(t),(u[0]*math.sin(t)+u[1]*math.cos(t))*.9,.05*math.sin(k*3+w*5))*V(e,e,1)+V(0,y,z))
        pz.append(tube(curve(L_,46),.058*np.sin(np.linspace(.5,3.02,46))**.6+.004,10))
    an=np.linspace(0,2*np.pi,30); pz.append(tube(np.c_[.115*np.cos(an),1.02+.06*np.sin(an),.50+.115*np.sin(an)],.035,10))
    va,fa=join(pz); return mesh('pelo_vidrio',va,fa,M)

def ico_mini(h):
    """Medallón fijo en la esquina: el perfil de la cabeza y un punto que se enciende en el cerebro."""
    fp=humano._datos()['f_piel'].astype(int); p=(h.v0-V(0,-.045,.712))*E; q=p[fp]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9):
            s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    from scipy.ndimage import binary_closing,binary_fill_holes
    im=binary_fill_holes(binary_closing(im>0,iterations=14)|(im>0)).astype(float); im[:,:24]=0        # el cráneo entero, antes de añadir la coleta
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.6),.5),key=len)[::3]/62-V(2,2.4)
    if np.allclose(c[0],c[-1]): c=c[:-1]
    c=c*.140+V(-.03,.10); n=len(c); K=[]
    an=np.linspace(0,2*np.pi,61)[:-1]; K.append((mesh('mini_f',np.c_[.34*np.cos(an),.34*np.sin(an),0*an],[list(range(60))],plano('mf',(.030,.006,.050))),0))
    a2=np.linspace(0,2*np.pi,61); K.append((mesh('mini_a',*tube(np.c_[.34*np.cos(a2),.34*np.sin(a2),0*a2],.010,8),plano('ma',(.72,.50,.95),.9)),.01))
    K.append((mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.36,.20,.52),.8),smooth=False),.01)); K.append((mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6),plano('mc',(.92,.80,1.),1.)),.015))
    v,f=ico(3); pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',(1,.80,.62),1)); ha=mesh('mini_ha',np.c_[np.cos(an),np.sin(an),0*an],[list(range(60))],plano('mh',(.75,.32,.62),1)); K+=[(ha,.02),(pt,.04)]
    return K,pt,ha

def construir():
    reset(**R); world((.05,.015,.08),.8); bpy.context.scene.cycles.transparent_max_bounces=18
    # fondo berenjena con un halo suave detrás de la cabeza
    m=plano('fondo',FON); N,L=nodos(m); co=N.new('ShaderNodeTexCoord').outputs['Object']; gr=N.new('ShaderNodeVectorMath'); gr.operation='LENGTH'; L.new(co,gr.inputs[0]); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.5; r.inputs[2].default_value=6.5; r.inputs[3].default_value=1; r.inputs[4].default_value=0; L.new(gr.outputs['Value'],r.inputs[0])
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(r.outputs[0],x.inputs[0]); x.inputs[6].default_value=(.020,.004,.036,1); x.inputs[7].default_value=(.125,.026,.185,1); L.new(x.outputs[2],N['E'].inputs[0])
    fo=mesh('fondo',[(0,-14,-14),(0,14,-14),(0,14,14),(0,-14,14)],[(0,1,2,3)],m); fo.location=(-6,.4,1.4)
    for a in((4.5,-3.5,4.2),(0,0,0),2.0,420,(1,.90,.95)),((1.5,3.8,2.6),(0,.2,0),1.3,420,(.80,.50,1.)),((3.2,-1.5,-4.8),(0,0,-.6),2.2,260,(1,.22,.12)): area(*a).visible_glossy=a[3]!=260
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,centro='head',escala=E,rayosx=True,piel=cristal('piel_v',fuera=True,op=.85,pot=2.4))
    h.poner({}, {}, mover=(0,0,-.082))
    for o in bpy.data.objects:
        if o.type=='MESH' and (o.name.split('.')[0] in('camiseta','pantalon','zapatos','pelo','dientes_a','dientes_b','lengua')): o.hide_render=True
    h._neutro.iterations=6
    piel=h.partes[0][0]; piel.data.materials[0]=cristal('piel_v2',fuera=True,op=.85,pot=2.4)
    # ojos de vidrio con el iris castaño
    me=cristal('ojo_v',op=.60,pot=1.3,lila=(1,.88,.86),brillo=.35); N,L=nodos(me); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission'); L.new(attr(N,'Col','Color'),e.inputs[0]); e.inputs[1].default_value=1.6; X=N.new('ShaderNodeMixShader'); L.new(attr(N,'iris'),X.inputs[0]); L.new(ant,X.inputs[1]); L.new(e.outputs[0],X.inputs[2]); L.new(X.outputs[0],s0.inputs[0])
    for o in h.ojos:
        o.data.materials[0]=me; at=o.data.attributes.new('iris','FLOAT','POINT'); at.data.foreach_set('value',ss(-h.vo[:,1]/np.linalg.norm(h.vo,axis=1),.865,.885).astype(np.float32))
    cabello(cristal('pelo_v',op=.55,pot=1.5,brillo=.22,lila=(.86,.58,.95)))
    # cerebro
    v,f,a,nor=cerebro(); n=len(v)
    col=V(.21,.022,.27)*(1-a)+V(.030,.002,.060)*a; emi=(V(.150,.014,.200)*(1-a)+V(.010,.001,.022)*a)
    M=mat('gel',attr='Col',var=(4,.16),bump=((30,.05,'n'),),rough=.20,coat=1,sss=.0,rim=((.95,.30,.95),.55,2.2)); N,L=nodos(M)
    e=N.new('ShaderNodeEmission'); at=N.new('ShaderNodeAttribute'); at.attribute_name='Luz'; L.new(at.outputs['Color'],e.inputs[0]); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket
    A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.93,.70,.97,1); X=N.new('ShaderNodeMixShader'); L.new(attr(N,'vent'),X.inputs[0]); L.new(A.outputs[0],X.inputs[1]); L.new(tr.outputs[0],X.inputs[2]); L.new(X.outputs[0],s0.inputs[0])
    cer=mesh('cerebro',v,f,M,attrs={'Col':col,'Luz':emi,'vent':np.zeros(n)})
    # hilos: ojo -> quiasma -> occipital; techo de la nariz -> bulbo -> cara interna del temporal
    ho=curve([(.336,-.70,-.54),(.24,-.52,-.49),(.10,-.28,-.45),(.20,-.02,-.44),(.40,.24,-.36),(.42,.52,-.22),(.30,.78,-.10)],400)
    hn=curve([(.07,-1.14,-1.12),(.09,-1.06,-.90),(.08,-.90,-.62),(.09,-.74,-.415),(.10,-.55,-.40),(.17,-.36,-.42),(.27,-.20,-.40)],400)
    def hilo(nom,c):
        va,fa=tube(np.zeros((70,3))+np.linspace(0,1,70)[:,None],.02,10); return mesh(nom,va,fa,plano(nom,c,1.)),mesh(nom+'_p',ico(3)[0],ico(3)[1],plano(nom+'_p',tuple(min(1,k*1.15) for k in c),3.))
    Ho,Po=hilo('marfil',(1.,.74,.46)); Hn,Pn=hilo('verde',(.36,.92,.16)); bul=mesh('bulbo',ico(4)[0]*[.045,.12,.038]+V(.09,-.68,-.405),ico(4)[1],plano('bul',(.36,.92,.16),.0))
    K,pt,ha=ico_mini(h); D=dust(70,(-3,-3,-3),(2.4,3,3),.010,(.85,.55,1.),1.0)
    fin=(V(*ho[-1]),V(*hn[-1])); sup=[v[np.argmin(np.linalg.norm(v-(p+V(.25,q,0)),axis=1))] for p,q in zip(fin,(.1,-.2))]
    dis=[np.linalg.norm((v-s)*[.8,1,1.25],axis=1)+.07*a[:,0] for s in (V(.36,.80,-.08),V(.44,-.52,-.44))]; ondas=np.sin(v@V(5,7,6))
    def cam_en(u): c=[V(*k) for k in CAM]; return c[0]*(1-u)+c[2]*u,c[1]*(1-u)+c[3]*u
    def crece(c,s,t,fase):
        k=np.linspace(0,1,70)*(max(.02,s)*399); q=np.stack([np.interp(k,np.arange(400),c[:,i]) for i in range(3)],1); return q
    def mover(t,u,toma):
        C,Mi=cam_en(u); so=.10+.90*ss(t,-.25,TOQUE+.02)**.9; sn=.12+.88*ss(t,-.25,TOQUE+.12)
        vent=np.zeros(n); fr=V(*(Mi-C)); fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr)
        pr=lambda p:(lambda w: np.c_[w@de,w@ar]/(w@fr)[:,None]*8)(p-C)
        pv=pr(v); hv=(v-C)@fr
        for ob,bo,c,s,ve in((Ho,Po,ho,so,1),(Hn,Pn,hn,sn,1.1)):
            q=crece(c,s,t,0); la=.021*(1+.35*np.exp(-((np.linspace(0,1,70)-(t*1.6)%1)/.05)**2)); w,_=tube(q,la,10); setv(ob,w); bo.location=q[-1]; k=.052*(1+.9*np.exp(-((t-TOQUE-.05)/.10)**2)); bo.scale=(k,)*3
            dd,iq=cKDTree(pr(q)).query(pv); vent=np.maximum(vent,.95*np.exp(-(dd/.09)**4)*(hv<((q-C)@fr)[iq]+.03))
        to=t-TOQUE; lu=np.zeros((n,3)); osc=np.zeros(n); des=np.zeros((n,3)); des+=0
        for dk,s,c,t0 in((dis[0],sup[0],V(1.15,.50,.17),0.),(dis[1],sup[1],V(.16,.80,.03),.10)):
            z=to-t0
            if z>0:
                R_=.10+.42*(1-math.exp(-z*2.6)); b=ss(dk+.02*ondas,R_,R_*.35); on=np.exp(-((dk-R_)/.045)**2)*math.exp(-z*2)
                lu+=(b*(.9+1.2*math.exp(-z*5)))[:,None]*c*(1-.88*a)+(on*.5)[:,None]*c
                osc=np.maximum(osc,b); am=.15*math.exp(-z*3.2)*math.cos(z*15+.0)*(1-math.exp(-z*30)); des-=nor*(am*np.exp(-(dk/.26)**2))[:,None]+0
                des+=nor*(.022*np.sin(dk*16-z*17)*math.exp(-z*2.2)*np.exp(-(dk/.8)**2))[:,None]
        res=.006*math.sin(t*3); w=v*(1+res)+des
        cer.data.attributes['Col'].data.foreach_set('color',np.c_[col*(1-.88*osc[:,None]),np.ones(n)].astype(np.float32).ravel())      # la luz tapa el violeta: así no sale blanca
        cer.data.attributes['Luz'].data.foreach_set('color',np.c_[emi*(1+.12*math.sin(t*4))*(1-.9*osc[:,None])+lu,np.ones(n)].astype(np.float32).ravel()); cer.data.attributes['vent'].data.foreach_set('value',vent.astype(np.float32)); setv(cer,w)
        bul.data.materials[0].node_tree.nodes['E'].inputs[1].default_value=1.3*float(ss(sn,.42,.52))
        # medallón pegado a la cámara
        O=C+fr*5.0+de*.395+ar*.86; G=np.stack([de,ar,-fr],1); q=Matrix(G.tolist()).to_quaternion(); k=float(ss(t,TOQUE-.05,TOQUE+.2)); x=.66
        for o,dz in K:
            o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*dz; o.scale=(x,)*3
        c=V(-.03,.10,0); p=O+(de*c[0]+ar*c[1])*x; pt.location=p-fr*.04; ha.location=p-fr*.02; pt.scale=(x*(.55+.45*k+.35*math.exp(-abs(to-.12)*7)),)*3; ha.scale=(max(1e-3,.092*k*x*(1+.12*math.sin(t*9))),)*3
        pt.data.materials[0].node_tree.nodes['E'].inputs[1].default_value=.8+1.7*k; drift(D,t)
    return mover,{'t1':vista(CAM[0],CAM[1],CAM[2],CAM[3],lente=70,f=1.2)}
