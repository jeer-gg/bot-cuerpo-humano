from lib import *
from humano import *
import humano
# Escenario rojo tomate, frontal y simétrico: la campana de vidrio cae sobre la porción y encierra el vapor.
# Ella mira y espera; la mandíbula se le vuelve de cristal y solo asoma una gotita turquesa.
S=9.; GOLPE=.74; YP=-3.4; ALTO=.66; RAD=.92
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
def emision(N,c,k=1.):
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); e.inputs[1].default_value=k; return e.outputs[0]
def vidrio(N,L,borde=(1,.90,.84),fz=.7,op=.6,pot=3.,ref=.5,rug=.04):
    """Vidrio: deja ver lo de atrás, refleja las luces con nitidez y enciende el borde."""
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=nodo_mat(N,L,'POWER',lw.outputs['Facing'],pot)
    t=N.new('ShaderNodeBsdfTransparent'); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rug
    a=mezcla(N,L,nodo_mat(N,L,'MULTIPLY',f,op),t.outputs[0],emision(N,borde,fz)); return mezcla(N,L,nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'ADD',.12,f),ref),a,g.outputs[0])
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def giro(pr,n=96):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)

# --- pelo recogido en coleta, con flequillo (en metros, postura de reposo)
def hebras(P,gro):
    m,k=P.shape[:2]; T=np.gradient(P,axis=1); T/=np.linalg.norm(T,axis=2)[...,None]+1e-9; s=np.cross(T,[.3,.9,.2]); s/=np.linalg.norm(s,axis=2)[...,None]+1e-9; o=np.cross(T,s); a=np.arange(3)*2*np.pi/3
    g=(gro*np.r_[np.ones(k-2),.8,.25])[None,:,None,None]; v=P[:,:,None]+g*(np.cos(a)[None,None,:,None]*s[:,:,None]+np.sin(a)[None,None,:,None]*o[:,:,None])
    b=(np.arange(m)[:,None,None]*k+np.arange(k-1)[None,:,None])*3; j=np.arange(3)[None,None]; return v.reshape(-1,3),np.stack([b+j,b+(j+1)%3,b+3+(j+1)%3,b+3+j],-1).reshape(-1,4)
class Coleta:
    def __init__(s,h,color=(.105,.026,.010),lado=1):
        g=np.random.default_rng(11); D=humano._datos(); f=D['f_piel'].astype(int); p=h.v0; c=p[f].mean(1); cen=np.mean(h.ojo,0); z=lambda q:h._cuero(q,cen,None)
        w=(z(c)>.02)&(D['m_orejas'][f].mean(1)<.1); r,n=h._muestrear(f,w.astype(float)+1e-12,26000,g); r=r[z(r)>g.uniform(.2,.8,len(r))][:15000]; m=len(r)
        a,b,c_,e=(p[f[:,i]] for i in range(4)); x=np.cross(c_-a,e-b); nv=np.zeros_like(p)
        for i in range(4): np.add.at(nv,f[:,i],x)
        nv/=np.linalg.norm(nv,axis=1)[:,None]+1e-9; ar=cKDTree(p[:13380]); T=V(0,.024,.768); capa=(.0015+.0065*g.random(m)**1.3)[:,None]; pt=[]
        for w in np.linspace(0,1,11):
            q=r*(1-w)+(T+(r-T)*.06)*w; q[:,0]+=np.sin(r[:,0]*160)*.002*np.sin(w*np.pi)
            for _ in range(3):
                i=ar.query(q)[1]; d=((q-p[i])*nv[i]).sum(1)[:,None]; q=q+nv[i]*np.clip(capa*min(1,w*5+.12)-d,0,.05)
            pt.append(q)
        A=hebras(np.stack(pt,1),.00042)
        ej=curve(np.array([(0,.018,.764),(0,.040,.789),(.030,.060,.790),(.072,.066,.752),(.100,.058,.695),(.108,.045,.635),(.100,.030,.578)])*[lado,1,1],22); k=5200; an=g.uniform(0,2*np.pi,k); ra=np.sqrt(g.random(k)); wr=np.interp(np.linspace(0,1,22),[0,.08,.35,.7,1],[.014,.014,.026,.024,.006])
        Q=ej[None]+wr[None,:,None]*ra[:,None,None]*(np.cos(an)[:,None,None]*V(1,.2,.35)+np.sin(an)[:,None,None]*V(0,1,.2))+(.003*np.sin(np.linspace(0,9,22)[None]+an[:,None]*2))[...,None]*V(1,.4,0)
        Q=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,Q);
        for i in range(1,22): Q[:,i]=np.where((Q[:,i]==0).all(1)[:,None],Q[:,i-1]+(0,0,-.0004),Q[:,i])
        B=hebras(Q,.00042)
        k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7045-.010*u*u+dj-.007*g.random(k)]],1)
        from scipy.interpolate import CubicSpline
        s.F=CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w); s.w=w; s.az=u; C=hebras(s.F,.00042); s.n0=len(A[0])+len(B[0])
        v,fa=join([A,B,C]); s.v=v; tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(15000 if m==15000 else m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0)
        s.o=mesh('coleta',v,fa,h.mpelo,attrs={'Col':tono}); s.h=h
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s,alza=0,t=0):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=s.v
        if alza:
            w=s.w[None]**1.6; F=s.F.copy(); f=alza*(.8+.35*np.sin(s.az*7+t*19))[:,None]*w; F[...,2]+=.030*f; F[...,1]-=.020*f; v=v.copy(); v[s.n0:]=hebras(F,.00042)[0]
        setv(s.o,H(v)); setv(s.g,H(s.gv))
        return H

