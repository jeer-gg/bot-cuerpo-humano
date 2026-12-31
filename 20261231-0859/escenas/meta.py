from lib import *
from humano import *
import humano
from skimage.measure import find_contours
# Suelo de la boca bajo la lengua levantada. +X = izquierda de la persona, -Y = labios. Frenillo en x=0, un bultito a cada lado con su orificio.
# t1: la cámara entra por los labios, pasa sobre los dientes y ve brotar la gota del bultito izquierdo. t2: contraplano hacia fuera, la meta.
def nodos(m): return m.node_tree.nodes,m.node_tree.links
def attr(N,n,s='Fac'):
    a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[s]
def plano(nombre,col,fz=1):
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); o=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=fz; L.new(e.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2]); L.new(f,x.inputs[0]); return x.outputs[0]
def color(N,L,f,a,b):
    c=N.new('ShaderNodeMix'); c.data_type='RGBA'; L.new(f,c.inputs[0]); c.inputs[6].default_value=(*a,1); c.inputs[7].default_value=(*b,1); return c.outputs[2]
# ---- medallón con el perfil
def perfil(h):
    from scipy.ndimage import binary_closing,binary_fill_holes
    p=(h.v0-V(0,-.045,.712))*12; q=p[humano._datos()['f_piel'].astype(int)]; q=q[(q[:,:,2]>-2.25).all(1)]; im=np.zeros((260,260))
    for a in np.linspace(0,1,9):
        for b in np.linspace(0,1,9): s=(q[:,0]*(1-a)+q[:,1]*a)*(1-b)+(q[:,3]*(1-a)+q[:,2]*a)*b; im[np.clip(((s[:,1]+2)*62),0,259).astype(int),np.clip(((s[:,2]+2.4)*62),0,259).astype(int)]=1
    im=binary_fill_holes(binary_closing(im>0,iterations=3)|(im>0)).astype(float); im[:,:24]=0
    tail=curve([(.96,.44),(1.16,.60),(1.42,.48),(1.56,.10),(1.56,-.45),(1.48,-.98),(1.36,-1.4)],90); yy,zz=np.meshgrid(np.arange(260)/62-2,np.arange(260)/62-2.4,indexing='ij')
    for (y,z),r in zip(tail,.23*np.sin(np.linspace(.6,2.95,90))**.6+.02): im[(yy-y)**2+(zz-z)**2<r*r]=1
    c=max(find_contours(gaussian_filter(im,1.3),.5),key=len)[::2]/62-V(2,2.4); return (c[:-1] if np.allclose(c[0],c[-1]) else c)*.140+V(-.03,.10)
