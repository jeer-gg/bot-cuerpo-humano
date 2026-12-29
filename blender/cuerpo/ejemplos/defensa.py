from lib import *
import lib


def construir():
    s=reset(**R); world((.02,.045,.05),.8); fg=((.03,.085,.10),6,15)
    M=mat('m',(.74,.56,.60),var=(3,.25),bump=((7,.5,'n'),(24,.45,'n'),(70,.2,'n')),rough=.42,coat=.3,sss=.35,sssr=(.22,.10,.09),rim=((1,.72,.72),.7,2.3),fog=fg)
    h=.032 if not Q else .05; lo=V(-1.9,-1.6,-1.9); P=grid(lo,V(1.9,1.6,1.9),h); n1=noise3(P.shape[:3],.13/h,1); n2=noise3(P.shape[:3],.055/h,2)
    g=np.random.default_rng(3); ho=[None]
    # bacteria
    def rod(seed):
        q=np.random.default_rng(seed); c=curve([(-.34,0,0),(0,.03,.03),(.34,0,0)],26); x=np.linspace(-1,1,26); r=.135*np.sqrt(np.clip(1-np.abs(x)**6,0,1))+.002; parts=[tube(c,r,24)]
        for _ in range(150):
            i=q.integers(1,25); a=q.uniform(0,6.28); d=V(q.normal(0,.3)+(x[i]>.85)*1-(x[i]<-.85)*1,math.cos(a),math.sin(a)); d/=np.linalg.norm(d); b=c[i]+V(0,math.cos(a),math.sin(a))*r[i]*.95; parts.append(tube(np.array([b,b+d*.05,b+d*.09+q.normal(0,.012,3)]),np.array([.006,.005,.003]),5))
        for k in range(4):
            z=np.linspace(0,1,40); a=k*1.6; parts.append(tube(np.c_[-.34-z*1.0,.05*math.cos(a)+.07*z**.5*np.sin(z*16+a)+z*.2*math.cos(a),.05*math.sin(a)+.07*z**.5*np.cos(z*16+a)+z*.2*math.sin(a)],np.linspace(.011,.005,40),6))
        return join(parts)
    MB=mat('b',(.10,.42,.10),var=(6,.35),bump=((22,.5,'n'),(60,.3,'v')),rough=.35,coat=.4,rim=((.45,1,.25),.8,2.3),fog=fg)
    rv,rf=rod(1); base=mesh('rod',rv,rf,MB); base.location=(.62,-1.12,.42); base.rotation_euler=(.2,.5,.5); base.scale=(1.05,)*3
    ot=[inst(base.data,p,g.uniform(0,6,3),1.0) for p in((-1.1,-1.5,-1.35),(1.5,-.4,1.75),(-1.4,.3,1.8),(1.6,.4,-1.5),(2,2.6,.3),(-2.2,3,-.4),(.5,4,2.4),(-.9,4.5,-2.6))]
    ot0=[tuple(q.location) for q in ot]
    pd=[(g.normal(0,1,3)*V(1,.4,1),g.uniform(.10,.2)) for _ in range(13)]
    far=[]
    def shape(u):
        body=ball(P,(0,.35,0),(1.12,.95,1.15))+n1*.055
        t=V(.62,-1.12,.42); e=ss(u,-.15,.85); mouth=V(.36,-.35,.24)
        F=body
        for d,r in pd:
            d=d/np.linalg.norm(d); w=.12*math.sin(u*4+d[0]*9); c0=V(0,.35,0)+d*.85; F=smin(F,cone(P,c0,V(0,.35,0)+d*(1.28+w)+V(0,-.12,.06*math.sin(u*5+d[2]*7)),r,.05),.16)
        for k in range(7):
            a=k*2*math.pi/7+.4; ax=V(.55,-.75,.35); ax/=np.linalg.norm(ax); u1=np.cross(ax,(0,0,1)); u1/=np.linalg.norm(u1); u2=np.cross(ax,u1); s_=math.cos(a)*u1+math.sin(a)*u2
            p0=mouth+s_*.46; p1=mouth+s_*(.6-.1*e)+ax*(.28+.55*e); p2=t+s_*(.52-.42*e)+ax*(-.1+.42*e); F=smin(F,smin(cone(P,p0,p1,.2,.14),cone(P,p1,p1+(p2-p1)*(.15+.85*e),.14,.085),.05),.13)
        F=F+np.abs(n2)*-.022+n2*.008
        return iso(F,lo,h)
    area((-2.6,-3.4,3),(0,0,0),1.8,240,(1,.93,.85)); area((2.8,1.5,1.5),(0,0,0),1.6,330,(.3,.85,1)); area((-2.4,1.6,-2),(0,0,0),1.6,200,(.5,.4,1))
    v,f=ico(2); Mr=mat('r',(.6,.02,.015),rough=.35,coat=.3,rim=((1,.15,.06),.5,2.5),fog=fg); rb=rbcmesh(Mr); rb.location=(-2.1,3.6,1.6); rb.scale=(.8,)*3; r2=inst(rb.data,(2.0,4.6,-1.3),(1,.6,0),.9); r3=inst(rb.data,(-1.2,5.6,-2.2),(.4,1,0),.9)
    D=dust(70,(-3,-3,-3),(3,5,3),.006,(.5,.9,1),1.4)
    def mover(t,u):
        if ho[0]: m=ho[0].data; bpy.data.objects.remove(ho[0]); bpy.data.meshes.remove(m)
        v,f=shape(u); ho[0]=mesh('m',v,f,M)
        base.rotation_euler=(.2+.15*math.sin(u*14),.5+.12*math.sin(u*19),.5+.1*math.sin(u*23)); base.location=V(.62,-1.12,.42)+V(-.10,.24,-.06)*ss(u,.3,1)
        for k,(q,p) in enumerate(zip(ot,ot0)): q.location=V(*p)+V(math.sin(k),.3,math.cos(k*2))*t*.18; q.rotation_euler=(k+t*.3,k*2,k+t*.2)
        rb.rotation_euler=(1+t*.7,.4,t*.7); drift(D,t)
    V_={'ataque':('un glóbulo blanco atrapando y tragándose una bacteria',orb(.42,5.3,.75),(.1,-.15,.05),orb(-.03,4.2,.65),(.1,-.15,.1),4.25,3.15,50,2.6),
        'cerca':('la bacteria muy de cerca mientras el glóbulo blanco la rodea',(1.9,-3.4,1.3),(.5,-.9,.35),(1.3,-3.3,1.0),(.45,-.8,.35),2.9,2.6,55,2.6)}
    return mover,V_