def pizza():
    """Porción con la punta hacia la cámara: masa, borde inflado, queso que rebosa, salami y albahaca."""
    h=.0125 if not Q else .02; lo=V(-.66,-.80,-.03); P=grid(lo,V(.66,.72,.40),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y0=-.74; R_=np.sqrt(X**2+(Y-y0)**2); an=np.arctan2(X,Y-y0); L_=1.16; am=.44
    n=noise3(F_:=X.shape,.055/h,3); n2=noise3(F_,.022/h,4); n3=noise3(F_,.11/h,5); bor=(np.abs(an)-am)*np.maximum(R_,.05)
    masa=np.maximum(np.maximum(bor+.008*n,R_-L_),np.maximum(Z-.085,-Z+.012*np.clip(n,-1,1)))
    cor=np.maximum(np.sqrt((R_-L_-.02)**2+((Z-.105)*1.05)**2)-(.115+.018*n3+.008*n),bor-.02)
    q=np.maximum(np.maximum(bor-.030-.022*n3,R_-L_+.05),np.abs(Z-.098-.010*n-.006*n2)-.030)
    for x,l in((-.93,.10),(-.38,.075),(.32,.09),(.80,.12),(.02,.05)):                        # hilos de queso que caen por el corte
        r=.28+.75*abs(x); s=np.sign(x) if abs(x)>.1 else 0; c=V(math.sin(am*s*1.03)*r,y0+math.cos(am*s*1.03)*r-(0 if s else .25),.09); q=smin(q,cone(P,c,c-V(0,.01,l*.75),.036,.026),.03)
    F=smin(masa,cor,.035); pep=None; cs=[(-.13,.13,.115),(.17,.02,.105),(-.02,-.25,.100),(.19,.29,.09)]
    for x,y,r in cs:
        d=np.sqrt((X-x)**2+(Y-y)**2); k=np.maximum(np.abs(Z-.134-.34*np.clip(d-r*.55,0,1)-.004*n2)-.013,d-r); pep=k if pep is None else np.minimum(pep,k)
    hoja=None
    for x,y,g_,l in((.03,.12,.6,.10),(-.16,-.06,2.5,.085),(.05,-.10,-.7,.075)):
        a=(X-x)*math.cos(g_)+(Y-y)*math.sin(g_); b=-(X-x)*math.sin(g_)+(Y-y)*math.cos(g_); e=np.maximum(np.sqrt((a/l)**2+(b/(l*.5))**2)-1,-1)*l*.5; k=np.maximum(np.abs(Z-.158-.30*np.abs(b)-.05*np.cos(a*16))-.010,e); hoja=k if hoja is None else np.minimum(hoja,k)
    T=smin(F,q,.012); G=np.minimum(np.minimum(T,pep),hoja); v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dm,dq,dp,dh=s(F),s(q),s(pep),s(hoja); nn,m2,m3=s(n),s(n2),s(n3); r=s(R_)
    c=np.tile(V(.52,.22,.065),(len(v),1)); tost=ss(nn+.6*m3+7*(v[:,2]-.12),.5,2.2)[:,None]*(r>L_-.12)[:,None]; c=c*(1-.78*tost)+V(.12,.032,.010)*.78*tost
    qk=ss(dm-dq,-.004,.006)[:,None]; qc=V(.80,.50,.19)*(1+.10*nn[:,None]); tz=ss(m3+.5*m2,.9,1.7)[:,None]; qc=qc*(1-.6*tz)+V(.52,.17,.035)*.6*tz; sa=ss(-m3+.4*nn,.9,1.5)[:,None]; qc=qc*(1-.8*sa)+V(.50,.035,.012)*.8*sa; c=c*(1-qk)+qc*qk
    pk=(dp<np.minimum(dq,dm)-.002)[:,None]; rd=np.min([np.hypot(v[:,0]-x,v[:,1]-y)/r_ for x,y,r_ in cs],0); c=np.where(pk,V(.40,.026,.014)*(1-.45*ss(rd,.75,1.)[:,None])*(1+.25*np.clip(m2,-1,1.5)[:,None]),c); c=np.where((dh<np.minimum(np.minimum(dq,dm),dp)-.002)[:,None],V(.045,.15,.018)*(1+.2*nn[:,None]),c)
    return mesh('pizza',v,f,mat('pizza',attr='Col',var=(9,.12),bump=((60,.18,'n'),(22,.12,'n')),rough=.30,coat=.55,sss=.0),attrs={'Col':np.clip(c,0,1)})

def domo(r): return ALTO*np.clip(1-(np.asarray(r)/RAD)**2.6,0,1)**.5       # perfil de la campana por encima del borde

def construir():
    reset(**R); world((.20,.022,.014),.55); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=26; sc.cycles.glossy_bounces=2
    g=np.random.default_rng(5)
    # pared: tomate plano con un círculo de luz de teatro
    m,N,L,o=nuevo('pared'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rango(N,L,le.outputs['Value'],1.2,3.6),x.inputs[0]); x.inputs[6].default_value=(.52,.026,.018,1); x.inputs[7].default_value=(.17,.008,.009,1); e=N.new('ShaderNodeEmission'); L.new(x.outputs[2],e.inputs[0]); L.new(e.outputs[0],o.inputs[0])
    pa=mesh('pared',[(-14,0,-9),(14,0,-9),(14,0,14),(-14,0,14)],[(0,1,2,3)],m); pa.location=(0,4.2,1.05)
    # mesa y mantel, con el borde justo bajo la barbilla
    nx,ny=200,170; X,Y=np.meshgrid(np.linspace(-6,6,nx),np.linspace(-9.5,-.42,ny),indexing='ij'); Z=.010*np.sin(X*2.3+np.sin(Y*1.4))*ss(np.hypot(X,Y-YP),1.3,2.6); v=np.stack([X,Y,Z],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij'); f=np.stack([i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1],-1).reshape(-1,4)
    man=mat('mantel',(.36,.010,.007),var=(1.1,.10),bump=((95,.25,'v'),(240,.2,'n')),rough=.85,spec=.2); mesh('mantel',v,f,man)
    b=np.linspace(0,1,14)[:,None]; xs=np.linspace(-6,6,240); ca=np.stack([np.tile(xs,(14,1)),-.42+.10*np.sin(b*1.57)+.05*np.sin(xs*5)*b,-1.4*b**1.5+0*xs],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(13),np.arange(239),indexing='ij'); mesh('caida',ca,np.stack([i*240+j,i*240+j+1,(i+1)*240+j+1,(i+1)*240+j],-1).reshape(-1,4),man)
    # plato de loza con filete rojo oscuro
    pr=[(0,.05),(.98,.05),(1.03,.055),(1.10,.075),(1.17,.105),(1.20,.115),(1.205,.10),(1.10,.03),(.8,.0)]; pr=np.array(pr); q=np.linspace(0,1,70); s=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))]; s/=s[-1]; v,f=giro(np.c_[np.interp(q,s,pr[:,0]),np.interp(q,s,pr[:,1])]); rr=np.hypot(v[:,0],v[:,1]); v[:,:2]*=.93; c=np.where(((rr>1.125)&(rr<1.150))[:,None],V(.28,.015,.015),V(.66,.58,.47)); pl=mesh('plato',v,f,mat('loza',attr='Col',rough=.16,coat=.7),attrs={'Col':c}); pl.location=(0,YP,0)
    piz=pizza(); BZ=.052
    # campana: pared doble, labio inferior y pomo redondo
    r=np.r_[np.linspace(0,RAD*.93,40),RAD*np.sin(np.linspace(1.2,np.pi/2,24))][:]; r=np.unique(np.r_[r,RAD*.9999]); pf=np.c_[r,domo(r)]; pf=np.r_[pf,[[RAD,.0]]]; m,N,L,o=nuevo('vidrio'); L.new(vidrio(N,L,fz=.85,op=.72,pot=2.6,ref=.55),o.inputs[0])
    vb,fb=giro(pf,128); lab=tube(np.c_[RAD*np.cos(np.linspace(0,2*np.pi,130)),RAD*np.sin(np.linspace(0,2*np.pi,130)),0*np.arange(130)+.022],.022,10)
    po=giro(np.r_[[(.13,ALTO-.012),(.075,ALTO+.03),(.062,ALTO+.065)],np.c_[.128*np.sin(np.linspace(.45,np.pi,26)),ALTO+.185-.128*np.cos(np.linspace(.45,np.pi,26))]],48)
    cam_=mesh('campana',*join([(vb,fb),lab]),m); m2,N,L,o=nuevo('pomo'); L.new(vidrio(N,L,fz=.95,op=.85,pot=1.5,ref=.8),o.inputs[0]); pom=mesh('pomo',*po,m2)
    # vaho por dentro: baja desde lo alto, con regueros
    m,N,L,o=nuevo('vaho'); tr=N.new('ShaderNodeBsdfTransparent'); di=N.new('ShaderNodeBsdfDiffuse'); di.inputs[0].default_value=(.85,.76,.70,1); ad=N.new('ShaderNodeAddShader'); L.new(di.outputs[0],ad.inputs[0]); L.new(emision(N,(1,.80,.70),.30),ad.inputs[1]); L.new(mezcla(N,L,at_(N,'v'),tr.outputs[0],ad.outputs[0]),o.inputs[0])
    vv=vb*[.975,.975,.975]; vah=mesh('vaho',vv,fb,m,attrs={'v':np.zeros(len(vv))}); az=np.arctan2(vv[:,1],vv[:,0]); rv=np.hypot(vv[:,0],vv[:,1]); gr=g.standard_normal((220,48)); gr=gaussian_filter(gr,(3,1.2),mode='wrap'); gr/=gr.std(); ruid=map_coordinates(gr,np.stack([(az/(2*np.pi)%1)*219,(1-vv[:,2]/ALTO)*30]),order=1,mode='wrap')
    reg=np.zeros(len(vv))
    for a in g.uniform(0,2*np.pi,26): reg=np.maximum(reg,np.exp(-((((az-a+np.pi)%(2*np.pi)-np.pi)+.012*np.sin(vv[:,2]*22+a*9))/.014)**2)*ss(rv,.35,.6)*(vv[:,2]>g.uniform(.05,.45)))
    # vapor: nubecillas suaves que miran a la cámara
    m,N,L,o=nuevo('vapor'); oi=N.new('ShaderNodeObjectInfo'); co=N.new('ShaderNodeTexCoord').outputs['Object']; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(co,le.inputs[0]); no=N.new('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=1.7; no.inputs['Detail'].default_value=3; no.inputs['Distortion'].default_value=1.2; L.new(co,no.inputs['Vector']); L.new(nodo_mat(N,L,'MULTIPLY',oi.outputs['Random'],50),no.inputs['W'])
    al=nodo_mat(N,L,'MULTIPLY',rango(N,L,le.outputs['Value'],1,.05),rango(N,L,no.outputs[0],.36,.68)); al=nodo_mat(N,L,'MULTIPLY',al,oi.outputs['Alpha']); tr=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,tr.outputs[0],emision(N,(1,.86,.78),.95)),o.inputs[0])
    qd=mesh('nube',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(0,1,2,3)],m); qd.location=(0,0,-999); nub=[inst(qd.data,(0,0,-99),name='n') for _ in range(34)]; az_=g.uniform(0,2*np.pi,34); fa_=(np.arange(34)*.618)%1; ra_=np.sqrt(g.random(34))
    # lámpara esmaltada, centrada
    lp=giro([(.05,.62),(.09,.60),(.12,.42),(.30,.36),(.62,.18),(.80,0),(.77,0),(.60,.15),(.30,.31),(.0,.36)],80); la=mesh('lampara',*lp,mat('esmalte',(.62,.52,.40),rough=.25,coat=.8)); la.location=(0,.3,3.45); mesh('cable',*tube([(0,.3,4.0),(0,.3,5.5),(0,.3,9)],.022,8),mat('cable',(.05,.01,.01))); fo=mesh('foco',ico(3)[0]*.24+V(0,.3,3.52),ico(3)[1],mat('foco',(1,.8,.6),emit=lambda N,L,c:(7,(1,.72,.45))))
    # luces
    area((0,-2.4,5.2),(0,-2.2,0),1.3,300,(1,.80,.60)); area((-3.2,-7.2,3.2),(0,-1.2,.8),2.0,250,(1,.84,.70)); area((3.6,-5.5,1.8),(0,-1.2,.8),1.6,70,(1,.62,.50)); area((2.6,2.6,2.8),(0,-.4,1.1),1.1,300,(1,.60,.42)); area((-2.6,2.6,2.8),(0,-.4,1.1),1.1,220,(1,.60,.42))
    # ella
    h=Humano(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); pe=Coleta(h); q=[k for k in h.mpelo.node_tree.nodes if k.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28
    CV=V(0,-.128,.5985); RV=V(.049,.075,.0275); pm=h.partes[0][0].data.materials[0]; N,L=nl(pm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket
    su=N.new('ShaderNodeVectorMath'); su.operation='SUBTRACT'; L.new(at_(N,'pos0','Vector'),su.inputs[0]); su.inputs[1].default_value=CV; dv=N.new('ShaderNodeVectorMath'); dv.operation='DIVIDE'; L.new(su.outputs[0],dv.inputs[0]); dv.inputs[1].default_value=RV; ln=N.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; L.new(dv.outputs[0],ln.inputs[0])
    kv=N.new('ShaderNodeValue'); kv.name='VID'; kv.outputs[0].default_value=0; ma=nodo_mat(N,L,'MULTIPLY',rango(N,L,ln.outputs['Value'],1.0,.90),kv.outputs[0]); aro=nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'MULTIPLY',rango(N,L,ln.outputs['Value'],.78,.95),at_(N,'fuera')),.26)
    vi=vidrio(N,L,borde=(1,.80,.74),fz=.70,op=.62,pot=2.4,ref=.12,rug=.06); vi=mezcla(N,L,aro,vi,emision(N,(1,.80,.72),.75)); tr=N.new('ShaderNodeBsdfTransparent'); vi=mezcla(N,L,at_(N,'fuera'),tr.outputs[0],vi); L.new(mezcla(N,L,ma,ant,vi),s0.inputs[0])
    # dentro de la boca: cuenca granate casi seca, lengua levantada, dientes de cristal y la gotita
    vi_,fi=ico(5); ok=(vi_[fi][:,:,1]>-.30).all(1)&(vi_[fi][:,:,2]<.92).all(1); cu=mesh('cuenca',vi_,fi[ok],mat('mucosa',(.23,.014,.022),var=(30,.2),bump=((14,.15,'n'),),rough=.55,coat=.1,emit=lambda N,L,c:(.42,(.34,.018,.032)))); cuv=vi_*[.0335,.036,.0225]+V(0,-.1035,.6020)
    lo=V(-.03,-.135,.57); hh=.0007; P=grid(lo,V(.03,-.06,.635),hh); F=smin(cone(P,(0,-.070,.594),(0,-.094,.610),.014,.013),cone(P,(0,-.094,.610),(0,-.112,.616),.0125,.0075),.008); F=smin(F,ball(P,(.007,-.085,.605),(.012,.018,.009)),.006); F=smin(F,ball(P,(-.007,-.085,.605),(.012,.018,.009)),.006); F=smin(F,cone(P,(0,-.098,.603),(0,-.106,.586),.0022,.0022),.005); lv,lf=iso(F,lo,hh); le_=mesh('lengua2',lv,lf,mat('lengua2',(.46,.060,.065),rough=.45,coat=.15,rim=((1,.35,.32),.35,2.),emit=lambda N,L,c:(.5,(.62,.085,.090))))
    m,N,L,o=nuevo('diente'); L.new(vidrio(N,L,borde=(1,.90,.84),fz=.8,op=.55,pot=1.4,ref=.25,rug=.1),o.inputs[0])
    for k in h.partes:
        if k[0].name.startswith('dientes'): k[0].data.materials[0]=m
        if k[0].name.startswith('lengua'): k[0].hide_render=True
    gv,gf=ico(4); gv=gv*(1+.0*gv[:,2:]); got=mesh('gota',gv,gf,mat('gota',(.0,.42,.44),rough=.05,coat=1,rim=((.35,1,.95),.9,2.0),emit=lambda N,L,c:(.55,(.0,.80,.82)))); bri=mesh('brillo',ico(2)[0],ico(2)[1],mat('bri',(1,1,1),emit=lambda N,L,c:(3,(1,1,1))))
    CAMS={'t1':((0,-7.3,1.10),(0,-6.95,1.03)),'t2':((0,-14.5,5.2),)*2}; lams=[(o,tuple(o.location)) for o in bpy.data.objects if o.name in('lampara','cable','foco')]
    def mover(t,u,toma):
        for o,q in lams: o.location=(q[0],q[1],q[2]+(4 if toma=='t2' else 0))
        # campana: espera un instante, cae y se asienta
        a=float(np.clip((t-.12)/(GOLPE-.12),0,1)); z=2.35*(1-a**2.1); x=t-GOLPE; z+=.05*abs(math.sin(x*17))*math.exp(-x*9) if x>0 else 0
        for q in(cam_,pom,vah): q.location=(0,YP,BZ+z)
        piz.location=(0,YP,BZ+(.035*max(0,math.sin(x*16))*math.exp(-x*10) if x>0 else 0)); piz.scale=(1,1,1)
        em=float(ss(t,GOLPE,3.0)); baja=.12+.75*em; al=ss(vv[:,2]/ALTO+.10*ruid,1-baja,1-baja+.35)*(.55+.10*ruid)*float(ss(t,GOLPE-.05,GOLPE+.5)); al=np.clip(al*(1-.85*reg*float(ss(t,1.6,3.2))),0,.8)*(.46-.24*ss(-vv[:,1],.0,.6)); vah.data.attributes['v'].data.foreach_set('value',al.astype(np.float32)); vah.data.update_tag()
        # vapor: sube, choca con la cúpula, se abre hacia los lados y baja
        c0,c1=(V(*k) for k in CAMS[toma]); C=c0*(1-u)+c1*u; tapa=ss(t,GOLPE-.25,GOLPE+.1)
        for k,o in enumerate(nub):
            p=(fa_[k]+t*(.62-.30*float(ss(t,GOLPE,GOLPE+1.2))*0))%1; sub=.17+1.75*p; r=(.05+.13*ra_[k]+.08*p)*(1+.8*tapa); te=z+ALTO-.13
            if sub>te: r=min(.62,r+(sub-te)*.85); sub=te-.30*(sub-te)
            sub=min(sub,z+float(domo(min(.86,r+.16)))-.10) if tapa>0 else sub; sub=max(sub,.20); w=az_[k]+t*.5*(1 if k%2 else -1); q=V(math.cos(w)*r,YP+math.sin(w)*r,BZ+sub); o.location=q; d=Vector(C-q); o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); o.scale=(float((.17+.20*p)*(1-.25*tapa)),)*3
            f=math.sin(math.pi*min(1,p*1.02))**.7; o.color=(1,1,1,f*(.34+.40*math.exp(-max(0,x)*2.2)*(x>0))*(1-.45*float(ss(t,1.8,3.2))))
        # ella: estira el cuello; golpe; espera; ladea la cabeza; suspiro
        es=float(ss(t,-.1,.45)*(1-.8*ss(t,GOLPE,GOLPE+.35))); sus=float(np.exp(-((x-.10)/.10)**2)) if x>0 else 0; par=max(float(np.exp(-((t-2.35)/.075)**2)),.75*sus); lad=float(ss(t,2.65,3.15)); vid=float(ss(t,2.75,3.25)); sp=float(ss(t,4.05,4.25)*(1-ss(t,4.62,4.8)))
        ab=(.95*float(ss(t,-.2,.4)))*(1-.55*float(ss(t,1.8,2.2))); ge={'eye-left-opened-up':ab*(1-par),'eye-right-opened-up':ab*(1-par),'cerrar_ojos':max(par,.42*sp),'eyebrows-left-up':.9*ab,'eyebrows-right-up':.9*ab,'eyebrows-left-inner-up':.7*lad,'eyebrows-right-inner-up':.7*lad,'mouth-pursing':.15+.75*sp,'mouth-depression':.55*lad*(1-sp)}
        mir=V(0,YP,.25+.5*max(0,1-a)*float(ss(t,.1,.3))) if t<GOLPE else V(0,YP,.35); ojo=float(ss(t,3.55,3.65)*(1-ss(t,4.0,4.1))); mir=mir*(1-ojo)+V(0,-9,2.6)*ojo
        res=.0012*math.sin(t*3.2)+.004*sp; h.poner({'spine01':(16,0,0),'neck01':(10-6*es,0,0),'neck02':(-8,0,0),'head':(-16-3*es+3*sp,9*lad,0),'upperarm01.L':(0,38,0),'upperarm01.R':(0,-38,0),'lowerarm01.L':(-55,0,0),'lowerarm01.R':(-55,0,0)},ge,mirada=tuple(mir),mover=(-.006*lad,-.045-.080*es,.0665+.004*lad+res))
        H=pe.poner(sp,t); pm.node_tree.nodes['VID'].outputs[0].default_value=vid
        setv(cu,H(cuv)); setv(le_,H(lv)); cu.hide_render=le_.hide_render=got.hide_render=bri.hide_render=vid<.02
        n=float(ss(t,3.2,3.6)); te=.12*math.sin(t*26)*(math.exp(-max(0,t-3.6)*1.6)+.25)*n; k=.0052*max(.01,n); pg=V(0,-.1195,.5835+.0040*n); G=gv*[k*(1-te*.6),k*(1-te*.6),k*1.08*(1+te)]; setv(got,H(G+pg)); setv(bri,H(ico_*.0011*n+pg+V(-.0018,-.0045,.0020)*n))
    ico_=ico(2)[0]
    return mover,{'t1':vista(CAMS['t1'][0],(0,-1.6,1.02),CAMS['t1'][1],(0,-1.6,.98),foco=(0,-2.1,.8),lente=35,f=1.4),'t2':vista(CAMS['t2'][0],(0,-1.6,1.02),foco=(0,-1.6,.8),lente=95,f=2)}
