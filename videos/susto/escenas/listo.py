from lib import *
from humano import *
# Cuerpo entero de cristal, encendido por dentro, listo para salir corriendo
def malla_cerebro(h=.028):
    """Cerebro, cerebelo y tronco (frente -Y). Devuelve (corteza, resto)."""
    lo=V(-1.3,-1.65,-2.1); P=grid(lo,V(1.3,1.65,1.45),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,0,.22),(1.02,1.42,.98)); F=-smin(-F,Z+.32,.18)
    for s in(-1,1): F=smin(F,ball(P,(.62*s,-.28,-.30),(.42,.80,.34)),.09)
    F=F+.30*np.exp(-(X/.035)**2)*ss(Z,-.35,.0); n=banda(F.shape,.074,h,5); F=F+.115*np.exp(-(n/.24)**2)
    cb=smin(ball(P,(.36,.92,-.58),(.50,.46,.38)),ball(P,(-.36,.92,-.58),(.50,.46,.38)),.05)+.024*np.abs(np.sin(Z*34+Y*9))
    st=cadena(P,[(0,.35,-.30),(0,.42,-.75),(0,.62,-1.25),(0,.74,-2.05)],[.26,.31,.19,.135],14)
    a=iso(F,lo,h); b=iso(cb,lo,h); c=iso(st,lo,h); return a,b,c
def cristal(nombre,color,fuerza=.8,pot=1.8,base=.0):
    m=bpy.data.materials.new(nombre)
    try: m.use_nodes=True
    except Exception: pass
    N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); o=N.new('ShaderNodeOutputMaterial'); w=N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value=.4
    p=nodo_mat(N,L,'ADD',nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'POWER',w.outputs['Facing'],pot),.8),base); e=N.new('ShaderNodeEmission'); e.name='E'; e.inputs[0].default_value=(*color,1); e.inputs[1].default_value=fuerza
    x=N.new('ShaderNodeMixShader'); t=N.new('ShaderNodeBsdfTransparent'); L.new(p,x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(e.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0]); bpy.context.scene.cycles.transparent_max_bounces=24; return m
