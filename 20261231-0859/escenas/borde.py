from lib import *
from humano import *
import humano
from scipy.interpolate import CubicSpline
# La porción entra por la izquierda, con la punta hacia los labios y el corte de miga (con sus collares de almidón) hacia la cámara. La mejilla de ella
# es de cristal siguiendo la mandíbula: dientes de abajo, lengua levantada y, bajo ella, la gota con las tijeras que apuntan al collar.
S=24.; CM=S/100; EJ=12.                                     # 1 metro = 24 unidades; dentro de la mandíbula se trabaja a 12 por metro
AZ=math.radians(17); CD=V(math.cos(AZ),-math.sin(AZ),.15)   # hacia dónde está la cámara
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def rampa(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2]); L.new(f,x.inputs[0]); return x.outputs[0]
def color(N,L,f,a,b):
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(f,c.inputs[0]); c.inputs[6].default_value=(*a,1); c.inputs[7].default_value=(*b,1); return c.outputs[2]
def vidrio(N,L,col,op,pot,velo,brillo,rug=.08,fz=.9,tinte=(.985,.96,.95)):
    M=lambda *x: nodo_mat(N,L,*x); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],pot),op),velo); e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*tinte,1); return mezcla(N,L,M('MULTIPLY',M('ADD',.25,f),brillo),mezcla(N,L,f,tr.outputs[0],e.outputs[0]),g.outputs[0])
def cristal(nombre,**k):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); L.new(vidrio(N,L,**k),N.new('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling='NONE'; return m
# ---- dentro de la mandíbula (unidades de cabeza: 12 por metro)
JAW=[(.590,.02,-.83),(.555,-.01,-1.03),(.495,-.07,-1.31),(.440,-.23,-1.47),(.370,-.48,-1.53),(.265,-.74,-1.575),(.120,-.915,-1.60),(0,-.95,-1.605)]
JAL=[.050,.095,.14,.115,.100,.100,.105,.11]; JAG=[.038,.030,.032,.038,.044,.046,.050,.055]
def mandibula():
    h=.0125 if not Q else .02; lo=V(-.70,-1.14,-1.80); P=grid(lo,V(.70,.14,-.70),h); q=np.stack([np.abs(P[...,0]),P[...,1],P[...,2]],-1).astype(np.float32); d=None
    ej=curve(JAW,34); an=np.interp(np.linspace(0,1,34),np.linspace(0,1,8),JAL); gr=np.interp(np.linspace(0,1,34),np.linspace(0,1,8),JAG); T=np.gradient(ej,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
    for i in range(33):
        up=np.cross(T[i],V(1,.25,0)*(1-i/33)+V(.35,.9,0)*(i/33)); up/=np.linalg.norm(up); la=np.cross(T[i],up); r=q-ej[i].astype(np.float32); u=np.clip(r@T[i],0,np.linalg.norm(ej[i+1]-ej[i])); w=r-u[...,None]*T[i]; e=np.sqrt((w@la/gr[i])**2+(w@up/an[i])**2+((w@T[i])/gr[i])**2); k=(e-1)*gr[i]; d=k if d is None else smin(d,k,.03)
    return iso(gaussian_filter(d,.8),lo,h)
ARC=lambda k: V(.345*math.sin(k*1.45)/math.sin(1.45),-1.005+.52*(1-math.cos(k*1.45))/(1-math.cos(1.45)),0)
def dientes(z,cuales):
    """14 dientes de abajo: corona hacia arriba."""
    v0,f=ico(3); v0=np.sign(v0)*np.abs(v0)**.62; P=[]
    for i in cuales:
        k=(i-6.5)/6.5; p=ARC(k); t=ARC(k+.03)-ARC(k-.03); t/=np.linalg.norm(t); n=V(t[1],-t[0],0); m=abs(k); w=.040+.018*ss(m,.45,.7); pr=.030+.026*ss(m,.35,.7); al=.074-.016*ss(m,.4,.8)
        q=v0*V(w,pr,al); afi=1-.35*ss(-v0[:,2],-.1,1); cu=1-(.45*(1-ss(m,.3,.6)))*ss(v0[:,2],0,1); q[:,0]*=afi; q[:,1]*=afi*cu; q[:,2]+=.010*(np.cos(v0[:,0]*6)*np.cos(v0[:,1]*6))*ss(v0[:,2],.5,.9)*(m>.45); P.append((q[:,:1]*t+q[:,1:2]*n+q[:,2:]*V(0,0,1)+p+V(0,0,z),f))
    return join(P)
def lengua():
    """Lengua con la punta levantada: deja un hueco debajo para la gota."""
    h=.014; lo=V(-.34,-1.0,-1.72); P=grid(lo,V(.34,.24,-.86),h); X=P[...,0]; d=cadena(P*V(.74,1,1),[(0,.05,-1.50),(0,-.08,-1.30),(0,-.34,-1.075),(0,-.62,-1.005),(0,-.84,-1.015)],[.13,.16,.115,.080,.050],20); return iso(d+.014*np.exp(-(X/.02)**2)*ss(P[...,2],-1.10,-1.02),lo,h)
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
def oro(luz=.22): return mat('oro',(.80,.36,.025),rough=.20,coat=.6,spec=1,rim=((1,.62,.12),.45,1.8),emit=lambda N,L,c:(luz,(1,.42,.02)))
def agua(nombre,cen=(.0,.60,.58),bor=(.10,1.,.93),velo=.16,op=.80,pot=2.0,fz=.95,brillo=.16):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x); out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    p=M('POWER',lw.outputs['Facing'],pot); e=N.new('ShaderNodeEmission'); L.new(color(N,L,p,cen,bor),e.inputs[0]); e.inputs[1].default_value=fz; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.95,.98,.96,1)
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.07; det=M('SUBTRACT',1,N.new('ShaderNodeNewGeometry').outputs['Backfacing'])
    a=mezcla(N,L,M('MULTIPLY',M('MINIMUM',M('ADD',M('MULTIPLY',p,op),velo),1),M('ADD',.25,M('MULTIPLY',det,.75))),tr.outputs[0],e.outputs[0]); L.new(mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.35,p),brillo),det),a,g.outputs[0]),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def orienta(o,x,z):
    x=V(*x)/np.linalg.norm(x); z=V(*z)-x*(V(*z)@x); z/=np.linalg.norm(z); y=np.cross(z,x); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix(np.stack([x,y,z],1).tolist()).to_quaternion()
