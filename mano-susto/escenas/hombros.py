from lib import *
from humano import *
# De espaldas, a cámara lenta: el trapecio se contrae y los hombros suben a tapar el cuello
def construir():
    reset(**R); world((.05,.018,.02),1); K=4.6
    h=Humano(genero=.05,edad=.12,pelo=None,centro='spine01',escala=K,rayosx=True)
    # abanico de fibras del trapecio: de la nuca y la columna hasta la punta del hombro
    n=18; lado=[(s,k) for s in 'LR' for k in range(26)]; T=np.linspace(0,1,n)
    def fibras(sube):
        nu=h.punto('head')+np.array([0,.062,.012])*K; ba=h.punto('spine02')+np.array([0,.085,-.02])*K; P=[]
        for s,k in lado:
            e=1 if s=='L' else -1; q=k/25; ini=nu*(1-q)+ba*q+[e*.012*K,.02*K*math.sin(q*3.1),0]; hom=h.punto('upperarm01.'+s)+np.array([-e*(.012+.05*q),.030+.02*q,.040-.055*q**1.5])*K
            me=(ini+hom)/2+np.array([0,.030,.012-.03*q])*K; c=((1-T)**2)[:,None]*ini+(2*T*(1-T))[:,None]*me+(T**2)[:,None]*hom
            P.append(tube(c,(.0062+.0032*sube)*K*(.35+.65*np.sin(np.pi*np.clip(T,.03,.97))**.6),8))
        return join(P)
    def luz(N,L,co):
        q=N.new('ShaderNodeValue'); q.name='LUZ'; return q.outputs[0],(1,.16,.05)
    M=mat('mus',(.50,.045,.035),var=(8,.3),bump=((30,.35,'n'),),rough=.32,coat=.6,rim=((1,.45,.3),.8,2.2),emit=luz); v,f=fibras(0); mu=mesh('trapecio',v,f,M)
    # columna del cuello y espalda
    vb=[]; ps=curve([h.punto('head')+np.array([0,.035,.0])*K,h.punto('neck01')+np.array([0,.03,0])*K,h.punto('spine01')+np.array([0,.055,.04])*K,h.punto('spine03')+np.array([0,.05,0])*K],22); d0=ps-h.punto('spine01')
    P=grid((-.24,-.24,-.12),(.24,.34,.12),.014); F=smin(ball(P,(0,-.04,0),(.13,.12,.075)),cone(P,(0,.06,0),(0,.25,-.05),.05,.022),.05); F=smin(F,cone(P,(-.19,.06,.0),(.19,.06,.0),.032,.032),.04); vv,vf=iso(F,(-.24,-.24,-.12),.014)
    MH=mat('hue',(.62,.52,.38),bump=((22,.3,'n'),),rough=.5,rim=((1,.9,.7),.5,2)); hu=mesh('ver',vv,vf,MH); hu.location=(0,0,-99); V_=[inst(hu.data,p,sc=.92+.02*i) for i,p in enumerate(ps)]
    g=np.random.default_rng(8); tz=[]
    for k in range(10):
        v1,f1=ico(3); v1=v1*[1,.08,.7]*(1+.3*np.sin(v1@V(5,3,4))[:,None])*g.uniform(.10,.26); o=mesh('goma',v1,f1,mat('goma',(.55,.008,.01),rough=.15,coat=1,rim=((1,.1,.06),.5,2))); tz.append((o,g.uniform((-2.2,-1.5,-1.2),(2.2,3.0,3.0)),g.uniform(0,6,3),g.uniform(-1,1,3)))
    area((-3.5,4.5,4),(0,0,.8),2,330,(1,.80,.66)); area((4,-2.5,3),(0,0,.8),1.8,520,(1,.28,.18)); area((3,4,-1),(0,0,0),2,90,(.45,.6,1)); D=dust(60,(-3,-3,-2),(3,3,3.5),.010,(1,.7,.6),1.3)
    def mover(t,u,toma):
        k=ss(u,.12,.55); h.poner(mezclar(POSES['de_pie'],{'upperarm01.L':(-22,42,0),'upperarm01.R':(-22,-42,0),'lowerarm01.L':(-85,0,-15),'lowerarm01.R':(-85,0,15),'clavicle.L':(-6,-26,0),'clavicle.R':(-6,26,0),'neck01':(14,0,0),'head':(10,0,0)},k)); h.rayosx(1,(.75,.35,.35))
        setv(mu,fibras(k)[0]); M.node_tree.nodes['LUZ'].outputs[0].default_value=.38*k
        for o,p,r,w in tz: o.location=tuple(p+np.array([.5,.1,-.3])*t*.4); o.rotation_euler=tuple(r+w*t)
        for i,o in enumerate(V_):
            o.rotation_euler=(-.25*k*max(0,1-i/9),0,0); o.location=tuple(ps[i]+[0,-.10*k*max(0,1-i/8)**2,-.05*k*max(0,1-i/8)])
        drift(D,t)
    return mover,{'t1':vista((2.6,6.6,1.7),(0,.1,.95),(1.3,5.2,1.5),(0,.1,1.0),lente=48,f=3)}
