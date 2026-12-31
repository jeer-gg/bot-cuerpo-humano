from lib import *
from humano import *
import humano
from scipy.interpolate import PchipInterpolator, CubicSpline
# El ojo de ella, enorme y de perfil, se vuelve una esfera de cristal: la luz del queso entra por la pupila, se cruza en la lente
# y pinta en la curva de la retina la misma porción, pequeña y boca abajo. De ahí sale un hilo marfil por el único nervio.
S=20.0                      # 1 metro = 20 unidades; el hueso de la cabeza está en el origen
MARFIL=(1,.80,.56)
h_d=humano._datos
# --- pelo recogido en coleta con flequillo (metros, reposo): la misma mujer de la mesa
def hebras(P,gro,sg=3):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(sg)*2*np.pi/sg
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*sg; j=np.arange(sg)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%sg,b+sg+(j+1)%sg,b+sg+j],-1).reshape(-1,4)
class Coleta:
    def __init__(s,h,color=(.105,.026,.010),eje=((0,.018,.764),(.0,.046,.790),(-.004,.082,.790),(-.010,.112,.748),(-.014,.122,.690),(-.012,.114,.630),(-.008,.098,.578))):
        g=np.random.default_rng(11); D=h_d(); f=D['f_piel'].astype(int); p=h.v0; c=p[f].mean(1); cen=np.mean(h.ojo,0); z=lambda q:h._cuero(q,cen,None)
        w=(z(c)>.02)&(D['m_orejas'][f].mean(1)<.1); r,n=h._muestrear(f,w.astype(float)+1e-12,26000,g); r=r[z(r)>g.uniform(.2,.8,len(r))][:15000]; m=len(r)
        a,b,c_,e=(p[f[:,i]] for i in range(4)); x=np.cross(c_-a,e-b); nv=np.zeros_like(p)
        for i in range(4): np.add.at(nv,f[:,i],x)
        nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9; ar=cKDTree(p[:13380]); T=V(0,.024,.768); capa=(.0015+.0065*g.random(m)**1.3)[:,None]; pt=[]
        for w in np.linspace(0,1,11):
            q=r*(1-w)+(T+(r-T)*.06)*w; q[:,0]+=np.sin(r[:,0]*160)*.002*np.sin(w*np.pi)
            for _ in range(3):
                i=ar.query(q)[1]; d=((q-p[i])*nv[i]).sum(1)[:,None]; q=q+nv[i]*np.clip(capa*min(1,w*5+.12)-d,0,.05)
            pt.append(q)
        PA=np.stack(pt,1); A=hebras(PA,.00042)
        ej=curve(np.array(eje),22); k=5200; an=g.uniform(0,2*np.pi,k); ra=np.sqrt(g.random(k)); wr=np.interp(np.linspace(0,1,22),[0,.08,.35,.7,1],[.014,.014,.026,.024,.006])
        Q_=ej[None]+wr[None,:,None]*ra[:,None,None]*(np.cos(an)[:,None,None]*V(1,.0,.0)+np.sin(an)[:,None,None]*V(0,.8,.5))+(.003*np.sin(np.linspace(0,9,22)[None]+an[:,None]*2))[...,None]*V(1,.4,0)
        Q_=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,Q_)
        for i in range(1,22): Q_[:,i]=np.where((Q_[:,i]==0).all(1)[:,None],Q_[:,i-1]+(0,0,-.0004),Q_[:,i])
        B=hebras(Q_,.00042)
        k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7150-.008*u*u+dj*.6-.007*g.random(k)]],1)
        PC=CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w); C=hebras(PC,.00042); v,fa=join([A,B,C]); s.v=v; s.h=h
        tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0); s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono})
        # varillas para la versión de vidrio del flequillo
        u=np.linspace(-1,1,40); c2=np.stack([np.c_[.040*u,-.100+.012*u*u,.757-.004*u*u],np.c_[.052*u,-.136+.026*u*u,.745-.004*u*u],np.c_[.058*u,-.1485+.034*u*u,.722-.004*u*u],np.c_[.061*u,-.1495+.040*u*u,.7110-.008*u*u]],1)
        s.fle=hebras(CubicSpline(np.array([0,.36,.70,1]),c2,axis=1)(w),.0017,8)
    def H(s,p): h=s.h; i=h.hue.index('head'); return (p@h.R[i].T+h.t[i]+h.des)*h.s
class Mujer(Humano):
    def _tapado(s,f,d): return super()._tapado(f,d)&(s.v0[f][:,:,2]<s._alturas()[0]-.13).all(1)