# ---- pelo de la mujer de la mesa: tirante, coleta y flequillo recto (metros, reposo)
def hebras(P,gro):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*3; j=np.arange(3)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)
class Coleta:
    def __init__(s,h,color=(.105,.026,.010)):
        g=np.random.default_rng(11); D=humano._datos(); f=D['f_piel'].astype(int); p=h.v0; c=p[f].mean(1); cen=np.mean(h.ojo,0); z=lambda q:h._cuero(q,cen,None)
        w=(z(c)>.02)&(D['m_orejas'][f].mean(1)<.1); r,n=h._muestrear(f,w.astype(float)+1e-12,26000,g); r=r[z(r)>g.uniform(.2,.8,len(r))][:15000]; m=len(r)
        a,b,c_,e=(p[f[:,i]] for i in range(4)); x=np.cross(c_-a,e-b); nv=np.zeros_like(p)
        for i in range(4): np.add.at(nv,f[:,i],x)
        nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9; ar=cKDTree(p[:13380]); T=V(0,.024,.768); capa=(.0015+.0065*g.random(m)**1.3)[:,None]; pt=[]
        for w in np.linspace(0,1,11):
            q=r*(1-w)+(T+(r-T)*.06)*w; q[:,0]+=np.sin(r[:,0]*160)*.002*np.sin(w*np.pi)
            for _ in range(3): i=ar.query(q)[1]; d=((q-p[i])*nv[i]).sum(1)[:,None]; q=q+nv[i]*np.clip(capa*min(1,w*5+.12)-d,0,.05)
            pt.append(q)
        A=hebras(np.stack(pt,1),.00042); k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7150-.008*u*u+dj*.6-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00042); v,fa=join([A,C]); s.v=v
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(k,36)],0)}); s.h=h
    def poner(s): h=s.h; i=h.hue.index('head'); setv(s.o,(s.v@h.R[i].T+h.t[i]+h.des)*h.s)
class Mujer(Humano):
    def _tapado(s,f,d): return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.22).all(1)      # deja piel bajo el cuello de la blusa
