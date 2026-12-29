from lib import *
import lib


def construir():
    reset(**R); world((.25,.28,.33),.45); fg=((.13,.15,.18),7,15); g=np.random.default_rng(6)
    h=.02 if not Q else .034; lo=V(-1.5,-.95,-2.3); P=grid(lo,V(1.5,1.0,.25),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    n2=noise3(X.shape,.09/h,1); sup=.05*np.sin(X*3+1)+.012*n2; cel=banda(X.shape,.05,h,3); alto=sup-.03*np.exp(-(cel/.3)**2)
    F=np.maximum(np.maximum(Z-alto,-(Y+.75)),np.maximum(np.abs(X)-1.4,np.maximum(Y-.9,-(Z+1.35+.05*n2)))); F=F+.004*n2
    v,f=iso(F,lo,h); lim=-.20+.055*np.sin(v[:,0]*16)+.02*np.sin(v[:,0]*37); a=ss(v[:,2],lim-.012,lim+.012)[:,None]; b=ss(v[:,2],-.075,-.055)[:,None]
    col=V(.78,.30,.24)*(1-a)+a*V(.62,.22,.15); col=col*(1-b)+b*V(.74,.44,.32); mesh('p',v,f,mat('p',attr='Col',var=(6,.2),bump=((26,.35,'n'),(70,.25,'v')),rough=.42,coat=.2,sss=.15,sssr=(.1,.04,.03),rim=((1,.6,.45),.25,2.6),fog=fg),attrs={'Col':col})
    gr=[]
    while len(gr)<330: 
        q=V(g.uniform(-1.35,1.35),g.uniform(-.68,.5),g.uniform(-2.9,-1.4)); r=g.uniform(.12,.21)
        if all(np.linalg.norm(q-V(*p[:3]))>.62*(r+p[3]) for p in gr[-330:]) or g.random()<.004: gr.append((*q,r))
        
    bolas('gr',gr,mat('gr',(.95,.46,.05),var=(3,.15),bump=((9,.25,'n'),),rough=.28,coat=.6,sss=.1,sssr=(.1,.06,.02),rim=((1,.85,.45),.5,2.4),fog=fg),4)
    pe=[];fo=[];bu=[]
    for x,y,s in((-.92,-.74,1),(-.05,-.74,.9),(.80,-.74,1.05),(-.5,-.2,1),(.4,-.3,.9),(1.15,-.1,1),(-1.1,.2,1),(.0,.35,1),(.75,.4,1),(-.55,.6,1)):
        z=np.linspace(-1.12*s,.95+.2*s,46); c=np.c_[x+.16*(z+1.12)+.07*z*np.abs(z),np.full(46,y)+.0*z,z]; pe.append(tube(c,np.r_[np.full(30,.036),np.linspace(.036,.005,16)],12)); m=z<-.01
        if y<-.7: fo.append(tube(c[m],.075+.012*np.sin(np.arange(m.sum())*.9),14)); bu.append((c[0][0]-.01,y,c[0][2]-.01,.135))
    mesh('pe',*join(pe),mat('pe',(.055,.028,.016),bump=((60,.3,'n'),),rough=.35,coat=.4,rim=((1,.8,.6),.15,2.5),fog=fg)); mesh('fo',*join(fo),mat('fo',(.80,.40,.34),bump=((22,.4,'n'),),rough=.35,coat=.4,rim=((1,.6,.5),.4,2.4),fog=fg)); bolas('bu',bu,mat('bu',(.66,.22,.26),bump=((12,.4,'n'),),rough=.35,coat=.4,rim=((1,.5,.5),.4,2.4),fog=fg),4)
    def ov(x,z,k): 
        s=np.linspace(0,1,240); a=s*2*np.pi*6; c=np.c_[x+.17*np.cos(a)*(.6+.4*np.sin(s*23)),-.80+.05*np.sin(a*1.7),z+.15*np.sin(a*1.13)*(.6+.4*np.cos(s*17))]; t=np.linspace(0,1,50); d=np.c_[x+.05*np.sin(t*22)*(1-t*.5)+c[-1][0]*0,np.full(50,-.77),z+.1+(-.02-z-.1)*t]; return [tube(c,.036,10),tube(d,.028,10)]
    mesh('su',*join(ov(.42,-1.0,0)+ov(-.48,-1.05,1)),mat('su',(.55,.35,.72),rough=.3,coat=.6,rim=((.85,.65,1),.5,2.3),fog=fg))
    rj=[];az=[]
    for lst,zz,dy in((rj,-1.24,-.80),(az,-1.31,-.78)):
        x=np.linspace(-1.4,1.4,90); lst.append(tube(np.c_[x,np.full(90,dy),zz+.03*np.sin(x*5+zz*9)],.04,12))
        for k in range(9):
            x0=-1.25+k*.31+(.08 if lst is az else 0); t=np.linspace(0,1,40); H=g.uniform(.72,.95); lst.append(tube(np.c_[x0+.09*np.sin(t*6+k)*t,np.full(40,dy+.01),zz+H*t],np.linspace(.024,.009,40),8))
    mesh('rj',*join(rj),mat('rj',(.62,.015,.015),rough=.28,coat=.7,rim=((1,.2,.1),.4,2.4),fog=fg)); mesh('az',*join(az),mat('az',(.09,.12,.48),rough=.28,coat=.7,rim=((.4,.5,1),.4,2.4),fog=fg))
    luces(1.15,con=(.7,.8,1),bor=(1,.75,.55),c=(0,0,-.7))
    def mover(t,u): pass
    return mover,{'corte':('la piel cortada en capas: pelos con su raíz, vasos, glándulas de sudor y grasa',orb(-.45,6.2,1.7),(0,-.2,-.75),orb(.15,5.5,1.2),(0,-.2,-.78),5.7,4.95,50,3),
        'raiz':('la raíz de un pelo dentro de la piel, muy de cerca',(-.9,-3.2,-.3),(-.55,-.75,-.75),(-.3,-3.0,-.5),(-.45,-.75,-.8),2.5,2.25,46,2.4),
        'arriba':('la superficie de la piel con los pelos saliendo, a ras',(-1.7,-2.3,.75),(.1,0,.12),(-1.0,-2.5,.6),(.1,0,.12),2.3,2.25,42,2.2)}
