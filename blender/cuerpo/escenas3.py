"""Tercera parte de la biblioteca: el cuerpo por fuera (mano, huella, piel erizada y sudor, boca) y el cuerpo
entero translúcido. Mismo formato que escenas.py: cada función devuelve (mover, vistas)."""
from lib import *
from escenas2 import orb, luces, cadena, bolas, banda, samp, pulso, nodo_mat
from scipy.spatial import cKDTree
R=dict(w=540,h=960,spp=6); Q=0
PIEL=V(.66,.36,.25)
def caja(P,c,b,r): 
    q=np.abs(P-np.asarray(c,np.float32))-(np.asarray(b,np.float32)-r); return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r

def cuerpo():
    reset(**R); world((.006,.014,.035),1); g=np.random.default_rng(1)
    h=.026 if not Q else .042; lo=V(-1.75,-.62,-3.3); P=grid(lo,V(1.75,.62,2.35),h); X=np.abs(P[...,0]); PS=P.copy(); PS[...,0]=X
    ca=smin(ball(P,(0,0,1.80),(.33,.38,.43)),ball(P,(0,-.10,1.58),(.25,.27,.27)),.10); ca=smin(ca,cone(P,(0,.03,1.45),(0,.05,1.12),.165,.18),.08)
    to=smin(ball(PS,(.20,.0,.72),(.44,.29,.48)),ball(P,(0,0,.18),(.42,.26,.55)),.18); to=smin(to,ball(PS,(.16,.02,-.28),(.36,.28,.34)),.16); to=smin(to,cone(PS,(.10,.04,1.08),(.60,.03,.95),.15,.15),.14)
    br=cadena(PS,[(.66,.03,.93),(.84,.05,.40),(.98,-.02,-.08),(1.10,-.10,-.52)],[.17,.135,.115,.075],12); ma=smin(ball(PS,(1.15,-.13,-.70),(.10,.07,.17)),cadena(PS,[(1.16,-.14,-.78),(1.18,-.18,-.98)],[.075,.045],4),.06); ma=smin(ma,cone(PS,(1.08,-.15,-.62),(1.02,-.22,-.80),.04,.03),.04); br=smin(br,ma,.05)
    pi=cadena(PS,[(.22,.0,-.42),(.25,-.02,-1.10),(.27,.02,-1.55),(.29,.05,-2.10),(.30,.03,-2.80)],[.26,.20,.145,.15,.085],16); pi=smin(pi,cadena(PS,[(.30,.05,-2.85),(.33,-.20,-2.98),(.35,-.36,-3.02)],[.10,.085,.065],5),.06)
    F=smin(smin(smin(ca,to,.12),br,.10),pi,.10); v,f=iso(F,lo,h)
    m=bpy.data.materials.new('vid'); m.use_nodes=True; T=m.node_tree; N=T.nodes; L=T.links; N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=30; bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.12; L.new(n.outputs[0],bu.inputs['Height']); L.new(bu.outputs[0],lw.inputs['Normal'])
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(.10,.45,1,1); L.new(M('ADD',M('MULTIPLY',M('POWER',lw.outputs['Facing'],2.6),1.5),.018),e.inputs[1]); tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.90,.95,1,1); a=N.new('ShaderNodeAddShader'); L.new(tr.outputs[0],a.inputs[0]); L.new(e.outputs[0],a.inputs[1]); L.new(a.outputs[0],out.inputs[0]); m.cycles.emission_sampling='NONE'
    o=mesh('cuerpo',v,f,m); o.visible_shadow=False
    # organos sencillos, encendidos
    def org(nm,F_,lo_,h_,col,rim): return mesh(nm,*iso(F_,lo_,h_),mat(nm,col,var=(8,.25),bump=((18,.4,'n'),),rough=.4,coat=.4,rim=(rim,1.0,2)))
    l2=V(-.42,-.42,1.35); h2=.013 if not Q else .022; Pb=grid(l2,V(.42,.42,2.2),h2); nb=banda(Pb.shape[:3],.032,h2,3); org('cer',ball(Pb,(0,.02,1.88),(.255,.32,.27))+.03*np.exp(-(nb/.3)**2)+.05*np.exp(-(Pb[...,0]/.018)**2)*(Pb[...,2]>1.78),l2,h2,(.85,.38,.30),(1,.5,.35))
    l3=V(-.62,-.32,-.62); Po=grid(l3,V(.62,.36,1.15),h2*1.2); pu=np.minimum(ball(Po,(-.23,.03,.72),(.185,.17,.36)),ball(Po,(.24,.03,.70),(.165,.17,.34))); pu=np.maximum(pu,-ball(Po,(.05,-.12,.62),(.17,.19,.20))); org('pul',pu,l3,h2*1.2,(.80,.36,.36),(1,.5,.5))
    org('hig',smin(ball(Po,(-.15,-.02,.27),(.25,.15,.12)),ball(Po,(.06,-.04,.30),(.16,.11,.07)),.06),l3,h2*1.2,(.42,.07,.05),(1,.25,.15)); org('est',smin(ball(Po,(.18,-.03,.17),(.11,.10,.13)),cadena(Po,[(.14,-.03,.08),(.04,-.05,.02),(-.05,-.05,.04)],[.08,.06,.045],6),.05),l3,h2*1.2,(.80,.42,.24),(1,.6,.35))
    s=np.linspace(0,1,240); c=np.c_[.19*np.sin(s*44)*(1-.25*s),-.05+.05*np.cos(s*31),-.02-.40*s+.03*np.cos(s*44)]; mesh('int',*tube(c,.045,10),mat('int',(.86,.46,.36),rough=.35,coat=.5,rim=((1,.6,.4),.9,2)))
    hv,hf=ico(5); hv=hv*V(.125,.11,.15)*(1-.25*np.clip(-hv[:,2:],0,1)); hv=hv@np.array([[.85,0,.5],[0,1,0],[-.5,0,.85]]).T; ho=mesh('cor',hv,hf,mat('cor',(.75,.03,.02),bump=((14,.4,'n'),),rough=.3,coat=.6,rim=((1,.15,.08),1.6,1.6),emit=lambda N,L,c:(.5,(1,.06,.03)))); ho.location=(.05,-.13,.62)
    vas=[];ds=[]
    def va(p,r0,r1,d0=0.):
        c=curve(p,46); q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; vas.append(tube(c,np.linspace(r0,r1,46),8)); ds.append(np.repeat(q+d0,8))
    for k in(-1,1):
        va([(.05,-.05,.72),(.12*k,.0,1.05),(.10*k,-.02,1.35),(.14*k,-.02,1.75)],.022,.010); va([(.05,-.05,.72),(.40*k,.03,.98),(.80*k,.05,.45),(.96*k,-.02,-.08),(1.12*k,-.12,-.62)],.024,.009); va([(.05,.0,.70),(.02,.09,.2),(.17*k,.02,-.35),(.25*k,-.02,-1.1),(.28*k,.03,-1.9),(.31*k,.02,-2.8)],.028,.010)
        for _ in range(5): 
            z=g.uniform(-2.2,-.7); va([(.25*k,0,z+.2),(.25*k+g.uniform(-.09,.09),g.uniform(-.09,.09),z-.05),(.27*k+g.uniform(-.1,.1),g.uniform(-.09,.05),z-.35)],.011,.005,1.1-z)
        for _ in range(4): 
            z=g.uniform(-.1,.6); x=.80+.22*(.45-z)/.55*.8; va([(x*k,.04,z+.1),((x+.05)*k,-.03,z-.08),((x+.03+g.uniform(0,.06))*k,.02,z-.25)],.010,.005,1.4-z)
    vv,ff=join(vas); mv=mat('vas',(.6,.02,.015),rough=.35,rim=((1,.2,.1),.8,2),emit=pulso(1.1,10,3.2,(1,.16,.05))); mesh('vas',vv,ff,mv,attrs={'dist':np.concatenate(ds)})
    luces(.8,cal=(.8,.9,1),con=(.3,.6,1),bor=(.5,.4,1),c=(0,0,.5)); D=dust(110,(-2.5,-2.5,-3.2),(2.5,3,2.8),.009,(.35,.65,1),1.6)
    def mover(t,u):
        ph=(t*1.3)%1; e=ss(ph,.05,.2)*(1-ss(ph,.3,.62)); ho.scale=(1.18-.2*e,)*3; mv.node_tree.nodes['T'].outputs[0].default_value=t*1.5; drift(D,t)
    return mover,{'entero':('el cuerpo humano entero, translúcido, con sus órganos y su sangre encendidos',orb(-.45,9.4,.1),(0,0,-.42),orb(.15,8.2,-.1),(0,0,-.42),9.2,8,50,4),
        'torso':('el torso translúcido con corazón, pulmones, estómago e intestinos',orb(-.5,4.6,.9),(0,0,.45),orb(.2,3.7,.7),(0,0,.42),4.4,3.5,50,3),
        'cabeza':('la cabeza translúcida con el cerebro dentro',(-1.6,-2.4,2.05),(0,0,1.74),(-.5,-2.5,1.95),(0,0,1.76),2.7,2.35,50,2.6),
        'piernas':('las piernas translúcidas con la sangre bajando',(-1.3,-4.3,-.9),(0,0,-1.6),(.7,-4.2,-1.4),(0,0,-1.75),4.4,4.2,50,3)}

