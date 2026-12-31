from lib import *
from humano import *
import humano
from scipy.interpolate import CubicSpline
# Prueba oficial: dos cabinas gemelas de madera roja, la misma mujer, el mismo plato y el mismo vaso bajo el labio.
# La izquierda solo mira; la derecha cierra los ojos y mastica aire. Su vaso termina más lleno. Medidas en metros desde la cabeza, por S.
S=5.; XC=.195; ZM=-.268; HV=.182; RV_=.040; YV=-.152
GOT={0:[1.28,2.20,3.02,3.62],1:[1.12,1.42,1.74,2.06,2.36,2.68,2.98,3.28,3.56]}; PASO=(.062,.0665); CAE=.24
def nl(m): return m.node_tree.nodes,m.node_tree.links
def at_(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def rango(N,L,x,a,b,c=0,d=1):
    r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((a,b,c,d)): r.inputs[i+1].default_value=k
    L.new(x,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: L.new(f,x.inputs[0])
    return x.outputs[0]
def emision(N,c,k=1.,L=None):
    e=N.new('ShaderNodeEmission'); e.inputs[1].default_value=k
    if isinstance(c,tuple): e.inputs[0].default_value=(*c,1)
    else: L.new(c,e.inputs[0])
    return e.outputs[0]
def vidrio(N,L,borde=(1,.90,.84),fz=.7,op=.6,pot=3.,ref=.5,rug=.04):
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=nodo_mat(N,L,'POWER',lw.outputs['Facing'],pot)
    t=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug
    a=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',f,op),t.outputs[0],emision(N,borde,fz)); return mezcla(N,L,nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'ADD',.12,f),ref),a,g.outputs[0])
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def giro(pr,n=96):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
def hebras(P,gro):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*3; j=np.arange(3)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)
CV,RV=V(0,-.075,.752),V(.100,.085,.078)              # óvalo de cristal de la frente
CB,RB=V(0,-.125,.5790),V(.054,.080,.0205)          # óvalo de cristal de la mandíbula
NH,NCO,NFL=9500,3400,2400
class Coleta:
    def __init__(s,h,color=(.105,.026,.010)):
        g=np.random.default_rng(11); D=humano._datos(); f=D['f_piel'].astype(int); p=h.v0; c=p[f].mean(1); cen=np.mean(h.ojo,0); z=lambda q:h._cuero(q,cen,None)
        w=(z(c)>.02)&(D['m_orejas'][f].mean(1)<.1); r,n=h._muestrear(f,w.astype(float)+1e-12,26000,g); r=r[z(r)>g.uniform(.2,.8,len(r))][:NH]; m=len(r)
        a,b,c_,e=(p[f[:,i]] for i in range(4)); x=np.cross(c_-a,e-b); nv=np.zeros_like(p)
        for i in range(4): np.add.at(nv,f[:,i],x)
        nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9; ar=cKDTree(p[:13380]); T=V(0,.024,.768); capa=(.0015+.0065*g.random(m)**1.3)[:,None]; pt=[]
        for w in np.linspace(0,1,11):
            q=r*(1-w)+(T+(r-T)*.06)*w; q[:,0]+=np.sin(r[:,0]*160)*.002*np.sin(w*np.pi)
            for _ in range(3):
                i=ar.query(q)[1]; d=((q-p[i])*nv[i]).sum(1)[:,None]; q=q+nv[i]*np.clip(capa*min(1,w*5+.12)-d,0,.05)
            pt.append(q)
        A=hebras(np.stack(pt,1),.00056)
        ej=curve(np.array([(0,.018,.764),(0,.040,.789),(.030,.060,.790),(.072,.066,.752),(.100,.058,.695),(.108,.045,.635),(.100,.030,.578)]),22); k=NCO; an=g.uniform(0,2*np.pi,k); ra=np.sqrt(g.random(k)); wr=np.interp(np.linspace(0,1,22),[0,.08,.35,.7,1],[.014,.014,.026,.024,.006])
        q_=ej[None]+wr[None,:,None]*ra[:,None,None]*(np.cos(an)[:,None,None]*V(1,.2,.35)+np.sin(an)[:,None,None]*V(0,1,.2))+(.003*np.sin(np.linspace(0,9,22)[None]+an[:,None]*2))[...,None]*V(1,.4,0)
        q_=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,q_)
        for i in range(1,22): q_[:,i]=np.where((q_[:,i]==0).all(1)[:,None],q_[:,i-1]+(0,0,-.0004),q_[:,i])
        B=hebras(q_,.00056)
        k=NFL; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7045-.010*u*u+dj-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00056); n0=len(A[0]); n1=n0+len(B[0])
        v,fa=join([A,B,C]); s.v=v; tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(NCO,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(NCO,66),np.full(k,36)],0)
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono}); s.h=h; s.ce=np.repeat(v.reshape(-1,3,3).mean(1),3,0); d=np.linalg.norm((s.ce-CV)/RV,axis=1); s.q=ss(d,1.22,.98); s.q[n0:n1]=0; s.q[n1:]=np.where(np.repeat(g.random(k)<.02,36),0,np.maximum(s.q[n1:],ss(s.ce[n1:,1],-.05,-.08)))
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s,k=0.):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=s.ce+(s.v-s.ce)*(1-ss(k*1.6-.6*(1-s.q),0,1)*s.q)[:,None] if k>0 else s.v
        setv(s.o,H(v)); setv(s.g,H(s.gv)); return H
