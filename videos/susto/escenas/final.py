from lib import *
from humano import *
# Remate: ella recupera el aliento, mira el pedazo de goma en su mano y sonríe
def construir():
    reset(**R); world((.075,.045,.035),.8); h=Humano(genero=.05,edad=.12,tono='trigueno',pelo='largo',ropa=(.62,.36,.05),centro='head',escala=6,iris=(.13,.06,.02))
    mesh('pared',[(-14,7,-8),(14,7,-8),(14,7,12),(-14,7,12)],[(0,1,2,3)],mat('pared',(.16,.10,.085),var=(.3,.3),rough=.9),False)
    for x,z,r,c in((-3.6,2.6,.42,(1,.62,.25)),(-2.4,3.6,.20,(1,.7,.35)),(3.4,3.1,.30,(1,.55,.22)),(2.9,-1.9,.24,(.35,.6,1)),(-3.3,-1.0,.22,(1,.4,.25)),(4.0,.6,.2,(1,.7,.4))):
        v,f=ico(3); mesh('luz',v*r+[x,6,z],f,mat('luz',c,emit=lambda N,L,co,c=c:(3.2,c)))
    area((-3.5,-4.5,4),(0,0,.4),2.4,430,(1,.86,.70)); area((4,2.5,3),(0,0,.4),1.4,430,(.45,.65,1)); area((2,-5,-1),(0,0,0),3,90,(1,.75,.6))
    n=90; X,Z=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n),indexing='ij'); rr=np.hypot(X,Z); an=np.arctan2(Z,X); bo=.72+.16*np.sin(an*3+1)+.09*np.sin(an*7)+.05*np.sin(an*13); s=np.minimum(1,bo/np.maximum(rr,1e-6)); X2,Z2=X*s,Z*s
    i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing='ij'); fa=np.stack([i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1],-1).reshape(-1,4); base=np.stack([X2*.55,.16*np.sin(X2*3+1)*np.cos(Z2*2.4)+.10*np.abs(X2)**2,Z2*.62-.42],-1).reshape(-1,3)
    go=mesh('goma',base,fa,mat('goma',(.60,.008,.012),rough=.14,coat=1,sss=.1,sssr=(.3,.02,.02),rim=((1,.12,.08),.5,2))); k=go.modifiers.new('g','SOLIDIFY'); k.thickness=.018
    B={'upperarm01.L':(-34,40,0),'upperarm01.R':(-10,-38,0),'lowerarm01.L':(-104,0,-26),'lowerarm01.R':(-12,0,0),**{f'finger{d}-{q}.L':(-16*q,0,0) for d in(2,3,4,5) for q in(1,2)},'finger1-2.L':(0,0,22)}
    def mover(t,u,toma):
        r=math.sin(t*5.5)*math.exp(-t*.5); q=ss(u,.25,.55); s_=ss(u,.55,.78); pa=math.exp(-((u-.50)/.035)**2)
        h.poner({**B,'neck01':(4+4*q,0,-5*q),'head':(5*q-4*s_,0,-9*q+7*s_),'spine02':(-1.5*r,0,0)},{'susto':.35*(1-q),'boca_abierta':.18*(1-s_),'sonrisa':1.0*s_,'duda':.35*q*(1-s_),'cerrar_ojos':pa},mirada=tuple(h.punto('finger2-3.L',True)) if .22<u<.62 and hasattr(h,'R') else (.3,-9,.6),mover=(0,0,.004*r))
        p=(h.punto('finger1-3.L',True)+h.punto('finger2-3.L',True))/2; go.location=tuple(p); go.rotation_euler=(.12*math.sin(t*3),.10*math.sin(t*2.3),.35)
    return mover,{'t1':vista((.5,-6.2,.45),(.25,-.2,-.15),(.35,-5.3,.45),(.22,-.2,-.02),lente=46,f=2.4)}
