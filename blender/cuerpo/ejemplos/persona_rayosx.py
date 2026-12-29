from lib import *
from humano import *
# Técnica: una persona se asusta, su cuerpo se vuelve cristal y la cámara entra hasta el corazón que late.
def construir():
    reset(**R); world((.03,.05,.09),.9); fg=((.03,.05,.09),7,16)
    area((-3,-4,3.5),(0,0,.4),2,300,(1,.84,.68)); area((3.6,2,2.4),(0,0,.4),1.2,520,(.35,.6,1)); area((1.5,-4.5,-.5),(0,0,0),3,45,(.7,.85,1))
    h=Humano(genero=1,edad=.25,tono='trigueno',pelo='corto',ropa=(.30,.035,.03),centro='spine02',escala=4.2,rayosx=True)
    c=np.array([.10,-.10,.62])*1.0      # sitio del corazón en unidades de la escena (algo a la izquierda de la persona)
    P=grid((-.42,-.42,-.55),(.42,.42,.62),.017)
    F=smin(ball(P,(0,0,.06),(.27,.23,.25)),cone(P,(0,0,.02),(.11,-.07,-.20),.215,.135),.14)
    F=smin(F,ball(P,(-.18,.03,.20),(.15,.15,.14)),.05); F=smin(F,ball(P,(.15,.05,.22),(.12,.13,.11)),.05)
    F=smin(F,cone(P,(.03,-.13,.16),(.10,-.02,.40),.075,.065),.03); F=smin(F,cone(P,(-.15,.06,.2),(-.17,.06,.58),.06,.055),.03)
    F+=noise3(F.shape,5)*.006; v,f=iso(F,(-.42,-.42,-.55),.017)
    g=np.exp(-((v@[.8,.5,.33]-.02+.02*np.sin(v[:,2]*14))/.045)**2); col=np.array([.34,.018,.016])*(1-.7*g[:,None])+np.array([.75,.45,.16])*.7*g[:,None]
    col=np.where((v[:,2]>.33)[:,None],[.07,.08,.34],col)
    co=mesh('corazon',v+c,f,mat('musculo',attr='Col',var=(12,.3),bump=((38,.4,'n'),(9,.3,'n')),rough=.28,coat=.7,sss=.08,rim=((1,.35,.2),.8,2.5)),attrs={'Col':col})
    luz=area(c+[.3,-1.2,.5],c,.5,0,(1,.75,.6))
    ao=curve(np.array([(-.02,-.03,.15),(-.05,-.03,.40),(-.02,.03,.57),(.08,.13,.62),(.16,.22,.50),(.17,.27,.2),(.14,.28,-.4),(.06,.28,-1.6)])+c,70); vasos=[tube(ao,np.linspace(.082,.055,70),16)]   # aorta: sube, hace el arco hacia la izquierda y atrás, y baja por detrás
    for k,b in((24,(-.14,.10,.86)),(28,(-.06,.12,.88)),(32,(.02,.14,.86))): vasos.append(tube(curve([ao[k],(ao[k]*.55+(np.array(b)+c)*.45)+[0,.02,0],np.array(b)+c],20),np.linspace(.034,.024,20),10))
    va,vf=join(vasos); mesh('vasos',va,vf,mat('vaso',(.5,.03,.03),rough=.3,coat=.5,rim=((1,.3,.2),.6,2)))
    def mover(t,u,toma):
        k=ss(t,.5,1.1); s=ss(t,.05,.35); h.poner(mezclar(POSES['de_pie'],POSES['manos_arriba'],.35*s),{'susto':s},mirada=(.4,-9,1.5)); h.rayosx(k)
        fase=(t*2.1)%1; b=np.exp(-((fase-.12)/.06)**2)+.5*np.exp(-((fase-.32)/.06)**2); setv(co,c+v*(1-.10*b)); luz.data.energy=22*k
    return mover,{'t1':vista((.9,-6.4,1.7),(0,0,1.25),(.5,-5.2,1.4),(0,0,1.0),lente=50,f=4),'t2':vista((.5,-5.2,1.4),(0,0,1.0),(.35,-1.9,.75),tuple(c),lente=50,f=2.8)}