def pizza():
    """Porción en capas: masa, salsa roja, queso marfil; borde curvo tostado en +Y y punta en -Y. Devuelve también colores y normales."""
    h=.0125 if not Q else .02; lo=V(-.66,-.80,-.18); P=grid(lo,V(.66,.66,.34),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44; F_=X.shape
    n=noise3(F_,.055/h,3); n2=noise3(F_,.022/h,4); n3=noise3(F_,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05); al=lambda a,b: np.maximum(a-Z,Z-b)
    masa=-smin(-np.maximum(bor+.007*n,R_-L_),-al(-.005,.070),.03); cor=np.maximum(np.sqrt((R_-L_+.01)**2+((Z-.080)*1.05)**2)-(.080+.014*n3+.008*n),bor-.02); F=smin(masa,cor,.035)
    sal=-smin(-np.maximum(bor-.004-.010*n3,R_-L_+.06),-al(.055,.108+.006*n),.02)
    q=-smin(-np.maximum(bor+.030-.026*n3,R_-L_+.10+.02*n3),-al(.095,.150+.012*n+.006*n2),.03)
    for x,l,rr in((-.96,.13,.74),(-.98,.09,.46),(-.95,.07,.95),(.97,.12,.60),(.96,.09,.88),(0,.07,.05)):
        c=V(math.sin(am*x)*rr,y0+math.cos(am*x)*rr,.125); q=smin(q,cone(P,c,c-V(-.012*np.sign(x),0,l),.030,.022),.035)
    pep=None; cs=[(-.14,.10,.115),(.16,.02,.105),(-.03,-.26,.090),(.10,.27,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.160-.30*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    G=np.minimum(smin(np.minimum(F,sal),q,.008),pep); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,ds,dq,dp=s(F),s(sal),s(q),s(pep); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.56,.29,.11),(len(v),1)); tost=ss(nn+.6*m3+9*(v[:,2]-.10),.2,2.0)[:,None]*ss(r,L_-.16,L_-.05)[:,None]; c=c*(1-.8*tost)+V(.17,.045,.012)*.8*tost
    c=np.where((ds<dm-.002)[:,None],V(.50,.020,.008)*(1+.2*np.clip(m2,-1,1)[:,None]),c); qk=ss(np.minimum(dm,ds)-dq,-.003,.005)[:,None]; qc=V(.84,.64,.36)*(1+.07*nn[:,None]); tz=ss(m3+.5*m2,1.1,1.9)[:,None]; qc=qc*(1-.5*tz)+V(.58,.24,.06)*.5*tz; c=c*(1-qk)+qc*qk
    rd=np.min([np.hypot(v[:,0]-x,v[:,1]-y)/r_ for x,y,r_ in cs],0); c=np.where((dp<np.minimum(np.minimum(dq,dm),ds)-.002)[:,None],V(.42,.026,.014)*(1-.45*ss(rd,.75,1.)[:,None])*(1+.25*np.clip(m2,-1,1.5)[:,None]),c)
    c=np.clip(c,0,1); g=np.stack([samp(q_,v,lo,h) for q_ in np.gradient(G,h)],-1); g/=np.linalg.norm(g,axis=1)[:,None]+1e-9
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.10),bump=((60,.16,'n'),(22,.12,'n')),rough=.24,coat=.75),attrs={'Col':c}),v,c,g

# ---------- cristal
def nodo(N,L,tipo,ent={},**pr):
    n=N.new(tipo)
    for k,x in pr.items(): setattr(n,k,x)
    for k,x in ent.items():
        if hasattr(x,'node'): L.new(x,n.inputs[k])
        else: n.inputs[k].default_value=x
    return n
def atr(N,L,n,s='Fac'): return nodo(N,L,'ShaderNodeAttribute',attribute_name=n).outputs[s]
def vidrio(N,L,borde=(1,.50,.30),fu=.9,po=2.2,al=.02,mx=.8,tin=(1,.97,.95),extra=None,gl=1.,arc=0):
    """Cristal barato: casi invisible de frente, borde cálido y brillo de verdad. arc = luz y sombra de rostro iluminado, para que se reconozca la cara."""
    M=lambda *a: nodo_mat(N,L,*a); lw=nodo(N,L,'ShaderNodeLayerWeight',{0:.42}); a=M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],po),mx),al)
    if arc:
        ge=nodo(N,L,'ShaderNodeNewGeometry'); d=nodo(N,L,'ShaderNodeVectorMath',{0:ge.outputs['Normal'],1:(.30,-.72,.62)},operation='DOT_PRODUCT').outputs['Value']; s=nodo(N,L,'ShaderNodeMapRange',{0:d,1:.30,2:1.},interpolation_type='SMOOTHSTEP').outputs[0]
        a=M('MINIMUM',M('ADD',a,M('MULTIPLY',M('MULTIPLY',s,M('SUBTRACT',1.,ge.outputs['Backfacing'])),arc)),1.)
    if extra is not None: a=M('MULTIPLY',a,extra)
    tr=nodo(N,L,'ShaderNodeBsdfTransparent',{0:(*tin,1)}); em=nodo(N,L,'ShaderNodeEmission',{0:(*borde,1),1:fu}); g=nodo(N,L,'ShaderNodeBsdfGlossy',{'Roughness':.10,'Color':(1,.9,.82,1)})
    x=nodo(N,L,'ShaderNodeMixShader',{0:a,1:tr.outputs[0],2:em.outputs[0]}); b=M('MULTIPLY',nodo(N,L,'ShaderNodeFresnel',{0:1.30}).outputs[0],gl)
    if extra is not None: b=M('MULTIPLY',b,extra)
    return nodo(N,L,'ShaderNodeMixShader',{0:b,1:x.outputs[0],2:g.outputs[0]}).outputs[0]