class Medallon:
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
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nodos(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x); out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    p=M('POWER',lw.outputs['Facing'],pot); e=N.new('ShaderNodeEmission'); L.new(color(N,L,p,cen,bor),e.inputs[0]); e.inputs[1].default_value=fz; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.70,.97,.96,1)
    g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.07; det=M('SUBTRACT',1,N.new('ShaderNodeNewGeometry').outputs['Backfacing'])
    a=mezcla(N,L,M('MULTIPLY',M('MINIMUM',M('ADD',M('MULTIPLY',p,op),velo),1),M('ADD',.25,M('MULTIPLY',det,.75))),tr.outputs[0],e.outputs[0]); L.new(mezcla(N,L,M('MULTIPLY',M('MULTIPLY',M('ADD',.35,p),brillo),det),a,g.outputs[0]),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
def orienta(o,x,z):
    x=V(*x)/np.linalg.norm(x); z=V(*z)-x*(V(*z)@x); z/=np.linalg.norm(z); y=np.cross(z,x); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Matrix(np.stack([x,y,z],1).tolist()).to_quaternion()
# ---- la boca
ARC=lambda k: V(1.15*math.sin(k*1.45)/math.sin(1.45),-1.15+1.73*(1-math.cos(k*1.45))/(1-math.cos(1.45)),0)
def dientes(z,sg):
    """14 dientes; sg=+1 arriba, -1 abajo. Los cuatro del centro son incisivos: anchos, planos y de filo recto."""
    v0,f=ico(4); v0=np.sign(v0)*np.abs(v0)**.62; P=[]
    for i in range(14):
        k=(i-6.5)/6.5; p=ARC(k); t=ARC(k+.03)-ARC(k-.03); t/=np.linalg.norm(t); n=V(t[1],-t[0],0); m=abs(k); inc=m<.28; can=.28<m<.43; w=(.125 if inc else .135 if can else .145+.05*ss(m,.5,.75)); pr=.10+.09*ss(m,.35,.7); al=.27+.03*can-.05*ss(m,.4,.8)
        c=-v0[:,2]*sg; q=v0*V(w,pr,al); q[:,0]*=1-.30*ss(-c,-.1,1); q[:,1]*=(1-.35*ss(-c,-.1,1))*(1-(.62*(1-ss(m,.3,.6)))*ss(c,-.2,1)); q[:,0]*=1-(.45*ss(c,.3,1) if can else 0); q[:,2]+=-sg*.035*(np.cos(v0[:,0]*6)*np.cos(v0[:,1]*6))*ss(c,.5,.9)*(m>.45); P.append((q[:,:1]*t+q[:,1:2]*n+q[:,2:]*V(0,0,1)+p+V(0,0,z),f))
    return join(P)
OR=V(.165,-.44,.085)                                        # orificio del bultito izquierdo
def frente(z): return -.34+.34*z/1.15+.17*np.sin(np.pi*np.clip(z/1.15,0,1))        # borde libre del frenillo
def boca():
    h=.030 if not Q else .045; lo=V(-1.95,-2.25,-.62); P=grid(lo,V(1.95,1.95,2.72),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; A=np.abs(X); sh=X.shape; n1=noise3(sh,.12/h,1); n2=noise3(sh,.05/h,2)
    ab=(np.sqrt((X/1.18)**2+((Z-1.02)/.86)**2)-1)*.9; yf=-1.80+.22*X**2; cav=smin(ball(P,(0,.15,.95),(1.62,1.80,1.25)),np.maximum(ab,Y),.15); cara=np.maximum(yf-Y,-cav)
    ab=np.where(Z<1.02,(np.sqrt((X/1.18)**2+((Z-1.02)/.75)**2)-1)*.9,ab)          # el labio de abajo sube y asoma tras los dientes
    lab=np.sqrt((ab-.13)**2+((Y-yf+.02)*.9)**2)-.20-.05*np.exp(-((Z-.1)/.35)**2)+.008*np.abs(np.sin(np.arctan2(Z-1.02,X)*44+3*np.sin(X*6))); pared_=smin(cara,lab,.08)
    base=-.05-.05*ss(-Y,.45,.95)+.10*A**2; suelo=Z-base; k=np.linspace(-1.05,1.05,40); arc=np.stack([ARC(q) for q in k]); q=np.sqrt(np.min([(X-a[0])**2+(Y-a[1])**2 for a in arc],0))
    suelo=smin(suelo,np.sqrt((q*.95)**2+(Z+.02)**2)-.185,.12); enc=np.sqrt((q*.95)**2+(Z-2.13)**2)-.20
    for s in(1,-1):                                           # pliegue sublingual a cada lado y bultito en su punta
        suelo=smin(suelo,cadena(P,[(.18*s,-.40,-.02),(.30*s,-.10,.02),(.50*s,.35,.06),(.62*s,.9,.10)],[.085,.10,.13,.14],10),.07); suelo=smin(suelo,ball(P,(OR[0]*s,OR[1],.015),(.095,.095,.085)),.035)
        d=np.sqrt((X-OR[0]*s)**2+(Y-OR[1])**2); suelo=np.maximum(suelo,-(np.maximum(d-.020-.012*ss(Z,.06,.10),-(Z+.02))))
    suelo=suelo+n2*.0035
    Q_=P*V(.60,1,1); le=cadena(Q_,[(0,1.6,.25),(0,1.10,.80),(0,.62,1.32),(0,.15,1.66),(0,-.22,1.86)],[.62,.52,.42,.30,.17],22,.04); xv=.235+.030*np.sin(Z*9+1); ve=np.exp(-((A-xv)/.042)**2); xw=.40+.05*np.sin(Z*12); vw=np.exp(-((A-xw)/.020)**2)*.6; fi=np.exp(-((A-.56-.02*np.sin(Z*30))/.022)**2); ab_=ss(-(Y-.3)+(Z-1.0)*0,-1.2,.6); le=le-(.030*ve+.012*vw+.022*fi)*ab_+n1*.005
    fr=np.maximum(np.maximum(A-(.018+.030*np.exp(-Z/.10)+.030*ss(Z,.75,1.2)),frente(Z)-Y),np.maximum(Y-1.2,-Z-.2)); fr=np.maximum(fr,Z-1.6)
    T=smin(le,fr,.05); F=smin(np.minimum(pared_,enc),suelo,.06); F=smin(F,T,.035); v,f=iso(F,lo,h); S=lambda a: samp(a.astype(np.float32),v,lo,h)
    cs=np.stack([S(pared_),S(lab),S(suelo),S(le),S(fr),S(enc)],1); w=np.exp(-np.clip(cs,0,1)/.035); w[:,0]*=.6; w/=w.sum(1)[:,None]; pal=np.array([(.24,.014,.024),(.56,.105,.090),(.60,.125,.120),(.50,.085,.090),(.68,.215,.190),(.52,.085,.085)]); c=w@pal
    piel=ss(-(v[:,1]-(-1.80+.22*v[:,0]**2)),-.03,.02)*ss(S(lab),.02,.09); c=c*(1-piel[:,None])+PIEL*V(.75,.62,.50)*piel[:,None]; vz=(S(ve*ab_)*.85+S(vw*ab_)*.5)*w[:,3]; c=c*(1-vz[:,None])+V(.060,.050,.260)*vz[:,None]
    d=np.hypot(np.abs(v[:,0])-OR[0],v[:,1]-OR[1]); u=ss(-d,-.034,-.018)*(v[:,2]<.16); c=c*(1-u[:,None])+V(.16,.006,.012)*u[:,None]; bu=np.exp(-(d/.10)**2)*(v[:,2]<.2)*(1-u); c=c*(1-.5*bu[:,None])+V(.74,.26,.22)*.5*bu[:,None]
    sube=ss(v[:,2],.10,1.1)*np.clip(w[:,3]+w[:,4],0,1)
    z=np.arange(sh[2])*h+lo[2]; kz=(z<.34); al=np.where((suelo[:,:,kz]<0),z[kz],-.6).max(-1); al=gaussian_filter(al,1.2); return v,f,c,sube,(al,lo,h)
def pizza():
    """Porción de punta al origen, hacia -Y; queso con goterones en la punta."""
    h=.045 if not Q else .06; lo=V(-2.5,-6.2,-.75); P=grid(lo,V(2.5,.35,.75),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; n1=noise3(X.shape,.30/h,1); n2=noise3(X.shape,.09/h,2); n3=noise3(X.shape[:2],.33/h,4)[...,None]; lat=lambda e: smax(np.abs(X)*.94-(-Y+.10)*.36+e,Y+.02+e,.10)
    masa=smax(lat(0),np.abs(Z+.06)-.10,.09)+n1*.018+n2*.007; masa=smin(masa,np.sqrt(((Y+5.9)*.8)**2+(Z-.08)**2+0*X)-.42+n1*.03+np.maximum(np.abs(X)-2.2,0),.1); sal=smax(lat(.03+n3*.02),np.abs(Z-.085)-.045,.03)+n2*.006
    q=smax(lat(.07+n3*.045),np.abs(Z-.165-n3*.03)-.060,.05)+n2*.006; q=smax(q,.10*(n3-1.05),.03)
    for x,y,l in((.0,-.10,.34),(-.36,-1.00,.20),(.44,-1.25,.30)): q=smin(q,cadena(P,[(x,y,.17),(x*1.12,y+.13,.10),(x*1.16,y+.16,-.05),(x*1.16,y+.16,-.10-l)],[.12,.10,.065,.095],10,.04),.09)
    out=[]; v,f=iso(masa,lo,h); a=np.clip(.45+.4*samp(n1,v,lo,h)+.25*samp(n2,v,lo,h),0,1)[:,None]; out.append((v,f,V(.62,.34,.13)*(1-a)+V(.34,.11,.03)*a)); v,f=iso(sal,lo,h); out.append((v,f,np.tile(V(.48,.018,.008),(len(v),1)))); v,f=iso(q,lo,h); t=ss(samp(np.broadcast_to(n3,X.shape).copy(),v,lo,h)*.6+samp(n1,v,lo,h)*.7,.8,1.6)[:,None]*.15; out.append((v,f,V(.86,.60,.22)*(1-t)+V(.50,.18,.03)*t))
    PE=((-.02,-1.55,.34),(-.42,-2.75,.42),(.52,-3.0,.42),(-.85,-4.3,.44),(.30,-4.45,.44)); e=None
    for x,y,r in PE: d=np.hypot(X-x,Y-y); k=np.maximum(d-r-n2*.012,np.abs(Z-.255-.30*np.clip(d-r*.6,0,1))-.045); e=k if e is None else np.minimum(e,k)
    v,f=iso(e,lo,h); d=np.min([np.hypot(v[:,0]-x,v[:,1]-y)/r for x,y,r in PE],0); out.append((v,f,V(.44,.030,.014)*(1-.4*ss(d,.8,1.))[:,None]*(1+.25*np.clip(samp(n2,v,lo,h),-1,1.5))[:,None])); return out
def smax(a,b,k): return -smin(-a,-b,k)
TP=1.417
def construir():
    reset(**R); world((.11,.012,.016),.7); bpy.context.scene.cycles.transparent_max_bounces=14
    h=Humano(genero=0,edad=.12,pelo=None,centro='head',escala=12); med=Medallon(h,(.075,.004,.010),(.92,.42,.38),(.50,.10,.10),(1.,.78,.72),(.0,.85,.82),(.75,1,.98))
    for o in list(bpy.data.objects):
        if not o.name.startswith('mini_'): bpy.data.objects.remove(o)
    v,f,c,sube,(al,l0,hh)=boca(); mb=mat('mucosa',attr='Col',var=(3,.12),bump=((22,.10,'n'),(60,.05,'n')),rough=.20,coat=.9,sss=.18,sssr=(.09,.025,.02),rim=((1,.36,.32),.22,2.6),emit=lambda N,L,co:(.07,(1,.10,.09))); te=mesh('boca',v,f,mb,attrs={'Col':c}); v0=v.astype(np.float32)
    zf=lambda x,y: map_coordinates(al,np.stack([(np.ravel(x)-l0[0])/hh,(np.ravel(y)-l0[1])/hh]),order=1,mode='nearest').reshape(np.shape(x))
    md=mat('diente',(.74,.66,.54),rough=.12,coat=.9,sss=.30,sssr=(.08,.06,.045),rim=((1,.80,.70),.35,2.2)); mesh('d_ab',*dientes(.205,-1),md); mesh('d_ar',*dientes(1.90,1),md)
    # fuera: trattoria tomate desenfocada y la porción
    mesh('fondo',[(-30,-22,-20),(30,-22,-20),(30,-22,24),(-30,-22,24)],[(0,1,2,3)],plano('fondo',(.36,.018,.010)),False); g=np.random.default_rng(5); bolas('velas',[(g.uniform(-9,9),-21,g.uniform(-3,11),g.uniform(.12,.34)) for _ in range(34)],plano('velas',(1,.42,.20),4.5),2)
    ps=pizza(); mp=mat('pizza',attr='Col',var=(3,.12),bump=((14,.3,'n'),(40,.15,'n')),rough=.55); mq=mat('queso',attr='Col',var=(2,.08),bump=((8,.2,'n'),),rough=.46,coat=.18,sss=.25,sssr=(.15,.09,.04)); piz=bpy.data.objects.new('piz',None); bpy.context.scene.collection.objects.link(piz)
    for k,(v,f,c) in enumerate(ps): o=mesh('piz%d'%k,v,f,mp if k==0 else mq,attrs={'Col':c}); o.parent=piz
    iv,fi=ico(4); gq=[mesh('gq%d'%k,iv,fi,mq,attrs={'Col':np.tile(V(.86,.60,.22),(len(iv),1))}) for k in range(2)]
    hv,hf=tube(np.c_[np.zeros(30),np.zeros(30),np.linspace(0,1,30)],1.,12); hb=hv.reshape(30,12,3); hil=mesh('hilo',hv,hf,mq,attrs={'Col':np.tile(V(.86,.60,.22),(len(hv),1))})
    # gota, tijeras, fila de gotas y charco
    ma=agua('agua',cen=(0,.50,.52),velo=.20,op=1.2,pot=1.8,fz=1.15,brillo=.22); go=mesh('gota',iv,fi,ma); tj,abrir=tijeras(oro(.75)); fila=[mesh('f%d'%k,iv,fi,agua('fila',velo=.45,op=1.,fz=1.15,brillo=.25)) for k in range(8)]
    nr,na=46,110; rr=np.linspace(0,1,nr)**.8; an=np.arange(na)*2*np.pi/na; i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k=(j+1)%na; ch=mesh('charco',np.zeros((nr*na,3)),np.stack([i*na+j,(i+1)*na+j,(i+1)*na+k,i*na+k],-1).reshape(-1,4),agua('charco',cen=(0,.33,.36),velo=.60,op=.6,pot=1.6,fz=1.0,brillo=.50))
    CH=V(.17,-.56); rad=lambda t:(.03+.16*float(ss(t,.55,1.45))+.10*float(ss(t,1.3,2.3)),.0+.10*float(ss(t,.75,1.42))+.42*float(ss(t,1.15,2.30)))       # (ancho, alcance extra hacia los dientes)
    # luz: cálida que entra por los labios, contraluz del comedor y relleno suave
    l3=area((.8,-5.2,3.4),(0,-.4,.6),1.3,300,(1,.74,.56)); area((-1.6,-4.0,.9),(0,0,.8),.9,90,(1,.34,.24)); l1=area((.5,-1.45,1.45),(.05,-.35,.4),.35,7,(1,.80,.70)); area((-2.6,-1.0,5.2),(0,-4.6,1.8),2.0,150,(1,.86,.68)).visible_glossy=False; l5=area((.9,-2.35,2.3),(-.25,-4.1,1.0),.9,58,(1,.90,.76)); l5.visible_glossy=l5.visible_camera=False; l2=area((.9,.35,1.0),(.2,-.9,.2),.5,6,(1,.50,.42))
    D=dust(24,(-1.2,-3.5,.5),(1.2,-.6,1.9),.006,(1,.6,.45),1.0); vis={}
    dd=v0[:,:2]-OR[:2]; dl=np.linalg.norm(dd,axis=1); cerca=np.where((dl<.30)&(v0[:,2]<.30))[0]; dc=dd[cerca]; dq=dl[cerca]
    def mover(t,u,toma):
        dos=toma=='t2'; l5.hide_render=not dos;l3.data.energy=55 if dos else 260; l1.data.energy=4 if dos else 5
        # tejido: la lengua se levanta, el bultito se hincha y el orificio se abre
        lev=float(ss(t,.30,1.25)); w=v0.copy(); w[:,2]+=sube*(.17*lev-.04+.012*math.sin(t*3)); w[:,1]+=sube*.06*lev; hin=float(ss(t,.12,.50))*(1-.65*float(ss(t,.56,.80)))+.10*math.sin(max(0,t-.6)*18)*math.exp(-max(0,t-.6)*4); ab=float(ss(t,.36,.56))*(1-.45*float(ss(t,.75,1.2)))
        w[cerca,2]+=.075*hin*np.exp(-(dq/.095)**2); w[cerca,:2]+=dc*(1.35*ab*np.exp(-(dq/.036)**2)+.45*hin*np.exp(-(dq/.10)**2))[:,None]; setv(te,w)
        # la gota: asoma, salta y cae hacia los dientes
        e=float(np.clip((t-.50)/.50,0,1)); r=.125*float(ss(t,.44,.66)); p1=V(.200,-.62,0); xy=OR[:2]*(1-e)+p1[:2]*e; z=OR[2]+.03+.21*4*e*(1-e)*.9+(zf(*p1[:2])+.085-OR[2]-.03)*e; bo_=math.exp(-max(0,t-1.0)*6)*math.sin(max(0,t-1.0)*22)*(t>1.0); st=1+.35*math.sin(math.pi*min(1,e*1.1))*(e<.9)-.22*bo_
        ab2=float(ss(t,1.30,1.75)); G=V(*xy,z-.05*ab2); d=V(.10,-.45,.6*(1-2*e))if 0<e<1 else V(0,-.2,1); d=d/np.linalg.norm(d); a=iv@d; q=iv-a[:,None]*d; setv(go,G+(d*a[:,None]*st*(1-.75*ab2)+q/math.sqrt(st)*(1+.5*ab2))*r*(1+.03*np.sin(iv@V(5,3,4)+t*18))[:,None]); go.hide_render=t>1.80 or r<.004
        # tijeras: dentro de la gota y luego de pie en el centro del charco, abiertas de par en par
        pl=float(ss(t,1.45,1.95)); es=.115*float(ss(t,.46,.68))*(1-pl)+.205*pl; bz=V(.40,-.80,zf(.40,-.80)+.325); Gt=(G+V(0,0,.0))*(1-pl)+bz*pl; tj.location=Gt; tj.scale=(max(es,1e-4),)*3; gi=.35*math.sin(t*7)*(1-pl)
        orienta(tj,V(.12+gi,.42 if not dos else 0,.85)*(1-pl)+V(.02*math.sin(t*4),-.05,1)*pl,V(.30,-.80,.62) if not dos else V(.42,1,.25)); abrir((.40+.22*math.sin(t*14))*(1-pl)+pl*(.30+.62*float(ss(t,1.80,2.15))+.06*math.exp(-max(0,t-2.15)*5)*math.sin(max(0,t-2.15)*24)))
        # más gotas en fila detrás
        for k,o in enumerate(fila):
            x=(t-.80-.17*k)/.62; x=x-math.floor(x/2.2)*2.2 if x>0 else x; vv=0<x<1; y=float(np.clip(x,0,1)); q=OR[:2]*(1-y)+V(.17,-.52)*y; r=.040*float(ss(y,0,.15))*(1-float(ss(y,.8,1)))*(1+.2*math.sin(k*3)); o.location=(q[0]+.03*math.sin(k*2+y*3),q[1],max(OR[2]+.02+.10*4*y*(1-y)*.6-.06*y,float(zf(*q))+.03)); o.scale=(r,r,r*1.12) if vv else (1e-4,)*3
        # charco
        an_,av=rad(t); fr=np.clip(-np.sin(an),0,1); la=np.abs(np.cos(an)); R_=an_*(1+.55*la*float(ss(t,1.4,2.3)))+av*fr**1.6+an_*(.05*np.sin(an*5+t*4)+.03*np.sin(an*9-t*5)); x=CH[0]+rr[:,None]*R_*np.cos(an); y=CH[1]+rr[:,None]*R_*np.sin(an); x=np.where(x<.02,.02+(x-.02)*.85,x); lim=-1.035+.62*np.clip(np.abs(x),0,1)**2; y=lim+.035*np.logaddexp(0,(y-lim)/.035); b=zf(x,y); niv=-.062+.095*float(ss(t,.6,2.3)); me=np.sqrt(np.clip(1-rr[:,None]**5,0,1)); z=niv+.03*np.logaddexp(0,(b-niv)/.03)+(.012+.032*float(ss(t,.55,1.3)))*me-.012*(1-me)
        dt=np.hypot(x-.40,y+.80); ond=0
        for t0 in(2.10,2.45,2.80): s=max(0,t-t0); fr_=s*.75; ond=ond+.030*np.exp(-((dt-fr_)/.060)**2)*np.cos((dt-fr_)*52)*math.exp(-s*1.7)*(s>0)
        z=z+(ond+.0035*np.sin(x*31+t*9)*np.sin(y*27-t*7))*me; setv(ch,np.stack([x,y,z],-1).reshape(-1,3)); ch.hide_render=t<.56
        # la pizza llega, pero se queda a un dedo de los labios; el queso gotea fuera
        yp=-3.05+.42*float(ss(t,.9,3.9)); zp=.93+.02*math.sin(t*2); inc=math.radians(-23); piz.location=(-.24+.02*math.sin(t*1.6),yp,zp); piz.rotation_euler=(inc,0,-.20); piz.scale=(.80,)*3; piz.hide_render=False
        for o in list(piz.children)+gq+[hil]: o.hide_render=not dos
        # hilo de queso que cuelga de la punta, por fuera del labio de abajo, con su gota; otra gota cae más tarde
        w=np.linspace(0,1,30); ln_=.30+.62*float(ss(t,1.2,3.5)); hx=-.02+.03*math.sin(t*2.6)*w**1.5; hr=.034+.040*np.exp(-w/.10)+.008*np.sin(w*9+t*2); a_=np.arange(12)*2*np.pi/12; top=V(-.22+.02*math.sin(t*1.6),yp-.03,zp+.03)
        setv(hil,np.stack([(top[0]+hx)[:,None]+hr[:,None]*np.cos(a_),np.full((30,12),top[1])+hr[:,None]*np.sin(a_),np.repeat((top[2]-ln_*w)[:,None],12,1)],-1).reshape(-1,3))
        gq[0].location=(top[0]+hx[-1],top[1],top[2]-ln_-.02); gq[0].scale=(.062,.062,.088); s=t-2.35; c_=max(s,0); rq=max(.050*float(ss(s,-.35,0)),1e-4); gq[1].location=(-.62,yp-.80,zp-.02-.12*c_-1.5*c_*c_); gq[1].scale=(rq,rq,rq*(1.25+.9*min(c_,.5)))
        if not dos:
            k=float(ss(t,-.12,.80)); C=V(.12,-5.3,1.12)*(1-k)+V(.32,-1.12,.76)*k; C[2]+=.16*math.sin(math.pi*k); C+=V(-.05,.08,-.06)*float(ss(t,.75,1.7)); M=V(0,-1.2,1.0)*(1-k)+V(.07,-.40,.24)*k; le=29; fo=G if k>.8 else V(0,-1.6,1)*(1-k)+V(.12,-.45,.25)*k; f_=1.0
        else:
            C=V(.88,.24,.80)+V(-.05,-.13,.02)*u; M=V(.30,-1.37,.66)+V(.0,0,.03)*u; le=26; fo=bz+V(0,-.45,.05); f_=2.6
        D_=min(.75*float(np.linalg.norm(fo-C)),1.6); med.poner(C,M,D_ if k<.99 or dos else D_,le,V(-.86,-1.40)*.14+V(-.03,.10)); vis[toma]=vista(C,M,C,M,foco=fo,lente=le,f=f_); drift(D,t,(0,0,.05))
    mover(1.5,0,'t2'); mover(0,0,'t1'); return mover,vis
