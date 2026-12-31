from lib import *
from humano import *
import humano
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
# Tabla de la trattoria: la sal gorda cae sobre la carne de la berenjena, brotan perlas de agua, se funden y una gota rueda y cuelga del borde.
# 25 unidades = 1 m. Tabla en z=0. La rodaja A se apoya inclinada en la B, así el agua corre hacia la cámara.
S=25.; RA_,GR=1.10,.46; TIL=math.atan2(.46,1.80); FA=V(.42,-1.38,0); EX,EY,EN=V(1,0,0),V(0,math.cos(TIL),math.sin(TIL)),V(0,-math.sin(TIL),math.cos(TIL)); CA=FA+EY*RA_+EN*GR
PIN=V(.35,.35,3.35)                                                                  # punta de los dedos
def aeuler(M): return tuple(math.degrees(x) for x in Matrix(M.tolist()).to_euler('YXZ'))
def r_(v): return Rot.from_rotvec(v).as_matrix()
class Brazo:
    def __init__(b,h,l='.R'):
        b.h=h; b.l=l; b.ix=h.hue.index; c=lambda n:h.cab[b.ix(n+l)]; w=c('wrist'); b.f0=c('finger3-1')-w; b.f0/=np.linalg.norm(b.f0); n=np.cross(c('finger2-1')-w,c('finger5-1')-w); b.n0=n-b.f0*(n@b.f0); b.n0/=np.linalg.norm(b.n0); b.M0=np.stack([b.f0,b.n0,np.cross(b.f0,b.n0)],1)
    def pose(b,loc):
        h=b.h; R={}; po={}
        for i,n in enumerate(h.hue):
            pa=h.pad[i]; A=R[pa] if pa>=0 else np.eye(3); R[i]=A@loc[n] if n in loc else A
            if n in loc: po[n]=aeuler(R[i]@A.T)
        return po
    def resuelve(b,mu,F,N,codo):
        """Muñeca en mu (metros desde la cabeza), dedos hacia F, palma hacia N."""
        h=b.h; ch=h.cab[b.ix('head')]; cu,cl,cw=(h.cab[b.ix(k+b.l)]-ch for k in('upperarm01','lowerarm01','wrist')); M=np.stack([F,N,np.cross(F,N)],1)@b.M0.T; b.W=M
        def fk(x): U=r_(x[:3]); L=U@r_(x[3:6]); e=cu+U@(cl-cu); return e,e+L@(cw-cl),L@r_(x[6:9])
        def err(x): e,w,W=fk(x); return np.concatenate([(w-mu)*1500,((W-M)*25).ravel(),x*[.12,.12,.12,.1,.25,.25,.35,.35,.35],(e-codo)*9])
        x=least_squares(err,np.zeros(9),max_nfev=90).x; return {k+b.l:r_(x[i:i+3]) for k,i in(('upperarm01',0),('lowerarm01',3),('wrist',6))}
    def pinza(b,mu,metas):
        h=b.h; w=h.cab[b.ix('wrist'+b.l)]; out={}
        for d,m in metas.items():
            c=[h.cab[b.ix(f'finger{d}-{k}{b.l}')] for k in(1,2,3)]+[h.cola[b.ix(f'finger{d}-3{b.l}')]]; dr=c[2]-c[0]; dr/=np.linalg.norm(dr); ej=np.cross(dr,b.n0); ej/=np.linalg.norm(ej); q=w+b.W.T@(m-mu)
            if d==1: ms=lambda x:(r_(x[:3]),r_(x[3:6]),r_(x[6:9])); x0=np.zeros(9); pes=np.r_[[.0012]*3,[.0035]*6]
            else: ms=lambda x:(r_(b.n0*x[2])@r_(ej*x[0]),r_(ej*x[1]),r_(ej*x[1]*.6)); x0=np.array([.6,.6,0.]); pes=np.array([.002,.002,.010])
            def fk(x): A,B,C=ms(x); p1=c[0]+A@(c[1]-c[0]); p2=p1+A@B@(c[2]-c[1]); return p2+A@B@C@(c[3]-c[2])
            x=least_squares(lambda x:np.r_[fk(x)-q,x*pes],x0,max_nfev=200).x
            for k,M in enumerate(ms(x)): out[f'finger{d}-{k+1}{b.l}']=M
        return out