def matnodos(nombre,fn):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; T=m.node_tree; T.nodes.clear(); O=T.nodes.new('ShaderNodeOutputMaterial'); T.links.new(fn(T.nodes,T.links),O.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def valor(N,L,n,x=0.):
    v=nodo(N,L,'ShaderNodeValue'); v.name=n; v.outputs[0].default_value=x; return v.outputs[0]
def plano(n,c,k=1.): return matnodos(n,lambda N,L: nodo(N,L,'ShaderNodeEmission',{0:(*c,1),1:k}).outputs[0])
def luzcorre(nombre,color,fuerza,fino=.05,ondas=0,suave=1.0):
    """Hilo que se enciende hasta donde dist < T; con ondas, sigue pasando señal."""
    def fn(N,L):
        M=lambda *a: nodo_mat(N,L,*a); d=atr(N,L,'dist'); T=valor(N,L,'T'); W=valor(N,L,'W'); K=valor(N,L,'K',1.)
        a=M('SUBTRACT',T,d); on=nodo(N,L,'ShaderNodeMapRange',{0:a,1:0.,2:fino},interpolation_type='SMOOTHSTEP').outputs[0]; cab=M('POWER',2.718,M('MULTIPLY',M('MAXIMUM',a,0.),-1/(fino*3))); st=M('ADD',fuerza,M('MULTIPLY',cab,fuerza*1.5))
        if ondas: st=M('MULTIPLY',st,M('ADD',.65,M('MULTIPLY',M('POWER',M('ADD',.5,M('MULTIPLY',M('SINE',M('SUBTRACT',M('MULTIPLY',d,ondas),W)),.5)),4),1.6)))
        lw=nodo(N,L,'ShaderNodeLayerWeight',{0:.5}); al=M('MULTIPLY',M('MULTIPLY',on,K),M('POWER',M('SUBTRACT',1,lw.outputs['Facing']),suave)); e=nodo(N,L,'ShaderNodeEmission',{0:(*color,1),1:st}); return nodo(N,L,'ShaderNodeMixShader',{0:al,1:nodo(N,L,'ShaderNodeBsdfTransparent').outputs[0],2:e.outputs[0]}).outputs[0]
    return matnodos(nombre,fn)
def pon(o,**k):
    for n,x in k.items(): o.data.materials[0].node_tree.nodes[n].outputs[0].default_value=float(x)
def largo(c): return np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
def esfera(a0,a1,nr=60,na=120,r=1.0):
    """Casquete alrededor de -Y (delante) entre los ángulos a0 y a1, en grados."""
    A,B=np.meshgrid(np.radians(np.linspace(a0,a1,nr)),np.arange(na)*2*np.pi/na,indexing='ij'); v=np.stack([np.sin(A)*np.cos(B),-np.cos(A),np.sin(A)*np.sin(B)],-1).reshape(-1,3)*r
    i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k=(j+1)%na; return v,np.stack([i*na+j,(i+1)*na+j,(i+1)*na+k,i*na+k],-1).reshape(-1,4),np.degrees(A).ravel()
YL=-.55                                                    # centro de la lente, justo detrás del iris
GD=math.radians(21)                                     # cuánto se desvía el nervio hacia la nariz
DISCO=V(-math.sin(GD),math.cos(GD),0)                      # ojo izquierdo: la nariz queda hacia -X
def globo():
    """Ojo de radio 1 mirando a -Y. El valor OP va de 1 (blanco real) a 0 (cristal que conserva su contorno y un aro blanco junto al iris)."""
    O={}; g=np.random.default_rng(5); v,f,an=esfera(31.5,180,90,160)
    def esc(N,L):
        M=lambda *a: nodo_mat(N,L,*a); a=M('MAXIMUM',atr(N,L,'alfa'),valor(N,L,'OP',1.)); c=atr(N,L,'Col','Color'); P=nodo(N,L,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.16,'Coat Weight':.8,'Emission Color':c,'Emission Strength':.22})
        return nodo(N,L,'ShaderNodeMixShader',{0:a,1:vidrio(N,L,borde=(1,.86,.72),fu=1.25,po=2.6,al=.0,mx=.95,gl=.6,extra=atr(N,L,'vent')),2:P.outputs[0]}).outputs[0]
    n=np.sin(v[:,0]*31+4*np.sin(v[:,2]*9))*np.sin(v[:,2]*27+3*np.sin(v[:,0]*11)); ven=np.exp(-(n/.05)**2)*ss(an,40,56)*.22; lim=1-ss(an,31.5,35); col=V(.80,.75,.68)*(1-ven[:,None])+ven[:,None]*V(.55,.08,.05); col=col*(1-.75*lim[:,None])+.75*lim[:,None]*V(.10,.04,.02)
    O['esclera']=mesh('esclera',v,f,matnodos('esclera',esc),attrs={'Col':col,'alfa':.92*(1-ss(an,34,41)),'vent':np.ones(len(v))})
    # retina: por dentro tapiz rojizo, por fuera cristal
    v,f,an=esfera(74,180,70,140,.955); dd=np.linalg.norm(v/.955-DISCO,axis=1); n=noise3((70,140),(3,5),3).ravel()
    col=V(.22,.016,.006)*(1+.10*n[:,None]); k=(1-ss(dd,.095,.125))[:,None]; col=col*(1-k)+k*V(.50,.17,.07)
    def ret(N,L):
        M=lambda *a: nodo_mat(N,L,*a); c=atr(N,L,'Col','Color'); P=nodo(N,L,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.5,'Coat Weight':.1}); e=nodo(N,L,'ShaderNodeEmission',{0:c,1:valor(N,L,'LUZ')}); s=nodo(N,L,'ShaderNodeAddShader',{0:P.outputs[0],1:e.outputs[0]}).outputs[0]
        s=nodo(N,L,'ShaderNodeMixShader',{0:atr(N,L,'alfa'),1:nodo(N,L,'ShaderNodeBsdfTransparent').outputs[0],2:s}).outputs[0]; bf=nodo(N,L,'ShaderNodeNewGeometry').outputs['Backfacing']
        return nodo(N,L,'ShaderNodeMixShader',{0:bf,1:nodo(N,L,'ShaderNodeBsdfTransparent').outputs[0],2:s}).outputs[0]
    O['retina']=mesh('retina',v,f,matnodos('retina',ret),attrs={'Col':col,'alfa':.90*ss(an,74,96)}); vs=[]
    for a0,cu,le,gr in ((60,-.05,.8,.0075),(118,.05,.8,.0075),(-60,.05,.55,.0065),(-120,-.05,.8,.0070),(172,.02,.5,.0045),(90,.01,.45,.0040)):      # vasos finos que nacen en el disco
        p=DISCO.copy(); pt=[p]; ang=math.radians(a0)
        for q in range(int(26*le)):
            ang+=cu+g.normal(0,.07); u=V(1,0,0)-p*p[0]; u/=np.linalg.norm(u); w=np.cross(p,u); w*=np.sign(w[2]); p=p+(u*math.cos(ang)+w*math.sin(ang))*.045; p/=np.linalg.norm(p); pt.append(p)
        vs.append(tube(curve(np.array(pt),50)*.948,np.linspace(gr,.0015,50),6))
    O['vasos']=mesh('vasos',*join(vs),mat('vaso',(.24,.012,.006),rough=.5))
    # iris marrón en anillo; el hueco del centro es la pupila
    nr,na=(70,720) if not Q else (50,400); T,A=np.meshgrid(np.linspace(0,1,nr),np.arange(na)*2*np.pi/na,indexing='ij'); fib=noise3((nr,na),(7,1.0),3)+.8*noise3((nr,na),(8,2.6),4); fib/=fib.std(); col_=np.exp(-((T-.30-.03*np.sin(A*9))/.06)**2)
    k=np.clip(.5+.28*fib,0,1)[...,None]; C=V(.050,.016,.006)*(1-k)+k*V(.34,.120,.036); C=C*(1+.6*col_[...,None])*(1-.8*ss(T,.86,1.0))[...,None]*(ss(T,-.02,.07))[...,None]; H=.012*fib*T*(1-T)*4+.022*col_
    def pos(rp): r=rp+(.530-rp)*T; return np.stack([r*np.cos(A),-(.805+H+.03*(1-T)),r*np.sin(A)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k2=(j+1)%na; O['iris']=mesh('iris',pos(.17),np.stack([i*na+j,i*na+k2,(i+1)*na+k2,(i+1)*na+j],-1).reshape(-1,4),mat('iris',attr='Col',rough=.4,coat=.3,emit=lambda N,L,c:(.55,atr(N,L,'Col','Color'))),attrs={'Col':C.reshape(-1,3)})
    # el fondo negro que se ve por el agujero de la pupila
    an_=np.linspace(0,2*np.pi,65)[:-1]; O['negro']=mesh('negro',np.c_[.34*np.cos(an_),0*an_-.77,.34*np.sin(an_)],[list(range(64))],matnodos('negro',lambda N,L: nodo(N,L,'ShaderNodeMixShader',{0:valor(N,L,'K',1.),1:nodo(N,L,'ShaderNodeBsdfTransparent').outputs[0],2:nodo(N,L,'ShaderNodeEmission',{0:(.004,.001,.001,1)}).outputs[0]}).outputs[0]),smooth=False)
    # córnea abombada y lente con forma de lenteja
    vc,fc,_=esfera(0,44,30,96); r=np.hypot(vc[:,0],vc[:,2]); r=r/r.max()*.535; vc=np.stack([vc[:,0]/np.hypot(vc[:,0],vc[:,2]).clip(1e-6)*r,-(.845+.255*np.sqrt(np.clip(1-(r/.60)**2,0,1))-.255*math.sqrt(1-(.535/.60)**2)),vc[:,2]/np.hypot(vc[:,0],vc[:,2]).clip(1e-6)*r],-1)
    O['cornea']=mesh('cornea',vc,fc,matnodos('cornea',lambda N,L: vidrio(N,L,borde=(1,.93,.86),fu=1.1,po=3.0,al=.0,mx=.8,tin=(1,1,1),gl=.9)))
    vl,fl=ico(4); O['lente']=mesh('lente',np.c_[.44*vl[:,0],np.sign(vl[:,1])*.20*np.abs(vl[:,1])**1.45+YL,.44*vl[:,2]],fl,matnodos('lente',lambda N,L: vidrio(N,L,borde=(1,.90,.76),fu=1.5,po=1.25,al=.12,mx=1.,tin=(1,.97,.93),gl=1.)))       # canto fino, caras abombadas
    return O,pos
def proyeccion(xy,prof,nl,c,cen,med,e,aW):
    """Imagen de la porción girada 180° (del revés) y pegada a la retina curva. xy = la porción tal como la ve la cámara; aW(X,Y) lleva cada punto de pantalla al fondo del ojo."""
    q=-xy*med; n=230 if not Q else 130; ij=((q+e)/(2*e)*(n-1)).round().astype(int); ok=(nl>0)&(ij>=0).all(1)&(ij<n).all(1); o=np.argsort(prof[ok]); ij=ij[ok][o]; col=1.25*c[ok][o]**1.35*(.55+.65*np.clip(nl,0,1)[ok][o])[:,None]
    im=np.zeros((n,n,3)); a=np.zeros((n,n)); im[ij[:,0],ij[:,1]]=col; a[ij[:,0],ij[:,1]]=1; s=1.0; w_=gaussian_filter(a,s); im=np.stack([gaussian_filter(im[...,k],s) for k in range(3)],-1)/(w_[...,None]+1e-4); al=ss(w_,.15,.5)
    X,Y=np.meshgrid(np.linspace(-e,e,n),np.linspace(-e,e,n),indexing='ij'); i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing='ij'); bri=np.clip(gaussian_filter(al,n/16)*1.3,0,1)*ss(np.hypot(X,Y),e,e*.70)*.55
    A=al+(1-al)*bri; C=(im*al[...,None]+V(1,.62,.32)*((1-al)*bri)[...,None])/(A[...,None]+1e-6)
    def fn(N,L): return nodo(N,L,'ShaderNodeMixShader',{0:nodo_mat(N,L,'MULTIPLY',atr(N,L,'alfa'),valor(N,L,'K')),1:nodo(N,L,'ShaderNodeBsdfTransparent').outputs[0],2:nodo(N,L,'ShaderNodeEmission',{0:atr(N,L,'Col','Color'),1:1.35}).outputs[0]}).outputs[0]
    return mesh('imagen',aW(X+cen[0],Y+cen[1]).reshape(-1,3),np.stack([i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1],-1).reshape(-1,4),matnodos('imagen',fn),attrs={'Col':C.reshape(-1,3),'alfa':A.ravel()})
def miniatura(h,punto):
    """Medallón fijo: perfil de la cabeza con coleta dentro de un círculo y un punto encendido. Medidas en metros, centro del círculo en el origen."""
    from scipy.ndimage import binary_closing,binary_fill_holes
    from skimage.measure import find_contours
    c0=V(.022,.035); fp=h_d()['f_piel'].astype(int); p=h.v0-h.cab[h.hue.index('head')]; q=p[fp]; q=q[(q[:,:,2]>-.115).all(1)]; im=np.zeros((260,260)); k=700
    for a in np.linspace(0,1,7):
        for b in np.linspace(0,1,7): s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip((s[:,1]+.16)*k,0,259).astype(int),np.clip((s[:,2]+.15)*k,0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=12)|(im>0)).astype(float); yy,zz=np.meshgrid(np.arange(260)/k-.16,np.arange(260)/k-.15,indexing='ij')
    for (y,z),r in zip(curve([(.075,.115),(.098,.145),(.128,.130),(.140,.085),(.137,.02),(.125,-.035)],60),.018*np.sin(np.linspace(.6,2.95,60))**.6+.002): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.6),.5),key=len)[::3]/k-V(.16,.15)-c0; c=c[:-1] if np.allclose(c[0],c[-1]) else c; n=len(c); an=np.linspace(0,2*np.pi,61); R_=.178; O=[]
    O.append(mesh('mini_f',np.c_[R_*np.cos(an[:-1]),R_*np.sin(an[:-1]),0*an[:-1]-.004],[list(range(60))],plano('mf',(.075,.008,.006)))); O.append(mesh('mini_a',*tube(np.c_[R_*np.cos(an),R_*np.sin(an),0*an],.0055,8),plano('ma',(1,.62,.42),.9)))
    O.append(mesh('mini_p',np.c_[c,0*c[:,0]],[list(range(n))],plano('mp',(.42,.085,.045),.9),smooth=False)); O.append(mesh('mini_c',*tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.0034,6),plano('mc',(1,.84,.68),1.)))
    v,f=ico(3); O.append(mesh('mini_pt',v*[.017,.017,.006]+[*(V(*punto)-c0),.008],f,plano('mt',(1,.88,.62),4.)))
    for o in O: o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False
    return O
