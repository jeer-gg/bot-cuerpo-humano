from lib import *
from humano import *
# La señal entra por el oído, esquiva la corteza (que ni se entera) y baja por el tronco del cerebro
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
    reset(**R); world((.012,.02,.05),1); K=9; k=.058*K
    h=Humano(genero=.05,edad=.12,pelo=None,centro='head',escala=K,rayosx=True); h.poner({}); oj=h.punto('ojo'); c0=np.array([0,oj[1]+.088*K,oj[2]+.040*K])
    a,b,c=malla_cerebro(); T=lambda v:v*k+c0
    cor=mesh('corteza',T(a[0]),a[1],mat('cor',(.13,.17,.27),bump=((9,.2,'n'),),rough=.5,coat=.2,rim=((.35,.55,1),.55,2.2)))
    mesh('cerebelo',T(b[0]),b[1],mat('ceb',(.12,.15,.24),rough=.5,rim=((.35,.5,1),.5,2.2)))
    def luz(N,L,co):
        q=N.new('ShaderNodeValue'); q.name='LUZ'; return q.outputs[0],(1,.45,.08)
    MT=mat('tronco',(.62,.30,.12),bump=((14,.2,'n'),),rough=.35,coat=.5,rim=((1,.7,.35),.9,2),emit=luz); mesh('tronco',T(c[0]),c[1],MT)
    ore=h.punto('oreja.L'); tr=T(np.array([[.12,.40,-.72]]))[0]; med=T(np.array([[0,.74,-2.05]]))[0]
    cam=curve([ore+[.6,-.1,.05],ore,(ore*.45+tr*.55)+[0,-.05,.05],tr,(tr+med)/2+[-.05,.02,0],med,med+[0,.10,-1.2],med+[0,.02,-3.4]],220); s=np.linspace(0,1,220)
    v,f=tube(cam,.030,8); mesh('via',v,f,mat('via',(.35,.2,.1),rough=.4,emit=lambda N,L,co:(.35,(1,.5,.1))))
    v1,f1=ico(3); bol=[mesh('sen',v1*(.105*(1-.075*i)),f1,mat('sen',(1,.7,.3),emit=lambda N,L,co:(8,(1,.62,.16)))) for i in range(10)]; foco=area((0,0,0),(0,1,0),.4,0,(1,.6,.2))
    ram=[]                                                    # del tronco salen órdenes hacia la cara y los hombros
    for sx in(-1,1):
        for p in((.36,-.55,-.05),(.42,-.30,-.35),(.55,.10,-1.25),(.95,.15,-2.2)): ram.append(tube(curve([tr*[0,1,1],tr*[0,1,1]+np.array(p)*[sx*.5,.6,.35],tr*[0,1,1]+np.array(p)*[sx,1,1]],24),np.linspace(.022,.008,24),6))
    o_=0;ds=[]
    for v,f in ram: ds.append(np.repeat(np.linspace(0,1,24),6))
    MR=mat('ram',(.4,.2,.08),emit=pulso(4,10,6,(1,.6,.15))); mesh('ram',*join(ram),MR,attrs={'dist':np.concatenate(ds)})
    area((-4,-3,4),(0,0,0),2,300,(.55,.7,1)); area((4,3,2),(0,0,.4),2,520,(.3,.5,1)); area((3,-4,-2),(0,0,-.5),1.5,120,(1,.55,.25)); D=dust(70,(-3,-3,-3),(3,3,3),.010,(.6,.8,1),1.4)
    def mover(t,u,toma):
        h.poner({}); h.rayosx(1,(.22,.50,1)); q=(ss(u,.0,.95)*.37 if toma=='t1' else .34+.62*u); i=int(q*219); 
        for n,o in enumerate(bol): o.location=tuple(cam[max(0,i-n*3)])
        g=ss(q,.26,.36); MT.node_tree.nodes['LUZ'].outputs[0].default_value=2.2*g*(.75+.25*math.sin(t*30)); foco.location=tuple(cam[i]+[.5,-.5,0]); foco.data.energy=40; MR.node_tree.nodes['T'].outputs[0].default_value=(u*1.4-.15) if toma=='t2' else -1.4; drift(D,t)
    return mover,{'t1':vista((6.4,-3.2,1.0),(.1,.15,.35),(4.9,-2.0,.6),(.15,.25,.2),lente=48,f=4),'t2':vista((3.4,-1.6,.1),tuple(tr+[0,0,.0]),(3.6,-2.4,-.7),tuple(tr+[0,0,-.55]),lente=42,f=3)}
