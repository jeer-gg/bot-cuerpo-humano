from lib import *
import lib


def construir():
    reset(**R); world((.10,.12,.16),.6); g=np.random.default_rng(3); fg=((.05,.06,.08),5,12)
    n=1100 if not Q else 620; x=np.linspace(-1.15,1.15,n); z=np.linspace(-1.75,1.65,int(n*1.45)); X,Z=np.meshgrid(x,z,indexing='ij'); s=x[1]-x[0]; q=(X/1.2)**2+(np.where(Z>0,Z/1.72,Z/2.4))**2; Y=-1.0*np.sqrt(np.clip(1-q,0,1))**.9
    w1=noise3(X.shape,.35/s,1)*.05; w2=noise3(X.shape,.16/s,2)*.018; r=np.sqrt((X*1.18)**2+((Z-.10)*.78)**2+.004); th=np.arctan2(Z-.10,X); ab=ss(-Z,.15,.95); fase=(r*(1-ab)+ab*(.55+(-Z-.35)*.95-.35*np.cos(X*1.7)))+.079*th/(2*np.pi)*(1-ab)+w1+w2
    c=np.sin(fase*2*np.pi/.079); al=np.tanh(c*1.6); H=.019*al; H*=ss(1-q,.02,.25)
    po=noise3(X.shape,.012/s,5); por=(po>2.1)&(c>.7); H-=gaussian_filter(por.astype(np.float32),.006/s)*.016; Yy=Y-H+noise3(X.shape,.02/s,7)*.0012
    ok=q<.985; idx=-np.ones(X.shape,int); idx[ok]=np.arange(ok.sum()); v=np.stack([X[ok],Yy[ok],Z[ok]],-1); a,b,c1,d=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]; m=(a>=0)&(b>=0)&(c1>=0)&(d>=0); k=(.5+.5*al)[ok][:,None]
    mesh('h',v,np.stack([a[m],b[m],c1[m],d[m]],-1),mat('h',attr='Col',var=(3,.12),bump=((60,.12,'n'),),rough=.40,coat=.22,sss=.2,sssr=(.05,.02,.012),rim=((1,.55,.4),.3,2.6),fog=fg),attrs={'Col':V(.50,.17,.12)*(1-k)+k*V(.74,.40,.29)})
    cand=np.argwhere(ok&(np.sin(fase*2*np.pi/.079)>.92)&(q<.75)); sel=cand[g.permutation(len(cand))[:150]]; w,ff=ico(4); gm=bpy.data.materials.new('ag'); gm.use_nodes=True; T=gm.node_tree; T.nodes.clear(); O=T.nodes.new('ShaderNodeOutputMaterial'); mx=T.nodes.new('ShaderNodeMixShader'); tr=T.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.93,.93,.95,1); gl=T.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.03; fr=T.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value=1.6
    for a_,b_ in((fr.outputs[0],mx.inputs[0]),(tr.outputs[0],mx.inputs[1]),(gl.outputs[0],mx.inputs[2]),(mx.outputs[0],O.inputs[0])): T.links.new(a_,b_)
    me=mesh('g',w,ff,gm); me.location=(0,0,-999); G=[(inst(me.data,(X[i,j],Yy[i,j]-.004,Z[i,j])),float(g.uniform(.014,.034)),float(g.uniform(0,.6))) for i,j in sel]
    luces(.9,con=(.6,.75,1),bor=(1,.6,.45)); area((-3.4,-1.2,.4),(0,-.8,0),1,170,(1,.93,.88))
    def mover(t,u):
        for o,r_,f in G: k=r_*(.25+.75*ss(t,f,f+1.2)); o.scale=(k,k*.75,k)
    return mover,{'completa':('la huella dactilar de un dedo, con todas sus líneas',orb(-.6,5.0,.35),(0,-.4,-.05),orb(.1,4.2,.1),(0,-.5,-.05),4.2,3.3,50,3),
        'macro':('las líneas de la huella muy de cerca, con gotitas de sudor saliendo de los poros',(-1.0,-2.7,.6),(-.1,-.9,.15),(-.4,-2.5,.3),(.05,-.95,.12),2.0,1.6,50,2)}
