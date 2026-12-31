from lib import *
from humano import *
import humano
from skimage.measure import find_contours
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
# Cabeza de cristal de perfil (mira a la izquierda). El cerebro de gelatina se abre como una casa de muñecas: dentro hay un comedor
# tallado en el mismo tejido plegado, con una figurita violeta que muerde su pizza a la vez que la mujer abre la boca vacía.
E=12.; FON=(.055,.012,.085)
VC,VR=V(-.04,.105),V(.72,.395)            # ventana ovalada (y,z) por la que se ve el comedor
PE=.78; PISO=-.235; AG=V(.03,.205)               # suelo y agujero (x,y), en la línea media y algo atrás
SF=.42; TB=1.95; XF=-.11                  # escala de la figurita, segundo del mordisco y dónde se sienta
MESA=V(XF,-.43); ZM=.045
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
def cristal(nombre,op=.75,pot=2.2,fuera=False,z0=-2.6,z1=-1.1,fz=.9,lila=(.80,.62,1.),brillo=.10):
    """Vidrio soplado: transparente de frente, borde encendido lila arriba y rojo de la mesa en el cuello; abajo se deshace."""
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; f=M('POWER',lw.outputs['Facing'],pot); xyz=N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'],xyz.inputs[0])
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(rampa(N,L,xyz.outputs[2],z0,z1),c.inputs[0]); c.inputs[6].default_value=(.62,.022,.020,1); c.inputs[7].default_value=(*lila,1); e=N.new('ShaderNodeEmission'); L.new(c.outputs[2],e.inputs[0]); e.inputs[1].default_value=fz
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12; g.inputs[0].default_value=(1,.92,1,1); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.975,.96,.99,1)
    k=attr(N,'fuera') if fuera else 1.; a=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',f,op),k),tr.outputs[0],e.outputs[0]); b=mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.25,f),brillo),k),a,g.outputs[0])
    L.new(mezcla(N,L,rampa(N,L,xyz.outputs[2],-4.3,-2.7),N.new('ShaderNodeBsdfTransparent').outputs[0],b),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def velo(m):
    """Mando para desvanecer un material entero."""
    N,L=nodos(m); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; v=N.new('ShaderNodeValue'); L.new(mezcla(N,L,v.outputs[0],N.new('ShaderNodeBsdfTransparent').outputs[0],s0.inputs[0].links[0].from_socket),s0.inputs[0]); return v.outputs[0]
def cabello(M,M2):
    """Pelo de vidrio: mechones que van de la frente a la goma, flequillo y coleta."""
    g=np.random.default_rng(4); goma=V(0,.98,.44); pz=[]; cas=[]
    for k in range(46):
        a=(k/45-.5)*2*1.28; o=V(.80*math.sin(a),-.83+.62*(1-math.cos(a)),.36-.62*(1-math.cos(a))*.95); c=[]
        for w in np.linspace(0,1,14):
            p=o*(1-w)+goma*w; q=(p-V(0,.0,-.12))/V(.86,1.06,.86); q=q/np.linalg.norm(q)*V(.86,1.06,.86)+V(0,.0,-.12); c.append(q*(1-w**5)+goma*w**5)
        cas.append(tube(curve(c,26),(.011+.007*g.random())*np.r_[np.linspace(.4,1,6),np.ones(14),np.linspace(1,.6,6)],6))
    for k in range(9):
        x=(k/8-.5)*2; a=V(.40*x,-.80+.16*x*x,.42); b=V(.58*x,-1.10+.24*x*x,.16); c=V(.66*x+.03,-1.07+.30*x*x,-.13-.10*x*x); d=V(.70*x+.06,-1.05+.33*x*x,-.32-.16*abs(x)+.05*g.random())
        pz.append(tube(curve([a,b,c,d],22),.078*np.sin(np.linspace(.35,3.0,22))**.7+.004,14))
    for k in range(15):
        an=k*2.399; r=.17*math.sqrt((k+.5)/15); u=V(math.cos(an)*r,math.sin(an)*r*.8,0); L_=[]
        for w,(y,z,e) in zip(np.linspace(0,1,7),((.96,.44,.35),(1.16,.60,.75),(1.40,.50,1.1),(1.56,.10,1.25),(1.58,-.45,1.2),(1.50,-.98,.95),(1.36,-1.46,.35))):
            t=w*2.2; L_.append(V(u[0]*math.cos(t)-u[1]*math.sin(t),(u[0]*math.sin(t)+u[1]*math.cos(t))*.9,.05*math.sin(k*3+w*5))*V(e,e,1)+V(0,y,z))
        pz.append(tube(curve(L_,46),.058*np.sin(np.linspace(.5,3.02,46))**.6+.004,10))
    an=np.linspace(0,2*np.pi,30); pz.append(tube(np.c_[.115*np.cos(an),1.02+.06*np.sin(an),.50+.115*np.sin(an)],.035,10)); return mesh('pelo_vidrio',*join(pz),M),mesh('casco',*join(cas),M2)

# --- brazos y manos de la figurita: cinemática inversa
def aeuler(M): return tuple(math.degrees(x) for x in Matrix(M.tolist()).to_euler('YXZ'))
class Brazo:
    def __init__(b,h,lado):
        b.h=h; b.l=lado; b.ix=h.hue.index; c=lambda n: h.cab[b.ix(n+lado)]; w=c('wrist')
        b.f0=c('finger3-1')-w; b.f0/=np.linalg.norm(b.f0); n=np.cross(c('finger2-1')-w,c('finger5-1')-w)*(1 if lado=='.R' else -1); n/=np.linalg.norm(n); b.n0=n-b.f0*(n@b.f0); b.n0/=np.linalg.norm(b.n0); b.M0=np.stack([b.f0,b.n0,np.cross(b.f0,b.n0)],1)
    def cadena(b,loc):
        h=b.h; R={}; t={}; pose={}
        for i,n in enumerate(h.hue):
            pa=h.pad[i]; A,q=(R[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3)); Rn=A@loc[n] if n in loc else A
            if n in loc: pose[n]=aeuler(Rn@A.T)
            R[i]=Rn; t[i]=A@h.cab[i]+q-Rn@h.cab[i]
        return pose,R,t
    def resuelve(b,base,muneca,F,N,codo):
        """muneca (metros respecto a la cabeza), F dirección de los dedos, N hacia donde mira la palma."""
        h=b.h; l=b.l; _,R0,t0=b.cadena(base); ch=b.ix('head'); des=-(R0[ch]@h.cab[ch]+t0[ch]); F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); M=np.stack([F,N,np.cross(F,N)],1)@b.M0.T
        iu,il,iw=(b.ix(k+l) for k in ('upperarm01','lowerarm01','wrist')); pa=h.pad[iu]; A=R0[pa]; cu,cl,cw=h.cab[iu],h.cab[il],h.cab[iw]; hom=A@cu+t0[pa]+des; r_=lambda v: Rot.from_rotvec(v).as_matrix()
        def fk(x): U=A@r_(x[:3]); L=U@r_(x[3:6]); e=hom+U@(cl-cu); return e,e+L@(cw-cl),L@r_(x[6:9])
        def err(x): e,w,W=fk(x); return np.concatenate([(w-muneca)*1500,((W-M)*25).ravel(),x*[.12,.12,.12,.10,.25,.25,.35,.35,.35],(e-codo)*9])
        x=least_squares(err,np.zeros(9),max_nfev=60).x; return {'upperarm01'+l:r_(x[:3]),'lowerarm01'+l:r_(x[3:6]),'wrist'+l:r_(x[6:9])},np.linalg.norm(fk(x)[1]-muneca)
