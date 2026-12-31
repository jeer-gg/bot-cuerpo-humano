from lib import *
from humano import *
import humano
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
# Una caja de plástico cerrada y llena de limones, vista entera a través: ella, al otro lado, aplasta la nariz por fuera, da dos golpecitos,
# el medio limón rueda y enseña la pulpa. En su boca, apenas una gotita.
S=6.5; YW=0.; AN=.78; AL=1.66; FO=1.16     # pared que toca la nariz, media anchura, altura y fondo de la caja (hacia la cámara, -Y)
T1,T2=.26,.46                              # los dos golpecitos
MIRA_L=(.94,1.20); ENC=(1.52,1.76)         # saca la lengua ante su reflejo; se encoge de hombros
def lengua_v(sale,n=(46,36)):
    """Lengua que asoma sobre el labio de abajo (metros, desde el hueso de la cabeza, con la mandíbula en reposo). sale: 0 dentro, 1 fuera."""
    a=np.array([(-.022,-.034),(-.045,-.026),(-.064,-.020),(-.074,-.0195),(-.079,-.0215),(-.081,-.024)]); b=np.array([(-.022,-.034),(-.050,-.019),(-.080,-.0125),(-.099,-.0125),(-.112,-.0205),(-.1185,-.0335)]); c=curve(np.c_[np.zeros(6),a*(1-sale)+b*sale],n[0]); s=np.linspace(0,1,n[0]); T_=np.gradient(c,axis=0); T_/=np.linalg.norm(T_,axis=1)[:,None]; N_=np.cross(T_,V(1,0,0)); N_*=np.sign(N_[:,2:3]+1e-9)*0+np.where((N_[len(N_)//3]@V(0,0,1))>0,1,-1)
    pun=np.sqrt(np.clip(1-((s-.80)/.2).clip(0)**2.2,.0009,1)); an=(.0175+.0015*np.sin(s*np.pi))*pun; gr=.0052*pun**.8; th=np.arange(n[1])*2*np.pi/n[1]; x=np.sign(np.cos(th))*np.abs(np.cos(th))**.8; z=np.sin(th)
    d=gr[:,None]*z[None]-(.0022*np.exp(-(x/.16)**2)*(z>0)*z)[None]*(pun*ss(s,1,.80))[:,None]+.0016*(np.abs(x)**2)[None]*pun[:,None]; v=c[:,None]+N_[:,None]*d[...,None]; v[...,0]+=an[:,None]*x[None]; return v.reshape(-1,3)
def lengua_f(n=(46,36)):
    i,j=np.meshgrid(np.arange(n[0]-1),np.arange(n[1]),indexing='ij'); k=(j+1)%n[1]; return np.r_[np.stack([i*n[1]+j,i*n[1]+k,(i+1)*n[1]+k,(i+1)*n[1]+j],-1).reshape(-1,4)]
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
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=nl(m); N.clear(); m.cycles.emission_sampling='NONE'; return m,N,L,N.new('ShaderNodeOutputMaterial')
def giro(pr,n=96):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
def rot(eje,g):
    return np.array(Matrix.Rotation(math.radians(g),3,Vector(eje)))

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
        Q=np.where((np.arange(22)/21>g.uniform(.55,1.0,k)[:,None])[...,None],0,Q)
        for i in range(1,22): Q[:,i]=np.where((Q[:,i]==0).all(1)[:,None],Q[:,i-1]+(0,0,-.0004),Q[:,i])
        B=hebras(Q,.00042)
        k=3600; u=g.uniform(-1,1,k); hu=g.random(k); me=np.sort(np.linspace(-1,1,17)+g.uniform(-.04,.04,17)); ju=me[np.abs(u[:,None]-me).argmin(1)]-u; dj=g.uniform(-.004,.004,17)[np.abs(u[:,None]-me).argmin(1)]; base=np.sin(u*13)*.004; w=np.linspace(0,1,12)
        ct=np.stack([np.c_[.040*u,-.102+.012*u*u+.012*hu,.757-.004*u*u],np.c_[.052*u,-.138+.026*u*u,.745-.004*hu-.004*u*u],np.c_[.058*u+base*.6,-.1500+.034*u*u-.003*hu,.722-.004*u*u],np.c_[.061*(u+.72*ju)+base+g.normal(0,.0009,k),-.1500+.040*u*u-.002*hu,.7045-.010*u*u+dj-.007*g.random(k)]],1)
        C=hebras(CubicSpline(np.array([0,.36,.70,1]),ct,axis=1)(w),.00042)
        s.v,fa=join([A,B,C]); tono=np.repeat(np.array(color)*np.r_[g.uniform(.55,1.55,(m,1)),g.uniform(.6,1.7,(5200,1)),g.uniform(.6,1.6,(k,1))],np.r_[np.full(m,33),np.full(5200,66),np.full(k,36)],0)
        s.o=mesh('coleta',s.v,fa,h.mpelo,attrs={'Col':tono}); s.h=h
        an=np.linspace(0,2*np.pi,24); s.gv,gf=tube(np.c_[.0155*np.cos(an),.027+.0155*np.sin(an)*.8,.7715-.0155*np.sin(an)*.6],.0085,10); s.gv=s.gv+(.0016*np.sin(np.arctan2(s.gv[:,1]-.027,s.gv[:,0])*15))[:,None]*V(.3,.3,1); s.g=mesh('goma',s.gv,gf,mat('goma',(.30,.015,.02),rough=.6))
    def poner(s):
        h=s.h; i=h.hue.index('head'); H=lambda p:(p@h.R[i].T+h.t[i]+h.des)*h.s; v=H(s.v); y=v[:,1]-YW; v[:,1]=YW+np.where(y<.09,.012+.078*np.exp((np.minimum(y,.09)-.09)/.078),y); setv(s.o,v); setv(s.g,H(s.gv)); return H

# --- limones
RL=.195
def limon(corte=False):
    v,f=ico(6 if not corte else 7); cz=v[:,2]; r=1+.30*np.exp(-((1-cz)/.022)**1.0)*1.0+.055*np.exp(-((1+cz)/.012)); w=v*r[:,None]*[1,1,1.20]; w[:,2]+=.10*np.exp(-((1-cz)/.05))
    w*=(1+.012*np.sin(3*np.arctan2(v[:,1],v[:,0])+1)*(1-cz**2))[:,None]; c=np.tile(V(.92,.74,.085),(len(v),1)); c=c*(1-.55*np.exp(-((1+cz)/.006))[:,None])+V(.20,.20,.03)*.55*np.exp(-((1+cz)/.006))[:,None]; c=c*(1-.25*np.exp(-((1-cz)/.03))[:,None])+V(.50,.52,.05)*.25*np.exp(-((1-cz)/.03))[:,None]
    if corte: ok=(w[f][:,:,2]<=.004).all(1); w[:,2]=np.minimum(w[:,2],0); f=f[ok]
    return w*RL,f,c
def rueda():
    """Cara del corte: 9 gajos iguales, membranas blancas, corteza blanca fina y semillas."""
    nr,na=100,540; r=np.linspace(0,1,nr); a=np.linspace(0,2*np.pi,na,endpoint=False); Ra,A=np.meshgrid(r,a,indexing='ij'); K=9; g=np.random.default_rng(6)
    s=((A/(2*np.pi)*K)%1)-.5; la=np.abs(s)*2*np.pi/K*Ra; me=(np.pi/K*Ra-la)                         # distancia a la membrana
    d=np.minimum(np.minimum(me-.013,.845-Ra),Ra-.085); d=d-.05*ss(np.abs(s),.30,.5)*ss(Ra,.72,.86); pul=ss(d,0,.018)
    n=gaussian_filter(g.standard_normal((nr,na)),(7,1.5),mode=('nearest','wrap')); n/=n.std(); n2=gaussian_filter(g.standard_normal((nr,na)),(2,1),mode=('nearest','wrap')); n2/=n2.std()
    cel=V(.74,.60,.10)*(1+.17*n[...,None]+.05*n2[...,None])*(1-.16*ss(Ra,.8,.3))[...,None]; bl=V(.80,.76,.58)*(1+.03*n2[...,None]); c=bl*(1-pul[...,None])+cel*pul[...,None]; cas=ss(Ra,.935,.962)[...,None]; c=c*(1-cas)+V(.80,.60,.045)*cas
    z=.035*pul*np.sqrt(np.clip(d/.12,0,1))+.006*n*pul
    v=np.stack([Ra*np.cos(A),Ra*np.sin(A),z+.004],-1).reshape(-1,3)*RL; i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k=(j+1)%na
    F=np.stack([i*na+j,(i+1)*na+j,(i+1)*na+k,i*na+k],-1).reshape(-1,4); sem=[]
    for q,rr in((1,.30),(4,.34),(7,.28)): sem.append(((q+.5)*2*np.pi/K+.05,rr))
    return v,F,np.clip(c.reshape(-1,3),0,1),sem

def construir():
    reset(**R); world((.16,.03,.022),.6); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=20; g=np.random.default_rng(4)
    # barra y azulejos rojo tomate
    ba=mesh('barra',*(lambda P:(P,[(0,1,2,3)]))([(-6,-6,-.03),(6,-6,-.03),(6,.10,-.03),(-6,.10,-.03)]),mat('barra',(.30,.012,.010),rough=.25,coat=.5))
    bv=[]; w,hh,e=.60,.30,.03
    for s,y in((0,0),(1,-.045)): bv+=[(-w/2+e*s*1.2,y,-hh/2+e*s*1.2),(w/2-e*s*1.2,y,-hh/2+e*s*1.2),(w/2-e*s*1.2,y,hh/2-e*s*1.2),(-w/2+e*s*1.2,y,hh/2-e*s*1.2)]
    az=[mesh('az',bv,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat('az%d'%k,c,var=(1.2,.12),rough=.12,coat=.8),smooth=False) for k,c in enumerate(((.42,.020,.012),(.35,.014,.010),(.48,.026,.015)))]
    for o in az: o.location=(0,0,-999)
    for i in range(24):
        for j in range(-8,9): inst(az[g.integers(3)].data,((j+.5*(i%2))*.625,3.1,-2.2+i*.325),(g.normal(0,.012),0,g.normal(0,.012)))
    mesh('junta',[(-9,3.13,-4),(9,3.13,-4),(9,3.13,8),(-9,3.13,8)],[(0,1,2,3)],mat('junta',(.16,.008,.008),rough=.9))
    # luces: fría sobre los limones, cálida en la piel
    area((-1.8,-3.2,3.6),(0,-.9,.3),1.6,240,(.90,.96,1)); area((2.4,-2.6,2.6),(0,.4,1.0),1.4,115,(1,.80,.62)); area((-2.4,2.2,2.6),(0,.5,1.),1.,190,(1,.62,.42)); area((2.2,2.4,3.0),(0,3,1.2),1.6,130,(1,.72,.5)); area((0,-5.6,2.4),(0,.4,1.),1.6,70,(1,.88,.78))
    # caja: seis caras transparentes, aristas gruesas y tapa encajada por los cuatro lados
    m,N,L,o=nuevo('plastico'); t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.965,.975,.975,1); gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.05; lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35
    L.new(mezcla(N,L,nodo_mat(N,L,'MULTIPLY',lw.outputs['Fresnel'],.20),t.outputs[0],gl.outputs[0]),o.inputs[0])
    x0,y0,y1=AN,YW-FO,YW-.012; q=[(-x0,y0,0),(x0,y0,0),(x0,y1,0),(-x0,y1,0),(-x0,y0,AL),(x0,y0,AL),(x0,y1,AL),(-x0,y1,AL)]
    mesh('caja',q,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],m,smooth=False)
    m,N,L,o=nuevo('arista'); t=N.new('ShaderNodeBsdfTransparent'); gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.12; lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=nodo_mat(N,L,'ADD',nodo_mat(N,L,'MULTIPLY',lw.outputs['Facing'],.62),.20); a=mezcla(N,L,f,t.outputs[0],emision(N,(.86,.92,.95),.80)); L.new(mezcla(N,L,.22,a,gl.outputs[0]),o.inputs[0])
    ed=[tube([q[a],q[b]],.016,8) for a,b in((0,1),(1,2),(2,3),(3,0),(0,4),(1,5),(2,6),(3,7))]
    # la tapa: faldón que abraza el borde y nervio doble
    for z,r,e in((AL+.012,.022,.020),(AL-.115,.014,.026)):
        c=[(-x0-e,y0-e,z),(x0+e,y0-e,z),(x0+e,y1+e*.3,z),(-x0-e,y1+e*.3,z)]; ed+=[tube([c[i],c[(i+1)%4]],r,8) for i in range(4)]+[(ico(2)[0]*r+V(*k),ico(2)[1]) for k in ()]
    mesh('aristas',*join(ed),m); m,N,L,o=nuevo('faldon'); t=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,.20,t.outputs[0],emision(N,(.80,.90,.94),.8)),o.inputs[0]); e=.024; z0,z1=AL-.115,AL+.012; c=[(-x0-e,y0-e),(x0+e,y0-e),(x0+e,y1+.008),(-x0-e,y1+.008)]; mesh('faldon',[(*k,z0) for k in c]+[(*k,z1) for k in c],[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,smooth=False)
    # tapa lechosa entera y dos cierres abrochados
    m,N,L,o=nuevo('tapa'); t=N.new('ShaderNodeBsdfTransparent'); gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.10; L.new(mezcla(N,L,.10,mezcla(N,L,.30,t.outputs[0],emision(N,(.84,.90,.93),.75)),gl.outputs[0]),o.inputs[0]); z=AL+.022; mesh('tapa',[(*k,z) for k in c],[(0,1,2,3)],m,smooth=False)
    cm=mat('cierre',(.62,.66,.68),rough=.25,coat=.6); P=grid((-.13,-.06,-.17),(.13,.06,.17),.008)
    for x in(-.40,.40):
        F=np.minimum(caja(P,(0,0,0),(.075,.012,.125),.012),caja(P,(0,-.018,-.075),(.055,.014,.022),.012)); v_,f_=iso(F,(-.13,-.06,-.17),.008); mesh('cierre',v_+V(x,y0-e-.016,AL-.085),f_,cm)
    # brillos blancos en diagonal sobre la pared
    m,N,L,o=nuevo('reflejo'); t=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,at_(N,'v'),t.outputs[0],emision(N,(.92,.96,1),.9)),o.inputs[0]); X,Z=np.meshgrid(np.linspace(-AN+.03,AN-.03,140),np.linspace(.05,AL-.14,120),indexing='ij'); d=X+.55*(Z-.9); a=(.22*ss(d,.74,.77)*(1-ss(d,.85,.88))+.15*ss(d,.905,.92)*(1-ss(d,.94,.955))+.10*ss(-d,.66,.68)*(1-ss(-d,.76,.79)))*ss(Z,.15,.6); i,j=np.meshgrid(np.arange(139),np.arange(119),indexing='ij'); mesh('reflejo',np.stack([X,0*X+YW-FO-.004,Z],-1).reshape(-1,3),np.stack([i*120+j,(i+1)*120+j,(i+1)*120+j+1,i*120+j+1],-1).reshape(-1,4),m,attrs={'v':a.ravel()})
    # limones: se reparten empujándose hasta que ninguno se monta, dejando un pasillo en el centro
    lv,lf,lc=limon(); piel_l=mat('limon',attr='Col',var=(5,.10),bump=((62,.42,'v'),(17,.15,'n')),rough=.30,coat=.35,rim=((.95,.95,.70),.12,2.5)); ma=mesh('limon',lv,lf,piel_l,attrs={'Col':lc}); ma.location=(0,0,-999)
    n=15; p=np.c_[g.uniform(-.55,.55,n),g.uniform(-1.0,-.2,n),g.uniform(.2,1.2,n)]; rr=.212; ME=V(.03,-.76,.56)
    for k in range(700):
        p[:,2]-=.006; d=p[:,None]-p[None]; D=np.linalg.norm(d,axis=2)+np.eye(n)*9; o_=np.clip(2*rr-D,0,1); p+=.5*(d/D[...,None]*o_[...,None]).sum(1)
        ce=(np.abs(p[:,0])<.42)&(p[:,2]>.24); p[ce,0]+=np.where(p[ce,0]>0,1,-1)*.012*(p[ce,2]>.33); d=p-ME; D=np.linalg.norm(d,axis=1)[:,None]; p+=d/D*np.clip(.24+rr*.75-D,0,1)
        p[:,0]=np.clip(p[:,0],-AN+.262,AN-.262); p[:,1]=np.clip(p[:,1],YW-FO+.255,YW-.26); p[:,2]=np.clip(p[:,2],RL+.03,np.where(p[:,0]>.45,.60,np.where(p[:,0]<-.33,.60,np.where(p[:,1]<-.5,.225,.46))))      # montón bajo en el centro: deja ver nariz y boca
    for k,(a,b,c) in enumerate(p): inst(ma.data,(a,b,c),(g.uniform(0,6),g.uniform(0,6),g.uniform(0,6)),float(g.uniform(.92,1.0)))
    # medio limón
    v1,f1,c1=limon(True); v2,f2,c2,sem=rueda(); ra=np.hypot(v1[:,0],v1[:,1]).max(); v2[:,:2]*=ra/RL*.995; me=[mesh('medio',v1,f1,piel_l,attrs={'Col':c1}),mesh('pulpa',v2,f2,mat('pulpa',attr='Col',rough=.16,coat=.8,emit=lambda N,L,c:(.10,(.80,.70,.22))),attrs={'Col':c2})]
    sv,sf=ico(3); me.append(mesh('semillas',*join([((sv*[.55,.30,.30]*(1+.35*sv[:,:1]))*.050@rot((0,0,1),-math.degrees(a))+V(math.cos(a)*r*RL,math.sin(a)*r*RL,.010),sf) for a,r in sem]),mat('semilla',(.62,.46,.22),rough=.3,coat=.6)))
    em=bpy.data.objects.new('medio_e',None); sc.collection.objects.link(em); em.rotation_mode='QUATERNION'
    for o in me: o.parent=em
    # ella
    h=Humano(genero=0,edad=.10,peso=-.1,tono=(.46,.225,.125),pelo='rapado',color_pelo=(.075,.020,.009),iris=(.13,.055,.02),ropa=(.66,.54,.38),centro='head',escala=S); pe=Coleta(h); q=[k for k in h.mpelo.node_tree.nodes if k.type=='BSDF_PRINCIPLED'][0]; q.inputs['Roughness'].default_value=.46; q.inputs['Specular IOR Level'].default_value=.28
    base={'spine01':(20,0,0),'neck01':(6,0,0),'neck02':(-10,0,0),'head':(-18,0,0),'upperarm01.L':(0,34,0),'lowerarm01.L':(-40,0,0)}; piel=h.partes[0][0]; us=h.partes[0][1]; npi=len(us)
    def leer(o):
        a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(float)
    h.poner(base); a=leer(piel); cara=np.where((np.abs(a[:,0])<.12)&(us<13380)&(humano._datos()['m_cara'][us]>.4))[0]; nz=a[cara[np.argmin(a[cara,1])]]; M0=V(0,YW-nz[1]-.0100*S,1.03-nz[2])/S      # la nariz se mete 10 mm: eso es lo que se aplasta
    # brazo derecho: cinemática inversa hasta que la yema toca el plástico
    I={k:i for i,k in enumerate(h.hue)}
    def fk(po,mv):
        Rr=np.zeros((len(h.hue),3,3)); t=np.zeros((len(h.hue),3))
        for i,k in enumerate(h.hue):
            pa=h.pad[i]; A,b=(Rr[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3)); r=np.array(Euler([math.radians(x) for x in po[k]],'YXZ').to_matrix()) if k in po else np.eye(3); Rr[i]=r@A; t[i]=A@h.cab[i]+b-Rr[i]@h.cab[i]
        de=np.array(mv)-(Rr[h.ic]@h.cab[h.ic]+t[h.ic]); return lambda k,ex=False:(Rr[I[k]]@(h.cola if ex else h.cab)[I[k]]+t[I[k]]+de)*S
    def brazo(x): return {'upperarm01.R':tuple(x[:3]*60),'lowerarm01.R':tuple(x[3:6]*60),'wrist.R':tuple(x[6:9]*60)}
    def ik(meta,x0):
        def res(x):
            P=fk({**base,**brazo(x)},M0); y=P('finger2-3.R',True); d=y-P('finger2-1.R'); d/=np.linalg.norm(d); la=P('finger2-1.R')-P('finger5-1.R'); la/=np.linalg.norm(la); co=P('lowerarm01.R'); return np.r_[(y-meta)*6,(d-V(.12,-.78,.61))*.8,(la-V(.75,.1,.65))*.5,(co[0]+1.1)*.15,(x-x0)*.06]
        return least_squares(res,x0,max_nfev=35,diff_step=.02).x
    YE=V(-.60,YW+.012,1.08); xa=ik(YE,V(-1.0,-.1,0,-1.0,0,0,0,0,0)); xb=ik(YE+V(-.03,.17,.03),xa)
    def dedos(po):
        P=fk(po,M0); e=P('finger5-1.R')-P('finger2-1.R'); e/=np.linalg.norm(e); f=P('finger3-1.R')-P('wrist.R'); up=np.cross(e,f); sg=1; r={}
        prueba=rot(e,40)@f                                  # doblar = hacia la palma (abajo)
        if prueba[2]>f[2]: sg=-1
        ang=lambda k:tuple(math.degrees(x) for x in Matrix(rot(e,sg*k).tolist()).to_euler('YXZ'))
        for d in(3,4,5):
            for j,k in((1,58),(2,82),(3,45)): r[f'finger{d}-{j}.R']=ang(k)
        r['finger1-2.R']=ang(25); r['finger1-3.R']=ang(20); return r
    # vaho por fuera de la pared, debajo y alrededor de la nariz
    m,N,L,o=nuevo('vaho'); co=N.new('ShaderNodeTexCoord').outputs['Object']; no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=26; no.inputs['Detail'].default_value=5; L.new(co,no.inputs['Vector']); al=nodo_mat(N,L,'MULTIPLY',at_(N,'v'),rango(N,L,no.outputs[0],.25,.62,.72,1.)); t=N.new('ShaderNodeBsdfTransparent'); L.new(mezcla(N,L,al,t.outputs[0],emision(N,(.90,.83,.80),.80)),o.inputs[0])
    X,Z=np.meshgrid(np.linspace(-.62,.62,150),np.linspace(-.55,.45,120),indexing='ij'); i,j=np.meshgrid(np.arange(149),np.arange(119),indexing='ij'); va=mesh('vaho',np.stack([X,0*X,Z],-1).reshape(-1,3),np.stack([i*120+j,(i+1)*120+j,(i+1)*120+j+1,i*120+j+1],-1).reshape(-1,4),m,attrs={'v':np.zeros(X.size)}); va.location=(0,YW-.005,1.01); on=gaussian_filter(np.random.default_rng(2).standard_normal(X.shape),9); on/=on.std()
    dv=(X/.31)**2+((Z+.02)/.215)**2; dv=np.sqrt(dv)+.05*on; nar=np.sqrt((X/.135)**2+((Z-.045)/.105)**2)
    # gotita turquesa en el suelo de la boca, junto a la punta de la lengua
    gv,gf=ico(4); got=mesh('gota',gv,gf,mat('gota',(.0,.42,.44),rough=.05,coat=1,rim=((.35,1,.95),.6,2.0),emit=lambda N,L,c:(.6,(.0,.80,.82)))); bri=mesh('brillo',ico(2)[0],ico(2)[1],mat('bri',(1,1,1),emit=lambda N,L,c:(3,(1,1,1)))); bv0=ico(2)[0]
    lb=bpy.data.objects.new('luz_boca',bpy.data.lights.new('luz_boca','POINT')); lb.data.shadow_soft_size=.05; lb.data.color=(1,.80,.70); lb.data.energy=0; sc.collection.objects.link(lb)
    dib=[k for k in h.partes if k[0].name.startswith('dientes_b')][0][0]; len_=[k for k in h.partes if k[0].name.startswith('lengua')][0][0]; len_.data.materials[0]=mat('lengua_l',(.46,.075,.075),bump=((70,.3,'v'),),rough=.55,coat=.1,emit=lambda N,L,c:(.22,(.62,.10,.10))); colp=np.empty(npi*4,np.float32); piel.data.attributes['Col'].data.foreach_get('color',colp); colp=colp.reshape(-1,4)[:,:3].astype(float)
    # luz de la cara: solo la ilumina a ella, no quema los limones ni la caja
    cl=bpy.data.collections.new('ella'); [cl.objects.link(k) for k in [q[0] for q in h.partes]+h.ojos+[h.pelo,pe.o,pe.g]]
    lt=mesh('lengua_f',lengua_v(1),lengua_f(),mat('lengua_f',(.50,.070,.075),bump=((420,.25,'v'),),rough=.42,coat=.25,emit=lambda N,L,c:(.10,(.70,.14,.13)))); cl.objects.link(lt); len_.hide_render=True; Jc,Hc=I['jaw'],h.cab[h.hue.index('head')]
    for p_,m_l,s_,w_,c_ in(((1.5,-2.2,2.0),(0,.1,.95),1.1,95,(1,.83,.68)),((-1.3,-2.4,1.0),(0,.1,.75),1.0,42,(1,.76,.62))):
        l=area(p_,m_l,s_,w_,c_); l.visible_camera=False; l.visible_glossy=False; l.light_linking.receiver_collection=cl
    def mover(t,u,toma):
        fu=float(ss(t,.80,1.02)); ab=float(ss(t,.88,1.10)); sale=float(ss(t,*MIRA_L)); en=float(ss(t,*ENC)); pr=.75+.25*float(ss(t,-.1,.2)); pa=float(np.exp(-((t-.84)/.06)**2)); to=max(float(np.exp(-((t-k)/.065)**4)) for k in(T1,T2))
        x=xb*(1-to)+xa*to; po={**base,**brazo(x)}; po.update(dedos(po)); po['head']=(-18+5*fu,-9*en,0); po['clavicle.L']=(0,7*fu-37*en,0); po['clavicle.R']=(0,-7*fu+37*en,0); po['jaw']=(20*ab-3*en,0,0)
        mira=V(.05,-1.5,.62) if t<.84 else V(0,YW-.62,.86)*(1-en)+V(.25,-3.4,1.6)*en      # primero su reflejo en el plástico; al encogerse, a nosotros
        ge={'eye-left-opened-up':.55*(1-pa),'eye-right-opened-up':.55*(1-pa),'cerrar_ojos':pa,'eyebrows-left-up':.45+.5*en,'eyebrows-right-up':.45+.5*en,'eyebrows-left-inner-up':.6*en,'eyebrows-right-inner-up':.6*en}
        mv=M0+V(0,.0022*(1-pr)*4+.030*fu,.016*fu+.0006*math.sin(t*4)); h.poner(po,ge,mirada=tuple(mira),mover=tuple(mv)); H=pe.poner(); HJ=lambda p:((p+Hc)@h.R[Jc].T+h.t[Jc]+h.des)*h.s
        # la piel no cruza el plástico: lo que se pasaría se aplana y se abre hacia los lados
        a=leer(piel); w=np.zeros(npi); m_=np.zeros(npi,bool); m_[cara]=True; ex=np.clip(YW+.004-a[:,1],0,1)*m_
        if ex.max()>1e-4:
            c=(a*ex[:,None]).sum(0)/ex.sum(); r=np.linalg.norm((a-c)[:,[0,2]],axis=1); k=float(ex.max()); em_=np.exp(-(r/.16)**2)*m_*np.clip(1-(a[:,1]-YW)/.22,0,1); a[:,0]+=(a[:,0]-c[0])*em_*k*4.2; a[:,2]+=(a[:,2]-c[2])*em_*k*2.4+.25*k*em_
            w=ss(YW+.045-a[:,1],0,.045)*m_*np.exp(-((r-.02)/.17).clip(0)**4)
        a[:,1]=np.maximum(a[:,1],YW+.004); setv(piel,a); w2=ss(YW+.07-a[:,1],0,.05)*m_*(1-w)*float(ex.max()>.01); cc=colp*(1-V(.10,.40,.40)*w2[:,None])*(1-.80*w[:,None])+V(.86,.56,.42)*.80*w[:,None]; piel.data.attributes['Col'].data.foreach_set('color',np.c_[cc,np.ones(npi)].astype(np.float32).ravel())
        # vaho: crece al respirar y se queda, con el hueco limpio que dejó la nariz
        k=.45+.55*float(ss(t,-.1,1.0))+.05*math.sin(t*5); q=ss(dv,1.0*k,.45*k)*(.56-.50*float(ss(t,.95,1.35)))*ss(nar,.75,1.25); va.data.attributes['v'].data.foreach_set('value',q.astype(np.float32).ravel()); va.data.update_tag()
        # medio limón: los golpes lo sacuden, rueda y se queda con la pulpa hacia arriba y hacia la cámara
        g_=.10*float(ss(t,T1,T1+.12))+.90*float(ss(t,T2,T2+.38)); re=float(math.sin((t-T2-.36)*16)*math.exp(-(t-T2-.36)*6)) if t>T2+.36 else 0; vi=math.sin(t*70)*.006*sum(math.exp(-(t-k)*14) for k in(T1,T2) if t>k)
        inc=138*(1-g_)+40+5*re; qn=Matrix(rot((1,0,0),inc).tolist())@Matrix(rot((0,0,1),35*(1-g_)).tolist()); em.rotation_quaternion=qn.to_quaternion(); em.location=(ME[0]+vi+.10*(1-g_),ME[1]-.12*g_+.06,ME[2]-.02+.05*math.sin(math.pi*g_)); em.scale=(1.12,)*3
        # gotita
        l=HJ(lengua_v(sale)); setv(lt,l); lb.location=H(V(0,-.150,.607)); lb.data.energy=1.6*ab; n_=float(ss(t,1.14,1.36)); R_=.0036*S*max(.01,n_); y=l[l[:,1]<l[:,1].min()+.004*S].mean(0)+V(0,-.0028*S,-.002*S); tr=.10*math.sin(t*28)      # una sola gotita en la punta de la lengua
        setv(got,gv*[R_*(1-tr*.5),R_*(1-tr*.5),R_*(1+tr)]+y); setv(bri,bv0*.0008*S*n_+y+V(-.0012,-.0033,.0012)*S); got.hide_render=bri.hide_render=n_<.02
    return mover,{'t1':vista((.36,YW-4.05,1.84),(-.03,YW-.3,.84),(.16,YW-3.0,1.36),(0,YW-.1,.90),foco=(0,YW,1.),lente=36,f=2.4)}