def torno(pr,n):
    pr=np.asarray(pr,float); a=np.arange(n)*2*np.pi/n; v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],n,1)],-1); i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(n),indexing='ij'); k=(j+1)%n; return v,np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4)
def rodaja(sem,R_):
    """Disco grueso: carne esponjosa con semillas en arcos y piel solo en el canto. Devuelve malla, función de altura y semillas."""
    g=np.random.default_rng(sem); n1=noise3((256,256),9,sem); n2=noise3((256,256),2.4,sem+1); n3=noise3((256,256),1.1,sem+2); at=lambda n,x,y: map_coordinates(n,np.stack([(x/R_+1.1)*116,(y/R_+1.1)*116]),order=1,mode='nearest')
    bor=lambda a: R_*(1+.018*np.sin(a*2+sem)+.012*np.sin(a*3+1.7*sem)); sem_=[]
    for c0 in range(4):                                                               # cuatro lóbulos: cada uno, arcos concéntricos
        a0=c0*np.pi/2+.5+sem; ce=V(math.cos(a0),math.sin(a0))*.36*R_
        for ra,m in((.17,8),(.27,13),(.36,17)):
            for q in np.linspace(-2.0,2.0,m)+g.normal(0,.05,m): p=ce+V(math.cos(a0+q)*1.05,math.sin(a0+q)*.95)*ra*R_*(1+g.normal(0,.05)); sem_.append((p[0],p[1],a0+q))
    sem_=np.array([s for s in sem_ if .10*R_<np.hypot(s[0],s[1])<.80*R_]); ar=cKDTree(sem_[:,:2])
    def alt(x,y):
        d=ar.query(np.stack([x,y],-1))[0]; r=np.hypot(x,y)/R_; return .010*at(n1,x,y)+.0065*at(n2,x,y)+.004*at(n3,x,y)-.020*np.exp(-(d/.040)**2)-.05*ss(r,.93,1.02)-.012*np.exp(-((r-.86)/.02)**2)
    rs=np.r_[np.linspace(0,.965,150),.985,.997,1.0,1.004]; n=420; pr=np.c_[rs,0*rs]; pr=np.r_[pr,np.c_[1.012+.02*np.sin(np.linspace(0,np.pi,14)),np.linspace(-.05,-GR+.04,14)],[[.97,-GR],[0,-GR]]]; v,f=torno(pr,n); a=np.arange(n)*2*np.pi/n; v[...,:2]*=bor(a)[None,:,None]; k=len(rs); v[:k,:,2]=alt(v[:k,:,0].ravel(),v[:k,:,1].ravel()).reshape(k,n); v=v.reshape(-1,3)
    d=ar.query(v[:,:2])[0]; r=np.hypot(v[:,0],v[:,1])/R_; m=at(n2,v[:,0],v[:,1])[:,None]; m1=at(n1,v[:,0],v[:,1])[:,None]; c=V(.66,.52,.31)*(1+.07*m+.07*m1); z=(np.exp(-(d/.075)**2)*.70)[:,None]; c=c*(1-z)+V(.42,.27,.09)*z; z=(np.exp(-((r-.95)/.035)**2)*.35)[:,None]; c=c*(1-z)+V(.62,.56,.28)*z
    piel=np.repeat(np.r_[np.zeros(k-2),1,1,np.ones(15),0.],n)[:,None]; c=c*(1-piel)+V(.030,.005,.038)*piel; return v,f[:,::-1],np.clip(c,0,1),piel[:,0],alt,sem_
def semillas(sem_,alt,g):
    v,f=ico(2); p=[]
    for x,y,a in sem_: s=g.uniform(.8,1.2); q=v*V(.036,.019,.014)*s; an=a+g.normal(0,.3); q=np.c_[q[:,0]*math.cos(an)-q[:,1]*math.sin(an),q[:,0]*math.sin(an)+q[:,1]*math.cos(an),q[:,2]]; p.append((q+V(x,y,float(alt(np.array([x]),np.array([y]))[0])+.007),f))
    return join(p)
