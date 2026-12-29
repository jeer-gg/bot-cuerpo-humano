from lib import *
import lib


def construir():
    reset(**R); world((.012,.014,.05),1); fg=((.016,.018,.07),5.5,14); g=np.random.default_rng(3)
    h=.022 if not Q else .035; lo=V(-1.5,-1.4,-2.5); P=grid(lo,V(1.5,1.4,2.7),h); nz=noise3(P.shape[:3],.09/h,2)*.014
    b=smin(ball(P,(0,0,.86),(1.06,.95,.62)),cadena(P,[(0,.1,1.2),(.05,.15,1.9),(-.05,.2,3)],[.32,.27,.3],8),.35)+nz
    cas=np.maximum(np.abs(b+.045)-.045,-(P[...,1]+.30+.05*np.sin(P[...,0]*7+P[...,2]*5)))
    e=smin(ball(P,(0,.05,-1.42),(1.2,1.0,.60)),cadena(P,[(0,.05,-1.6),(.1,.1,-2.2),(0,.1,-3)],[.6,.4,.42],8),.3)+nz
    mb=mat('b',(.16,.22,.62),var=(4,.3),bump=((26,.35,'v'),(60,.2,'n')),rough=.38,coat=.3,rim=((.4,.6,1),.8,2.2),fog=fg)
    me_=mat('e',(.10,.38,.46),var=(4,.3),bump=((26,.35,'v'),(60,.2,'n')),rough=.38,coat=.3,rim=((.3,.95,1),.75,2.3),fog=fg)
    mesh('b',*iso(cas,lo,h),mb); mesh('e',*iso(e,lo,h),me_)
    mv=mat('ve',(.92,.44,.08),bump=((22,.4,'v'),),rough=.3,coat=.6,rim=((1,.7,.3),.6,2.3),fog=fg); iv,ff=ico(4); vb=mesh('vb',iv,ff,mv); vb.location=(0,0,-999); ves=[]
    while len(ves)<34:
        q=V(g.uniform(-.85,.85),g.uniform(-.28,.55),g.uniform(.42,1.25))
        if ((q-V(0,0,.86))/V(.92,.8,.50)).dot((q-V(0,0,.86))/V(.92,.8,.50))<.85 and all(np.linalg.norm(q-p)>.235 for p in ves): ves.append(q)
    vo=[inst(vb.data,q,sc=float(g.uniform(.095,.12))) for q in ves]; baja=[k for k,q in enumerate(ves) if q[2]<.66][:7]
    mr=mat('re',(.75,.16,.42),bump=((20,.3,'n'),),rough=.35,coat=.4,rim=((1,.45,.7),.7,2.2),fog=fg); prs=[]
    for x in np.arange(-.9,.95,.235):
        for y in np.arange(-.75,.6,.27):
            x_,y_=x+g.normal(0,.03),y+g.normal(0,.03); rr=1-(x_/1.2)**2-((y_-.05)/1)**2
            if rr>.12:
                z=-1.42+.60*math.sqrt(rr); 
                for s in(-1,1): prs.append(tube(np.array([(x_+s*.035,y_,z-.06),(x_+s*.042,y_,z+.05),(x_+s*.06,y_,z+.13),(x_+s*.062,y_,z+.15)]),np.array([.034,.04,.042,.012]),10))
    mesh('re',*join(prs),mr)
    mn=mat('ne',(1,.75,.25),emit=lambda N,L,c:(3.2,(1,.62,.15))); nb=mesh('nb',*ico(3),mn); nb.location=(0,0,-999); nt=[(inst(nb.data,(0,0,0),sc=float(g.uniform(.02,.032))),g.uniform(-.72,.72),g.uniform(-.65,.4),g.uniform(0,1),g.uniform(.45,.75)) for _ in range(120)]
    luces(1.05,cal=(.95,.95,1),con=(.4,.55,1),bor=(1,.35,.6))
    def mover(t,u):
        for k,o in enumerate(vo):
            q=ves[k]; w=V(math.sin(t*2+k),math.cos(t*1.7+k*2),math.sin(t*1.3+k*3))*.018; d=0
            if k in baja: d=min(1,((t*.55+baja.index(k)*.14)%1)*1.2)*(q[2]-.36)
            o.location=q+w-V(0,0,d)
        for o,x,y,f,vel in nt:
            s=(f+t*vel)%1; o.location=(x+.07*math.sin(s*9+f*20),y+.06*math.cos(s*8+f*30),.24-s*1.02+.35*(x*x)*.3)
    return mover,{'completa':('la conexión entre dos neuronas: bolsitas naranjas sueltan mensajeros que cruzan el espacio',orb(-.35,6.4,.5),(0,0,-.12),orb(.15,5.4,.2),(0,0,-.2),5.6,4.75,50,2),
        'espacio':('los mensajeros químicos cayendo sobre los receptores de la otra neurona, muy cerca',(-1.0,-2.9,-.2),(0,-.1,-.45),(.3,-2.8,-.3),(.05,-.1,-.5),2.5,2.4,45,2),
        'bolsitas':('las bolsitas llenas de mensajeros dentro de la punta de la neurona',(.9,-2.7,1.3),(0,-.1,.82),(.1,-2.5,1.0),(0,-.1,.78),2.6,2.25,46,2)}