def corteza():
    h=.019 if not Q else .03; lo=V(-.86,-1.06,-.75); P=grid(lo,V(.86,1.12,.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,-.02,-.02),(.70,.90,.62)); F=-smin(-F,Z+.33,.16); F=smin(F,ball(P,(0,.55,-.10),(.52,.42,.36)),.12)
    for s in(-1,1): F=smin(F,ball(P,(.47*s,-.16,-.33),(.25,.47,.19)),.05)
    F=F+.17*np.exp(-(X/.028)**2)*ss(Z,-.30,-.05); F=gaussian_filter(F,.012/h); g=np.stack(np.gradient(F,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; n=banda(F.shape,.046,h,8); q=(P-g*F[...,None]*.95-lo)/h
    n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/.30)**2); F=F+.088*sur-.020*np.clip(np.abs(n),0,1.4); v,f=iso(F,lo,h); return v,f,ss(samp(sur,v,lo,h),.15,.85)[:,None]
def pizza():
    h=.014 if not Q else .02; lo=V(-.66,-.80,-.03); P=grid(lo,V(.66,.72,.40),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44; F_=X.shape
    n=noise3(F_,.055/h,3); n2=noise3(F_,.022/h,4); n3=noise3(F_,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05)
    masa=np.maximum(np.maximum(bor+.008*n,R_-L_),np.maximum(Z-.085,-Z+.012*np.clip(n,-1,1))); cor=np.maximum(np.sqrt((R_-L_-.02)**2+((Z-.105)*1.05)**2)-(.115+.018*n3+.008*n),bor-.02)
    q=np.maximum(np.maximum(bor-.030-.022*n3,R_-L_+.05),np.abs(Z-.098-.010*n-.006*n2)-.030); F=smin(masa,cor,.035); pep=None; cs=[(-.13,.13,.115),(.17,.02,.105),(-.02,-.25,.100),(.19,.29,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.134-.34*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    hoja=None
    for x,y,g_,l in((.03,.12,.6,.10),(-.16,-.06,2.5,.085),(.05,-.10,-.7,.075)):
        a=(X-x)*math.cos(g_)+(Y-y)*math.sin(g_); b=-(X-x)*math.sin(g_)+(Y-y)*math.cos(g_); e=np.maximum(np.sqrt((a/l)**2+(b/(l*.5))**2)-1,-1)*l*.5; k=np.maximum(np.abs(Z-.158-.30*np.abs(b)-.05*np.cos(a*16))-.010,e); hoja=k if hoja is None else np.minimum(hoja,k)
    T=smin(F,q,.012); G=np.minimum(np.minimum(T,pep),hoja); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,dq,dp,dh=s(F),s(q),s(pep),s(hoja); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.52,.22,.065),(len(v),1)); tost=ss(nn+.6*m3+7*(v[:,2]-.12),.5,2.2)[:,None]*(r>L_-.12)[:,None]; c=c*(1-.78*tost)+V(.12,.032,.010)*.78*tost
    qk=ss(dm-dq,-.004,.006)[:,None]; qc=V(.80,.50,.19)*(1+.10*nn[:,None]); tz=ss(m3+.5*m2,.9,1.7)[:,None]; qc=qc*(1-.6*tz)+V(.52,.17,.035)*.6*tz; c=c*(1-qk)+qc*qk
    c=np.where((dp<np.minimum(dq,dm)-.002)[:,None],V(.40,.026,.014)*(1+.25*np.clip(m2,-1,1.5)[:,None]),c); c=np.where((dh<np.minimum(np.minimum(dq,dm),dp)-.002)[:,None],V(.045,.15,.018)*(1+.2*nn[:,None]),c)
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.12),bump=((60,.18,'n'),(22,.12,'n')),rough=.30,coat=.55),attrs={'Col':np.clip(c,0,1)})
def madera(n,c,eje='Z'):
    """Madera pintada de rojo: veta alargada y brillo de barniz."""
    m=mat(n,c,rough=.38,coat=.35,spec=.4); N,L=nl(m); P=[k for k in N if k.type=='BSDF_PRINCIPLED'][0]; ge=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(5,5,.35) if eje=='Z' else (.35,5,5); L.new(ge.outputs['Position'],mp.inputs[0]); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=6; t.inputs['Distortion'].default_value=.6; L.new(mp.outputs[0],t.inputs['Vector'])
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,t.outputs[0],.35,.65),x.inputs[0]); x.inputs[6].default_value=(*[k*.55 for k in c],1); x.inputs[7].default_value=(*c,1); L.new(x.outputs[2],P.inputs['Base Color']); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.25; b.inputs['Distance'].default_value=.03; L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],P.inputs['Normal']); return m
def tabla(c,b,m,bis=.004):
    """Tabla en metros: centro y medias medidas, con canto redondeado."""
    bpy.ops.mesh.primitive_cube_add(); o=bpy.context.object; o.location=V(*c)*S; o.scale=V(*b)*S; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); k=o.modifiers.new('b','BEVEL'); k.width=bis*S; k.segments=3; o.data.materials.append(m); return o