def agarre(b,mu,F,N,metas,codo1):
    """Dobla cada dedo hasta que su yema toca su meta (ejes de la porción, metros). codo1 = por dónde pasa el nudillo del pulgar."""
    h=b.h; F=np.array(F,float); F/=np.linalg.norm(F); N=np.array(N,float); N-=F*(N@F); N/=np.linalg.norm(N); W=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; w=h.cab[b.ix('wrist'+b.l)]
    rep=lambda p: w+W.T@(np.array(p,float)-np.array(mu,float)); out={}; r_=lambda v: Rot.from_rotvec(v).as_matrix()
    for d,m in metas.items():
        c=[h.cab[b.ix(f'finger{d}-{k}{b.l}')] for k in (1,2,3)]+[h.cola[b.ix(f'finger{d}-3{b.l}')]]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej); m=rep(m)
        if d==1: ms=lambda x:(r_(x[:3]),r_(x[3:6]),r_(x[6:9])); x0=np.zeros(9); pes=np.r_[[.004]*3,[.012]*6]
        else: ms=lambda x:(r_(b.n0*x[2])@r_(ej*x[0]),r_(ej*x[1]),r_(ej*x[1]*.55)); x0=np.array([.6,.6,0.]); pes=np.array([.002,.002,.012])
        def fk(x): A,B,C=ms(x); p1=c[0]+A@(c[1]-c[0]); p2=p1+A@B@(c[2]-c[1]); return p1,p2,p2+A@B@C@(c[3]-c[2])
        def err(x):
            p1,p2,p3=fk(x); e=[p3-m,x*pes]
            if d==1: e.append((p2-rep(codo1))*.6)
            return np.concatenate(e)
        x=least_squares(err,x0,max_nfev=200).x
        for k,M in enumerate(ms(x)): out[f'finger{d}-{k+1}{b.l}']=M
    return out

# --- el tejido plegado
def pliega(F,lo,h,s,amp,sem,anc=.30,mask=1.):
    """Pliegues de corteza sobre cualquier forma: cada punto lee el surco al pie de su normal."""
    G=gaussian_filter(F,.6); g=np.stack(np.gradient(G,h),-1); g/=np.linalg.norm(g,axis=-1)[...,None]+1e-6; P=np.stack(np.meshgrid(*[np.arange(k,dtype=np.float32) for k in F.shape],indexing='ij'),-1)
    n=banda(F.shape,s,h,sem); q=P-g*(F[...,None]*.95/h); n=map_coordinates(n,q.reshape(-1,3).T,order=1,mode='nearest').reshape(F.shape); sur=np.exp(-(n/anc)**2)*mask
    return F+amp*sur-.22*amp*np.clip(np.abs(n),0,1.4)*mask,sur
