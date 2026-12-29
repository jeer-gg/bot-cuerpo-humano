from lib import *
# Dentro de un cerebro de cristal suenan dos alarmas: las amígdalas. Luego, una almendra de verdad se transforma en una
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
def almendra(n=6):
    v,f=ico(n); p=v*[.62,.40,1.0]; q=np.clip((v[:,2]+1)/2,0,1); p[:,:2]*=(1.10-.75*q**2.2)[:,None]; p[:,0]+=.10*np.sin(q*2.2); return p*.5,f,v
def construir():
    reset(**R); world((.05,.012,.012),1)
    a,b,c=malla_cerebro(.026); GL=cristal('vid',(.42,.30,.75),.75,1.6,.012); gl=[mesh('cr',v,f,GL) for v,f in(a,b,c)]
    def luz(N,L,co):
        q=N.new('ShaderNodeValue'); q.name='LUZ'; return q.outputs[0],(1,.13,.03)
    v,f,s=almendra(); MA=mat('ami',(.70,.10,.05),bump=((9,.35,'n'),(24,.2,'n')),rough=.35,coat=.5,rim=((1,.4,.2),.8,2),emit=luz); am=[]
    for e in(-1,1): o=mesh('amig',v*.42,f,MA); o.location=(.46*e,-.40,-.34); o.rotation_euler=(1.0,.35*e,0); am.append(o)
    v1,f1=ico(4); on=[(mesh('onda',v1,f1,cristal('ond',(1,.25,.08),1.4,3.0)),e,k) for e in(-1,1) for k in(0,1)]; lu=[area((.46*e,-.7,-.2),(.46*e,-.4,-.34),.3,0,(1,.25,.1)) for e in(-1,1)]
    # la almendra y la amígdala: mismo contorno, dos materiales que se funden
    L0=np.array([0,-20,0.]); g=np.random.default_rng(4); an=np.arctan2(s[:,1],s[:,0]); sur=np.sin(an*19+2.2*np.sin(s[:,2]*3+an)+noise3((len(s),),1,1)*0)+.5*np.sin(an*41+s[:,2]*5)
    rel=v*(1+.014*sur*(1-np.abs(s[:,2])**4))[:,None]; ca=V(.34,.135,.045)*np.ones((len(v),1))*(1+.22*sur)[:,None]
    mb=mat('alm',attr='Col',var=(5,.25),bump=((60,.5,'n'),(20,.3,'n')),rough=.62,rim=((1,.7,.4),.3,2.2)); N,L=mb.node_tree.nodes,mb.node_tree.links
    ou=next(n for n in N if n.type=='OUTPUT_MATERIAL'); an0=ou.inputs[0].links[0].from_socket; P2=N.new('ShaderNodeBsdfPrincipled'); P2.inputs['Base Color'].default_value=(.62,.07,.05,1); P2.inputs['Roughness'].default_value=.25; P2.inputs['Coat Weight'].default_value=.7
    E=N.new('ShaderNodeEmission'); E.name='E'; E.inputs[0].default_value=(1,.13,.04,1); E.inputs[1].default_value=0; A=N.new('ShaderNodeAddShader'); L.new(P2.outputs[0],A.inputs[0]); L.new(E.outputs[0],A.inputs[1])
    no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=3.2; no.inputs['Detail'].default_value=5; L.new(N['Texture Coordinate'].outputs['Object'],no.inputs['Vector']); va=N.new('ShaderNodeValue'); va.name='K'
    ma=N.new('ShaderNodeMapRange'); ma.inputs[3].default_value=0; ma.inputs[4].default_value=1; L.new(no.outputs[0],ma.inputs[0]); L.new(nodo_mat(N,L,'SUBTRACT',va.outputs[0],.04),ma.inputs[2]); L.new(nodo_mat(N,L,'ADD',va.outputs[0],.04),ma.inputs[1]); X=N.new('ShaderNodeMixShader'); L.new(ma.outputs[0],X.inputs[0]); L.new(an0,X.inputs[1]); L.new(A.outputs[0],X.inputs[2]); L.new(X.outputs[0],ou.inputs[0])
    al=mesh('alm',rel*2.4,f,mb,attrs={'Col':ca}); al.location=tuple(L0); otras=[inst(al.data,L0+[x,y,z],(rx,ry,rz),q) for x,y,z,rx,ry,rz,q in((-1.9,2.2,-1.2,1,.5,.3,.8),(1.8,2.6,1.2,.3,1.2,.9,.8),(1.5,3.2,-1.7,2,.4,.2,.8),(-1.5,3.4,1.9,.7,2,.6,.8))]
    m2=mat('alm2',attr='Col',var=(5,.25),bump=((60,.5,'n'),),rough=.62); 
    for o in otras: o.data=o.data.copy(); o.data.materials.clear(); o.data.materials.append(m2)
    area((-3.5,-4,4),(0,0,0),2,150,(1,.75,.8)); area((3.5,2.5,3),(0,0,0),2,260,(.6,.4,1)); area(L0+[-3,-3.5,3.5],L0,1.6,330,(1,.86,.70)); area(L0+[3.5,2,1.5],L0,1.6,420,(1,.35,.2)); D=dust(60,(-3,-3,-3),(3,3,3),.010,(1,.6,.5),1.3)
    def mover(t,u,toma):
        pu=.5+.5*math.cos(t*2*np.pi*2.6); MA.node_tree.nodes['LUZ'].outputs[0].default_value=.4+3.2*pu*ss(t,.05,.3)
        for l in lu: l.data.energy=12+60*pu
        for o,e,k in on: q=(t*1.3+k*.5)%1; o.location=(.46*e,-.40,-.34); o.scale=(.15+.75*q,)*3; o.data.materials[0].node_tree.nodes['E'].inputs[1].default_value=1.5*(1-q)**1.5
        va.outputs[0].default_value=.20+.62*ss(u,.38,.74); q2=ss(u,.6,.95); E.inputs[1].default_value=q2*(.12+.35*pu); al.rotation_euler=(.25,.30+.25*u,-.5+1.3*u); drift(D,t)
    return mover,{'t1':vista((3.4,-5.6,1.5),(0,-.1,-.1),(1.0,-2.9,.35),(0,-.40,-.28),lente=46,f=3),'t2':vista(tuple(L0+[.5,-5.2,.7]),tuple(L0),tuple(L0+[-.2,-4.1,.3]),tuple(L0),lente=52,f=2.2)}