def ventana(N,L,sh,C,R_,nom,borde,hondo=.0):
    """Mezcla el material de la piel con vidrio dentro de un óvalo medido en reposo."""
    su=N.new('ShaderNodeVectorMath'); su.operation='SUBTRACT'; L.new(at_(N,'pos0','Vector'),su.inputs[0]); su.inputs[1].default_value=C; dv=N.new('ShaderNodeVectorMath'); dv.operation='DIVIDE'; L.new(su.outputs[0],dv.inputs[0]); dv.inputs[1].default_value=R_; ln=N.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; L.new(dv.outputs[0],ln.inputs[0]); d=ln.outputs['Value']
    kv=N.new('ShaderNodeValue'); kv.name=nom; kv.outputs[0].default_value=0; ma=nodo_mat(N,L,'MULTIPLY',rango(N,L,d,1.02,.95),kv.outputs[0]); vi=vidrio(N,L,borde=borde,fz=.72,op=.58,pot=2.8,ref=.10,rug=.06)
    vi=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,d,.80,.96),at_(N,'fuera')),.32),vi,emision(N,borde,.7)); tr=N.new('ShaderNodeBsdfTransparent'); vi=mezcla(N,L,at_(N,'fuera'),tr.outputs[0],vi); ge=N.new('ShaderNodeNewGeometry'); vi=mezcla(N,L,ge.outputs['Backfacing'],vi,tr.outputs[0]); return mezcla(N,L,ma,sh,vi),d
def dist_mand(p):
    """Milímetros hacia dentro de la mandíbula (reposo): labio inferior, mentón, ángulo y rama hasta delante de la oreja; el cuello queda fuera."""
    q=np.asarray(p)*1000; y,z=q[:,1],q[:,2]; arriba=604+np.maximum(0,y+130)/68*46-z; atras=np.interp(z,[560,590,618,650],[-62,-50,-55,-66])-y; abajo=z-np.interp(y,[-140,-80,-48],[548,558,584]); return np.minimum(np.minimum(arriba*.83,atras),abajo*.9)
def ventana_m(N,L,sh):
    """Piel de la mandíbula hecha de vidrio, continua con las mejillas; el labio inferior queda teñido."""
    kv=N.new('ShaderNodeValue'); kv.name='MAN'; d=at_(N,'dm'); ma=nodo_mat(N,L,'MULTIPLY',rango(N,L,d,-.5,.6),kv.outputs[0]); vi=vidrio(N,L,borde=(1,.72,.60),fz=.80,op=.50,pot=3.2,ref=.10,rug=.05)
    vi=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',rango(N,L,d,2.4,.4),.30),vi,emision(N,(1,.70,.58),.75)); vi=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',at_(N,'lab'),.80),vi,emision(N,(.44,.095,.065),.85))
    tr=N.new('ShaderNodeBsdfTransparent'); vi=mezcla(N,L,nodo_mat(N,L,'MAXIMUM',at_(N,'fuera'),at_(N,'lab')),tr.outputs[0],vi); ge=N.new('ShaderNodeNewGeometry'); vi=mezcla(N,L,ge.outputs['Backfacing'],vi,tr.outputs[0]); return mezcla(N,L,ma,sh,vi)
def dentadura():
    """Catorce dientes inferiores separados, en arco, y la encía que los sujeta (metros, reposo)."""
    a=np.radians(np.linspace(-90,90,400)); arc=np.stack([.0285*np.sin(a),-.088-.0385*np.cos(a)],1); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arc,axis=0),axis=1))]; an=np.array([5.4]*2+[6.2]*2+[6.6]*2+[8.2]*2+[9.2]*4)/1000; an=np.r_[an[1::2][::-1],an[::2]]; an*=s[-1]*.98/an.sum(); ce=np.cumsum(an)-an/2+.01*s[-1]
    v0,f0=ico(4); v0=np.sign(v0)*np.abs(v0)**.62; v0=v0/np.abs(v0).max(); L_=[]
    for c,w in zip(ce,an):
        p=np.array([np.interp(c,s,arc[:,0]),np.interp(c,s,arc[:,1])]); q=np.array([np.interp(c+.0005,s,arc[:,0]),np.interp(c+.0005,s,arc[:,1])]); t=(q-p)/np.linalg.norm(q-p); n=np.array([-t[1],t[0]]); gr=.0026+.35*max(0,w-.0065); u=v0*[w*.47,gr,.0068]; u[:,0]*=1+.10*v0[:,2]; L_.append((np.c_[p+u[:,:1]*t+u[:,1:2]*n,.5975+u[:,2]],f0))
    return join(L_),tube(np.c_[arc[::10],np.full(40,.5905)],.0042,10)