def berenjena():
    """Entera y tumbada: eje x, cuello y cáliz a la derecha."""
    s=np.linspace(0,1,120); R_=1.12*np.sin(np.pi*np.clip(s,0,1)**.86*.5+0)**0*np.interp(s,[0,.02,.06,.13,.25,.40,.55,.70,.82,.92,1.],[0,.30,.52,.76,.98,1.0,.90,.74,.62,.52,.40]); from scipy.interpolate import PchipInterpolator
    R_=1.15*PchipInterpolator([0,.012,.05,.13,.27,.42,.57,.72,.85,.95,1.],[0,.20,.50,.80,1.0,.99,.87,.70,.57,.49,.40])(s); L_=5.7; ej=np.c_[(s-.5)*L_,0*s,.10*np.cos((s-.5)*4)+.02*0+.30*ss(s,.55,1.0)]; n=140; a=np.arange(n)*2*np.pi/n
    def sup(u,an,ex=0): r=np.interp(u,s,R_)+ex; return np.stack([np.interp(u,s,ej[:,0]),r*np.cos(an)*(1+.02*np.sin(an*3)),np.interp(u,s,ej[:,2])+r*np.sin(an)],-1)
    U,A=np.meshgrid(s,a,indexing='ij'); v=sup(U,A).reshape(-1,3); i,j=np.meshgrid(np.arange(119),np.arange(n),indexing='ij'); k=(j+1)%n; f=np.stack([i*n+j,(i+1)*n+j,(i+1)*n+k,i*n+k],-1).reshape(-1,4)
    w=np.linspace(0,1,40); W_,A=np.meshgrid(w,a,indexing='ij'); La=.085+.155*np.abs(np.cos(A*2.5+.4))**1.7*(1+.15*np.sin(A*3)); u=1.0-W_*La; q=sup(u,A,.075*(1-W_**5)+.035*np.sin(np.pi*W_)*np.abs(np.cos(A*2.5+.4))-.01*W_**8+.012*np.sin(A*20)*(1-W_)).reshape(-1,3); i,j=np.meshgrid(np.arange(39),np.arange(n),indexing='ij'); k=(j+1)%n; fc=np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4); q[:n]=q[:n]*V(1,.55,1)+0*q[:n]; e=V(ej[-1,0],0,ej[-1,2]); q[:n]=e+(q[:n]-e)*V(1,.7,.55)+V(.08,0,0)
    ra=curve([e+V(-.10,0,0),e+V(.22,0,.05),e+V(.52,.03,.20),e+V(.76,.05,.46)],24); tv,tf=tube(ra,np.interp(np.linspace(0,1,24),[0,.18,.5,.9,1],[.36,.22,.165,.19,.21]),20); tp=np.r_[tv[-20:],[tv[-20:].mean(0)]]; return (v,f),(q,fc),join([(tv,tf),(tp,np.array([[k,(k+1)%20,20] for k in range(20)]))]) if False else (tv,tf),(tp,np.array([[k,(k+1)%20,20] for k in range(20)]))