def metrica(Y,Z): return np.sqrt(((Y-VC[0])/VR[0])**2+((Z-VC[1])/VR[1])**2)
def cerebro():
    h=.0145 if not Q else .026; lo=V(-.86,-1.06,-1.5); P=grid(lo,V(.86,1.12,.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,-.02,-.02),(.70,.90,.62)); F=-smin(-F,Z+.33,.16); F=smin(F,ball(P,(0,.55,-.10),(.52,.42,.36)),.12)
    for s in(-1,1): F=smin(F,ball(P,(.47*s,-.16,-.33),(.25,.47,.19)),.05)
    F=F+.17*np.exp(-(X/.028)**2)*ss(Z,.50,.56)
    zs=-.20+.36*(Y+.55); F=F+.05*np.exp(-((Z-zs)/.030)**2)*ss(np.abs(X),.34,.5)*ss(Y,-.72,-.55)*(1-ss(Y,.15,.4)); F=gaussian_filter(F,.012/h); F,sur=pliega(F,lo,h,.046,.088,8)
    cb=smin(ball(P,(.24,.60,-.60),(.30,.28,.19)),ball(P,(-.24,.60,-.60),(.30,.28,.19)),.04); cb=cb+.013*np.abs(np.sin(Z*46+Y*14))
    st=cadena(P,[(0,.21,-.30),(0,.22,-.58),(0,.27,-.85),(0,.31,-1.6)],[.15,.15,.10,.075],14); B=smin(cb,st,.05)
    tv,tf=iso(F,lo,h); tas=samp(sur,tv,lo,h)                                                               # piel entera: la tapa que se abre
    m=metrica(Y,Z); C=(m-1)*.45; C=-smin(-C,X+.40,.16); C=-smin(-C,Z-(PISO-.03),.05); C,s2=pliega(C,lo,h,.085,-.030,5,mask=ss(Z,PISO+.04,PISO+.16))
    raj=np.maximum(np.hypot((Y-.43+.04*np.sin(Z*16))/.050,(Z-.10)/.20)-1,X+.2)*.05; C=np.minimum(C,raj)        # resquicio al fondo
    C=np.minimum(C,cone(P,(AG[0],AG[1],PISO+.05),(0,.22,-.55),.075,.055)); F0=F; sal=[]
    for corte in(False,True):                 # entero (t1) y cortado como maqueta, con el tronco a la vista bajo el suelo (t2)
        F=np.maximum(np.maximum(F0,X-.24+.42*ss(Z,PISO+.02,PISO+.12)),-np.maximum(-.34-X,Z-(PISO-.03))) if corte else F0
        U=np.minimum(F,B); G=np.maximum(U,-C); v,f=iso(G,lo,h); en=samp(-C,v,lo,h)>samp(U,v,lo,h)-.004
        a=np.where(en,ss(samp(s2,v,lo,h),.15,.9),ss(samp(sur,v,lo,h),.15,.85)*(samp(F,v,lo,h)<samp(B,v,lo,h)))
        nor=np.stack([samp(k,v,lo,h) for k in np.gradient(G)],-1); nor/=np.linalg.norm(nor,axis=1)[:,None]+1e-9; sal.append((v,f,a[:,None],en,nor,ss(.03-samp(B,v,lo,h),0,.03)*(np.abs(v[:,0])<.2)*(v[:,1]<.42)))
    m0=metrica(tv[:,1],tv[:,2]); mt=m0+.035*np.sin(tv[:,1]*23+np.sin(tv[:,2]*19)*2); ok=((m0<1.03)&(tv[:,0]>.05))[tf].all(1); us=np.unique(tf[ok]); inv=np.zeros(len(tv),int); inv[us]=np.arange(len(us))
    return sal,(tv[us],inv[tf[ok]],tas[us][:,None],mt[us])