def mano():
    reset(**R); world((.16,.19,.24),.6); fg=((.10,.12,.15),6,15)
    h=.0155 if not Q else .026; lo=V(-1.35,-.75,-2.0); P=grid(lo,V(.85,.55,1.25),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    pa=smin(caja(P,(0,.0,-.42),(.50,.155,.47),.15),ball(P,(-.27,-.09,-.60),(.24,.19,.33)),.12); pa=smin(pa,ball(P,(.30,-.06,-.55),(.19,.16,.36)),.10); pa=smin(pa,cadena(P,[(0,.02,-.85),(0,.03,-1.3),(0,.04,-2.2)],[.30,.235,.27],8),.16)
    F=pa; jun=[]; nail=[]; pun=[]
    for x,L_,r,ab,cu in((-.385,.80,.118,-.10,.16),(-.125,.93,.125,-.02,.10),(.135,.86,.120,.05,.12),(.375,.66,.103,.14,.18)):
        b=V(x,.0,.02); a1=V(ab,-cu*.5,1); a1/=np.linalg.norm(a1); a2=V(ab*1.0,-cu*1.4,1); a2/=np.linalg.norm(a2); a3=V(ab*.9,-cu*2.2,1); a3/=np.linalg.norm(a3); p1=b+a1*L_*.46; p2=p1+a2*L_*.30; p3=p2+a3*L_*.24; c=curve([b-a1*.25,b,p1,p2,p3],34)
        d=None
        for i in range(33):
            s=i/32; rr=r*(1.06-.16*s)+.010*math.exp(-((s-.55)/.05)**2)+.008*math.exp(-((s-.80)/.04)**2); q=cone(P,c[i],c[i+1],rr,rr); d=q if d is None else smin(d,q,.01)
        F=smin(F,d,.045); jun+=[(b+V(0,0,.05),a1,r),(p1,a2,r),(p2,a3,r)]; nail.append((p3+a3*(-.02),a3,r)); pun.append(p3)
    tc=curve([(-.28,-.06,-.72),(-.56,-.10,-.46),(-.80,-.15,-.16),(-.95,-.20,.10)],26); d=None
    for i in range(25):
        s=i/24; rr=.165-.05*s+.012*math.exp(-((s-.66)/.06)**2); q=cone(P,tc[i],tc[i+1],rr,rr); d=q if d is None else smin(d,q,.01)
    F=smin(F,d,.09); ta=(tc[-1]-tc[-6])/np.linalg.norm(tc[-1]-tc[-6]); jun.append((tc[16],ta,.13)); nail.append((tc[-1]-ta*.02,ta,.118)); pun.append(tc[-1])
    gr=np.zeros_like(F)
    for p,a,r in jun:
        q=P-np.asarray(p,np.float32); al=q@np.asarray(a,np.float32); ce=np.linalg.norm(q,axis=-1)<r*1.9; fr=ss(-q[...,1],-.03,.05)
        gr=np.maximum(gr,ce*fr*(np.exp(-(al/.011)**2)*.020+np.exp(-((al-.035)/.009)**2)*.010)); gr=np.maximum(gr,ce*(1-fr)*.012*np.exp(-(al/.06)**2)*np.abs(np.sin(al*150)))
    def linea(pts,w,k):
        nonlocal gr
        c=curve(pts,40); t=cKDTree(c[:,[0,2]]); m=(Y<.02)&(np.abs(pa)<.05); dd=np.full(F.shape,9.,np.float32); dd[m]=t.query(np.stack([X[m],Z[m]],-1))[0]; gr=np.maximum(gr,k*np.exp(-(dd/w)**2))
    linea([(-.50,0,-.22),(-.18,0,-.30),(-.03,0,-.62),(-.06,0,-.92)],.014,.024); linea([(-.50,0,-.20),(-.10,0,-.28),(.22,0,-.46),(.42,0,-.62)],.013,.020); linea([(.50,0,-.26),(.20,0,-.20),(-.08,0,-.10),(-.22,0,.0)],.013,.022); linea([(-.24,0,-1.02),(0,0,-1.04),(.24,0,-1.0)],.010,.016)
    F=F+gr+noise3(F.shape,.05/h,4)*.0022; v,f=iso(F,lo,h)
    dorso=ss(v[:,1],.02,.12); ve=np.zeros(len(v))
    for p in([(-.10,.2,-1.7),(-.16,.2,-1.0),(-.24,.2,-.45),(-.27,.2,-.02)],[(.12,.2,-1.7),(.06,.2,-1.0),(.14,.2,-.5),(.0,.2,-.05)],[(.06,.2,-1.0),(.24,.2,-.6),(.26,.2,-.05)]): ve=np.maximum(ve,np.exp(-(cKDTree(curve(p,50)[:,[0,2]]).query(v[:,[0,2]])[0]/.024)**2))
    v[:,1]+=.016*ve*dorso; ro=np.exp(-(cKDTree(np.array(pun)).query(v)[0]/.17)**2)[:,None]*.55; g_=samp(gr,v,lo,h); k=np.clip(g_/.02,0,1)[:,None]*.45
    col=PIEL*(1-ro)+ro*V(.72,.27,.20); col=col*(1-k)+k*V(.48,.17,.12); vv=(ve*dorso*.35)[:,None]; col=col*(1-vv)+vv*V(.30,.30,.42)
    mesh('m',v,f,mat('m',attr='Col',var=(5,.12),bump=((70,.32,'v'),(28,.18,'n'),(150,.18,'n')),rough=.45,coat=.08,sss=.25,sssr=(.10,.04,.022),rim=((1,.55,.4),.18,3),fog=fg),attrs={'Col':col})
    un=[]
    for p,a,r in nail:
        w,ff=ico(4); w=w.copy(); s=np.sign(w)*np.abs(w)**.75; ex=np.cross(a,(0,1,0)); ex/=np.linalg.norm(ex); ey=np.cross(ex,a); ey=ey if ey[1]>0 else -ey; q=s*V(r*.72,.03,r*1.0); q[:,1]+=-(q[:,0]**2)*3.6; un.append((p+q[:,:1]*ex+(q[:,1:2]+r*.93)*ey+q[:,2:]*a,ff))
    mesh('un',*join(un),mat('un',(.80,.46,.40),rough=.2,coat=.8,sss=.2,sssr=(.05,.02,.02),rim=((1,.8,.75),.25,3),fog=fg))
    luces(1.0,con=(.6,.75,1),bor=(1,.75,.6),c=(-.1,0,-.2))
    return (lambda t,u: None),{'palma':('una mano humana abierta, vista por la palma con sus líneas',orb(-.55,5.4,.3),(-.18,0,-.18),orb(.15,4.5,.0),(-.18,0,-.18),5.2,4.35,50,3),
        'dorso':('el dorso de la mano con sus venas y uñas',(2.0,4.4,.6),(-.18,0,-.18),(.8,4.5,.4),(-.18,0,-.18),4.75,4.45,50,3),
        'dedos':('las yemas de los dedos muy de cerca',(-1.3,-2.6,1.2),(-.1,-.1,.62),(-.4,-2.7,1.0),(-.05,-.1,.62),2.7,2.5,48,2.4),
        'unas':('las uñas de la mano muy de cerca',(1.2,2.5,1.3),(-.1,0,.62),(.4,2.6,1.2),(-.1,0,.62),2.7,2.6,48,2.4)}

def huella():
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

def erizada():
    reset(**R); world((.14,.16,.20),.5); g=np.random.default_rng(5); fg=((.14,.16,.19),5,12)
    n=560 if not Q else 340; x=np.linspace(-2.4,2.4,n); y=np.linspace(-2.2,5.2,int(n*1.55)); X,Y=np.meshgrid(x,y,indexing='ij'); s=x[1]-x[0]; Ny=len(y); cel=banda(X.shape,.055,s,2); B=.10*np.sin(X*.9)-.05*X**2+.05*noise3(X.shape,.7/s,1)-.014*np.exp(-(cel/.28)**2)+.004*noise3(X.shape,.02/s,3)
    ps=[]
    while len(ps)<150:
        q=V(g.uniform(-2.1,2.1),g.uniform(-1.9,4.9)); 
        if all(np.hypot(*(q-p))>.29 for p in ps): ps.append(q)
    ps=np.array(ps); D,_=cKDTree(ps).query(np.c_[X.ravel(),Y.ravel()]); D=D.reshape(X.shape); G_=np.exp(-(D/.105)**2); base=np.stack([X,Y,B],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(n-1),np.arange(Ny-1),indexing='ij'); rj=(np.exp(-(D/.12)**2)*.5).reshape(-1,1)
    so=mesh('p',base,np.stack([i*Ny+j,(i+1)*Ny+j,(i+1)*Ny+j+1,i*Ny+j+1],-1).reshape(-1,4),mat('p',attr='Col',var=(3,.12),bump=((38,.3,'v'),(90,.2,'n')),rough=.42,coat=.12,sss=.2,sssr=(.08,.035,.02),rim=((1,.6,.45),.2,3),fog=fg),attrs={'Col':PIEL*(1-rj)+rj*V(.70,.25,.18)})
    iz=np.clip(((ps[:,0]-x[0])/s).astype(int),0,n-1),np.clip(((ps[:,1]-y[0])/(y[1]-y[0])).astype(int),0,Ny-1); z0=B[iz]; Ls=g.uniform(.65,1.0,len(ps)); az=g.normal(.5,.25,len(ps)); q=np.linspace(0,1,14); seg=7; pel=[tube(np.c_[q,q*0,q],np.linspace(.013,.0022,14),seg) for _ in range(1)][0]; pf=join([(np.zeros((14*seg,3)),pel[1])]*len(ps))[1]; th=np.arange(seg)*2*np.pi/seg; rr=np.linspace(.014,.0022,14)
    def pelos(e):
        out=[]
        for p,z,L_,a in zip(ps,z0,Ls,az):
            an=(1-e)*1.25+e*.20; cu=(1-e)*.35+.12*e; f_=an+cu*q; d=np.c_[np.cumsum(np.sin(f_))*L_/14,np.cumsum(np.cos(f_))*L_/14]; c=np.c_[p[0]+d[:,0]*math.cos(a),p[1]+d[:,0]*math.sin(a),z-.03+.10*e+d[:,1]]
            out.append((c[:,None]+rr[:,None,None]*np.stack([np.cos(th),np.sin(th),0*th],-1)).reshape(-1,3))
        return np.concatenate(out)
    po=mesh('pe',pelos(0.),pf,mat('pe',(.10,.05,.028),rough=.4,coat=.3,rim=((1,.8,.6),.35,2.4),fog=fg)); luces(.62,cal=(1,.86,.74),con=(.7,.78,1),bor=(1,.7,.5),c=(0,.5,0)); area((-4,1,1.1),(0,.6,0),1.2,210,(1,.80,.62))
    def mover(t,u): e=float(ss(t%2.74,.15,.95)); w=base.copy(); w[:,2]+=(e*.115*G_).ravel(); setv(so,w); setv(po,pelos(e))
    return mover,{'erizar':('la piel de gallina: los poros se levantan y los pelos se ponen de punta',(-1.5,-3.6,1.7),(0,.5,.12),(-.6,-3.2,1.3),(0,.6,.15),4.2,3.8,42,2.2),
        'ras':('los pelos erizándose, vistos a ras de la piel',(-1.7,-2.5,.75),(.1,.7,.3),(-1.1,-2.4,.7),(.15,.8,.3),3.3,3.2,40,2.0)}

def boca():
    reset(**R); world((.10,.05,.05),.7); g=np.random.default_rng(2); fg=((.06,.010,.012),4.2,8)
    h=.021 if not Q else .034; lo=V(-1.6,-1.2,-1.75); P=grid(lo,V(1.6,2.6,1.75),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    # labios y paladar: un hueco dentro de un bloque
    ab=np.sqrt((X/1.13)**2+(np.where(Z>0,Z/.92,Z/.98))**2)-1; arco=.42*X**2; hueco=ab*.9+.10*np.clip(Y,0,3)*.0; prof=Y-2.1; cav=smin(np.maximum(ab*.95-.10*ss(Y,.0,.5),prof),ball(P,(0,2.0,-.15),(.55,.8,.62)),.1)
    lab=np.sqrt(((np.abs(ab)*.95-.04))**2+((Y+.42-arco)*.95)**2)-.205-.05*np.exp(-((Z+.98)/.35)**2)-.03*np.exp(-((np.abs(X)-.28)/.2)**2)*(Z>0); lab=lab+.010*np.abs(np.sin(np.arctan2(Z,X)*46+3*np.sin(X*7)))*1.0
    cara=np.maximum(-(Y+.34-arco),-cav); cara=smin(cara,lab,.07); cara=cara+noise3(X.shape,.08/h,2)*.004; v,f=iso(cara,lo,h); L_=ss(.06-samp(lab,v,lo,h),0,.05)[:,None]; de=ss(v[:,1]-.42*v[:,0]**2,-.24,-.05)[:,None]; col=PIEL*(1-L_)+L_*V(.62,.17,.15); col=col*(1-de)+de*V(.48,.085,.075)
    mesh('la',v,f,mat('la',attr='Col',var=(4,.15),bump=((45,.25,'v'),(90,.15,'n')),rough=.34,coat=.45,sss=.12,sssr=(.08,.03,.02),rim=((1,.5,.45),.18,3),fog=fg),attrs={'Col':col})
    T_=None;E_=None
    for sg in(1,-1):
        es=[(.115,.0),(.105,1),(.115,2),(.125,3),(.13,4),(.16,5),(.165,6)]; x_=0; an=0.
        pos=[]; s_=0
        for w_,k in es: s_+=w_; pos.append((s_,w_,k)); s_+=w_
        t=np.linspace(0,1.62,400); cx=.80*np.sin(np.clip(t,0,1.57)); cy=1.25*(1-np.cos(np.clip(t,0,1.57)))-.16; dl=np.r_[0,np.cumsum(np.hypot(np.diff(cx),np.diff(cy)))]
        for lado in(-1,1):
            for s0,w_,k in pos:
                w=w_*(1 if sg>0 else .88); t0=np.interp(max(.05,s0*(1 if sg>0 else .93)-.012),dl,t); x0,y0=.80*(1 if sg>0 else .95)*math.sin(t0)*lado,1.25*(1-math.cos(t0))-(.16 if sg>0 else .08); tx=V(math.cos(t0)*.8*lado,1.25*math.sin(t0)); tx/=np.linalg.norm(tx); al=.205 if k<3 else .17; zc=sg*(.62-(.05 if k==2 else 0)-.02*k*(k>3)); q=P-np.asarray((x0,y0,zc),np.float32); lx=q[...,0]*tx[0]+q[...,1]*tx[1]; ly=-q[...,0]*tx[1]+q[...,1]*tx[0]; lz=q[...,2]*-sg; M_=np.abs(q).max(-1)<.55
                if not M_.any(): continue
                gz=lz[M_]; an_=w*.93*(1-.16*ss(-gz,.0,.3))*(1-(.35*ss(gz,.08,.26) if k==2 else 0)); gr=.085*(1-.42*ss(gz,-.05,.25)) if k<3 else .135+.02*(k>4); a_=np.abs(lx[M_])-an_+.055; b_=np.abs(ly[M_])-gr+.05; c_=np.abs(gz)-al+.05; d=np.sqrt(np.maximum(a_,0)**2+np.maximum(b_,0)**2+np.maximum(c_,0)**2)+np.minimum(np.maximum(np.maximum(a_,b_),c_),0)-.05
                if k>2: d=d+.030*ss(gz,al-.09,al)*(np.exp(-(lx[M_]/.03)**2)+np.exp(-(ly[M_]/.03)**2))*.9
                if T_ is None: T_=np.full(X.shape,3.,np.float32); E_=T_.copy()
                T_[M_]=np.minimum(T_[M_],d); r_=np.sqrt(lx[M_]**2*.75+ly[M_]**2*.9+((gz+al+.02)*1.05)**2)-.165-.02*(k>2); E_[M_]=smin(E_[M_],r_,.07)
    mesh('di',*iso(T_,lo,h),mat('di',(.86,.80,.68),var=(3,.08),bump=((9,.06,'n'),),rough=.16,coat=.8,sss=.25,sssr=(.05,.045,.035),rim=((1,.95,.85),.15,3),fog=fg)); E_=E_+noise3(X.shape,.05/h,5)*.004; mesh('en',*iso(np.maximum(E_,-(T_+.004)),lo,h),mat('en',(.70,.20,.19),bump=((40,.25,'v'),),rough=.25,coat=.8,sss=.15,sssr=(.05,.02,.02),rim=((1,.5,.5),.2,3),fog=fg))
    # lengua con papilas
    n=(200,300) if not Q else (120,180); u_=np.linspace(-1,1,n[0]); w_=np.linspace(0,1,n[1]); U,W=np.meshgrid(u_,w_,indexing='ij'); an=.56*np.sqrt(np.clip(1-(1-np.clip(W/.28,0,1))**2,0,1))*(1+.12*W); tx=U*an; ty=-.12+W*2.2; top=-.40+.30*np.sin(np.clip(W*1.25,0,1.6))-.20*np.abs(U)**3-.055*np.exp(-(U/.09)**2)*ss(W,.05,.3); 
    sup=np.stack([tx,ty,top],-1); inf=np.stack([tx*.96,ty+.03,top-.26*np.sqrt(np.clip(1-np.abs(U)**4,0,1))*np.clip(W/.12,0,1)**.5],-1)[:,::-1]; an_=np.concatenate([sup,inf],1); m=an_.shape[1]; i,j=np.meshgrid(np.arange(n[0]-1),np.arange(m-1),indexing='ij'); lv=an_.reshape(-1,3)
    ml=mat('le',(.66,.20,.18),var=(3,.2),bump=((34,.45,'v'),(70,.2,'n')),rough=.30,coat=.7,sss=.15,sssr=(.06,.02,.02),rim=((1,.5,.45),.25,2.6),fog=fg); lo_=mesh('le',lv,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1],-1).reshape(-1,4),ml)
    np_=2600 if not Q else 1300; a=g.uniform(-.93,.93,np_); b=g.uniform(.02,.8,np_); fi=np.clip(((a+1)/2*(n[0]-1)).astype(int),0,n[0]-1),np.clip((b*(n[1]-1)).astype(int),0,n[1]-1); pp=sup[fi]; gd=g.random(np_)<.07; rp=np.where(gd,g.uniform(.020,.027,np_),g.uniform(.009,.014,np_))
    pq=np.c_[pp,rp]; g1=bolas('p1',pq[~gd],mat('p1',(.74,.36,.33),rough=.35,coat=.6,rim=((1,.6,.55),.3,2.4),fog=fg),2); g2=bolas('p2',pq[gd],mat('p2',(.80,.16,.15),rough=.25,coat=.8,rim=((1,.4,.4),.3,2.4),fog=fg),3); base=[(o,np.array([w.co[:] for w in o.data.vertices])) for o in(lo_,g1,g2)]
    uv=cadena(grid(V(-.3,1.5,-.1),V(.3,2.1,.9),.02),[(0,1.85,.85),(0,1.80,.45),(0,1.76,.15)],[.13,.09,.10],8); mesh('uv',*iso(uv,V(-.3,1.5,-.1),.02),mat('uv',(.62,.14,.13),rough=.25,coat=.8,rim=((1,.4,.4),.3,2.5)))
    mesh('fo',[(-1.5,2.35,-1.7),(1.5,2.35,-1.7),(1.5,2.35,1.7),(-1.5,2.35,1.7)],[(0,1,2,3)],mat('fo',(.10,.008,.010),rough=.8,fog=fg),False)
    area((-1.5,-3.4,1.9),(0,.2,-.1),1.4,190,(1,.94,.88)); area((1.9,-3.0,-.4),(0,.2,0),1.4,90,(.8,.88,1)); area((0,-1.6,.15),(0,1,-.2),.5,22,(1,.85,.8)); area((0,-3,-2.6),(0,0,0),1.4,40,(1,.7,.6))
    def mover(t,u):
        for o,b_ in base:
            w=b_.copy(); k=(1-ss(b_[:,1],-.1,1.4)); w[:,2]+=k*.075*np.sin(t*2.4); w[:,0]+=k*.03*np.sin(t*1.7); setv(o,w)
    return mover,{'abierta':('una boca abierta: labios, dientes, lengua y garganta',orb(-.28,4.9,.2),(0,0,-.02),orb(.1,4.0,.08),(0,.1,-.02),4.7,3.8,50,4),
        'lengua':('la lengua muy de cerca, con las papilas del gusto',(-.35,-1.9,.42),(0,.55,-.22),(.05,-1.55,.32),(0,.65,-.22),2.0,1.75,42,2.4),
        'dientes':('los dientes muy de cerca, en la encía',(-1.0,-2.3,-.05),(-.1,-.1,.55),(-.2,-2.2,.0),(.05,-.1,.55),2.3,2.2,48,2.6)}