def fija(objs,K,d,x,y,al,lente):
    """Coloca el medallón a distancia d de la cámara K: x,y en fracción de media pantalla, al = alto."""
    hy=.5*K.data.sensor_height/lente*d; hx=hy*9/16; s=al*2*hy/.37
    for o in objs: o.parent=K; o.matrix_parent_inverse=Matrix(); o.location=(x*hx,y*hy,-d); o.scale=(s,)*3

LEN=60
def dirs(az,el):
    """Ejes de una cámara que mira al ojo desde el acimut az (0 = de frente, 90 = perfil) y la altura el: hacia la cámara, derecha, arriba."""
    a,e=math.radians(az),math.radians(el); cam_=V(math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)); de=V(math.cos(a),math.sin(a),0); return cam_,de,np.cross(cam_,de)
def construir():
    s=reset(**R); world((.14,.015,.010),.6); s.cycles.transparent_max_bounces=28
    h=Mujer(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); q=[a for a in h.mpelo.node_tree.nodes if a.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28
    pe=Coleta(h); H0=h.cab[h.hue.index('head')]
    # --- la piel se vuelve cristal por debajo de un frente que baja
    pm=bpy.data.objects['piel'].data.materials[0]; T=pm.node_tree; N,L=T.nodes,T.links; out=next(n for n in N if n.type=='OUTPUT_MATERIAL'); antes=out.inputs[0].links[0].from_socket; M=lambda *a: nodo_mat(N,L,*a)
    p0=atr(N,L,'pos0','Vector'); z=nodo(N,L,'ShaderNodeSeparateXYZ',{0:p0}).outputs[2]; nz=nodo(N,L,'ShaderNodeTexNoise',{'Vector':p0,'Scale':38.}).outputs[0]
    d=M('SUBTRACT',M('ADD',z,M('MULTIPLY',nz,.022)),valor(N,L,'FR')); cue=nodo(N,L,'ShaderNodeMapRange',{0:z,1:H0[2]-.70,2:H0[2]-.60},interpolation_type='SMOOTHSTEP').outputs[0]; k=M('MULTIPLY',nodo(N,L,'ShaderNodeMapRange',{0:d,1:0.,2:.010},interpolation_type='SMOOTHSTEP').outputs[0],cue); fu=atr(N,L,'fuera'); vi=vidrio(N,L,extra=fu,al=.01,po=2.6,mx=.70,borde=(1,.42,.22),fu=.85,gl=.25,arc=.05)
    x=nodo(N,L,'ShaderNodeMixShader',{0:k,1:antes,2:vi}).outputs[0]; on=M('POWER',2.718,M('MULTIPLY',M('POWER',M('MULTIPLY',d,170.),2),-1.)); em=nodo(N,L,'ShaderNodeEmission',{0:(1,.62,.36,1),1:M('MULTIPLY',M('MULTIPLY',on,fu),valor(N,L,'ON'))}); L.new(nodo(N,L,'ShaderNodeAddShader',{0:x,1:em.outputs[0]}).outputs[0],out.inputs[0])
    fle=mesh('flequillo_v',*pe.fle,matnodos('fv',lambda N,L: vidrio(N,L,borde=(1,.46,.26),fu=.8,po=1.6,al=.05,mx=.60,tin=(1,.90,.84),gl=.5))); fle.visible_shadow=False
    for n in ('dientes_a','dientes_b','lengua'): bpy.data.objects[n].hide_render=True
    pose=dict(POSES['de_pie']); h.poner(pose,{}); ih=h.hue.index('head'); OJ=lambda e:(h.R[ih]@e+h.t[ih]+h.des)*S; RO=h.ro*S; c,c2=OJ(h.ojo[0]),OJ(h.ojo[1])
    if c[0]<c2[0]: c,c2=c2,c
    eje=lambda p: V(0,-math.cos(math.radians(p)),-math.sin(math.radians(p))); gir=lambda a: Vector(a).to_track_quat('-Y','Z'); ax=eje(38); G=np.array(gir(ax).to_matrix()); W=lambda p: c+G@(np.array(p,float)*RO)
    O,pos=globo()
    for o in O.values(): o.matrix_world=Matrix.LocRotScale(Vector(c),Matrix(G.tolist()).to_quaternion(),Vector((RO,)*3)); o.visible_shadow=False
    # --- la porción de verdad, fuera y delante del ojo: la punta mira a la pupila y el queso se ve entero desde la cámara
    AZ1,EL1=56,6; CA,DE,AR=dirs(AZ1,EL1); ES=.34; DP=2.35; piz,pv,pc,pn=pizza(); piz.scale=(ES,)*3
    ny=-(ax-CA*(ax@CA)); ny=ny/np.linalg.norm(ny); zz=CA*.90+AR*.44; zz/=np.linalg.norm(zz); yy=-(ny-zz*(ny@zz)); yy/=np.linalg.norm(yy); MG=np.stack([np.cross(yy,zz),yy,zz],1); PZ=c+ax*RO*DP; piz.rotation_euler=Matrix(MG.tolist()).to_euler(); piz.location=PZ
    # --- la imagen: la misma porción, girada 180° y adherida al fondo curvo
    w=(pv*ES)@MG.T; xy=np.stack([w@DE,w@AR],1)/RO; IC=V(.62,.22); med=.54/np.ptp(xy@V(ny@DE,ny@AR)/np.hypot(ny@DE,ny@AR)); aW=lambda X,Y: c+RO*(DE*X[...,None]+AR*Y[...,None]-CA*np.sqrt(np.clip(.935**2-X**2-Y**2,.02,None))[...,None])
    im=proyeccion(xy,w@CA,(pn@MG.T)@CA,pc,IC,med,.34,aW); fin=lambda p:aW(np.array(IC[0]-((MG@V(*p)*ES)@DE)/RO*med),np.array(IC[1]-((MG@V(*p)*ES)@AR)/RO*med))
    # --- nervio: un solo cordón que sale del disco, desplazado hacia la nariz, y se va hacia atrás
    dW=G@DISCO; ner=curve([W(DISCO*.96),W(DISCO*1.45),c+RO*(dW*1.72+V(0,.20,.16)),c+RO*(dW*1.9+V(-.05,.85,.50)),c+RO*(dW*1.9+V(-.25,2.6,1.1)),c+RO*(dW*1.9+V(-.7,6,1.6))],90)
    v,f=tube(ner,np.interp(np.linspace(0,1,90),[0,.05,.12,1],[.13,.155,.165,.165])*RO,28); mesh('nervio',v,f,matnodos('nervio',lambda N,L: vidrio(N,L,borde=(1,.40,.22),fu=.95,po=1.5,al=.12,mx=.75,tin=(1,.86,.78),gl=.3))).visible_shadow=False
    # fibras de la retina: nacen en la imagen, recorren la pared curva, convergen en el disco y ya juntas siguen por dentro del cordón
    fib=[]; ha=[]; df=[]; dha=[]; nf=9
    for k in range(nf):
        an=math.radians(118+72*(2*k/(nf-1)-1)); ic=G.T@((aW(np.array(IC[0]+.19*math.cos(an)),np.array(IC[1]+.19*math.sin(an)))-c)/RO); ic/=np.linalg.norm(ic); la=np.cross(ic,DISCO); arc_=[]
        for a in np.linspace(0,1,16): q=ic*(1-a)+DISCO*a+la*.10*(2*k/(nf-1)-1)*math.sin(np.pi*a); arc_.append(W(q/np.linalg.norm(q)*.925))
        co=curve(np.concatenate([np.array(arc_)[:-1],ner[2::6]]),240); d_=largo(co); i0=int(np.argmin(np.linalg.norm(co-W(DISCO*.96),axis=1))); d_=d_-d_[i0]+.22; fi=2*np.pi*k/nf; sep=ss(d_,.20,.36)*.013; co=co+sep[:,None]*(math.cos(fi)*AR+math.sin(fi)*CA)
        v,f=tube(co,np.interp(d_,[0,.2,.36,9],[.0028,.0045,.0085,.0085]),7); fib.append((v,f)); df.append(np.repeat(d_,7))
        if k==0: cam_h=co[i0-6:]; dh=d_[i0-6:]
    v,f=join(fib); hilo=mesh('hilo',v,f,luzcorre('hilo',MARFIL,3.0,.06,16,.35),attrs={'dist':np.concatenate(df)})
    v,f=tube(cam_h,np.interp(dh,[dh[0],.3,.45,dh[-1]],[.004,.024,.034,.036]),14); halo=mesh('hilo2',v,f,luzcorre('hilo2',(1,.70,.44),.5,.06,16,2.2),attrs={'dist':np.repeat(dh,14)})
    # la pared se vuelve transparente donde tapa el arranque del nervio, para que se vea que hilo y cordón son uno
    nw=np.c_[(ner-c)@DE,(ner-c)@AR]/RO
    for nom,atn,mi in (('retina','alfa',.12),('esclera','vent',.10)):
        me=O[nom].data; rv=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',rv); rw=rv.reshape(-1,3)@G.T; dn=cKDTree(nw).query(np.c_[rw@DE,rw@AR])[0]
        al_=np.zeros(len(me.vertices),np.float32); me.attributes[atn].data.foreach_get('value',al_); me.attributes[atn].data.foreach_set('value',(al_*(mi+(1-mi)*ss(dn,.13,.24))).astype(np.float32))
    # la cara de cristal se aclara donde sus curvas parecían otra bola junto al globo
    me=bpy.data.objects['piel'].data; rv=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',rv); rw=(rv.reshape(-1,3)-c)/RO; sx,sy=rw@DE,rw@AR
    al_=np.zeros(len(me.vertices),np.float32); me.attributes['fuera'].data.foreach_get('value',al_); me.attributes['fuera'].data.foreach_set('value',(al_*ss(np.hypot(sx+1.9,sy-.1),1.4,1.9)*ss(np.hypot(sx+.4,sy+1.4),1.0,1.4)).astype(np.float32))
    # --- la luz: tres rayos finos que se cruzan en la lente (la punta va a la punta, el borde al borde) dentro de un haz suave
    parts=[]; dist=[]
    for p in ((0,-.72,.13),(-.46,.24,.10),(.46,.24,.10)):
        a=PZ+MG@V(*p)*ES; b=W((0,YL,0)); e=fin(p); u=(b-a)/np.linalg.norm(b-a); pp=np.concatenate([np.linspace(a,b,50)[:-1],np.linspace(b,e,40)]); L_=largo(pp); parts.append(tube(pp,.0042,8)); dist.append(np.repeat(L_-L_[49],8))
    v,f=join(parts); rayo=mesh('rayo',v,f,luzcorre('rayo',MARFIL,1.5,.10,0,.6),attrs={'dist':np.concatenate(dist)})
    a,b,e=PZ+MG@V(0,-.05,.16)*ES,W((0,YL,0)),aW(np.array(IC[0]),np.array(IC[1])); pp=np.concatenate([np.linspace(a,b,50)[:-1],np.linspace(b,e,40)]); L_=largo(pp); L_=L_-L_[49]; v,f=tube(pp,np.interp(L_,[L_[0],-.62*RO,-.33*RO,0,L_[-1]*.97,L_[-1]],[.62*RO,.24*RO,.20*RO,.045*RO,.20*RO,.21*RO]),28); haz=mesh('haz',v,f,luzcorre('haz',(1,.78,.52),.62,.12,0,1.5),attrs={'dist':np.repeat(L_,28)}); D0,D1=float(L_[0]),float(L_[-1])
    for o in (rayo,haz,hilo,halo,im): o.visible_shadow=False; o.visible_glossy=False
    # --- fondo tomate oscuro con un halo cálido suave detrás del ojo
    def fon(N,L):
        co=nodo(N,L,'ShaderNodeTexCoord').outputs['Object']; le=nodo(N,L,'ShaderNodeVectorMath',{0:co},operation='LENGTH').outputs['Value']; k=nodo(N,L,'ShaderNodeMapRange',{0:le,1:0.,2:9.},interpolation_type='SMOOTHSTEP').outputs[0]; x=nodo(N,L,'ShaderNodeMix',data_type='RGBA'); L.new(k,x.inputs[0]); x.inputs[6].default_value=(.34,.022,.010,1); x.inputs[7].default_value=(.080,.006,.004,1); return nodo(N,L,'ShaderNodeEmission',{0:x.outputs[2]}).outputs[0]
    q=mesh('pared',[(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[(0,1,2,3)],matnodos('pared',fon),False); q.location=c-CA*22+DE*1.5; q.rotation_mode='QUATERNION'; q.rotation_quaternion=Vector(CA).to_track_quat('Z','Y')
    # luces (el cristal vive de los contraluces)
    area((12,-17,10),(0,-3,0),5,5200,(1,.82,.62)); area((-10,-10,8),(0,-5,-1.5),4,3600,(1,.55,.34)); area((-8,9,6),(0,1,.8),4,3800,(1,.44,.28)); area((18,-3,.5),(0,-3,-.8),10,2200,(1,.80,.66)); area(tuple(PZ+CA*3+AR*2.5),tuple(PZ),1.6,130,(1,.86,.68))
    mini=miniatura(h,(-.066,.040)); vp=h.vpelo.copy(); n0=(2*330+2*270)*15; cen=vp.reshape(-1,3,3).mean(1).repeat(3,0); vz=cen[:,2]-H0[2]; cc_=pe.v.reshape(-1,3,3).mean(1).repeat(3,0); cz=cc_[:,2]-H0[2]; rf=pe.fle[0].reshape(-1,8,3).mean(1).repeat(8,0)
    CK=PchipInterpolator([0,.16,.62,.95,1.5],np.array([(60,1,2.05,-.42,-.10),(59,2,2.05,-.42,-.12),(AZ1+3,EL1-1,2.85,-.38,-.36),(AZ1,EL1,2.70,-.34,-.38),(AZ1-3,EL1+1,2.45,-.22,-.30)])); est={'E':None,'F':None}      # acimut, altura, distancia, encuadre
    def mover(t,u,toma):
        fr=.125-.215*float(ss(t,.12,.52)); N=pm.node_tree.nodes; N['FR'].outputs[0].default_value=H0[2]+fr; N['ON'].outputs[0].default_value=1.3*float(ss(t,.10,.18)*(1-ss(t,.42,.52)))
        N['FR'].outputs[0].default_value-=.6*float(ss(t,.42,.60)); bpy.data.objects['camiseta'].hide_render=bpy.data.objects['pantalon'].hide_render=t>.42          # ya nada queda opaco debajo
        a_=eje(6+32*float(ss(t,.10,.34))); q=gir(a_); PZt=c+a_*RO*DP+(ax*.9-AR*.35)*RO*1.3*(1-float(ss(t,-.10,.32))); piz.location=PZt          # el ojo baja la mirada hacia la porción que se acerca
        for o in O.values(): o.matrix_world=Matrix.LocRotScale(Vector(c),q,Vector((RO,)*3))
        k=np.clip((fr-vz)/.006,0,1); k[:n0]=1-float(ss(t,.34,.48)); h.vpelo=cen+(vp-cen)*k[:,None]; h.poner(pose,{'mouth-compression':.3,'eye-left-opened-up':.55,'eye-right-opened-up':.55},mirada=tuple(c+a_*4))
        for o in h.ojos: o.hide_render=bool(np.linalg.norm(np.array(o.data.vertices[0].co)-c)<2*RO or t>.34)
        for o in bpy.data.objects:                                                                       # el otro globo de cristal, detrás, confundía
            if o.name.startswith('ojo') and t>.34: o.hide_render=True
        k=np.clip((fr-cz)/.006,0,1); setv(pe.o,pe.H(cc_+(pe.v-cc_)*k[:,None])); k=1-np.clip((fr-(rf[:,2]-H0[2]))/.006,0,1); setv(fle,pe.H(rf+(pe.fle[0]-rf)*k[:,None]))
        rp=.17+.12*ss(t,.40,.52)-.02*ss(t,.56,.76); O['iris'].data.vertices.foreach_set('co',pos(rp).astype(np.float32).ravel()); O['iris'].data.update()
        op=1-float(ss(t,.36,.52)); pon(O['esclera'],OP=op); pon(O['negro'],K=.88+.12*op); pon(O['retina'],LUZ=.30+.35*float(ss(t,.58,.68)))
        T=D0+(D1*1.1-D0)*float(np.clip((t-.30)/.30,0,1)); pon(rayo,T=T); pon(haz,T=min(T,D1*.66),K=.30); pon(im,K=ss(t,.56,.66)); Th=dh[-1]*1.05*np.clip((t-.66)/.42,0,1)**1.2; [pon(o,T=Th,W=(t-.6)*30) for o in (hilo,halo)]
        # cámara propia: cuelga de un vacío que deshace el recorrido recto y pone el nuestro
        K=bpy.context.scene.camera
        if K is None: return
        if est['E'] is None or K.parent is None:
            est['E']=bpy.data.objects.new('E',None); est['F']=bpy.data.objects.new('F',None); [bpy.context.scene.collection.objects.link(est[a]) for a in 'EF']; est['E'].rotation_mode='QUATERNION'; K.parent=est['E']; K.matrix_parent_inverse=Matrix(); K.data.dof.focus_object=est['F']
        az,el,d,mx,my=CK(t); ca,de,ar=dirs(az,el); m=c+RO*(de*mx+ar*my); p=Vector(m+ca*d); m=Vector(m); est['F'].location=Vector(c+ca*RO*.6); quat=lambda a,b:(b-a).to_track_quat('-Z','Y'); A=Matrix.LocRotScale(p,quat(p,m),None); B=Matrix.LocRotScale(Vector((0,-10,0)),quat(Vector((0,-10,0)),Vector((0,0,0))),None); est['E'].matrix_world=A@B.inverted()
        fija(mini,K,.35*d,-.66,.80,.145,LEN)
    return mover,{'t1':vista((0,-10,0),(0,0,0),lente=LEN,f=16)}
