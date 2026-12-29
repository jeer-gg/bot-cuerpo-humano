from lib import *
import lib


def construir():
    reset(**R); world((.012,.012,.035),1); fg=((.014,.014,.045),6,15)
    h=.02 if not Q else .032; lo=V(-1.3,-1.65,-1.7); P=grid(lo,V(1.3,1.65,1.45),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=ball(P,(0,0,.22),(1.02,1.42,.98)); F=-smin(-F,Z+.32,.18)
    for s in(-1,1): F=smin(F,ball(P,(.62*s,-.28,-.30),(.42,.80,.34)),.09)
    F=F+.30*np.exp(-(X/.035)**2)*ss(Z,-.35,.0)
    n=banda(F.shape,.074,h,5); sur=np.exp(-(n/.24)**2); F=F+.115*sur+.006*banda(F.shape,.03,h,2)
    cb=np.maximum(ball(P,(.36,.92,-.58),(.50,.46,.38)),-9); cb=smin(cb,ball(P,(-.36,.92,-.58),(.50,.46,.38)),.05); cb=cb+.024*np.abs(np.sin(Z*34+Y*9))
    st=cadena(P,[(0,.45,-.2),(0,.55,-.75),(0,.72,-1.25),(0,.8,-1.9)],[.24,.27,.17,.15],12)
    G=np.minimum(F,smin(cb,st,.04)); v,f=iso(G,lo,h); a=samp(sur,v,lo,h)*(samp(F,v,lo,h)<samp(np.minimum(cb,st),v,lo,h))
    ve=np.exp(-(samp(banda(F.shape,.11,h,11),v,lo,h)/.07)**2)*(1-a)*.75; ve2=np.exp(-(samp(banda(F.shape,.15,h,21),v,lo,h)/.045)**2)*(1-a)*.6
    a=ss(a,.12,.75); col=V(.66,.25,.20)*(1-a[:,None])+a[:,None]*V(.16,.014,.014); col=col*(1-ve[:,None])+ve[:,None]*V(.52,.03,.03); col=col*(1-ve2[:,None])+ve2[:,None]*V(.22,.07,.20)
    def act(N,L,co):
        t=N.new('ShaderNodeValue'); t.name='T'; z=N.new('ShaderNodeTexNoise'); z.noise_dimensions='4D'; z.inputs['Scale'].default_value=2.3; z.inputs['Detail'].default_value=1; L.new(co,z.inputs['Vector']); L.new(t.outputs[0],z.inputs['W'])
        r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=.60; r.inputs[2].default_value=.76; r.inputs[4].default_value=1.5; L.new(z.outputs[0],r.inputs[0]); return r.outputs[0],(1,.22,.02)
    M=mat('c',attr='Col',var=(5,.15),bump=((40,.14,'n'),(90,.08,'n')),rough=.42,coat=.3,rim=((1,.35,.28),.3,2.6),fog=fg,emit=act); mesh('c',v,f,M,attrs={'Col':col})
    luces(1.05,con=(.35,.55,1)); D=dust(80,(-3,-3,-3),(3,4,3),.009,(.6,.75,1),1.6)
    def mover(t,u): M.node_tree.nodes['T'].outputs[0].default_value=1+t*.55; drift(D,t)
    return mover,{'lado':('el cerebro completo visto de lado, con zonas que se encienden',orb(-1.25,7.6,.8),(0,.1,-.12),orb(-.75,6.3,.7),(0,0,-.08),6.5,5.0,50,2),
        'cerca':('los pliegues del cerebro muy de cerca, con sus vasos',(-2.6,-1.6,1.1),(-.3,-.2,.5),(-2.0,-2.0,1.5),(-.2,-.25,.6),1.95,1.75,50,2),
        'frente':('el cerebro visto de frente y desde arriba, con sus dos mitades',(-.9,-3.9,3.0),(0,-.1,.15),(.4,-3.8,3.1),(0,-.1,.15),3.7,3.7,48,2),
        'base':('la parte de atrás del cerebro, con el cerebelo y el tronco que baja a la médula',(-3.9,3.9,-1.0),(0,.35,-.35),(-3.1,4.5,-.9),(0,.4,-.4),4.4,4.5,50,2)}
