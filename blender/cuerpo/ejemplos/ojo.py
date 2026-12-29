from lib import *
import lib


def construir():
    s=reset(**R); world((.35,.4,.5),.25); g=np.random.default_rng(1)
    nr,na=(260,2400) if not Q else (120,1200); a=np.arange(na)*2*np.pi/na; t=np.linspace(0,1,nr); T,A=np.meshgrid(t,a,indexing='ij')
    def nz(sr,sa,sd): return noise3((nr,na),(sr*nr,sa*na),sd)
    warp=(nz(.10,.02,1)*.008*na).astype(int); ii=np.arange(nr)[:,None]; jj=np.arange(na)[None]
    fib=np.zeros((nr,na))
    for sa,w,sd in((.0009,.5,2),(.0022,.8,3),(.005,.7,4)): fib+=w*nz(.09,sa,sd)[ii,(jj+warp)%na]
    fib/=fib.std(); col_r=.30+.035*np.sin(A*9+1)+.03*np.sin(A*23)+.02*nz(.3,.004,8)  # collarete
    cry=np.clip(nz(.05,.012,7)-1.0,0,2)*np.exp(-((T-.45)/.2)**2)
    H=.020*fib*(.3+T*(1-T)*3)+.045*np.exp(-((T-col_r)/.05)**2)-.045*cry+.02*np.sin(T*42+nz(.3,.03,6)*1.2)*ss(T,.6,.8)
    inner=1-ss(T,col_r-.06,col_r+.12); k=np.clip(.5+.24*fib,0,1)[...,None]
    C=(V(.03,.12,.20)*(1-k)+k*V(.30,.58,.68)); C=C*(1-inner[...,None]*.85)+inner[...,None]*.85*(V(.20,.07,.015)*(1-k)+k*V(.80,.42,.10))
    C*=(1-.9*ss(T,.84,1.0))[...,None]; C*=(ss(T,-.02,.05))[...,None]; C*=(1-.6*np.clip(cry,0,1))[...,None]
    Ri=.50; zI=.80
    def pos(rp): 
        r=rp+(Ri-rp)*T; return np.stack([r*np.cos(A),-(zI+H*.75-.035*(1-T)*0+.03*(1-T)),r*np.sin(A)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(nr-1),np.arange(na),indexing='ij'); k2=(j+1)%na; F=np.stack([i*na+j,i*na+k2,(i+1)*na+k2,(i+1)*na+j],-1).reshape(-1,4)
    ir=mesh('iris',pos(.2),F,mat('iris',attr='Col',rough=.5,rim=None),attrs={'Col':C.reshape(-1,3)})
    v,f=tube(np.array([(0,-.70,0),(0,-.69,0)]),np.array([.5,.5]),64); blk=mat('blk',(.0,.0,.0),rough=1,spec=0)
    mesh('p',[(-.52,-.70,-.52),(.52,-.70,-.52),(.52,-.70,.52),(-.52,-.70,.52)],[(0,1,2,3)],blk,False)
    # esclera con hueco
    n=500 if not Q else 260; ph=np.linspace(math.asin(.485),2.2,n); th=np.arange(2*n)*np.pi/n; Ph,Th=np.meshgrid(ph,th,indexing='ij'); sv=np.stack([np.sin(Ph)*np.cos(Th),-np.cos(Ph),np.sin(Ph)*np.sin(Th)],-1).reshape(-1,3)
    ve=np.zeros(len(sv)); 
    from scipy.spatial import cKDTree
    pt=[];pw=[]
    def vein(p,d,r,n_,l):
        for q in range(n_):
            d=d+g.normal(0,.33,3); d-=p*(d@p); d/=np.linalg.norm(d); p=p+d*.018; p/=np.linalg.norm(p); pt.append(p.copy()); pw.append(r*(1-.6*q/n_))
            if l<2 and g.random()<.10: e=d+g.normal(0,.8,3); vein(p.copy(),e,r*.7,int(n_*.6),l+1)
    for q in range(34):
        b=g.uniform(0,6.28); p=V(.92*math.cos(b),-.38,.92*math.sin(b)); p/=np.linalg.norm(p); vein(p,V(0,-1,0)-V(math.cos(b),0,math.sin(b))*.5,g.uniform(.006,.012),int(g.integers(14,34)),0)
    d_,ix=cKDTree(np.array(pt)).query(sv); ve=1-ss(d_/np.array(pw)[ix],.5,1.5); lim=1-ss(Ph.ravel(),math.asin(.485),math.asin(.485)+.07)
    base=V(.80,.76,.72)-np.outer(ss(Ph.ravel(),.7,1.3),V(.05,.24,.26)); sc=base*(1-ve[:,None]*.75)+ve[:,None]*.75*V(.6,.05,.04); sc=sc*(1-lim[:,None])+lim[:,None]*V(.05,.09,.12)
    m=2*n; i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); k2=(j+1)%m
    mesh('scl',sv,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+k2,i*m+k2],-1).reshape(-1,4),mat('scl',attr='Col',bump=((9,.12,'n'),),rough=.3,coat=1),attrs={'Col':sc})
    # cornea
    r=np.linspace(0,.53,60); zc=.846+.17*np.clip(1-(r/.53)**2,0,1)**.8; th=np.arange(128)*2*np.pi/128
    cv=np.stack([r[:,None]*np.cos(th),-np.repeat(zc[:,None],128,1)+.075*0,r[:,None]*np.sin(th)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(59),np.arange(128),indexing='ij'); k2=(j+1)%128
    cm=bpy.data.materials.new('cor'); cm.use_nodes=True; T_=cm.node_tree; T_.nodes.clear(); O=T_.nodes.new('ShaderNodeOutputMaterial'); X=T_.nodes.new('ShaderNodeMixShader'); tr=T_.nodes.new('ShaderNodeBsdfTransparent'); gl=T_.nodes.new('ShaderNodeBsdfAnisotropic') if 0 else T_.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.02; fr_=T_.nodes.new('ShaderNodeFresnel'); fr_.inputs[0].default_value=1.38
    for x,y in((fr_.outputs[0],X.inputs[0]),(tr.outputs[0],X.inputs[1]),(gl.outputs[0],X.inputs[2]),(X.outputs[0],O.inputs[0])): T_.links.new(x,y)
    co=mesh('cor',cv,np.stack([i*128+j,(i+1)*128+j,(i+1)*128+k2,i*128+k2],-1).reshape(-1,4)[:, ::-1],cm); co.visible_shadow=False
    # parpados
    h=.017 if not Q else .028; lo=V(-1.75,-1.5,-2.3); P=grid(lo,V(1.75,.2,2.3),h); X_,Y_,Z_=P[...,0],P[...,1],P[...,2]
    up=lambda x: .47*np.clip(1-(np.abs(x+.03)/1.05)**2.3,-1,1); dn=lambda x:-.47*np.clip(1-(np.abs(x-.03)/1.05)**2.1,-1,1)
    R_=np.linalg.norm(P,axis=-1); outer=R_-1.13
    face=(Y_+.60+.16*(X_**2)*.3-.30*np.exp(-((Z_-1.75)/.5)**2)*1.0+.10*np.exp(-((Z_+1.15)/.25)**2)*0)*-1
    skin=smin(outer,-(face)*1.0*-1*-1 if 0 else (-(Y_+.62-.26*np.exp(-((Z_-1.8)/.55)**2)*-1)),.22)
    crease=.055*np.exp(-((Z_-(up(X_)+.27))/.035)**2)+.022*np.exp(-((Z_-(dn(X_)-.20))/.03)**2)+.014*np.exp(-((Z_-(dn(X_)-.33))/.03)**2); skin=skin+crease
    op=np.maximum(Z_-up(X_),dn(X_)-Z_)  # <0 dentro de la abertura
    skin=-smin(-skin,op,.035); skin=np.maximum(skin,-(R_-1.015)); skin=skin+noise3(skin.shape,.06/h,3)*.0035
    v,f=iso(skin,lo,h); rd=np.minimum(np.abs(v[:,2]-up(v[:,0])),np.abs(v[:,2]-dn(v[:,0]))); wl=(1-ss(rd,.0,.09))
    sk=V(.62,.33,.22)*(1-wl[:,None]*.7)+wl[:,None]*.7*V(.66,.24,.19)
    mesh('lid',v,f,mat('lid',attr='Col',var=(5,.14),bump=((75,.35,'v'),(28,.3,'n'),(150,.2,'n')),rough=.42,coat=.12,sss=.25,sssr=(.09,.035,.02)),attrs={'Col':sk})
    L=[]
    for side,nn in((1,105),(-1,70)):
        for x in np.sort(g.uniform(-.96,.96,nn)):
            z=(up if side>0 else dn)(np.array(x)); r=1.10; y=-math.sqrt(max(r*r-x*x-z*z,.05)); p=V(x,y,float(z)+side*.012); ln=(g.uniform(.34,.50) if side>0 else g.uniform(.16,.25))*(.75+.3*(1-abs(x)))
            q=np.linspace(0,1,9)[:,None]; fan=x*.8+g.normal(0,.17); L.append(tube(p+q*V(fan,-1.0,-.25*side)*ln*.75+q**2*V(fan*.5,-.0,1.0*side)*ln*.8,np.linspace(.0095,.0012,9),6))
    lv,lf=join(L); mesh('lash',lv,lf,mat('lash',(.012,.007,.005),rough=.35))
    area((-1.6,-4.5,2.6),(0,-.8,0),1.1,150,(1,.97,.92)); area((3,-2.6,.4),(0,-.8,0),1.2,65,(.6,.8,1)); area((0,-3,-3),(0,-.8,0),1.5,25,(1,.8,.7))
    def mover(t,u): setv(ir,pos(.23-.10*ss(u,.15,.6)))
    V_={'entrar':('un ojo humano; la cámara se acerca hasta la pupila, que se cierra',(.35,-6.0,.12),(0,-.8,0),(0,-2.1,0),(0,-.8,0),5.2,1.3,70,2.8),
        'iris':('las fibras del iris muy de cerca',(-.5,-2.5,.35),(-.12,-.8,.05),(.2,-2.4,.25),(.05,-.8,.03),1.65,1.55,70,3.5),
        'lado':('el ojo y las pestañas vistos de lado',(-1.5,-5.6,.7),(0,-.8,0),(-.7,-4.9,.45),(0,-.8,0),4.8,3.95,70,3)}
    return mover,V_
