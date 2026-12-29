from lib import *
from humano import *
# Macro del ojo: abierto y brillante, y los párpados se cierran de golpe a cámara lentísima
def construir():
    reset(**R); world((.09,.055,.045),.8)
    h=Humano(genero=.05,edad=.12,tono='trigueno',pelo=None,ropa=(.62,.36,.05),centro='eye.L',escala=26,iris=(.15,.065,.02),detalle=3)
    area((-3.5,-5,3.5),(0,0,0),1.3,330,(1,.88,.76)); area((4.5,-2,1.5),(0,0,0),1.4,210,(.5,.7,1)); area((1,-5,-3),(0,0,0),2,45,(1,.7,.55))
    g=np.random.default_rng(2); tz=[]                       # trocitos del globo que pasan flotando
    for k in range(7):
        v,f=ico(3); v=v*[1,.10,.7]*(1+.25*np.sin(v@V(5,3,4))[:,None])*g.uniform(.14,.30); o=mesh('goma',v,f,mat('goma',(.55,.008,.01),rough=.15,coat=1,rim=((1,.1,.06),.5,2))); tz.append((o,g.uniform((-2,-4.0,-2.2),(2,-2.2,2.6)),g.uniform(0,6,3),g.uniform(-1,1,3)))
    def mover(t,u,toma):
        c=ss(u,.34,.66); h.poner({},{'cerrar_ojos':c,'eyebrows-left-down':.9*c,'eyebrows-right-down':.9*c,'eye-left-opened-up':.75*(1-c),'eye-right-opened-up':.75*(1-c),'nose-compression':.5*c},mirada=(1.2,-12,.3),mover=(0,.0008*c,0))
        for o,p,r,w in tz: o.location=tuple(p+np.array([-.9,.1,.25])*t*.5); o.rotation_euler=tuple(r+w*t)
    return mover,{'t1':vista((-.9,-5.4,.3),(.05,-.4,.10),(-.10,-3.3,.05),(0,-.4,.05),foco=(0,-.75,0),lente=55,f=2.4)}
