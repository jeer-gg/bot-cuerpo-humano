from lib import *
import lib


def construir():
    reset(**R); world((.02,.03,.055),1); fg=((.025,.04,.075),6,14)
    h=.021 if not Q else .034; lo=V(-1.7,-1.35,-1.5); P=grid(lo,V(2.1,1.5,2.4),h); nz=noise3(P.shape[:3],.10/h,2)*.010
    th=np.linspace(0,2*np.pi*2.6,84); rr=1.02*np.exp(-.118*th); c=np.c_[-rr*np.cos(th)*1.0-.15,-.08-.052*th*1.0,-rr*np.sin(th)*1.0-.05]; ra=np.linspace(.36,.13,84); D_=None
    for i in range(83):
        a=np.maximum(((np.minimum(c[i],c[i+1])-.55-lo)/h).astype(int),0); b=np.maximum(((np.maximum(c[i],c[i+1])+.55-lo)/h).astype(int),0); S=tuple(slice(p,q) for p,q in zip(a,b))
        if D_ is None: D_=np.full(P.shape[:3],2,np.float32)
        D_[S]=smin(D_[S],cone(P[S],c[i],c[i+1],ra[i],ra[i+1]),.012)
    ve=ball(P,(.10,.15,.78),(.50,.42,.42)); ve=smin(ve,cadena(P,[tuple(c[0]),(-1.0,.0,.45),(-.45,.1,.75)],[.36,.34,.34],8),.12); can=None
    for ej,(u1,u2,ce) in enumerate((((1,0,0),(0,0,1),(.62,.2,1.35)),((.2,.95,0),(0,.1,1),(.35,.75,1.25)),((.95,.3,0),(-.2,.9,.3),(.85,.55,.85)))):
        a=np.linspace(0,2*np.pi,40); u1,u2,ce=map(np.array,(u1,u2,ce)); p=ce+.56*(np.cos(a)[:,None]*u1+np.sin(a)[:,None]*u2)
        for i in range(39): q=cone(P,p[i],p[i+1],.105,.105); can=q if can is None else np.minimum(can,q)
    F=smin(smin(D_,ve,.09),can,.07)+nz; v,f=iso(F,lo,h); d,ix=cKDTree(c).query(v); dist=th[ix]/(2*np.pi)*1.0; far=ss(samp(ve,v,lo,h)-samp(D_,v,lo,h),-.02,.06); w=far[:,None]
    def lum(N,L,co):
        a=N.new('ShaderNodeAttribute'); a.attribute_name='lum'; return nodo_mat(N,L,'MULTIPLY',a.outputs['Fac'],2.6),(.05,.38,1)
    M=mat('o',attr='Col',var=(4,.15),bump=((20,.25,'n'),(60,.2,'n')),rough=.36,coat=.35,sss=.1,sssr=(.1,.06,.05),rim=((1,.75,.6),.5,2.4),fog=fg,emit=lum); oo=mesh('o',v,f,M,attrs={'Col':V(.72,.36,.24)*(1-w)+w*V(.74,.30,.24),'lum':np.zeros(len(v))})
    g=np.random.default_rng(1); ne=[]
    for k in range(46):
        a=k*2.4; r=.24*math.sqrt((k+.5)/46); s=np.linspace(0,1,40); ne.append(tube(np.c_[-.15+r*math.cos(a)+s*2.6+.10*np.sin(s*5+k)*s,.25+r*math.sin(a)*.7+s*.9+0*s,-.05-.95*s**1.4+r*math.sin(a+1)],.028,8))
    mesh('ne',*join(ne),mat('ne',(.92,.68,.20),rough=.33,coat=.5,rim=((1,.9,.5),.5,2.3),fog=fg))
    luces(1.05,con=(.35,.6,1),bor=(.6,.45,1)); D=dust(70,(-3,-3,-3),(3,4,3),.008,(.6,.8,1),1.4)
    def mover(t,u): q=(t*1.5+.35)%2.9; oo.data.attributes['lum'].data.foreach_set('value',((np.exp(-((dist-q)/.13)**2)+.45*np.exp(-np.clip(q-dist,0,9)/.25)*(dist<q))*far).astype(np.float32)); oo.data.update(); drift(D,t)
    return mover,{'caracol':('el caracol del oído: el sonido viaja por la espiral convertido en luz',orb(-.5,6.6,1.0),(.05,0,.35),orb(.0,5.6,.7),(.05,0,.35),5.9,4.95,50,2.2),
        'espiral':('la espiral del oído muy de cerca, con el sonido recorriéndola',(-1.1,-3.1,.5),(-.15,-.4,-.05),(-.3,-2.9,.2),(-.15,-.4,-.05),2.5,2.2,46,2)}
