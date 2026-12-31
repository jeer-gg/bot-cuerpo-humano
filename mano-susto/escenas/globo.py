from lib import *
from humano import *
# Sala cálida: una mujer distraída junto a un globo rojo que revienta. t1 = estallido, t2 = la cara del susto
BUM=.30
def construir():
    reset(**R); world((.075,.045,.035),.8)
    h=Humano(genero=.05,edad=.12,tono='trigueno',pelo='largo',ropa=(.62,.36,.05),centro='head',escala=6,iris=(.13,.06,.02))
    # pared, lámpara y luces desenfocadas
    mesh('pared',[(-14,7,-8),(14,7,-8),(14,7,12),(-14,7,12)],[(0,1,2,3)],mat('pared',(.16,.10,.085),var=(.3,.3),rough=.9),False)
    for x,z,r,c in((-3.6,2.6,.42,(1,.62,.25)),(-2.4,3.6,.20,(1,.7,.35)),(3.4,3.1,.30,(1,.55,.22)),(2.5,-1.9,.24,(.35,.6,1)),(-3.3,-1.0,.22,(1,.4,.25)),(4.0,.6,.2,(1,.7,.4))):
        v,f=ico(3); mesh('luz',v*r+[x,6,z],f,mat('luz',c,emit=lambda N,L,co,c=c:(3.2,c)))
    area((-3.5,-4.5,4),(0,0,.4),2.4,430,(1,.86,.70)); area((4,2.5,3),(0,0,.4),1.4,430,(.45,.65,1)); area((2,-5,-1),(0,0,0),3,70,(1,.75,.6))
    # globo: casco con forma de gota, repartido en trozos
    v,f=ico(5); g=np.random.default_rng(4); r0=1.05; v=v*[1,1,1.16]; v[:,2]-=.16*np.clip(-v[:,2]-.6,0,1)**1.5; cen=np.array([1.95,-1.25,-.15])
    s=g.normal(size=(84,3)); s/=np.linalg.norm(s,axis=1)[:,None]; ce=v[f].mean(1); tr=cKDTree(s).query(ce/np.linalg.norm(ce,axis=1)[:,None])[1]
    V3=v[f].reshape(-1,3)*r0; F3=np.arange(len(V3)).reshape(-1,3); T3=np.repeat(tr,3); mg=mat('globo',(.60,.008,.012),rough=.13,coat=1,sss=.15,sssr=(.4,.02,.02),rim=((1,.12,.08),.5,2))
    gl=mesh('globo',V3,F3,mg); nudo=mesh('nudo',*join([tube(np.array([(0,0,-1.10),(0,0,-1.2),(0,0,-1.27)])+cen,[.03,.05,.075],12),tube(curve([cen+[0,0,-1.22],cen+[.05,.02,-1.8],cen+[-.06,0,-2.6],cen+[0,0,-4]],30),.010,6)]),mg)
    pc=np.array([V3[T3==k].mean(0) for k in range(84)]); eje=g.normal(size=(84,3)); eje/=np.linalg.norm(eje,axis=1)[:,None]; vel=pc/np.linalg.norm(pc,axis=1)[:,None]*g.uniform(1.6,4.2,(84,1))+g.normal(0,.5,(84,3)); w=g.uniform(3,9,84); en=g.uniform(.35,.6,84)
    ani,af=tube(np.c_[np.cos(np.linspace(0,2*np.pi,80)),np.zeros(80),np.sin(np.linspace(0,2*np.pi,80))],.016,8); aro=mesh('aro',ani,af,mat('aro',(1,.9,.8),emit=lambda N,L,co:(1.6,(1,.85,.7))))
    def mover(t,u,toma):
        b=max(0,t-BUM); q=1-math.exp(-b*9)          # estalla de golpe y luego casi se congela (cámara lenta)
        if b<=0: setv(gl,V3*(1+.03*t/BUM)+cen); nudo.location=(0,0,0); aro.location=(0,0,-99)
        else:
            d=q*.42+b*.06; enc=1-(1-en)*min(1,b*14); a=w*d; X=(V3-pc[T3])*enc[T3][:,None]; k=eje[T3]; c,s_=np.cos(a[T3])[:,None],np.sin(a[T3])[:,None]
            X=X*c+np.cross(k,X)*s_+k*(X*k).sum(1)[:,None]*(1-c); setv(gl,X+pc[T3]+vel[T3]*d+cen-[0,0,.10*b*b]); nudo.location=(.1*b,0,-1.2*b)
            aro.location=cen if b<.22 else (0,0,-99); e=.7+9*b; aro.scale=(e,1,e)
        k=ss(b,.05,.17); p=mezclar(POSES['de_pie'],{'upperarm01.L':(-34,40,0),'upperarm01.R':(-34,-40,0),'lowerarm01.L':(-88,0,-22),'lowerarm01.R':(-88,0,22),'clavicle.L':(0,-12,0),'clavicle.R':(0,12,0),'head':(-7,0,10),'neck01':(-5,0,6)},k)
        ojo=ss(b,.02,.06)*(1-ss(b,.16,.34))
        h.poner(p,{'susto':k*(1-.5*ojo),'cerrar_ojos':ojo,'sonrisa':.35*(1-k)},mirada=(-2.5,-9,1) if k<.5 else (3.5,-6,.2),mover=(-.03*k,.012*k,.004*math.sin(t*3)))
    return mover,{'t1':vista((.35,-8.4,.9),(.75,0,.15),(.55,-7.0,.8),(.75,0,.15),lente=44,f=1.6),'t2':vista((1.5,-4.6,.45),(.05,-.4,.12),(.9,-3.4,.42),(.02,-.4,.10),lente=50,f=2.0)}
