from lib import *
# La pupila se abre de golpe: macro del iris marrón, con fibras que se pliegan como un acordeón
def construir():
    reset(**R); world((.30,.24,.20),.22); nr,na=(300,2600) if not Q else (120,1200); a=np.arange(na)*2*np.pi/na; t_=np.linspace(0,1,nr); T,A=np.meshgrid(t_,a,indexing='ij')
    def nz(sr,sa,sd): return noise3((nr,na),(sr*nr,sa*na),sd)
    w=(nz(.12,.02,1)*.010*na).astype(int); ii=np.arange(nr)[:,None]; jj=np.arange(na)[None]; fib=sum(q*nz(.10,sa,sd)[ii,(jj+w)%na] for sa,q,sd in((.0009,.55,12),(.0024,.8,13),(.006,.7,14))); fib/=fib.std()
    cr=.32+.04*np.sin(A*7+1)+.03*np.sin(A*19); cry=np.clip(nz(.05,.012,17)-.9,0,2)*np.exp(-((T-.5)/.2)**2); anillos=np.sin(T*46+nz(.3,.03,6)*1.3)*ss(T,.55,.8)
    H0=.022*fib*(.3+T*(1-T)*3)+.05*np.exp(-((T-cr)/.05)**2)-.05*cry
    inn=1-ss(T,cr-.06,cr+.14); k=np.clip(.5+.25*fib,0,1)[...,None]; C=V(.055,.018,.005)*(1-k)+k*V(.46,.17,.035); C=C*(1-inn[...,None]*.8)+inn[...,None]*.8*(V(.16,.05,.01)*(1-k)+k*V(.85,.40,.07))
    C*=(1-.92*ss(T,.84,1))[...,None]; C*=ss(T,-.02,.045)[...,None]; C*=(1-.6*np.clip(cry,0,1))[...,None]; R0=1.5
    def pos(rp): r=rp+(R0-rp)*T; H=H0*(1+1.2*(rp-.4))+.045*ss(rp,.45,1.0)*anillos; return np.stack([r*np.cos(A),-(H*2.2+.09*(1-T)),r*np.sin(A)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k2=(j+1)%na; ir=mesh('iris',pos(.42),np.stack([i*na+j,i*na+k2,(i+1)*na+k2,(i+1)*na+j],-1).reshape(-1,4),mat('iris',attr='Col',rough=.42,spec=.6),attrs={'Col':C.reshape(-1,3)})
    mesh('fondo',[(-1.5,.35,-1.5),(1.5,.35,-1.5),(1.5,.35,1.5),(-1.5,.35,1.5)],[(0,1,2,3)],mat('neg',(0,0,0),rough=1,spec=0),False)
    n2=500; rr=np.linspace(1.44,4,60); aa=np.arange(n2)*2*np.pi/n2; q=ss(rr,1.44,1.75)[:,None,None]; vs=np.stack([rr[:,None]*np.cos(aa),(.02+.10*(rr[:,None]-1.44)**1.6)*np.ones(n2),rr[:,None]*np.sin(aa)],-1); nv=noise3((60,n2),(6,2.0),4); ve=np.exp(-(nv/.07)**2)[...,None]*q*.55
    cs=(V(.05,.03,.02)*(1-q)+q*V(.74,.68,.63))*(1-ve)+ve*V(.55,.06,.05); i,j=np.meshgrid(np.arange(59),np.arange(n2),indexing='ij'); k2=(j+1)%n2; mesh('escl',vs.reshape(-1,3),np.stack([i*n2+j,i*n2+k2,(i+1)*n2+k2,(i+1)*n2+j],-1).reshape(-1,4),mat('es',attr='Col',rough=.25,coat=1),attrs={'Col':cs.reshape(-1,3)})
    cm=bpy.data.materials.new('cor')
    try: cm.use_nodes=True
    except Exception: pass
    N,L=cm.node_tree.nodes,cm.node_tree.links; N.clear(); O=N.new('ShaderNodeOutputMaterial'); X=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent'); gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.015; fr=N.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.38
    for x,y in((fr.outputs[0],X.inputs[0]),(tr.outputs[0],X.inputs[1]),(gl.outputs[0],X.inputs[2]),(X.outputs[0],O.inputs[0])): L.new(x,y)
    r=np.linspace(0,1.62,70); th=np.arange(128)*2*np.pi/128; z=-.10-.55*np.clip(1-(r/1.62)**2,0,1)**.85; cv=np.stack([r[:,None]*np.cos(th),np.repeat(z[:,None],128,1),r[:,None]*np.sin(th)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(69),np.arange(128),indexing='ij'); k2=(j+1)%128
    co=mesh('cornea',cv,np.stack([i*128+j,i*128+k2,(i+1)*128+k2,(i+1)*128+j],-1).reshape(-1,4),cm); co.visible_shadow=False
    area((-3,-4,3.4),(0,0,0),1.2,300,(1,.93,.84)); area((3.4,-3,-1),(0,0,0),1.2,130,(1,.62,.35)); area((2.5,-3.6,3),(0,0,0),.5,60,(.6,.8,1))
    def mover(t,u,toma): k=ss(u,.18,.52); setv(ir,pos(.38+.46*k+.035*math.sin((u-.52)*22)*math.exp(-max(0,u-.52)*7)*(u>.52)))
    return mover,{'t1':vista((.55,-5.4,.35),(0,0,0),(.05,-4.5,.05),(0,0,0),lente=52,f=3.2)}