def construir():
    reset(**R); world((.018,.012,.035),1); K=2.15; h=Humano(genero=.05,edad=.12,pelo=None,centro='spine04',escala=K,rayosx=True); g=np.random.default_rng(3)
    PO={'spine03':(14,0,0),'neck01':(6,0,-6),'head':(-14,0,-8),'upperarm01.L':(-38,42,0),'upperarm01.R':(48,-42,0),'lowerarm01.L':(-104,0,10),'lowerarm01.R':(-52,0,-8),'upperleg01.L':(30,0,0),'upperleg01.R':(-66,0,0),'lowerleg01.L':(62,0,0),'lowerleg01.R':(26,0,0)}
    h.poner(PO); P=h.punto; k=.058*K
    # red de vasos y nervios que sigue los huesos
    def via(ns,des=(0,0,0),r=(.030,.010),n=60,fin=False):
        p=[P(x)+np.array(des)*K for x in ns]+([P(ns[-1],True)] if fin else []); return curve(np.array(p),n),np.linspace(r[0],r[1],n)*K*.30
    tr=[]; ds=[]; cz=P('spine02')+np.array([.018,-.045,.03])*K
    def pon(c,r,d0): v,f=tube(c,r,8); tr.append((v,f)); ds.append(np.repeat(d0+np.linspace(0,1,len(c)),8))
    for s in 'LR':
        e=1 if s=='L' else -1
        for de,rr in(((0,-.012,0),(.030,.012)),((.012*e,.008,.004),(.018,.007))):
            c,r=via(['clavicle.'+s,'upperarm01.'+s,'upperarm02.'+s,'lowerarm01.'+s,'lowerarm02.'+s,'wrist.'+s],de,rr); c[:4]=c[:4]*np.linspace(0,1,4)[:,None]+cz*(1-np.linspace(0,1,4))[:,None]; pon(c,r,0)
            c,r=via(['spine05','upperleg01.'+s,'upperleg02.'+s,'lowerleg01.'+s,'lowerleg02.'+s,'foot.'+s],de,(rr[0]*1.25,rr[1])); pon(c,r,.35)
        for d in range(1,6): c,r=via(['wrist.'+s]+[f'finger{d}-{q}.{s}' for q in(1,2,3)],(0,0,0),(.008,.004),24,True); pon(c,r,1.0)
        c,r=via(['neck01','neck03','head'],(.022*e,-.018,0),(.022,.012),30); pon(c,r,0)
    c=curve(np.array([cz,P('spine03')+np.array([0,-.02,0])*K,P('spine04')+np.array([0,-.02,0])*K,P('spine05')]),40); pon(c,np.linspace(.042,.034,40)*K*.30,0)
    MV=mat('vasos',(.42,.02,.02),rough=.3,coat=.5,rim=((1,.3,.15),.9,2),emit=pulso(.75,7,4.0,(1,.50,.10))); mesh('vasos',*join(tr),MV,attrs={'dist':np.concatenate(ds)})
    a,b,_=malla_cerebro(.034); oj=P('ojo'); H=np.array(h.R[h.hue.index('head')]); c0=np.array([0,.088,.040]); base=lambda v:oj+((v*.058+c0)-[h.ojo[0][0],0,0])@H.T*K; MC=mat('cer',(.30,.16,.42),bump=((20,.2,'n'),),rough=.4,rim=((.8,.5,1),.9,2)); mesh('cer',base(a[0]),a[1],MC); mesh('ceb',base(b[0]),b[1],MC)
    Q_=grid((-.42,-.42,-.55),(.42,.42,.45),.03); F=smin(ball(Q_,(0,0,.06),(.27,.23,.25)),cone(Q_,(0,0,.02),(.11,-.07,-.20),.215,.135),.14); F=smin(F,cone(Q_,(.0,-.06,.2),(-.02,0,.42),.09,.07),.04); hv,hf=iso(F,(-.42,-.42,-.55),.03); hv=hv*.165*K
    co=mesh('cor',hv+cz,hf,mat('co',(.60,.03,.02),bump=((16,.3,'n'),),rough=.3,coat=.6,rim=((1,.5,.2),1,2),emit=lambda N,L,co:(.5,(1,.14,.04)))); lz=area(cz+[0,-.35,.1],cz,.2,0,(1,.45,.15))
    pv,pf=[],[]                                               # pulmones translúcidos
    for e in(-1,1):
        ce=P('spine02')+np.array([.068*e,-.012,.0])*K; v,f=ico(5); v=v*[.052,.068,.125]*(1+.03*np.sin(v@V(9,7,11)))[:,None]*K; v[:,0]*=1-.35*np.clip(v[:,2]/(.125*K),0,1); pv.append(v+ce);pf.append(ce)
    PU=cristal('pul',(.95,.45,.55),.8,1.4,.10); pu=[mesh('pul',v,f,PU) for v in pv]
    n=300; X,Y=np.meshgrid(np.linspace(-12,12,n),np.linspace(-6,18,n),indexing='ij'); zp=min(P('foot.L',True)[2],P('foot.R',True)[2],P('foot.R')[2])-.06*K; i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing='ij'); mesh('piso',np.c_[X.ravel(),Y.ravel(),np.full(n*n,zp)],np.stack([i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1],-1).reshape(-1,4),mat('piso',(.03,.02,.05),rough=.16,coat=.6,bump=((3,.10,'n'),),fog=((.022,.015,.045),7,15)))
    area((-3.5,-3,3.5),(0,0,.3),2,260,(1,.6,.45)); area((3.5,3,2.6),(0,0,.3),2,620,(.45,.4,1)); area((0,4,.4),(0,0,0),1.4,200,(1,.4,.2)).visible_glossy=False; D=dust(110,(-3,-3,-2),(3,4,3),.010,(1,.75,.5),1.7)
    def mover(t,u,toma):
        T=t*2.5; ph=T%1; e=ss(ph,.04,.18)*(1-ss(ph,.34,.66)); q=1+.04*math.sin(t*2.2); setv(co,hv*(1.06-.16*e)+cz); lz.data.energy=26+46*e; MV.node_tree.nodes['T'].outputs[0].default_value=t*1.5
        h.poner(PO); h.rayosx(1,(.34,.42,1))
        for o,v,c in zip(pu,pv,pf): setv(o,(v-c)*(1+.10*math.sin(t*4.2))+c)
        drift(D,t,(0,.1,.35))
    return mover,{'t1':vista((3.9,-3.0,-.75),(0,-.05,.05),(1.5,-4.6,-.15),(0,-.05,.18),lente=36,f=3.5)}