def construir():
    reset(**R); world((.16,.022,.014),.7); sc=bpy.context.scene; c=sc.cycles; c.max_bounces=5; c.transmission_bounces=4; c.transparent_max_bounces=12; g=np.random.default_rng(6); fg=((.20,.014,.009),16,42)
    # --- fondo: pared tomate con lámparas desenfocadas
    par=mat('pared',(.44,.026,.014),var=(.12,.30),rough=.9); mesh('pared',[(-45,30,-20),(45,30,-20),(45,30,40),(-45,30,40)],[(0,1,2,3)],par,False); luz_=mat('luz',(1,.6,.35),emit=lambda N,L,c:(4,(1,.46,.22))); bolas('bokeh',[(x,28,z,r) for x,z,r in((-7,9,.55),(-4.2,12.5,.42),(-9.5,14,.6),(3.4,10.5,.45),(-1.6,7.2,.38),(6.2,7,.5),(-5.6,5.4,.35),(1.4,14,.4))],luz_,3)
    tel=mat('mantel',(.50,.026,.014),var=(1.2,.18),bump=((16,.3,'n'),),rough=.85,spec=.15); mesh('mesa',[(-40,-14,-.62),(40,-14,-.62),(40,26,-.62),(-40,26,-.62)],[(0,1,2,3)],tel,False)
    # --- tabla de madera con veta
    h=.07; lo=V(-5.2,-2.75,-.70); P=grid(lo,V(5.2,5.6,.15),h); F=caja(P,(0,1.42,-.30),(4.9,3.95,.30),.10); v,f=iso(F,lo,h); md=mat('tabla',(.34,.135,.045),rough=.42,coat=.25); N,L=md.node_tree.nodes,md.node_tree.links; Pn=next(q for q in N if q.type=='BSDF_PRINCIPLED'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35,3.2,3.2); L.new(N.new('ShaderNodeTexCoord').outputs['Object'],mp.inputs[0]); w=N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=2.4; w.inputs['Detail'].default_value=9; w.inputs['Distortion'].default_value=1.1; L.new(mp.outputs[0],w.inputs[0]); x=N.new('ShaderNodeValToRGB'); x.color_ramp.elements[0].position=.36; x.color_ramp.elements[0].color=(.115,.036,.012,1); x.color_ramp.elements[1].position=.66; x.color_ramp.elements[1].color=(.44,.185,.062,1); L.new(w.outputs[0],x.inputs[0]); L.new(x.outputs[0],Pn.inputs['Base Color']); b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.03; L.new(w.outputs[0],b.inputs['Height']); L.new(b.outputs[0],Pn.inputs['Normal']); mesh('tabla',v,f,md)
    # --- berenjena entera
    A,B_,C_,D_=berenjena(); ms_=[mesh('berenjena',*A,mat('piel_b',(.020,.0035,.030),var=(2,.3),bump=((1.6,.10,'n'),),rough=.16,coat=1,rim=((.55,.16,.50),.30,3.2))),mesh('caliz',*B_,mat('caliz',(.085,.165,.030),var=(5,.35),bump=((22,.35,'n'),),rough=.5,coat=.15,rim=((.6,.8,.3),.2,3))),mesh('rabo',*C_,mat('rabo',(.10,.175,.035),var=(6,.3),bump=((14,.4,'n'),),rough=.5)),mesh('corte',*D_,mat('corte',(.42,.36,.16),rough=.7))]
    for o in ms_: o.location=(-.30,3.75,1.03); o.rotation_euler=(0,0,math.radians(-13))
    # --- rodajas
    mr=mat('carne',attr='Col',bump=((38,.22,'n'),(90,.14,'v')),rough=.55,coat=.12,sss=.22,sssr=(.12,.09,.05)); N,L=mr.node_tree.nodes,mr.node_tree.links; Pn=next(q for q in N if q.type=='BSDF_PRINCIPLED'); a=N.new('ShaderNodeAttribute'); a.attribute_name='piel'
    for soc,x0,x1 in(('Roughness',.55,.17),('Coat Weight',.12,1),('Subsurface Weight',.22,0)): q=N.new('ShaderNodeMapRange'); q.inputs[3].default_value=x0; q.inputs[4].default_value=x1; L.new(a.outputs['Fac'],q.inputs[0]); L.new(q.outputs[0],Pn.inputs[soc])
    msem=mat('semilla',(.70,.47,.19),rough=.35,coat=.4); va,fa,ca,pa,altA,sA=rodaja(3,RA_); vb,fb,cb,pb,altB,sB=rodaja(8,1.04); qa,qf=semillas(sA,altA,g); qb,qg=semillas(sB,altB,g); W=lambda p: CA+np.asarray(p)@np.stack([EX,EY,EN]); CB=V(-1.02,1.22,GR)
    mesh('rodajaA',W(va),fa,mr,attrs={'Col':ca,'piel':pa}); mesh('semA',W(qa),qf,msem); mesh('rodajaB',vb+CB,fb,mr,attrs={'Col':cb,'piel':pb}); mesh('semB',qb+CB,qg,msem)
    # --- la mano: persona al otro lado de la tabla, solo entra el brazo
    n0=set(bpy.data.objects); hu=Humano(genero=0,edad=.28,rasgos=(.72,.10,.18),tono=(.40,.205,.115),pelo=None,ropa=(.78,.70,.55),centro='head',escala=S); br=Brazo(hu); un=lambda x:np.array(x,float)/np.linalg.norm(x)
    Fd=un((-.45,-.66,-.60)); Nn=un((.55,-.25,-.80)); Nn=un(Nn-Fd*(Nn@Fd)); T=V(-.25,-.47,-.42); mu=T-Fd*.100-Nn*.074; loc=br.resuelve(mu,Fd,Nn,V(-.20,-.12,-.40)); la=br.W@(hu.cab[br.ix('finger2-1.R')]-hu.cab[br.ix('finger5-1.R')]); la=un(la-Fd*(la@Fd)-Nn*(la@Nn))
    yem={1:T-Fd*.012+la*.010+Nn*.002,2:T+Fd*.004+la*.004,3:T+Fd*.004-la*.013,4:T+Fd*.016-la*.036-Nn*.026,5:T+Fd*.006-la*.064-Nn*.044}; loc.update(br.pinza(mu,yem)); pose=br.pose(loc); pose['upperarm01.L']=(2,42,0); hu.poner(pose,{}); OF=PIN-T*S; mano=[o for o in bpy.data.objects if o not in n0]
    for o in mano: o.location=OF
    # --- sal gorda: cristales irregulares
    pc_=[]; iv,if_=ico(1)
    for k in range(6): q=np.clip(iv*V(1,.85,.8)*g.uniform(.85,1.35,(len(iv),1)),-.80,.80)*g.uniform(.75,1.15,3); o=mesh('sal%d'%k,q,if_,mat('sal%d'%k,(.86,.83,.79),rough=.12,coat=1,sss=.0,rim=((1,.96,.90),.35,1.6),emit=lambda N,L,c:(.10,(1,.93,.86))),smooth=False); o.location=(0,0,-999); pc_.append(o)
    NS,NB=64,34; pos=[]
    while len(pos)<NS:
        p=g.normal(0,.46,2)+V(.02,.05)
        if np.hypot(*p)<.86*RA_ and all(np.hypot(*(p-q))>.105 for q in pos): pos.append(p)
    pos=np.array(pos); rs=g.uniform(.030,.062,NS+NB); re=np.c_[pos,altA(pos[:,0],pos[:,1])+rs[:NS]*.62]; fin=W(re); oB=[]
    while len(oB)<NB:
        p=g.normal(0,1.05,2)+V(.0,1.0); x,y=p
        if np.hypot(x-CB[0],y-CB[1])<.9 and np.hypot(x-CA[0],y-CA[1])>1.2: oB.append((x,y,GR+float(altB(np.array([x-CB[0]]),np.array([y-CB[1]]))[0])))
        elif np.hypot(x-CB[0],y-CB[1])>1.2 and np.hypot(x-CA[0],y-CA[1])>1.25 and y<2.6 and abs(x)<2: oB.append((x,y,0.))
    fin=np.r_[fin,np.array(oB)+np.c_[0*rs[NS:],0*rs[NS:],rs[NS:]*.62]]; n=NS+NB; tl=np.r_[np.sort(g.uniform(-.40,1.05,NS)),g.uniform(-.6,1.35,NB)]; ix=g.permutation(NS); tl[:NS]=tl[ix]; bo=g.normal(0,.16,(n,3)); bo[:,2]=0; ro=g.uniform(0,6.28,(n,3)); vr=g.uniform(-9,9,(n,3)); al=g.uniform(.18,.34,n); sal=[inst(pc_[k%6].data,(0,0,0),ro[k],float(rs[k])) for k in range(n)]; or_=PIN+g.normal(0,.10,(n,3))*V(1,1,.4)+V(0,0,-.12); DUR=.62
    lluvia=[]                                                                          # granos que siguen saliendo de los dedos
    for k in range(46): lluvia.append((inst(pc_[k%6].data,(0,0,0),g.uniform(0,6,3),float(g.uniform(.020,.045))),g.uniform(-.6,1.75),PIN+g.normal(0,.08,3)*V(1,1,.3)+V(0,0,-.10),V(g.normal(.0,.75),g.normal(.55,.85),0)))
    # --- agua que sale de la carne: un relieve de casquetes que se funden
    ag=bpy.data.materials.new('agua'); ag.use_nodes=True; N,L=ag.node_tree.nodes,ag.node_tree.links; N.clear(); O=N.new('ShaderNodeOutputMaterial'); gl=N.new('ShaderNodeBsdfGlass'); gl.inputs['IOR'].default_value=1.36; gl.inputs['Roughness'].default_value=.0; gl.inputs['Color'].default_value=(1,.985,.96,1); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.90,.76,1); FC=lw.outputs['Facing']; M=lambda *x: nodo_mat(N,L,*x); at_=N.new('ShaderNodeAttribute'); at_.attribute_name='gota'; os_=N.new('ShaderNodeEmission'); os_.inputs[0].default_value=(.13,.045,.012,1); mx=N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY',M('MINIMUM',M('MULTIPLY',M('POWER',FC,1.7),1.5),.85),at_.outputs['Fac']),mx.inputs[0]); L.new(gl.outputs[0],mx.inputs[1]); L.new(os_.outputs[0],mx.inputs[2])
    L.new(M('MULTIPLY',M('POWER',FC,3.),M('SUBTRACT',.75,M('MULTIPLY',at_.outputs['Fac'],.70))),e.inputs[1]); gy=N.new('ShaderNodeBsdfGlossy'); gy.inputs['Roughness'].default_value=.12; m2=N.new('ShaderNodeMixShader'); m2.inputs[0].default_value=.10; L.new(mx.outputs[0],m2.inputs[1]); L.new(gy.outputs[0],m2.inputs[2]); ad=N.new('ShaderNodeAddShader'); L.new(m2.outputs[0],ad.inputs[0]); L.new(e.outputs[0],ad.inputs[1]); L.new(ad.outputs[0],O.inputs[0]); ag.cycles.emission_sampling='NONE'
    ng=230 if not Q else 130; gx=np.linspace(-1,1,ng)*RA_*.985; dx=gx[1]-gx[0]; GX,GY=np.meshgrid(gx,gx,indexing='ij'); GH=altA(GX.ravel(),GY.ravel()).reshape(ng,ng); dis=np.hypot(GX,GY)<RA_*.975; i,j=np.meshgrid(np.arange(ng-1),np.arange(ng-1),indexing='ij'); fw=np.stack([i*ng+j,(i+1)*ng+j,(i+1)*ng+j+1,i*ng+j+1],-1).reshape(-1,4); fw=fw[dis.ravel()[fw].all(1)]; agua=mesh('agua',W(np.stack([GX,GY,GH-.03],-1).reshape(-1,3)),fw,ag,attrs={'gota':np.ones(ng*ng)}); agua.visible_shadow=False
    guia=np.array([(.04,-.06),(-.42,.18),(.46,.26),(-.30,-.46),(.42,-.44),(-.06,.52)]); gi=np.argmin(((pos[:,None]-guia[None])**2).sum(-1)*np.r_[.55,1,1,1,1,1],1); nm=130; me=g.uniform(-1,1,(nm*3,2))*RA_; me=me[np.hypot(me[:,0],me[:,1])<.90*RA_][:nm]; mt=g.uniform(.0,1.6,len(me)); mr_=g.uniform(.014,.036,len(me)); fus=.95+.55*g.random(NS)
    XE=.10; EDG=-RA_*.985                                                              # por aquí rueda la gota gorda
    def camino(t):
        k=float(ss(t,1.18,1.92)); k=k*k*(1.6-.6*k); y=guia[0,1]*(1-k)+(EDG+.03)*k; return V(guia[0,0]*(1-k)+XE*k+.05*math.sin(k*7)*(1-k),y),k
    def relieve(t):
        F=np.full((ng,ng),-9.); L_=[]; pg,kg=camino(t); cre=[(g0,0) for g0 in guia]; cen=guia.copy(); cen[0]=pg
        for k in range(NS):
            if t<=tl[k]+.03: continue
            a=rs[k]*(1.1+2.3*float(ss(t,tl[k]+.02,tl[k]+.60)))
            m=float(ss(t,fus[k],fus[k]+.42)); d=np.linalg.norm(pos[k]-guia[gi[k]]); m*=1. if d<.42 else .25; p=pos[k]*(1-m)+(cen[gi[k]] if gi[k]==0 and t<1.5 else guia[gi[k]])*m; L_.append((p[0],p[1],a*(1-.55*m*(d<.42))))
        for q in range(6): a=(.29 if q==0 else .21+.025*(q%3))*float(ss(t,.45+.05*q,1.45)); a=a*(1-.88*float(ss(t,1.80,2.12))) if q==0 else a; a>.01 and L_.append((*cen[q],a))
        if kg>0:                                                                      # estela mojada que se rompe en cuentas
            for q in np.linspace(0,1,9)[1:-1]:
                if q<kg: p=(guia[0,0]*(1-q)+XE*q+.05*math.sin(q*7)*(1-q),guia[0,1]*(1-q)+EDG*q); L_.append((*p,.075*(1-.45*float(ss(kg-q,0,.5)))*(.7+.5*math.sin(q*40)**2)))
        for p,b,r0 in zip(me,mt,mr_):
            a=r0*float(ss(t,b-.25,b+.6)); a*=1-float(ss(.26-np.linalg.norm(p-pg),0,.1)) if kg>0 else 1
            if a>.006: L_.append((*p,a))
        for x,y,a in L_:
            m=int(a*2.2/dx)+3; i0,j0=int((x+RA_*.985)/dx),int((y+RA_*.985)/dx); s=(slice(max(i0-m,0),i0+m+2),slice(max(j0-m,0),j0+m+2)); q=((GX[s]-x)**2+(GY[s]-y)**2)/a**2
            if q.size==0: continue
            z=np.where(q<1,.78*a*np.sqrt(np.clip(1-q,0,1)),-.9*a*(np.sqrt(q)-1))-.004; F[s]=-smin(-F[s],-z,min(.035,a*.45))
        return GH+np.maximum(F,-.03)
    # gota que cuelga del borde (perfil de lágrima)
    pv,pf=torno(np.c_[np.sin(np.linspace(0,np.pi,40)),-np.cos(np.linspace(0,np.pi,40))],40); pv=pv.reshape(-1,3); cuelga=mesh('cuelga',pv,pf,ag); cuelga.visible_shadow=False; bx=W(np.array([[XE,-RA_*1.0,-.035]]))[0]
    def colgar(t):
        k=float(ss(t,1.78,2.22)); cuelga.hide_render=k<=.01
        if k<=.01: return
        w=t-2.0; es=1+.14*math.exp(-max(w,0)*4)*math.sin(max(w,0)*22)*(w>0); r=.185*k**.5; la_=.225*(.35+.65*k)*es; z=pv[:,2]; an=np.sqrt(np.clip(1-z*z,0,1))*(1-.42*ss(z,-.1,1.0))+.0; q=np.c_[pv[:,0]*0,pv[:,0]*0,z*la_]; rr=np.hypot(pv[:,0],pv[:,1])+1e-9; q[:,0]=pv[:,0]/rr*an*r/math.sqrt(es); q[:,1]=pv[:,1]/rr*an*r*.92/math.sqrt(es); up=ss(z,.2,1.); q[:,1]+=.12*up; setv(cuelga,q+bx+V(0,-.075-.02*k,-la_*.80))
    # --- luces de cena
    area((-3.6,-1.6,6.0),(0,.2,.4),1.5,420,(1,.80,.58)); area((3.4,6.5,4.6),(0,.2,.8),1.6,620,(1,.66,.42)); area((2.8,-6.5,2.6),(0,.5,1.4),2.6,230,(1,.82,.68)); area((-5,5.5,2.4),(-.3,3.4,1.2),1.5,330,(1,.50,.34)); area((1.0,1.0,9.5),(0,3,1),2.0,180,(1,.78,.6))
    area((-3.5,-1.0,9.5),(7.5,12.5,5.5),3.0,620,(1,.84,.62)).data.spread=math.radians(70)
    def mover(t,u,toma):
        for k,o in enumerate(sal):
            q=t-tl[k]
            if q<-DUR: o.location=(0,0,-999); continue
            if q<0: w=1+q/DUR; p=or_[k]*(1-w)+(fin[k]+bo[k])*w; p[2]=or_[k][2]+(fin[k][2]-or_[k][2])*w**1.8
            elif q<al[k]*1.4: w=q/(al[k]*1.4); p=fin[k]+bo[k]*(1-w); p=p+EN*al[k]*1.3*4*w*(1-w);
            else: p=fin[k]
            o.location=p; z=min(q,al[k]*1.4)-al[k]*1.4; o.rotation_euler=ro[k]+vr[k]*z
        for o,t0,p0,vv in lluvia:
            q=t-t0; p=p0+vv*q; p=V(p[0],p[1],p0[2]-.6*q-4.2*q*q); ok=(0<q) and p[2]>.62 ; o.location=p if ok else (0,0,-999); o.rotation_euler=(t0*9+q*7,q*5,t0*4)
        setv(agua,W(np.stack([GX,GY,relieve(t)],-1).reshape(-1,3))); colgar(t)
        fr=.012*np.sin(t*23)*(1-ss(t,1.6,1.9));
        for o in mano: o.location=OF+V(fr*2,.6*fr,.03*math.sin(t*5))+V(.2,.4,.9)*float(ss(t,1.75,2.5))
    mover(0,0,'t1'); return mover,{'t1':vista((.75,-9.0,4.1),(.25,.6,2.15),(.62,-4.35,2.45),(.36,-.72,.62),foco=(.3,-.4,.8),foco2=(.45,-1.15,.62),lente=36,f=1.1)}