# ---- la porción, en centímetros: punta en el origen, borde en -Y, queso arriba (+Z), el corte que se ve en +X
LP=7.7; ANC=.46;ROL=math.radians(24)
def ancho(y): return -y*ANC+.12
def burbujas():
    """Huecos de tamaños muy distintos pegados al corte; los del borde, mayores."""
    g=np.random.default_rng(12); L_=[]
    for r in np.r_[g.uniform(.50,.80,16),g.uniform(.22,.42,90),g.uniform(.09,.18,420)]:
        for _ in range(40):
            y=g.uniform(-LP-.6,-.7); z0,z1=(-2.05,-.12) if y>-LP+2.2 else (-2.3,1.3)
            if z1-z0<2*r*.8+.2: continue
            c=V(ancho(y)-r*g.uniform(.05,.45),y,g.uniform(z0+r*.8+.1,z1-r*.8-.1))
            if L_ and not (np.linalg.norm(np.array(L_)[:,:3]-c,axis=1)>(np.array(L_)[:,3]+r)*.94).all(): continue
            L_.append((*c,r)); break
    return L_
PEP=((.0,-2.45,.76),(-1.10,-4.5,.92),(1.05,-4.55,.88))
def porcion():
    h=.058 if not Q else .10; lo=V(-4.8,-12.6,-3.3); P=grid(lo,V(4.9,.5,2.0),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; sh=X.shape; n1=noise3(sh,.42/h,1); n2=noise3(sh,.10/h,2); n3=noise3(sh[:2],.55/h,4)[...,None]
    lat=(np.abs(X)-ancho(Y))*math.cos(math.atan(ANC)); R_=np.hypot(X,Y); losa=np.maximum(np.maximum(-2.15-Z,Z),R_-LP); bor=np.sqrt((R_-LP+.2)**2+((Z+.45)*.86)**2)-1.72; ent=-smin(-smin(losa,bor,.5),2.3+Z,.2)+n1*.055+n2*.012     # pieza sin cortar
    F=np.maximum(ent,lat+n1*.05+n2*.02); H=np.full(sh,9.,np.float32); g=np.random.default_rng(4); B=burbujas()
    for x,y,z,r in B:
        a0=np.floor((V(x,y,z)-r*1.6-lo)/h).astype(int).clip(0); a1=np.ceil((V(x,y,z)+r*1.6-lo)/h).astype(int); T=tuple(slice(p,q) for p,q in zip(a0,a1)); H[T]=np.minimum(H[T],ball(P[T],(x,y,z),r*g.uniform(.85,1.18,3)))
    F=-smin(-F,H+n2*.015,.05); v,f=iso(F,lo,h); s=samp(ent,v,lo,h); ho=samp(H,v,lo,h); a=samp(n1,v,lo,h); b=samp(n2,v,lo,h)
    c=V(.80,.60,.34)*(1-.38*ss(-ho,-.03,.10)*ss(ancho(v[:,1])-v[:,0],.1,.9))[:,None]*(1+.06*b[:,None]); k=ss(s,-.24,-.06)[:,None]; tu=np.clip(.45+.42*a+.30*ss(v[:,2],-.4,1.1)+.2*b,0,1)[:,None]; cor=V(.56,.235,.055)*(1-tu)+V(.27,.075,.018)*tu; q=ss(a+.5*b,.7,2.0)[:,None]; cor=cor*(1-q)+V(.080,.024,.010)*q; pan=(v,f,c*(1-k)+cor*k)
    # salsa, queso con goterones y pepperoni
    sal=np.maximum(np.maximum(np.abs(Z-.03)-.16,lat-.06+n3*.05),R_-LP+1.55+n3*.1)+n2*.02; pan2=iso(sal,lo,h)
    q=np.maximum(np.maximum(np.abs(Z-.30-n3*.05)-.20,lat+.10-n3*.10),R_-LP+1.95+n3*.18); q=-smin(-q,-(np.abs(Z-.30)-.22),.1)
    for y,l,r in((-1.2,.75,.17),(-3.6,.55,.15),(-5.3,.8,.18)): x=ancho(y); q=smin(q,cadena(P,[(x-.25,y,.28),(x+.10,y+.03,.12),(x+.17,y+.04,-.25),(x+.15,y+.04,-.1-l)],[r*1.2,r,r*.75,r*1.15],10,.05),.14)
    q=q+n2*.012; qv,qf=iso(q,lo,h); a=samp(n1,qv,lo,h); t=ss(a+.5*samp(n2,qv,lo,h),1.1,2.0)[:,None]*.7; qc=V(.90,.68,.32)*(1-t)+V(.55,.20,.04)*t
    pe=None
    for x,y,r in PEP: e=np.hypot(X-x,Y-y); k=np.maximum(e-r-.03*n2,np.abs(Z-.55-.35*np.clip(e-r*.62,0,1))-.075); pe=k if pe is None else np.minimum(pe,k)
    pv,pf=iso(np.maximum(pe,lat+.02),lo,h); e=np.min([np.hypot(pv[:,0]-x,pv[:,1]-y)/r for x,y,r in PEP],0); pc=V(.46,.035,.016)*(1-.45*ss(e,.80,1.))[:,None]*(1+.30*np.clip(samp(n2,pv,lo,h),-1,1.5))[:,None]
    return pan,pan2,(qv,qf,qc),(pv,pf,pc),B
RB=.215                                                       # radio de cada cuenta: todas iguales
def collares(B,ab):
    """Cadenas de cuentas iguales pegadas a la miga: (posiciones, peso de balanceo, fase). ab = abajo del mundo en ejes de la porción."""
    C=[]
    def hilo(a,b,cae,fa,fr=0.,suelto=False):
        a,b=V(*a),V(*b); w=np.linspace(0,1,240); p=a+(b-a)*w[:,None]+ab*(cae*4*w*(1-w))[:,None]+V(1,0,0)*(fr*4*w*(1-w))[:,None]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=max(2,int(round(l[-1]/(2*RB*.96)))); u=np.linspace(0,l[-1],n+1); q=np.stack([np.interp(u,l,p[:,k]) for k in range(3)],1); C.append((q,np.linspace(0,1,n+1) if suelto else np.sin(np.pi*np.linspace(0,1,n+1)),fa)); return q
    ca=lambda y,z,d=.02: (ancho(y)+d,y,z)
    m=hilo(ca(-1.35,-1.15),ca(-4.7,-1.25),2.35,.3,.45); k=int(len(m)*.62); hilo(m[k],m[k]+ab*1.35+V(0,-.45,0),0,.3,0,True); C[-1]=(C[-1][0],1+.35*C[-1][1],.3)       # el collar grande y su rama
    for x,y,z,r in sorted(B,key=lambda b:-b[3])[:14]:
        if r>.55 and (y<-5.2 or y>-1.2): hilo((x+r*.35,y+r*.93,z+.1*r),(x+r*.35,y-r*.93,z+.15*r),.30*r,y,.05)
    return C
def smn(N,L,a,b,k):
    q=N.new('ShaderNodeMath'); q.operation='SMOOTH_MIN'; L.new(a,q.inputs[0]); L.new(b,q.inputs[1]); q.inputs[2].default_value=k; return q.outputs[0]
def ventana(h,m):
    """La piel se vuelve cristal siguiendo la mandíbula, del mentón al ángulo. Se mide en el shader con la posición en reposo: borde fino y suave."""
    N,L=nodos(m); M=lambda *x: nodo_mat(N,L,*x); H0=h.cab[h.hue.index('head')]; ou=next(q for q in N if q.type=='OUTPUT_MATERIAL'); ant=ou.inputs[0].links[0].from_socket
    x=N.new('ShaderNodeSeparateXYZ'); L.new(attr(N,'pos0','Vector'),x.inputs[0]); ax=M('ABSOLUTE',x.outputs[0]); y=M('SUBTRACT',x.outputs[1],float(H0[1])); z=M('SUBTRACT',x.outputs[2],float(H0[2]))
    te=M('ADD',rampa(N,L,ax,.012,.042,-.0455,.0015),rampa(N,L,y,-.03,.012,0,.006)); pi=rampa(N,L,y,-.070,.008,-.076,-.032)
    c=smn(N,L,smn(N,L,M('SUBTRACT',te,z),M('SUBTRACT',z,pi),.010),M('SUBTRACT',.0065,y),.018); den=M('SUBTRACT',1,attr(N,'fuera'))
    k=M('MAXIMUM',rampa(N,L,c,-.0004,.0004),M('MULTIPLY',M('GREATER_THAN',den,.5),rampa(N,L,z,-.020,-.027))); lin=M('MULTIPLY',M('MULTIPLY',M('SUBTRACT',rampa(N,L,c,-.0008,.0),rampa(N,L,c,.0002,.0022)),attr(N,'fuera')),.32)
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.74,.60,1); e.inputs[1].default_value=.8; gl=mezcla(N,L,M('MULTIPLY',den,.98),vidrio(N,L,(1,.80,.70),.42,4.0,.0,.06),N.new('ShaderNodeBsdfTransparent').outputs[0]); L.new(mezcla(N,L,lin,mezcla(N,L,k,ant,gl),e.outputs[0]),ou.inputs[0])
def lamina(c,z0,z1,n=40):
    c=curve(c,n); z0=np.interp(c[:,1],[-.50,-.22,.05],z0); v=np.concatenate([np.c_[c,z0*(1-w)+z1*w] for w in np.linspace(0,1,8)]); i,j=np.meshgrid(np.arange(7),np.arange(n-1),indexing='ij'); return v,np.stack([i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j],-1).reshape(-1,4)