def suelo():
    h=.0065 if not Q else .012; lo=V(-.50,-.74,PISO-.10); P=grid(lo,V(.36,.66,PISO+.07),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; r=np.hypot(X-AG[0],Y-AG[1])
    F=Z-PISO; F,sur=pliega(F,lo,h,.050,.022,3,.26,mask=ss(r,.125,.175)); F=-smin(-F,r-.074,.022); F=-smin(-F,.23-X,.05)      # orificio redondo y liso
    F=np.maximum(F,(PISO-.085)-Z); F=np.maximum(F,np.hypot(X/.62,(Y+.04)/.70)-1); v,f=iso(F,lo,h); return v,f,ss(samp(sur,v,lo,h),.2,.9)[:,None]
def muebles():
    h=.0050 if not Q else .008; R_=[]
    lo=V(-.23,-.23,-.02); P=grid(lo,V(.23,.23,.34),h); al=ZM-PISO; r=np.hypot(P[...,0],P[...,1]); Z=P[...,2]
    F=np.maximum(r-.175,np.abs(Z-(al-.020))-.020); F=smin(F,cone(P,(0,0,.01),(0,0,al-.03),.040,.030),.05); F=smin(F,np.maximum(r-.10,np.abs(Z-.008)-.012),.05); ar=ss(Z,al-.022,al-.006)
    F,s=pliega(gaussian_filter(F,1.3),lo,h,.021,.016,2,.27,mask=1-.62*ar); v,f=iso(F,lo,h); R_.append((v+V(MESA[0],MESA[1],PISO),f,samp(s,v,lo,h)))
    lo=V(-.14,-.17,-.02); P=grid(lo,V(.14,.17,.46),h); Z=P[...,2]; F=caja(P,(0,0,.170),(.095,.095,.024),.022); F=smin(F,caja(P,(0,.092,.31),(.088,.020,.115),.018),.03)
    for x in(-1,1):
        for y in(-1,1): F=smin(F,cone(P,(.078*x,.078*y,-.005),(.066*x,.066*y,.17),.017,.021),.025)
    F,s=pliega(gaussian_filter(F,1.1),lo,h,.019,.014,4,.27); v,f=iso(F,lo,h); R_.append((v,f,samp(s,v,lo,h)))
    lo=V(-.15,-.15,-.17); P=grid(lo,V(.15,.15,.20),h); Z=P[...,2]; r=np.hypot(P[...,0],P[...,1])                 # lámpara: campana hueca colgada de un tallo
    d=np.sqrt(r**2+((Z+.13)*1.05)**2); F=np.maximum(np.abs(d-.108)-.011,-.13-Z); F=smin(F,cone(P,(0,0,-.03),(.004,.0,.21),.014,.010),.03); F,s=pliega(gaussian_filter(F,.9),lo,h,.017,.011,6,.28); v,f=iso(F,lo,h); R_.append((v,f,samp(s,v,lo,h)))
    return R_
def cabellera(h):
    """Casco tallado, flequillo recto y coleta alta, en metros y en reposo: la misma silueta que la mujer."""
    H=h.cab[h.hue.index('head')]; hh=.0024 if not Q else .004; lo=H+V(-.10,-.13,-.12); P=grid(lo,H+V(.10,.21,.215),hh); q=P-H; X,Y,Z=q[...,0],q[...,1],q[...,2]
    p=h.v0[:13380]; o=humano._datos()['m_orejas'][:13380]<.1; pr=p-H; ok=o&(pr[:,2]>-.06)&(np.abs(pr[:,0])<.1); ar=cKDTree(pr[ok]); fp=humano._datos()['f_piel'].astype(int); nv=np.zeros_like(h.v0); a,b,c,e=(h.v0[fp[:,i]] for i in range(4)); x=np.cross(c-a,e-b)
    for i in range(4): np.add.at(nv,fp[:,i],x)
    nv=(nv/(np.linalg.norm(nv,axis=1)[:,None]+1e-9))[:13380][ok]; Pq=q.reshape(-1,3); d,i=ar.query(Pq,k=6,workers=-1); w=1/(d+.002); D=((Pq[:,None]-pr[ok][i])*nv[i]).sum(-1); D=((D*w).sum(1)/w.sum(1)).reshape(X.shape)
    lin=np.interp(Y,[-.085,-.070,-.057,-.045,-.031,-.012,.012,.030,.10],[.112,.100,.080,.050,.024,.014,.004,-.022,-.034]); az=np.arctan2(X,Z-.05)
    F=np.maximum(D-.0085-.0016*np.sin(az*34),(lin-Z)*.8); F=np.maximum(F,-(D+.02))
    fl=np.maximum(np.abs(D-.011-.0018*np.sin(X*620))-.0115,np.maximum(.061+3.2*np.clip(np.abs(X)-.036,0,1)**1.6-Z,np.maximum(np.abs(X)-.066,Y+.030))); fl=np.maximum(fl,Z-.150)
    T=cadena(q,[(0,.050,.130),(0,.078,.168),(0,.106,.180),(0,.135,.146),(0,.146,.070),(0,.142,-.010),(0,.134,-.085)],[.013,.014,.026,.034,.036,.026,.008],26); T=T-.0022*np.sin(np.arctan2(X,Y-.13)*9+Z*14)*ss(Y,.09,.12)
    g=np.hypot(np.hypot(X,(Y-.066)*.8+(Z-.152)*.6)-.015,(Z-.152)*.8-(Y-.066)*.6)-.0055; F=np.minimum(smin(smin(F,fl,.003),T,.006),g); return iso(gaussian_filter(F,.6),lo,hh)
LP,WP=.30,.112
def porcion(mordida):
    h=.0036 if not Q else .006; lo=V(-.15,-.05,-.035); P=grid(lo,V(.15,LP+.03,.065),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; n=noise3(X.shape,.013/h,1); n2=noise3(X.shape,.006/h,2); al=math.atan2(WP,LP); lat=(np.abs(X)-WP*(1-Y/LP))*math.cos(al)
    F=np.maximum(np.maximum(lat,-Y),np.abs(Z)-.009)+.0009*n; F=smin(F,cone(P,(-WP+.01,0,.006),(WP-.01,0,.006),.021,.021)+.0026*n,.012); qs=np.maximum(np.maximum(lat+.006+.003*n,.026-Y),np.abs(Z-.012-.0012*n)-.007)
    for x0,y0,l in((.084,.07,.020),(.055,.15,.028),(.028,.22,.022)): qs=smin(qs,cone(P,(x0*.95,y0,.010),(x0*1.08,y0,.004-l),.0085,.005),.010)
    pep=None
    for x,y,r in((-.032,.075,.030),(.040,.085,.028),(.0,.158,.027)): e=np.hypot(X-x,Y-y)-r; k=np.maximum(e,np.abs(Z-.022-.10*np.clip(e+r*.5,0,1))-.0042); pep=k if pep is None else np.minimum(pep,k)
    G=np.minimum(smin(F,qs,.004),pep)
    if mordida:
        b=ball(P,(0,LP-.012,.0),.050)
        for k in range(7): a=(k/6-.5)*2.3; b=np.minimum(b,ball(P,(.047*math.sin(a),LP-.012-.047*math.cos(a),0),.0105))
        G=np.maximum(G,-b)
    v,f=iso(G,lo,h); s=lambda A:samp(A,v,lo,h); dF,dq,dp=s(F),s(qs),s(pep); c=np.tile(V(.33,.050,.30),(len(v),1))*(1+.25*np.clip(s(n),-1,1.5))[:,None]; c=np.where((dq<dF)[:,None],V(.80,.46,.92)*(1+.08*s(n2))[:,None],c); c=np.where((dp<np.minimum(dF,dq))[:,None],V(.30,.006,.17),c)      # queso claro, salami ciruela, borde tostado: todo en violetas
    if mordida: c=np.where((s(b)<.003)[:,None],V(.62,.36,.80),c)
    y=np.clip(v[:,1]/LP,0,1); v[:,2]-=.020*y**2.2; return v,f,np.clip(c,0,1)

# --- medallón
def perfil(h,ge):
    """Contorno de la cabeza con coleta (con la boca como diga el gesto)."""
    from scipy.ndimage import binary_closing,binary_fill_holes
    v0=h.v0.copy()
    for k,x in ge.items(): v0=v0+x*h.x[k]
    p=(v0-V(0,-.045,.712))*E; q=p[humano._datos()['f_piel'].astype(int)]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9): s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=3)|(im>0)).astype(float); im[:,:24]=0
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.3),.5),key=len)/62-V(2,2.4); c=c[:-1] if np.allclose(c[0],c[-1]) else c; c=np.roll(c,-int(c[:,1].argmax()),0); c=np.r_[c,c[:1]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; k=np.linspace(0,s[-1],241)[:-1]; return np.stack([np.interp(k,s,c[:,i]) for i in(0,1)],1)*.140+V(-.03,.10)
class Medallon:
    """Miniatura fija del perfil en la esquina: el punto dice dónde estamos y la mandíbula mastica con la mujer."""
    def __init__(s,h):
        s.c0,s.c1=perfil(h,{}),perfil(h,{'mouth-open':1.25}); zb=(h.v0[humano._datos()['m_labios']>.5].mean(0)[2]-.712)*E*.140+.10-.022; s.c1[:,0]+=.075*np.exp(-((s.c1[:,1]-zb)/.017)**2)*(s.c1[:,0]<-.12)       # muesca de la boca abierta
        an=np.linspace(0,2*np.pi,61); d=np.c_[np.cos(an[:-1]),np.sin(an[:-1]),0*an[:-1]]; fa=[list(range(60))]; n=len(s.c0)
        s.K=[(mesh('mini_f',d*.34,fa,plano('mf',(.030,.006,.050))),0),(mesh('mini_a',*tube(np.c_[.34*np.cos(an),.34*np.sin(an),0*an],.010,8),plano('ma',(.72,.50,.95),.9)),.01)]
        s.p=mesh('mini_p',np.c_[s.c0,0*s.c0[:,0]],[list(range(n))],plano('mp',(.36,.20,.52),.8),smooth=False); s.l=mesh('mini_c',*s.li(s.c0),plano('mc',(.92,.80,1.),1.)); s.K+=[(s.p,.01),(s.l,.015)]
        v,f=ico(3); s.pt=mesh('mini_pt',v*[.047,.047,.02],f,plano('mt',(1,.93,1.),1)); s.ha=mesh('mini_ha',d,fa,plano('mh',(.80,.36,.95),1))
        for o in bpy.data.objects:
            if o.name.startswith('mini_'): o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    def li(s,c): return tube(np.r_[np.c_[c,0*c[:,0]],[[*c[0],0]]],.007,6)
    def poner(s,C,M,D,lente,boca,punto,brillo,x=.546,y=.669):
        fr=M-C; fr/=np.linalg.norm(fr); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); ar=np.cross(de,fr); hh=D*18/lente; hw=hh*9/16; O=C+fr*D+de*x*hw+ar*y*hh; e=.66*hh/1.286; q=Matrix(np.stack([de,ar,-fr],1).tolist()).to_quaternion()
        c=s.c0*(1-boca)+s.c1*boca; setv(s.p,np.c_[c,0*c[:,0]]); setv(s.l,s.li(c)[0])
        for o,z in s.K+[(s.ha,.02),(s.pt,.04)]: o.rotation_mode='QUATERNION'; o.rotation_quaternion=q; o.location=O-fr*z*e; o.scale=(e,)*3
        p=O+(de*punto[0]+ar*punto[1])*e; s.pt.location=p-fr*.04*e; s.ha.location=p-fr*.02*e; s.ha.scale=(.085*e*(1+.25*brillo),)*3; s.pt.scale=(e*(.75+.25*brillo),)*3; s.pt.data.materials[0].node_tree.nodes['E'].inputs[1].default_value=1+1.5*brillo

