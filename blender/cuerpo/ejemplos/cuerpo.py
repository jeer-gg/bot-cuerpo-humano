from lib import *
import lib


def construir():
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