def construir():
    reset(**R); world((.22,.03,.018),.6); bpy.context.scene.cycles.transparent_max_bounces=26
    # ---------------- la mujer, con la mandíbula de cristal
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); pelo=Coleta(h)
    for o in list(bpy.data.objects):
        if o.type=='MESH' and o.name.split('.')[0] in('pantalon','zapatos','lengua','dientes_b'): h.partes=[q for q in h.partes if q[0] is not o]; bpy.data.objects.remove(o)
    da,us=next(q for q in h.partes if q[0].name.startswith('dientes_a')); y=h.v0[us][:,1]-h.cab[h.hue.index('head')][1]; tr=bpy.data.materials.new('nada'); tr.use_nodes=True; N,L=nodos(tr); N.clear(); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0],N.new('ShaderNodeOutputMaterial').inputs[0]); da.data.materials.append(tr)
    for q in da.data.polygons: q.material_index=int(y[list(q.vertices)].max()>-.072)      # de los de arriba solo asoman los de delante
    ventana(h,h.partes[0][0].data.materials[0]); h.poner({},{}); B0=h.punto('boca'); B0=V(0,B0[1],B0[2]); W=lambda x,y,z: tuple(B0+V(x,y,z)*CM)        # centímetros desde los labios
    v,f=ico(4); mesh('escote',V(*W(0,10.0,-13.7))+v*V(9.5,5.6,6.6)*CM,f,mat('escote',(.40,.19,.10),rough=.45,sss=.1,emit=lambda N,L,c:(.05,(.46,.20,.10))))      # piel del pecho: cierra el hueco del escote
    ej=bpy.data.objects.new('mand',None); bpy.context.scene.collection.objects.link(ej); PV=V(0,-.012,.008)*EJ+V(0,0,-.984); lo_=[]
    lo_.append(mesh('mandibula',*mandibula(),cristal('mand',col=(1,.86,.80),op=.34,pot=2.4,velo=.010,brillo=.03,rug=.2))); lo_.append(mesh('dientes',*dientes(-1.395,range(10)),mat('die',(.70,.62,.50),rough=.16,coat=.7,rim=((1,.95,.88),.25,2.5),emit=lambda N,L,c:(.12,(1,.85,.68))))); lo_.append(mesh('dientes_i',*dientes(-1.395,range(10,14)),cristal('die2',col=(1,.95,.90),op=.60,pot=2.0,velo=.09,brillo=.06,fz=.95)))
    muc=lambda n,c,e: mat(n,c,rough=.22,coat=.8,rim=((1,.45,.38),.30,2.2),emit=lambda N,L,q:(e,c)); lo_.append(mesh('lengua',*lengua(),muc('len',(.62,.10,.085),.35)))
    sx,sy=np.meshgrid(np.linspace(-1,1,30),np.linspace(0,1,30),indexing='ij'); an=.30*np.sqrt(np.clip(1-(1-sy)**2.2,0,1))+.02; sv=np.stack([sx*an,-.95+.85*sy,-1.475-.035*(1-sx**2)+.03*(1-sy)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(29),np.arange(29),indexing='ij'); lo_.append(mesh('suelo',sv,np.stack([i*30+j,(i+1)*30+j,(i+1)*30+j+1,i*30+j+1],-1).reshape(-1,4),muc('sue',(.56,.075,.070),.35)))
    lo_.append(mesh('pared',*lamina([(-.16,-.94),(-.32,-.80),(-.43,-.50),(-.42,-.18),(-.24,.04),(.10,.08),(.40,.02)],(-1.60,-1.72,-1.98),-.86),muc('par',(.20,.014,.020),.55)))       # el fondo de la boca, granate
    gv,gf=ico(4); go=mesh('gota',gv,gf,agua('agua',cen=(0,.50,.52),velo=.27,op=1.25,pot=2.0,fz=1.1,brillo=.12)); tj,abrir=tijeras(oro(.75))
    for o in lo_+[go,tj]: o.data and o.data.transform(Matrix.Translation(Vector(-PV))); o.parent=ej
    # ---------------- la porción
    piz=bpy.data.objects.new('piz',None); bpy.context.scene.collection.objects.link(piz); piz.scale=(CM,)*3; RP=np.array(Euler((math.radians(-5),ROL,0)).to_matrix()); piz.rotation_euler=(math.radians(-5),ROL,0); ab=RP.T@V(0,0,-1.)
    (v,f,c),(sv,sf),(qv,qf,qc),(pv,pf,pc),B=porcion(); mg=mat('miga',attr='Col',spec=.35,sssr=(.30,.16,.07),bump=((3.2,.25,'n'),(9,.20,'n')),rough=.60,sss=.22,var=(1.2,.08),coat=.08); ob=[mesh('miga',v,f,mg,attrs={'Col':c}),mesh('salsa',sv,sf,mat('salsa',(.50,.020,.008),var=(2,.3),bump=((4,.4,'n'),),rough=.2,coat=.6))]
    ob.append(mesh('queso',qv,qf,mat('queso',attr='Col',var=(1,.07),bump=((1.6,.2,'n'),),rough=.24,coat=.6,sss=.25,sssr=(.35,.2,.08)),attrs={'Col':qc})); ob.append(mesh('pepperoni',pv,pf,mat('pepperoni',attr='Col',bump=((5,.3,'n'),),rough=.28,coat=.6),attrs={'Col':np.clip(pc,0,1)}))
    CO=collares(B,ab); mb=mat('cuenta',(.88,.85,.78),rough=.16,coat=.9,sss=.30,sssr=(.12,.10,.08),rim=((1,.95,.86),.35,2.2),emit=lambda N,L,c:(.14,(1,.94,.84))); iv,fi=ico(3); nb=sum(len(q[0]) for q in CO); cu=mesh('cuentas',np.tile(iv,(nb,1)),(fi[None]+np.arange(nb)[:,None,None]*len(iv)).reshape(-1,3),mb); ob.append(cu)
    # miga suelta con tres cuentas colgando
    hh=.04; lo=V(-.8,-.8,-.8); P=grid(lo,-lo,hh); n=noise3(P.shape[:3],.10/hh,3); q=ball(P,(0,0,.1),(.52,.44,.36))+n*.06
    for x in((.42,-.10,.15,.16),(.35,.22,-.02,.12),(.40,-.05,-.18,.13),(-.1,-.38,.1,.15)): q=np.maximum(q,-(np.linalg.norm(P-V(*x[:3]),axis=-1)-x[3]))
    v,f=iso(q,lo,hh); mi=mesh('trozo',v,f,mg,attrs={'Col':np.tile(V(.80,.58,.31),(len(v),1))}); t3=bolas('tres',[(.30,.52,-.18,RB),(.34,.86,-.40,RB),(.34,1.18,-.64,RB)],mb,3); t3.parent=mi; mi.scale=(CM,)*3
    for o in ob: o.parent=piz
    # ---------------- luz y fondo
    m=mat('fondo',(.42,.022,.012),rough=.9,emit=lambda N,L,c:(.16,(.60,.030,.014))); de=V(math.sin(AZ),math.cos(AZ),0); fr=V(-math.cos(AZ),math.sin(AZ),0); fo=lambda a,b,c: B0+(de*a+fr*b+V(0,0,c))*CM; mesh('fondo',[fo(-90,55,-60),fo(90,55,-60),fo(90,55,70),fo(-90,55,70)],[(0,1,2,3)],m,False)
    g=np.random.default_rng(3); bolas('velas',[(*fo(g.uniform(-24,20),50,g.uniform(-16,18)),g.uniform(.07,.17)) for _ in range(22)],mat('velas',(1,.5,.3),emit=lambda N,L,c:(2,(1,.40,.20))),2)
    luz=lambda a,b,s,p,c: area(W(*a),W(*b),s,p,c); luz((20,-24,14),(1,-3,0),1.5,420,(1,.90,.78)); luz((26,10,2),(2,2,-2),1.6,170,(1,.76,.62)); luz((-13,9,15),(0,0,4),1.4,240,(1,.42,.24)); luz((-9,-22,11),(0,-6,0),1.0,170,(1,.70,.46)); luz((12,-14,-10),(2,-5,-1),1.2,75,(1,.75,.6))
    D=dust(50,W(-6,-14,-9),W(10,9,10),.007,(1,.75,.5),1.0); vis={}; T0=1.62; w0=V(ancho(-1.15)-.25,-1.15,-1.95)
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.visible_camera=False
    def lugar(t): return V(0,-(5.5-2.1*float(ss(t,-.9,3.3))),-.55+.05*math.sin(t*2.1))         # la punta, en cm desde los labios
    def mover(t,u,toma):
        pu=lugar(t); piz.location=W(*pu); aP=lambda p: pu+RP@V(*p)                              # de la porción a cm del mundo
        mo=.30+.34*float(ss(t,.1,2.2)); h.poner({},{'mouth-open':mo},mirada=W(0,-9,-.5),mover=(0,0,.0007*math.sin(t*2.4))); pelo.poner()
        ej.scale=(S/EJ,)*3; ej.rotation_euler=(math.radians(11*mo),0,0); ej.location=PV*(S/EJ)+V(0,0,.082*S)
        # la gota corre por el suelo de la boca hacia los incisivos; las tijeras apuntan al collar y dan dos tijeretazos
        s=float(ss(t,-.8,2.9)); G=V(.05*(1-s),-.43-.21*s,-1.295); w=gv; d=V(0,-1,0); at=np.clip(-w[:,:1],0,1); b=1+.05*math.sin(t*13); setv(go,G-PV+V(0,-1,0)*w[:,:1]*.245*(1+.35*at**2)+V(1,0,0)*w[:,1:2]*.165*b*(1-.35*at**2)+V(0,0,1)*w[:,2:]*.175/b*(1-.30*at**2)*np.where(w[:,2:]>0,1,.88))
        ti=lambda x: math.exp(-(x/.085)**2); cor=max(ti(t-1.02),ti(t-1.42)); tj.location=G-PV+V(.0,.035,0); tj.scale=(.265,)*3; cl=aP(CO[0][0][len(CO[0][0])//2]); g2=(np.array(ej.matrix_basis@Vector(G-PV))-B0)/CM; dr=cl-g2; dr/=np.linalg.norm(dr); orienta(tj,dr+V(0,0,.10*math.sin(t*3)+.12),CD); abrir(.86*(1-cor)+.02)
        # cuentas: tiemblan todas; el collar grande se balancea
        X=[]
        for i,(p0,pe,fa) in enumerate(CO): am=.26 if i<2 else .05; X.append(p0+pe[:,None]*(V(0,1,0)*am*math.sin(t*4.4+fa*.5)+V(1,0,0)*am*.5*math.sin(t*3.5+fa)-ab*am*.18*math.sin(t*8.8+fa))+(.014*np.sin(t*31+np.arange(len(p0))*.9))[:,None]*V(0,0,1)*pe[:,None])
        X=np.concatenate(X); setv(cu,(X[:,None]+iv[None]*RB).reshape(-1,3))
        y=max(0,t-T0); tb=.05*math.sin(t*42)*float(ss(t,1.38,1.5)) if y==0 else 0; q=(aP(w0)+V(tb,0,0)) if y==0 else lugar(T0)+RP@w0+V(.8*y,.5*y,-1.2*y-4.2*y*y); mi.location=W(*q); mi.rotation_euler=(.6*y,.2*y,-.2*y)
        # cámara: empieza en el collar y avanza con la pizza hasta tener a la vez collar y tijeras
        k=float(ss(t,.15,1.45)); an=15.4*(1-k)+19.2*k; M=V(0,-5.6,-.9)*(1-k)+V(0,-.35,-1.0)*k; di=an*16/9*CM*70/36*(1-.05*u); cd=CD/np.linalg.norm(CD); C=V(*W(*M))+cd*di
        ff=float(ss(t,.45,1.05)); f1=V(*W(*cl)); f2=V(*W(*g2)); pr=lambda p: float((C-p)@cd); fd=1/((1-.75*ff)/pr(f1)+.75*ff/pr(f2)); vis['t1']=('',tuple(C),W(*M),tuple(C),W(*M),fd,fd,70,.35); drift(D,t,(0,0,.1))
    mover(0,0,'t1'); return mover,vis