def herradura():
    """Hueso de la mandíbula en vidrio: cuerpo en herradura, ángulo y dos ramas que suben hasta delante de las orejas (metros, reposo)."""
    h=.0014; lo=V(-.067,-.140,.556); P=grid(lo,V(.067,-.040,.655),h); m=lambda l:[V(*k)/1000 for k in l]; F=None
    for s in(-1,1):
        A=cadena(P,curve(m([(0,-124,573),(17*s,-119,573),(32*s,-101,577),(43*s,-78,583),(49*s,-62,590)]),14),[.0072]*14,14); B=cadena(P,curve(m([(0,-122,587),(16*s,-117,587),(29*s,-100,589),(39*s,-80,594),(47*s,-64,602)]),14),[.0056]*14,14); C=cadena(P,curve(m([(48*s,-64,590),(52*s,-62,612),(54*s,-62,642)]),10),[.0085,.0085,.008,.0075,.007,.0065,.006,.0055,.005,.005],10)
        G=smin(smin(A,B,.009),C,.010); F=G if F is None else smin(F,G,.004)
    return iso(F,lo,h)

class Mujer(Humano):
    def _tapado(s,f,d): return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.13).all(1)      # deja piel bajo el cuello de la blusa
class Ella:
    """La misma mujer; lado 0 = izquierda del cuadro (mira), 1 = derecha (imagina)."""
    def __init__(e,lado):
        e.lado=lado; e.x=(-XC,XC)[lado]; h=e.h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); e.pe=Coleta(h)
        q=[k for k in h.mpelo.node_tree.nodes if k.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28
        pm=e.pm=h.partes[0][0].data.materials[0]; N,L=nl(pm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; sh=s0.inputs[0].links[0].from_socket; sh=ventana_m(N,L,sh); us=h.partes[0][1]
        for n_,x_ in(('dm',dist_mand(h.v0[us])),('lab',humano._datos()['m_labios'][us])): a=h.partes[0][0].data.attributes.new(n_,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(x_,np.float32))
        if lado:
            sh,d=ventana(N,L,sh,CV,RV,'VID',(.62,.34,.95)); fl=N.new('ShaderNodeValue'); fl.name='FLA'; fl.outputs[0].default_value=0; ha=N.new('ShaderNodeEmission'); ha.inputs[0].default_value=(.42,.05,.85,1); L.new(nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,d,1.30,1.02),rango(N,L,d,.96,1.02)),nodo_mat(N,L,'MULTIPLY',fl.outputs[0],.22)),ha.inputs[1]); ad=N.new('ShaderNodeAddShader'); L.new(sh,ad.inputs[0]); L.new(ha.outputs[0],ad.inputs[1]); sh=ad.outputs[0]
        L.new(sh,s0.inputs[0])
        # blusa: jaretas finas, tapeta con botones y ribete en el cuello, para que se lea como tela
        bl,B=next(k for k in h.partes if k[0].name.startswith('camiseta')); r0=np.asarray(B@h.v0); a=bl.data.attributes.new('pos0','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',r0.astype(np.float32).ravel()); fc=np.array([k.vertices[:] for k in bl.data.polygons]); ed=np.sort(np.concatenate([fc[:,[i,(i+1)%4]] for i in range(4)]),1); u_,nn_=np.unique(ed,axis=0,return_counts=True); bo=np.unique(u_[nn_==1]); bo=bo[(np.abs(r0[bo,0])<.12)&(r0[bo,2]>.42)]; dn=cKDTree(r0[bo]).query(r0)[0]; a=bl.data.attributes.new('bor','FLOAT','POINT'); a.data.foreach_set('value',ss(dn,.013,.008).astype(np.float32))
        mb=bl.data.materials[0]; N,L=nl(mb); P=[k for k in N if k.type=='BSDF_PRINCIPLED'][0]; cb=P.inputs['Base Color'].links[0].from_socket; xyz=N.new('ShaderNodeSeparateXYZ'); L.new(at_(N,'pos0','Vector'),xyz.inputs[0]); ax=nodo_mat(N,L,'ABSOLUTE',xyz.outputs[0]); ja=nodo_mat(N,L,'ABSOLUTE',nodo_mat(N,L,'SINE',nodo_mat(N,L,'MULTIPLY',ax,math.pi/.0125))); ja=rango(N,L,ja,.0,.42,1,0); ta_=nodo_mat(N,L,'MULTIPLY',rango(N,L,ax,.0095,.0105),1.); ja=nodo_mat(N,L,'MULTIPLY',ja,ta_); os2=nodo_mat(N,L,'MAXIMUM',nodo_mat(N,L,'MULTIPLY',ja,.55),nodo_mat(N,L,'MULTIPLY',at_(N,'bor'),.62))
        xx=N.new('ShaderNodeMix'); xx.data_type='RGBA'; L.new(os2,xx.inputs[0]); L.new(cb,xx.inputs[6]); xx.inputs[7].default_value=(.20,.060,.035,1); L.new(xx.outputs[2],P.inputs['Base Color']); L.new(xx.outputs[2],P.inputs['Emission Color']); P.inputs['Emission Strength'].default_value=.13; fr=np.where((np.abs(r0[:,0])<.006)&(r0[:,1]<-.02))[0]; cu_=r0[fr][:,2].max(); e.bl=bl; e.bi=[int(fr[np.argmin(np.abs(r0[fr][:,2]-(cu_-.026-.036*k)))]) for k in range(5)]; e.bt=[mesh('boton',ico(3)[0]*V(.0052,.0030,.0052)*S,ico(3)[1],mat('boton',(.17,.030,.018),rough=.2,coat=.8)) for _ in range(5)]
        # boca por dentro: cuenca granate, lengua y dientes de cristal
        vi_,fi=ico(5); ok=(vi_[fi][:,:,1]>-.30).all(1)&(vi_[fi][:,:,2]<.92).all(1); e.cu=mesh('cuenca',vi_,fi[ok],mat('mucosa',(.23,.014,.022),var=(30,.2),rough=.5,coat=.2,emit=lambda N,L,c:(.42,(.34,.018,.032)))); e.cuv=vi_*[.0400,.044,.0270]+V(0,-.0950,.5975)
        e.tj=mesh('tejido',vi_,fi,mat('tejido',(.20,.012,.018),var=(22,.25),bump=((40,.2,'n'),),rough=.45,coat=.3,emit=lambda N,L,c:(.30,(.34,.020,.030)))); e.tjv=vi_*V(.055,.040,.044)+V(0,-.040,.606)      # garganta detrás, para que el vidrio no dé a un hueco
        m,N,L,o=nuevo('mandibula'); L.new(vidrio(N,L,borde=(1,.80,.70),fz=.90,op=.62,pot=2.3,ref=.16,rug=.07),o.inputs[0]); e.mv,mf=herradura(); e.mo=mesh('mandibula',e.mv,mf,m)
        lo=V(-.03,-.135,.57); hh=.0009; P=grid(lo,V(.03,-.06,.635),hh); F=smin(cone(P,(0,-.070,.594),(0,-.094,.606),.014,.013),cone(P,(0,-.094,.606),(0,-.114,.606),.0125,.0085),.008); e.lv,lf=iso(F,lo,hh); e.le=mesh('lengua2',e.lv,lf,mat('lengua2',(.46,.060,.065),rough=.35,coat=.3,emit=lambda N,L,c:(.45,(.62,.085,.090))))
        m=mat('diente',(.74,.66,.53),rough=.2,coat=.7,emit=lambda N,L,c:(.30,(.95,.86,.72))); e.db=next(k for k in h.partes if k[0].name.startswith('dientes_b')); e.dr=h.v0[e.db[1]].astype(float)
        for k in h.partes:
            if k[0].name.startswith('dientes'): k[0].data.materials[0]=m
            if k[0].name.startswith('lengua'): k[0].hide_render=True
        us=h.partes[0][1]; p=h.v0[us]; la=humano._datos()['m_labios'][us]; c=np.where((la>.5)&(np.abs(p[:,0])<.004)&(p[:,2]<h.v0[np.where(humano._datos()['m_labios']>.5)[0]][:,2].mean()))[0]; e.lab=c[np.argmin(p[c][:,1]+.35*p[c][:,2])]
        e.db[0].hide_render=True; (e.nv,nf),(e.ev,ef)=dentadura(); e.dn=mesh('dientes_n',e.nv,nf,m); e.en=mesh('encia',e.ev,ef,mat('encia',(.46,.075,.075),rough=.3,coat=.6,emit=lambda N,L,c:(.30,(.60,.12,.11))))
        # saliva que se junta bajo la lengua, dentro de la mandíbula
        e.po=mesh('poza',ico(4)[0],ico(4)[1],TUR['agua']); e.pov=ico(4)[0]*V(.022,.017,.0050)+V(0,-.112,.5845)
        if lado:
            HR=h.cab[h.hue.index('head')].copy(); cv,cf,sur=corteza(); e.cv=cv/12+HR+V(0,0,.082); e.sur=sur; M=mat('gel',attr='Col',var=(4,.16),rough=.20,coat=1,rim=((.95,.30,.95),.45,2.2)); N,L=nl(M); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(emision(N,at_(N,'Luz','Color'),1.,L),A.inputs[1]); L.new(A.outputs[0],s0.inputs[0])
            col=V(.20,.020,.27)*(1-sur)+V(.030,.002,.060)*sur; e.cer=mesh('cerebro',e.cv,cf,M,attrs={'Col':col,'Luz':col*0}); e.foc=np.linalg.norm((e.cv-HR-V(0,-.070,.090))*[1,.8,1],axis=1); e.lz=area(V(e.x,-.30,.20)*S,V(e.x,-.08,.08)*S,.4,0,(.55,.18,1.)); e.lz.visible_glossy=False
    def poner(e,t,pose,ge,mir,mv,vid,I):
        h=e.h; h.poner(pose,ge,mirada=tuple(V(*mir)*S),mover=(e.x+mv[0],mv[1],mv[2])); k=vid if e.lado else 0.; H=e.pe.poner(k); N=e.pm.node_tree.nodes; N['MAN'].outputs[0].default_value=1
        # giro rígido de la mandíbula, sacado de los dientes de abajo: hueso, lengua y suelo de la boca se mueven con ellos
        q=np.empty(len(e.dr)*3,np.float32); e.db[0].data.vertices.foreach_get('co',q); i=h.hue.index('head'); q=(q.reshape(-1,3).astype(float)/h.s-h.t[i]-h.des)@h.R[i]; a_,b_=e.dr.mean(0),q.mean(0); U,_,W=np.linalg.svd((e.dr-a_).T@(q-b_)); Rj=U@np.diag([1,1,np.sign(np.linalg.det(U@W))])@W; e.J=lambda p:(p-a_)@Rj+b_
        setv(e.cu,H(e.J(e.cuv))); setv(e.tj,H(e.tjv)); setv(e.mo,H(e.J(e.mv))); setv(e.dn,H(e.J(e.nv))); setv(e.en,H(e.J(e.ev))); setv(e.le,H(e.J(e.lv+V(0,0,.0015*math.sin(t*11)*e.lado))))
        if e.lado:
            N['VID'].outputs[0].default_value=k; N['FLA'].outputs[0].default_value=k*min(1.6,I); e.lz.data.energy=9*k*I; on=.55+.45*np.exp(-(e.foc/(.035+.045*I))**2); lu=(V(.36,.012,.62)*(1-.93*e.sur)+V(.03,.0,.08)*e.sur)*(on*I*.70)[:,None]
            e.cer.data.attributes['Luz'].data.foreach_set('color',np.c_[lu,np.ones(len(e.cv))].astype(np.float32).ravel()); setv(e.cer,H(e.cv)); e.cer.hide_render=k<.02
        q=h.partes[0][0].data.vertices[int(e.lab)].co; e.labio=V(*q)/S
        for i,o in zip(e.bi,e.bt): o.location=V(*e.bl.data.vertices[i].co)+V(0,-.0165,.003)*S
        return H