def gel(nombre,ventana=False,bmp=(30,.05)):
    """Gelatina berenjena: color y luz propia por vértice; la tapa se abre como un iris."""
    M=mat(nombre,attr='Col',var=(4,.14),bump=((bmp[0],bmp[1],'n'),),rough=.22,coat=1,rim=((.95,.30,.95),.40,2.2)); N,L=nodos(M); e=N.new('ShaderNodeEmission'); L.new(attr(N,'Luz','Color'),e.inputs[0]); s0=[q for q in N if q.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket
    A=N.new('ShaderNodeAddShader'); L.new(ant,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); sal=A.outputs[0]
    if ventana:
        w=N.new('ShaderNodeValue'); w.name='W'; d=nodo_mat(N,L,'SUBTRACT',attr(N,'met'),w.outputs[0]); e2=N.new('ShaderNodeEmission'); e2.inputs[0].default_value=(.95,.42,1,1); L.new(nodo_mat(N,L,'MULTIPLY',rampa(N,L,d,.16,.0),.55),e2.inputs[1]); A2=N.new('ShaderNodeAddShader'); L.new(sal,A2.inputs[0]); L.new(e2.outputs[0],A2.inputs[1])
        sal=mezcla(N,L,rampa(N,L,d,-.02,.02),N.new('ShaderNodeBsdfTransparent').outputs[0],A2.outputs[0])
    L.new(sal,s0.inputs[0]); return M
def tinte(a,claro=1.): return (V(.21,.022,.27)*(1-a)+V(.030,.002,.060)*a)*claro,(V(.150,.014,.200)*(1-a)+V(.010,.001,.022)*a)

CAMS={'t1':((10.8,-2.3,-1.6),(0,.02,-.52),(1.95,-.60,.50),(-.08,-.16,.095)),'t2':((1.62,-.42,.86),(XF,-.13,.16),(2.88,-.14,1.52),(0,.015,-.09))}
LEN={'t1':70,'t2':90}

def construir():
    reset(**R); world((.05,.015,.08),.8); bpy.context.scene.cycles.transparent_max_bounces=18
    m=plano('fondo',FON); N,L=nodos(m); gr=N.new('ShaderNodeVectorMath'); gr.operation='LENGTH'; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],gr.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(rampa(N,L,gr.outputs['Value'],.5,6.5,1,0),x.inputs[0]); x.inputs[6].default_value=(.020,.004,.036,1); x.inputs[7].default_value=(.125,.026,.185,1); L.new(x.outputs[2],N['E'].inputs[0])
    fo=mesh('fondo',[(0,-16,-16),(0,16,-16),(0,16,16),(0,-16,16)],[(0,1,2,3)],m); fo.location=(-6,.4,.6)
    for a in((4.5,-3.5,4.2),(0,0,0),2.0,300,(1,.88,.98)),((1.5,3.8,2.6),(0,.2,0),1.3,380,(.80,.50,1.)),((3.2,-1.5,-4.8),(0,0,-.6),2.2,240,(1,.22,.12)): area(*a).visible_glossy=a[3]==380
    # --- la mujer real, de cristal, con la boca vacía
    h=Humano(genero=0,edad=.12,tono='trigueno',pelo=None,centro='head',escala=E,rayosx=True,piel=cristal('piel_v',fuera=True,op=.85,pot=2.4))
    for o in list(bpy.data.objects):
        if o.type=='MESH' and (o.name.split('.')[0] in('camiseta','pantalon','zapatos','pelo','lengua')): o.hide_render=True
        if o.type=='MESH' and o.name.startswith('dientes'): o.hide_render=True
    h._neutro.iterations=6; h.partes[0][0].data.materials[0]=cristal('piel_v2',fuera=True,op=.85,pot=2.4)
    me=cristal('ojo_v',op=.60,pot=1.3,lila=(1,.88,.86),brillo=.35); N,L=nodos(me); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; ant=s0.inputs[0].links[0].from_socket; e=N.new('ShaderNodeEmission'); L.new(attr(N,'Col','Color'),e.inputs[0]); e.inputs[1].default_value=1.6; L.new(mezcla(N,L,attr(N,'iris'),ant,e.outputs[0]),s0.inputs[0])
    for o in h.ojos:
        o.data.materials[0]=me; at=o.data.attributes.new('iris','FLOAT','POINT'); at.data.foreach_set('value',ss(-h.vo[:,1]/np.linalg.norm(h.vo,axis=1),.865,.885).astype(np.float32))
    mp,m2=(cristal(k,op=.55,pot=1.5,brillo=.22,lila=(.86,.58,.95)) for k in('pelo_v','casco_v')); vel=velo(m2); fuera=[h.partes[0][0],*h.ojos,*cabello(mp,m2)]; med=Medallon(h)
    # --- cerebro abierto, tapa, suelo y muebles: todo del mismo tejido
    LA=V(MESA[0]+.02,MESA[1]-.03,.385); FOCO=LA+V(0,0,-.135)
    CB,(tv,tf,ta,mt)=cerebro(); br=lambda p,k:(k*np.exp(-np.linalg.norm(p-FOCO,axis=1)/.26))[:,None]*V(.55,.17,.75); CE=[]; GC=gel('gel')
    for k,(v,f,a,en,nor,ta_) in enumerate(CB):
        col,emi=tinte(a); emi=np.where(en[:,None],emi*.22+br(v,.30)*(1-.8*a),emi); col=np.where(en[:,None],col*.42,col); CE.append((mesh('cerebro%d'%k,v,f,GC,attrs={'Col':col,'Luz':emi}),v,nor,emi,ta_))
    cer,cor_=CE[0][0],CE[1][0]; c,e=tinte(ta); GT=gel('tapa',True); tapa=mesh('tapa',tv,tf,GT,attrs={'Col':c,'Luz':e,'met':mt})
    v2,f2,a2=suelo(); c,e=tinte(a2,.75);r=ss(np.hypot(v2[:,0]-AG[0],v2[:,1]-AG[1]),.05,.085)[:,None]; sue=mesh('suelo',v2,f2,gel('gel2',bmp=(70,.10)),attrs={'Col':c*(.12+.88*r),'Luz':(e*.45+br(v2,.45)*(1-.8*a2))*r})
    mu=[]
    for k,(q,fa,s) in enumerate(muebles()): c,e=tinte(ss(s,.15,.9)[:,None],1.35); mu.append(mesh(('mesa_','silla_','lamp_')[k],q,fa,gel('mueble'+str(k),bmp=(110,.12)),attrs={'Col':c,'Luz':e*(.8 if k<2 else 2.6)}))
    lam=mu[2]; bom=mesh('bombilla',ico(3)[0]*.036,ico(3)[1],plano('bomb',(1,.80,1),5)); mesh('rojo',[(-.80,.26,-.14),(-.80,.62,-.14),(-.80,.62,.33),(-.80,.26,.33)],[(0,1,2,3)],plano('rojo',(.50,.004,.006),1.0)); mesh('fondo_hueco',ico(3)[0]*[.09,.09,.03]+V(0,.22,-.56),ico(3)[1],plano('hu',(.05,.004,.08)))
    # --- figurita maciza: el mismo cuerpo, sentado
    vio=mat('maciza',(.52,.25,.78),var=(9,.10),bump=((60,.10,'n'),),rough=.34,coat=.7,rim=((.90,.50,1),.45,2.),emit=lambda N,L,c:(.16,(.50,.20,.75))); ropa=mat('maciza_r',(.25,.050,.50),bump=((60,.12,'n'),),rough=.40,coat=.5,rim=((.80,.35,1),.35,2.2),emit=lambda N,L,c:(.08,(.20,.03,.36))); pel=mat('maciza_p',(.080,.010,.155),rough=.28,coat=.9,rim=((.85,.35,1),.45,2.2))
    n0=set(bpy.data.objects); w=Humano(genero=0,edad=.12,tono='trigueno',pelo='rapado',centro='head',escala=SF,ropa=(.2,.05,.4)); BR=Brazo(w,'.R'); BL=Brazo(w,'.L'); fig=[o for o in bpy.data.objects if o not in n0 and o.type=='MESH']
    for o in fig:
        n=o.name.split('.')[0]; o.data.materials[0]={'camiseta':ropa,'pantalon':ropa,'zapatos':pel}.get(n,vio)
        if n in('pelo','lengua'): o.hide_render=True
    pv,pf=cabellera(w); pe=mesh('peinado',pv,pf,pel); fig.append(pe)
    piz=[mesh('pizza_v%d'%k,q[0]*SF*PE,q[1],mat('pz%d'%k,attr='Col',bump=((130,.15,'n'),),rough=.30,coat=.8,rim=((.95,.55,1),.30,2.2),emit=lambda N,L,c:(.22,attr(N,'Col','Color'))),attrs={'Col':q[2]}) for k,q in enumerate((porcion(0),porcion(1)))]
    base={'neck01':(9,0,0),'head':(-3,0,0),'upperleg01.L':(-84,4,0),'upperleg01.R':(-84,-4,0),'lowerleg01.L':(86,0,0),'lowerleg01.R':(86,0,0)}; bas={}; Rm={}
    # en ejes propios: giro local = R_padre^T · giro_mundo · R_padre
    for i,n in enumerate(w.hue):
        A=Rm[w.pad[i]] if w.pad[i]>=0 else np.eye(3); G=np.array(Euler([math.radians(x) for x in base[n]],'YXZ').to_matrix()) if n in base else np.eye(3); Rm[i]=G@A
        if n in base: bas[n]=A.T@G@A
    MU,FF,NN=V(-.150,-.052,-.030),V(.93,.32,.05),V(.10,.10,.95); MT={1:(-.055,.018,.030),2:(-.018,.040,-.018),3:(-.020,.018,-.022),4:(-.030,-.002,-.022),5:(-.046,-.018,-.018)}; es=lambda p:V(-p[0],p[1],p[2]); PU=(-.085,-.010,.036)
    dR=agarre(BR,MU,FF,NN,MT,PU); dL=agarre(BL,es(MU),es(FF),es(NN),{k:es(p) for k,p in MT.items()},es(PU))
    w.poner(base,{}); mn=min(q.co[2] for o in fig if o.name.startswith('zapatos') for q in o.data.vertices); cu=w.punto('upperleg01.L'); OF=V(XF,-.105,PISO+.012-mn); boc0=w.punto('boca')/SF; mu[1].location=(XF,OF[1]+cu[1]-.02,PISO+.002)
    if globals().get('DEP'): print('cabeza',OF,'boca',boc0*SF+OF,'cadera',cu+OF)
    # --- migas de luz y la orden
    g=np.random.default_rng(9); iv,fi=ico(2); iv=iv*(1+.35*np.sin(iv@V(5,3,4)+1))[:,None]; NM=230; mo=mesh('miga0',iv,fi,plano('miga',(1,.86,1),2.6)); mo.location=(0,0,-999); mig=[inst(mo.data,(0,0,-99)) for _ in range(NM)]; tam=.0022+.0062*g.random(NM)**2.2
    a0,v0_=g.uniform(0,2*np.pi,NM),g.uniform(.34,.80,NM); ve=np.stack([g.uniform(-.10,.30,NM),v0_*np.cos(a0),v0_*np.sin(a0)+.16],1)      # corona que se abre: deja ver el mordisco en el centro
    gi=g.uniform(-9,9,(NM,3)); ang=g.uniform(0,2*np.pi,NM); tj=TB+.52+.30*g.random(NM); bol=mesh('orden',*ico(4),plano('orden',(1,.96,1),9))
    hm=plano('halo',(.95,.72,1),1.8); N,L=nodos(hm); s0=[k for k in N if k.type=='OUTPUT_MATERIAL'][0]; le=N.new('ShaderNodeVectorMath'); le.operation='LENGTH'; L.new(N.new('ShaderNodeTexCoord').outputs['Object'],le.inputs[0]); q=nodo_mat(N,L,'POWER',nodo_mat(N,L,'MAXIMUM',nodo_mat(N,L,'SUBTRACT',1,le.outputs['Value']),0),2.6); L.new(mezcla(N,L,nodo_mat(N,L,'MULTIPLY',q,.75),N.new('ShaderNodeBsdfTransparent').outputs[0],N['E'].outputs[0]),s0.inputs[0])
    an=np.linspace(0,2*np.pi,49)[:-1]; halo=mesh('halo',np.c_[np.cos(an),np.sin(an),0*an],[list(range(48))],hm); hal2=inst(halo.data,(0,0,-99))
    def punto_luz(p,e,c,r=.03): l=bpy.data.lights.new('p','POINT'); l.energy=e; l.color=c; l.shadow_soft_size=r; o=bpy.data.objects.new('p',l); bpy.context.scene.collection.objects.link(o); o.location=p; return o
    lb=punto_luz(FOCO,1.9,(.93,.62,1)); lo_=punto_luz((0,0,-99),1.,(1,.85,1)); clave=area((1.25,-.85,.80),(XF,-.12,.12),.30,11,(1,.86,.97)); area((.25,.52,.40),(0,-.1,.15),.12,2.2,(.85,.45,1)); area((-.36,-.38,.12),(.1,-.1,.1),.14,1.1,(1,.16,.09))
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.visible_camera=False
    D=dust(60,(-2.5,-3,-3),(2.4,3,3),.010,(.85,.55,1.),1.0); D2=dust(40,(-.3,-.6,-.2),(.6,.5,.42),.0022,(.95,.7,1.),1.6,seed=5)
    # recorrido de la orden: se junta en el aire junto a la silla y cae a plomo por el agujero
    RT=curve([(.16,.10,.06),(.13,.15,.085),(.07,.195,.02),(AG[0],AG[1],-.10),(AG[0],AG[1],PISO),(.01,.215,-.40),(0,.22,-.72)],200); sP=float(np.argmin(np.linalg.norm(RT-V(AG[0],AG[1],PISO),axis=1)))/199
    cur=lambda t:float(np.interp(t,[TB+.76,TB+.98,TB+1.28,TB+1.50,TB+1.62,TB+1.9],[0,.10,sP-.10,sP-.01,sP+.10,.9]))
    sc=[cer,cor_,tapa,sue]+mu+[bom]; p0={o.name:V(*o.location) for o in sc}; MAS=(TB+.30,TB+.80,TB+1.30)
    def mastica(t): return float(sum(math.sin(math.pi*np.clip((t-t0)/.42,0,1))**2 for t0 in MAS))
    def abre(t): return float(ss(t,.15,1.25)*(1-ss(t,TB-.05,TB+.06))+.42*mastica(t))       # la mandíbula de las dos, a la vez
    def mover(t,u,toma):
        c=CAMS[toma]; ku=1-(1-u)**1.9 if toma=='t1' else .94*float(ss(u,.0,.50))+.06*u; C=V(*c[0])*(1-ku)+V(*c[2])*ku; M=V(*c[1])*(1-ku)+V(*c[3])*ku; vis[toma]=vista(C,M,C,M,lente=LEN[toma],f=(1.4+5*ku,9)[toma=='t2']); fr=(M-C)/np.linalg.norm(M-C); de=np.cross(fr,[0,0,1]); de/=np.linalg.norm(de); q=Matrix(np.stack([de,np.cross(de,fr),-fr],1).tolist()).to_quaternion(); b=abre(t); z=t-TB; gol=math.exp(-max(z,0)*4.5)*(z>0)
        h.poner({},{'mouth-open':1.15*b,'eye-left-closure':.35*b,'eye-right-closure':.35*b},mirada=(.0,-20,-3.2),mover=(0,0,-.082))
        GT.node_tree.nodes['W'].outputs[0].default_value=-.1+1.35*float(ss(t,.18,.95)); vel.default_value=1-float(ss(t,.20,.65))
        clave.visible_glossy=toma=='t2'
        for o in [tapa,*D]+fuera: o.hide_render=toma=='t2'
        # el golpe sacude el comedor entero
        sa=V(.3,.6,1.)*.011*gol*math.sin(z*48)
        for o in sc: o.location=p0[o.name]+sa
        ph=.05*math.sin(t*2.1)+.42*gol*math.sin(z*15)+.12*math.exp(-max(z,0)*1.2)*(z>0)*math.sin(z*9); lam.rotation_euler=(ph,.3*ph,0); lam.location=LA+sa; bom.location=lam.location+Matrix.Rotation(ph,3,'X')@Vector((0,0,-.105)); lb.location=bom.location+Vector((0,0,-.05)); lb.data.energy=1.35*(1+.5*gol*math.sin(z*40))
        ob,v,nor,emi,ta_=CE[int(toma=='t2')]; cer.hide_render=toma=='t2'; cor_.hide_render=toma!='t2'; k=np.linalg.norm(v-V(0,-.1,.1),axis=1)
        if toma=='t2':                        # el brillo de la orden baja por el tronco
            zl=PISO-.03-1.25*max(0,t-TB-1.22); pul=ta_*float(ss(t,TB+1.18,TB+1.34))*(np.exp(-((v[:,2]-zl)/.055)**2)*1.1+.22*np.exp(-((v[:,2]-zl)/.16)**2)+.12*ss(v[:,2],zl,zl+.05)*(v[:,2]<PISO)); luz=emi+pul[:,None]*V(1.,.62,1.)
            ob.data.attributes['Luz'].data.foreach_set('color',np.c_[luz,np.ones(len(luz))].astype(np.float32).ravel())
        setv(ob,v+nor*(.012*np.sin(k*18-z*26)*math.exp(-z*3.5)*ss(z*3.5-k,0,.4))[:,None] if z>0 else v)
        # la figurita lleva la pizza a la boca, muerde y la aparta un poco
        ac=float(ss(t,-.55,1.88)); cab=5*b*(z<0)+7*math.exp(-((z-.03)/.09)**2); bo=boc0+V(0,.012,-.004); fin=bo-V(0,LP*PE-.018,-.012); ini=V(0,-.47,-.20); K=ini*(1-ac)+fin*ac+V(0,-.02,.05)*math.sin(math.pi*ac)*.6
        if z>0: K=K+V(0,-.075,-.030)*float(ss(z,.06,.40))
        pi=math.radians(-4-10*(1-ac)+3*math.sin(z*9)*gol); MP=np.array(Matrix.Rotation(math.radians(34),3,'Y')@Matrix.Rotation(pi,3,'X'))
        xR,eR=BR.resuelve(bas,K+MP@MU,MP@FF,MP@NN,V(-.27,-.12,-.42)); xL,eL=BL.resuelve(bas,K+MP@es(MU),MP@es(FF),MP@es(NN),V(.27,-.12,-.42))
        if globals().get('DEP'): print('error manos',round(eR,3),round(eL,3))
        po,_,_=BR.cadena({**bas,**xR,**xL,**dR,**dL}); hd=po['head']; po['head']=(hd[0]+cab,hd[1],hd[2])
        w.poner(po,{'mouth-open':1.2*b if z<.2 else .35*mastica(t),'cerrar_ojos':.55+.45*float(ss(z,-.05,.05)),'sonrisa':.5*float(ss(z,.15,.4))})
        i=w.hue.index('head'); setv(pe,(pv@w.R[i].T+w.t[i]+w.des)*SF)
        for o in fig: o.location=OF+sa
        for k,o in enumerate(piz): o.location=OF+K*SF+sa if k==(z>.0) else V(0,0,-99); o.rotation_euler=Matrix(MP.tolist()).to_euler()
        # migas: estallan, caen a cámara lenta, botan y se juntan
        B0=OF+(bo+V(0,-.03,.0))*SF; s=cur(t)*198.9; pb=RT[int(s)]*(1-s%1)+RT[int(s)+1]*(s%1); jun=0
        for k,o in enumerate(mig):
            if z<=0: o.location=(0,0,-99); continue
            p=B0+ve[k]*(1-math.exp(-z*2.4))/2.4*1.25; p[2]-=.26*z*z; su=PISO+.012
            if p[2]<su: p[2]=su+.035*abs(math.sin((z+k)*8))*math.exp(-z*2.2)
            j=float(ss(t,tj[k],tj[k]+.34)); jun+=j/NM; r=.09*(1-j); p=p*(1-j)+(pb+V(math.cos(ang[k]+t*9)*r,math.sin(ang[k]+t*9)*r,.03*(1-j)))*j; o.location=p; e=tam[k]*(1-.75*float(ss(j,.75,1)))*min(1,z*30); o.scale=(e,)*3; o.rotation_euler=gi[k]*t
        rb=.043*float(jun)**.5*(1+.08*math.sin(t*22)); on=rb>.004; bol.location=pb if on else (0,0,-99); bol.scale=(max(rb,1e-4),)*3; lo_.location=pb+V(.02,0,.05) if on else V(0,0,-99); lo_.data.energy=.9*float(jun)*(1+2.5*float(ss(PISO+.04-pb[2],0,.08)))
        for o,p,e in((halo,pb,rb*2.6),(hal2,B0+V(.02,0,0),.15*math.exp(-abs(z-.03)*9)*(z>0))): o.location=V(*p)-fr*.05 if e>.004 else V(0,0,-99); o.scale=(max(e,1e-4),)*3; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q
        med.poner(C,M,float(np.linalg.norm(M-C))*(.68 if toma=='t1' else .80),LEN[toma],min(1,b),(-.03,.135),.4+.6*min(1,b)); drift(D,t); drift(D2,t,(0,0,.015),.006)
    vis={}; mover(TB,0,'t2'); mover(0,0,'t1'); return mover,vis
