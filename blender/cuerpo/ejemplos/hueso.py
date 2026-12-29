from lib import *
import lib


def construir():
    reset(**R); world((.05,.02,.02),.9); fg=((.07,.022,.02),6,13); g=np.random.default_rng(8)
    h=.019 if not Q else .032; lo=V(-1.3,-1.3,-1.9); P=grid(lo,V(1.3,1.3,1.35),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; r=np.hypot(X,Y)*(1+.05*np.cos(3*np.arctan2(Y,X))); nz=noise3(X.shape,.12/h,3)*.016
    n=banda(X.shape,.075,h,4); tr=(np.abs(n)-.42)*.055; tr=np.maximum(tr,r-.90); sh=np.abs(r+nz-1.0)-.125; F=smin(tr,sh,.03); F=np.maximum(F,Z-1.2)
    F=np.maximum(F,-np.maximum(Y+.28+.04*np.sin(X*6),-(Z+1.0+.12*np.sin(X*5+1))))
    v,f=iso(F,lo,h); w=ss(np.hypot(v[:,0],v[:,1]),.80,.92)[:,None]; mesh('h',v,f,mat('h',attr='Col',var=(5,.2),bump=((30,.3,'n'),(80,.2,'n')),rough=.45,coat=.2,sss=.15,sssr=(.12,.06,.04),rim=((1,.75,.55),.35,2.5),fog=fg),attrs={'Col':V(.80,.50,.36)*(1-w)+w*V(.84,.74,.58)})
    k=np.argwhere((np.abs(n)>1.15)&(r<.80)&(Y>-.22)&(Y<.25)&(Z<1.12)&(Z>-1.0)); k=k[g.permutation(len(k))[:1500]]; q=k*h+lo; sel=[]; T=None
    for x in q:
        if len(sel)<520 and (not sel or np.min(np.linalg.norm(np.array(sel)-x,axis=1))>.085): sel.append(x)
    sel=np.array(sel); ti=g.random(len(sel)); rad=g.uniform(.04,.062,len(sel))
    bolas('ro',np.c_[sel,rad][ti<.72],mat('ro',(.60,.02,.015),bump=((18,.3,'n'),),rough=.3,coat=.6,rim=((1,.2,.1),.5,2.3),fog=fg)); bolas('bl',np.c_[sel,rad*1.15][(ti>=.72)&(ti<.88)],mat('bl',(.80,.70,.72),bump=((24,.6,'n'),),rough=.4,coat=.3,rim=((1,.9,.9),.5,2.3),fog=fg)); bolas('am',np.c_[sel,rad*1.1][ti>=.88],mat('am',(.90,.58,.10),rough=.3,coat=.6,rim=((1,.8,.3),.5,2.3),fog=fg))
    vs=[]
    for s,c in((0,1),(1,2),(2,1)):
        a=-1.1+.9*s; z=np.linspace(-1.9,-.95,30); vs.append(tube(np.c_[1.15*np.sin(a+.12*np.sin(z*5)),-1.15*np.cos(a+.12*np.sin(z*5)),z],np.linspace(.045,.02,30),10))
    mesh('vs',*join(vs),mat('vs',(.5,.02,.02),rough=.3,coat=.6,rim=((1,.2,.1),.4,2.4),fog=fg))
    luces(1.05,con=(.55,.65,1),bor=(1,.35,.2)); D=dust(60,(-3,-3,-3),(3,3,3),.008,(1,.7,.5),1.2)
    def mover(t,u): drift(D,t)
    return mover,{'corte':('un hueso abierto: por fuera es duro y por dentro parece una esponja con médula roja',orb(-.45,7.0,2.0),(0,0,-.2),orb(.2,5.8,1.6),(0,0,-.15),6.4,5.2,50,2.4),
        'medula':('la médula del hueso, donde se fabrican las células de la sangre, muy de cerca',(-.6,-2.5,.5),(0,-.2,.2),(.3,-2.0,.2),(.1,-.2,.05),2.15,1.65,46,2)}
