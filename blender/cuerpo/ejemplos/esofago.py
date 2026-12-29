from lib import *
import lib


def construir():
    reset(**R); world((.10,.03,.028),.8); fg=((.13,.022,.018),4.5,13); g=np.random.default_rng(6)
    n,m=460,300; y=np.linspace(-4.5,11,n); A=np.arange(m)*2*np.pi/m; Y,T=np.meshgrid(y,A,indexing='ij'); nz=noise3((n,m),(18,4),1); n2=noise3((n,m),(3,3),2); pl=np.abs(np.sin(T*4.5+.35*nz+.25*np.sin(Y*.7))); r0=1.45-.34*(1-pl)**1.5+.025*n2+.05*np.sin(Y*5.2)*.5
    i,j=np.meshgrid(np.arange(n-1),np.arange(m),indexing='ij'); q=(j+1)%m; k=ss(pl,.1,.8).reshape(-1,1)
    def tubo(t):
        yb=.6+((t*2.1+1.2)%9.0); on=.46*np.exp(-((Y-(yb-1.45))/.62)**2)-.13*np.exp(-((Y-yb)/.75)**2); r=np.maximum(r0*(1-1.55*np.clip(on,0,.5))-np.minimum(on,0),.16); return np.stack([r*np.cos(T),Y,r*np.sin(T)*1.05],-1).reshape(-1,3),yb
    v,_=tubo(0); pa=mesh('pa',v,np.stack([i*m+j,(i+1)*m+j,(i+1)*m+q,i*m+q],-1).reshape(-1,4)[:, ::-1],mat('pa',attr='Col',var=(3,.2),bump=((8,.4,'v'),(34,.25,'n')),rough=.27,coat=.85,rim=((1,.45,.35),.3,2.4),fog=fg),attrs={'Col':V(.80,.32,.27)*(1-k)+k*V(.56,.12,.10)})
    w,f=ico(5); w=w*(1+.10*np.sin(w@V(4,3,5))+.07*np.sin(w@V(-9,8,6))+.03*np.sin(w@V(19,-15,12)))[:,None]*V(.92,1.05,.88); bo=mesh('bo',w,f,mat('bo',(.80,.54,.24),var=(3,.35),bump=((7,.7,'n'),(24,.45,'n')),rough=.38,coat=.6,rim=((1,.8,.5),.35,2.4),fog=fg))
    sa=mat('sa',(.80,.62,.58),rough=.06,coat=1,rim=((1,.9,.85),.8,2),fog=fg); b0=mesh('sa',*ico(3),sa); b0.location=(0,0,-999); G=[(inst(b0.data,(0,0,0),sc=float(g.uniform(.02,.055))),g.uniform(-3,8),g.uniform(0,6.28)) for _ in range(110)]
    area((-.7,-2.7,.75),(0,2,0),1.0,85,(1,.90,.80)); area((.5,1.4,.85),(0,3,-.4),.6,70,(1,.65,.45)); area((-.3,5.2,.8),(0,4,-.4),.6,90,(1,.75,.5))
    def mover(t,u):
        v,yb=tubo(t); setv(pa,v); bo.location=(.03*math.sin(t*3),yb,-.04+.03*math.sin(t*4)); bo.rotation_euler=(-t*1.1,.2*math.sin(t*2),.15*math.sin(t*1.5)); bo.scale=(.98,)*3
        for o,y_,a in G: o.location=(1.13*math.cos(a),y_+.06*math.sin(t*2+a),1.17*math.sin(a))
    return mover,{'bocado':('dentro del esófago: un anillo de músculo se cierra detrás del bocado y lo empuja',(-.2,-3.2,.15),(0,2.2,-.03),(.15,-1.9,.12),(0,3.2,-.03),4.6,5.0,26,2.0),
        'cerca':('el bocado muy de cerca, empujado por las paredes del esófago',(-.35,-1.2,.35),(0,2.0,-.05),(.1,-.5,.3),(0,3.4,-.05),2.7,3.0,34,2.0)}