def esofago():
    reset(**R); world((.10,.03,.028),.8); fg=((.13,.022,.018),4.5,13); g=np.random.default_rng(6)
    n,m=460,300; y=np.linspace(-4.5,11,n); A=np.arange(m)*2*np.pi/m; Y,T=np.meshgrid(y,A,indexing='ij'); nz=noise3((n,m),(18,4),1); n2=noise3((n,m),(3,3),2); pl=np.abs(np.sin(T*4.5+.35*nz+.25*np.sin(Y*.7))); r0=1.45-.34*(1-pl)**1.5+.025*n2+.05*np.sin(Y*5.2)*.5
    i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); q=(j+1)%m; k=ss(pl,.1,.8).reshape(-1,1)
    def tubo(t):
        yb=.6+((t*2.1+1.2)%9.0); on=.46*np.exp(-((Y-(yb-1.45))/.62)**2)-.13*np.exp(-((Y-yb)/.75)**2); r=np.maximum(r0*(1-1.55*np.clip(on,0,.5))-np.minimum(on,0),.16); return np.stack([r*np.cos(T),Y,r*np.sin(T)*1.05],-1).reshape(-1,3),yb
    v,_=tubo(0); pa=mesh('pa',v,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+q,i*m+q],-1).reshape(-1,4)[:, ::-1],mat('pa',attr='Col',var=(3,.2),bump=((8,.4,'v'),(34,.25,'n')),rough=.27,coat=.85,rim=((1,.45,.35),.3,2.4),fog=fg),attrs={'Col':V(.80,.32,.27)*(1-k)+k*V(.56,.12,.10)})
    w,f=ico(5); w=w*(1+.10*np.sin(w@V(4,3,5))+.07*np.sin(w@V(-9,8,6))+.03*np.sin(w@V(19,-15,12)))[:,None]*V(.92,1.05,.88); bo=mesh('bo',w,f,mat('bo',(.80,.54,.24),var=(3,.35),bump=((7,.7,'n'),(24,.45,'n')),rough=.38,coat=.6,rim=((1,.8,.5),.35,2.4),fog=fg))
    sa=mat('sa',(.80,.62,.58),rough=.06,coat=1,rim=((1,.9,.85),.8,2),fog=fg); b0=mesh('sa',*ico(3),sa); b0.location=(0,0,-999); G=[(inst(b0.data,(0,0,0),sc=float(g.uniform(.02,.055))),g.uniform(-3,8),g.uniform(0,6.28)) for _ in range(110)]
    area((-.7,-2.7,.75),(0,2,0),1.0,85,(1,.90,.80)); area((.5,1.4,.85),(0,3,-.4),.6,70,(1,.65,.45)); area((-.3,5.2,.8),(0,4,-.4),.6,90,(1,.75,.5))
    def mover(t,u):
        v,yb=tubo(t); setv(pa,v); bo.location=(.03*math.sin(t*3),yb,-.04+.03*math.sin(t*4)); bo.rotation_euler=(-t*1.1,.2*math.sin(t*2),.15*math.sin(t*1.5)); bo.scale=(.98,)*3
        for o,y_,a in G: o.location=(1.13*math.cos(a),y_+.06*math.sin(t*2+a),1.17*math.sin(a))
    return mover,{'bocado':('dentro del esófago: un anillo de músculo se cierra detrás del bocado y lo empuja',(-.2,-3.2,.15),(0,2.2,-.03),(.15,-1.9,.12),(0,3.2,-.03),4.6,5.0,26,2.0),
        'cerca':('el bocado muy de cerca, empujado por las paredes del esófago',(-.35,-1.2,.35),(0,2.0,-.05),(.1,-.5,.3),(0,3.4,-.05),2.7,3.0,34,2.0)}

TODAS=dict(cuerpo=cuerpo,mano=mano,huella=huella,erizada=erizada,boca=boca,esofago=esofago)