TUR={}
def nivel(l,t): return sum(PASO[l]*float(ss(t,a+CAE-.01,a+CAE+.10)) for a in GOT[l])
def construir():
    reset(**R); world((.16,.018,.012),.6); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=24; g=np.random.default_rng(5)
    m=TUR['agua']=mat('agua',(.0,.36,.38),rough=.05,coat=1,rim=((.40,1,.95),.75,1.8),emit=lambda N,L,c:(.42,(.0,.72,.74))); N,L=nl(m); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.55,1,.97,1); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; L.new(mezcla(N,L,rango(N,L,lw.outputs['Facing'],.55,.0,0,.42),ant,tr.outputs[0]),s0.inputs[0])      # gota transparente en el centro, borde encendido
    # --- cabinas
    cl,os_=madera('madera',(.44,.020,.012)),madera('madera2',(.20,.009,.008)); cx=madera('madera_x',(.44,.020,.012),'X'); AN=2*XC; F0=-.095
    m,N,L,o=nuevo('sala'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],1.5,7),x.inputs[0]); x.inputs[6].default_value=(.30,.014,.010,1); x.inputs[7].default_value=(.07,.004,.004,1); L.new(emision(N,x.outputs[2],1.,L),o.inputs[0]); mesh('sala',[(-20,3.5,-14),(20,3.5,-14),(20,3.5,16),(-20,3.5,16)],[(0,1,2,3)],m)
    ZA=.40; ZB=-.95
    for x_ in(-AN,0,AN): tabla((x_,.08,(ZA+ZB)/2),(.0145,abs(F0)+.08,(ZA-ZB)/2),cl)                                    # laterales y el único tabique, en el centro exacto
    for x_ in(-AN,0,AN): tabla((x_,F0-.385,-.615),(.0145,.020,.335),cl); tabla((x_,F0-.20,ZM-.012),(.0145,.206,.014),cl)
    for x_ in(-XC,XC):
        for k in range(5): tabla((x_+(k-2)*.0722,.245,-.25),(.0350,.012,.66),os_,.005)                              # fondo de tablas
        tabla((x_,F0-.21,ZM-.0125),(XC-.004,.215,.0125),cx,.005)                                                      # mostrador
        for k in range(5): tabla((x_+(k-2)*.0722,F0-.385,-.62),(.0348,.012,.33),cl if k%2 else os_,.005)              # frente de tablas
        tabla((x_,F0-.366,-.62),(XC-.002,.006,.335),os_); tabla((x_,.262,-.25),(XC-.002,.004,.66),os_)               # tapan las rendijas
        tabla((x_,F0-.402,-.33),(XC-.004,.012,.030),cx); tabla((x_,F0-.402,-.90),(XC-.004,.012,.035),cx)
        # dintel en arco
        an=np.linspace(0,np.pi,49); r=XC-.0145; ar=np.c_[x_+r*np.cos(an),.225+.115*np.sin(an)]; b=np.c_[ar[:,0],np.full(49,ZA)]; vv=np.concatenate([np.c_[q[:,0],np.full(49,y),q[:,1]] for y in(F0,F0+.03) for q in(ar,b)])*S; i=np.arange(48); fa=np.concatenate([np.stack([i,i+1,i+50,i+49],-1),np.stack([i+98,i+147,i+148,i+99],-1),np.stack([i,i+98,i+99,i+1],-1)]); mesh('dintel',vv,fa,cx,smooth=False)
        w=np.c_[ar[:,0],np.full(49,F0-.002),ar[:,1]]; mesh('moldura',*tube(w*S,.0065*S,10),os_)
        bolas('bombillas',[(*(V(x_+(k-2)*.066,F0-.012,.372)*S),.0105*S) for k in range(5)],mat('bomb',(1,.8,.6),emit=lambda N,L,c:(5,(1,.66,.42))),3)
    tabla((0,F0+.09,ZA+.018),(AN+.030,.115,.020),cx,.006); tabla((0,F0+.09,ZA+.050),(AN+.012,.10,.014),os_,.005)
    # --- plato, pizza, vaso
    pr=np.array([(0,.05),(.98,.05),(1.03,.055),(1.10,.075),(1.17,.105),(1.20,.115),(1.205,.10),(1.10,.03),(.8,.0)]); q=np.linspace(0,1,70); s=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; s/=s[-1]; v,f=giro(np.c_[np.interp(q,s,pr[:,0]),np.interp(q,s,pr[:,1])]); rr=np.hypot(v[:,0],v[:,1]); v[:,:2]*=.93; c=np.where(((rr>1.125)&(rr<1.150))[:,None],V(.28,.015,.015),V(.66,.58,.47))
    pl=mesh('plato',v,f,mat('loza',attr='Col',rough=.16,coat=.7),attrs={'Col':c}); pz=pizza(); esc=S/9; YP=-.365
    for k,x_ in enumerate((-XC,XC)):
        for ob,dz in((pl,0),(pz,.052*esc)):
            o=ob if k==0 else inst(ob.data,(0,0,0)); o.location=V(x_,YP,ZM)*S+V(0,0,dz); o.scale=(esc*1.05,)*3
    m,N,L,o=nuevo('vaso'); L.new(vidrio(N,L,borde=(1,.93,.90),fz=.80,op=.70,pot=2.1,ref=.45,rug=.03),o.inputs[0]); ta=lambda z: RV_*(.90+.10*z/HV)
    zz=np.linspace(0,HV,24); pf=np.r_[[(0,0)],np.c_[ta(zz),zz],np.c_[ta(zz)-.0022,zz][::-1][:-2],[(0,.0085)]]; vas=[mesh('vaso',giro(pf,80)[0]*S,giro(pf,80)[1],m)]; vas.append(inst(vas[0].data,(0,0,0)))
    lb=tube(np.c_[(RV_-.0011)*np.cos(np.linspace(0,2*np.pi,90)),(RV_-.0011)*np.sin(np.linspace(0,2*np.pi,90)),np.full(90,HV)]*S,.0016*S,8); ml=mat('labio',(.8,.72,.68),rough=.05,coat=1,emit=lambda N,L,c:(.35,(1,.9,.85))); lab=[mesh('labio',*lb,ml)]; lab.append(inst(lab[0].data,(0,0,0)))
    m,N,L,o=nuevo('liquido'); P=N.new('ShaderNodeBsdfPrincipled'); P.inputs['Base Color'].default_value=(0,.34,.36,1); P.inputs['Roughness'].default_value=.06; ge=N.new('ShaderNodeNewGeometry'); xyz=N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'],xyz.inputs[0]); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    ad=N.new('ShaderNodeAddShader'); L.new(P.outputs[0],ad.inputs[0]); L.new(emision(N,(.0,.66,.68),.40),ad.inputs[1]); a2=N.new('ShaderNodeAddShader'); L.new(ad.outputs[0],a2.inputs[0]); e_=N.new('ShaderNodeEmission'); e_.inputs[0].default_value=(.45,1,.95,1); L.new(nodo_mat(N,L,'MULTIPLY',rango(N,L,xyz.outputs[2],.6,.95),.45),e_.inputs[1]); L.new(e_.outputs[0],a2.inputs[1]); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.45,1,.97,1); L.new(mezcla(N,L,.14,a2.outputs[0],tr.outputs[0]),o.inputs[0])
    nl_,ns=10,22; perf=lambda n,on: np.r_[[(1e-5,.010)],np.c_[ta(np.linspace(.010,n,nl_))-.0030,np.linspace(.010,n,nl_)],np.c_[(ta(n)-.0030)*np.linspace(1,0,ns)+1e-5,n+on(np.linspace(1,0,ns))]]
    liq=[mesh('liquido',*giro(perf(.05,lambda r:0*r),64),m) for _ in(0,1)]
    vg,fg_=ico(4); gt=[[mesh('gota',vg,fg_,TUR['agua']) for _ in GOT[l]] for l in(0,1)]; sal=[[mesh('salp',ico(2)[0],ico(2)[1],TUR['agua']) for _ in range(6)] for l in(0,1)]
    # --- luces: idénticas en las dos cabinas
    area(V(0,-2.6,1.3)*S,V(0,-.1,-.05)*S,3.2,640,(1,.86,.72))
    for x_ in(-XC,XC): area(V(x_-.09,-.62,.52)*S,V(x_,-.1,-.02)*S,1.0,75,(1,.80,.60)); area(V(x_+.05,.18,.36)*S,V(x_,0,.05)*S,.7,46,(1,.58,.40)); area(V(x_,-.05,.20)*S,V(x_,.24,-.15)*S,.6,10,(1,.50,.35))
    ee=[Ella(0),Ella(1)]; fb=.52
    def mover(t,u,toma):
        # se sientan a la vez y los vasos encajan
        a=float(np.clip(t/.42,0,1)); baj=.115*(1-ss(a,-.25,1.)); x=t-.42; baj+=-.006*math.sin(x*16)*math.exp(-x*8) if x>0 else 0
        w=float(np.clip((t+.10)/.62,0,1)); w=w*w*(3-2*w); y=t-.52; ry=YV-.115*(1-w); rz=ZM+.0005+.05*(1-w)*math.sin(math.pi*min(1,.25+w))+(.007*abs(math.sin(y*22))*math.exp(-y*13) if y>0 else 0)
        abre=float(ss(t,.48,.68)); ci=float(ss(t,.50,.72)); cerr=[1.70+.60*k for k in range(5)]; mas=float(ss(t,.95,1.15)); ab=.5-.5*math.cos(2*math.pi*(t-1.12)/.60); ab*=mas
        ba=.18+.62*float(ss(t,1.1,3.6)); I=ba+sum(.85*math.exp(-max(0,t-b)*5.)*float(ss(t,b-.05,b+.01)) for b in cerr); vid=float(ss(t,.92,1.25))
        gi=float(ss(t,3.42,3.66)); pa=math.exp(-((t-2.05)/.06)**2)+math.exp(-((t-3.44)/.05)**2); res=.0009*math.sin(t*3.1)
        P0={'spine01':(16,0,0),'neck01':(10,0,0),'neck02':(-8,0,0),'head':(-14,0,0),'upperarm01.L':(0,46,0),'upperarm01.R':(0,-46,0),'lowerarm01.L':(-50,0,0),'lowerarm01.R':(-50,0,0)}
        piz=V(-XC,-1.0,-.27); ojo=V(-XC+.34,-.52,-.10); g0={'eye-left-opened-up':.95*abre*(1-.55*gi)*(1-pa),'eye-right-opened-up':.95*abre*(1-.55*gi)*(1-pa),'eyebrows-left-up':.8*abre*(1-gi),'eyebrows-right-up':.8*abre*(1-gi),'cerrar_ojos':min(1,pa),'eyebrows-left-down':1.*gi,'eyebrows-right-down':1.*gi,'mouth-depression':.75*gi,'mouth-compression':.35*gi}
        p0=dict(P0); p0['head']=(-14+2*gi,0,20*gi)
        ee[0].poner(t,p0,g0,piz*(1-gi)+ojo*gi,(0,0,baj+res),0,0)
        g1={'cerrar_ojos':ci,'mouth-open':.55*ab,'mouth-corner-puller':.35*ci,'eyebrows-left-up':.35*ci,'eyebrows-right-up':.35*ci}; ee[1].poner(t,P0,g1,(XC,YP,ZM),(0,0,baj+res),vid,I)
        for l,e in enumerate(ee):
            n=nivel(l,t); vas[l].location=lab[l].location=V(e.x,ry,rz)*S
            h=.010+max(.0004,n*.205); on=lambda r: sum((.0040*np.cos(r*11-(t-b-CAE)*30)*np.exp(-r*1.2)*math.exp(-(t-b-CAE)*6) if t>b+CAE else 0*r) for b in GOT[l]); setv(liq[l],giro(perf(h,on),64)[0]*S); liq[l].location=vas[l].location; liq[l].hide_render=n<.004
            H=lambda p,h=e.h:(lambda i:(p@h.R[i].T+h.t[i]+h.des)*h.s)(h.hue.index('head')); setv(e.po,H(e.J((e.pov-V(0,-.112,.580))*[.8,.6,.30+(.55 if l else .10)*float(ss(t,1.,1.6))]+V(0,-.110,.588))))
            lp=e.labio+V(0,-.001,-.0045)
            for k,b in enumerate(GOT[l]):                    # cada gota se hincha en el labio y cae al vaso
                q=t-b; o=gt[l][k]; r=.0064*float(ss(q,-.26,-.02)); z1=rz+h; fin=lp*[1,0,0]+V(0,YV*.55+lp[1]*.45,z1)
                if q<-.26 or q>CAE: o.location=(0,0,-999); continue
                k_=max(0,q)/CAE; p=lp+(fin-lp)*[1,0,0]*k_; p[1]=lp[1]+(fin[1]-lp[1])*k_**.7; p[2]=lp[2]-(lp[2]-z1)*k_**1.9-.004*float(ss(q,-.2,0)); es=1+.55*math.sin(math.pi*min(1,k_*1.2+.12)) if q>0 else 1.15
                zz_=vg[:,2]; af=1-.42*ss(zz_,.0,1.)*(1 if q<.12 else .5); setv(o,np.c_[vg[:,0]*af,vg[:,1]*af,zz_*es]*r*S); o.location=p*S
            for j,o in enumerate(sal[l]):                    # corona de salpicaduras
                b=[b for b in GOT[l] if 0<t-b-CAE<.26]
                if not b: o.location=(0,0,-999); continue
                q=t-b[-1]-CAE; an=j*1.047+b[-1]*9; rr_=.006+.075*q; o.location=(V(e.x,ry,rz+h)+V(rr_*math.cos(an),rr_*math.sin(an),.19*q-.75*q*q))*S; o.scale=(.0017*S*(1-q/.27)+1e-4,)*3
    return mover,{'t1':vista((0,-2.58*S,.13*S),(0,-.1*S,-.185*S),(0,-2.46*S,.10*S),(0,-.1*S,-.175*S),foco=(0,-.13*S,0),lente=50,f=2.8),
                  't2':vista((0,-1.95*S,.12*S),(0,-.12*S,-.10*S),(0,-1.50*S,-.06*S),(0,-.12*S,-.115*S),foco=(0,-.16*S,-.1*S),lente=50,f=2.8)}
