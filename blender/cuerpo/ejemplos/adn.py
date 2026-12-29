from lib import *
import lib


def construir():
    s=reset(**R); world((.004,.01,.03),1); fg=((.006,.02,.055),5,15)
    v,f=ico(3); g=np.random.default_rng(2)
    def mm(n,c,rc): return mat(n,c,bump=((14,.12,'n'),),rough=.28,coat=.5,rim=(rc,.55,2.2),fog=fg)
    ms={'P':mm('P',(.95,.38,.05),(1,.6,.2)),'O':mm('O',(.05,.30,.62),(.3,.7,1)),'C':mm('C',(.10,.42,.60),(.3,.8,1)),
        'A':mm('A',(.75,.10,.28),(1,.35,.5)),'T':mm('T',(.80,.52,.08),(1,.75,.3)),'G':mm('G',(.12,.55,.30),(.4,1,.6)),'Y':mm('Y',(.38,.16,.75),(.7,.45,1))}
    me={k:mesh('s'+k,v,f,m).data for k,m in ms.items()}
    for o in list(bpy.context.scene.objects): o.location=(0,0,-999)
    pts={k:[] for k in me}
    dz=.17; tw=2*math.pi/10.5; nb=76
    pair={'A':'T','T':'A','G':'Y','Y':'G'}
    for b in range(nb):
        z=(b-nb/2)*dz; th=b*tw; k='ATGY'[g.integers(4)]
        for s_,kk,of in((1,k,0),(-1,pair[k],2.45)):
            th2=th+(0 if s_==1 else of); er=V(math.cos(th2),math.sin(th2),0); et=V(-math.sin(th2),math.cos(th2),0); ez=V(0,0,1)
            at=lambda r,t,zz: er*r+et*t+ez*(z+zz*s_)
            for t,r,q,zz,R_ in(('P',1.0,0,0,.105),('O',1.09,.08,.05,.075),('O',1.07,-.10,-.03,.075),('O',.95,.10,.07,.07),('O',.94,-.09,-.07,.07),('C',.86,.12,.11,.085),('C',.80,.03,.03,.085),('C',.80,-.10,.0,.085),('C',.70,-.08,-.06,.08),('O',.72,.07,-.02,.07)): pts[t].append((*at(r,q,zz),R_))
            # bases: anillos hacia la otra hebra
            m1=at(.64,0,0); oth=th+(of if False else (2.45 if s_==1 else 0)); er2=V(math.cos(oth),math.sin(oth),0); e_=er2*.64+ez*z-m1; Ln=np.linalg.norm(e_); e=e_/Ln; w=np.cross(ez,e); big=kk in 'AG'; half=.55 if big else .42
            cs=[(.14,.105,6)]+([(.30,.095,5)] if big else [])
            for cc,rad,nn in cs:
                for j in range(nn):
                    a=j*2*math.pi/nn+(.3 if nn==5 else 0); pts[kk].append((*(m1+e*(cc*Ln/.95+rad*math.cos(a))+w*rad*math.sin(a)),.062))
            pts[kk].append((*(m1+e*(half*Ln-.07)+w*.09),.05)); pts[kk].append((*(m1+e*(half*Ln-.07)-w*.09),.05))
    root=bpy.data.objects.new('root',None); bpy.context.scene.collection.objects.link(root)
    big={}
    for k,p in pts.items():
        p=np.array(p); vv=(p[:,None,:3]+v[None]*p[:,None,3:]).reshape(-1,3); ff=(f[None]+np.arange(len(p))[:,None,None]*len(v)).reshape(-1,3); big[k]=mesh('D'+k,vv,ff,ms[k]); big[k].parent=root
    for p,r,sc in(((-3,5,0),(.3,.5,0),1),((3.2,6.5,1),(-.2,-.6,1),1)):
        e=bpy.data.objects.new('e',None); bpy.context.scene.collection.objects.link(e); e.location=p; e.rotation_euler=r
        for o in big.values(): q=inst(o.data,(0,0,0)); q.parent=e
    area((-2.6,-3,2.5),(0,0,0),1.6,220,(.9,.95,1)); area((2.6,1.6,0),(0,0,0),1.6,380,(.25,.6,1)); area((-2.4,1.5,-2),(0,0,0),1.4,260,(1,.35,.6)); area((1.5,-3,-3),(0,0,0),1.5,70,(1,.7,.4))
    D=dust(110,(-3,-3,-4),(3,7,4),.011,(.45,.8,1),2.2); root.rotation_mode='XYZ'
    def mover(t,u): root.rotation_euler=(.12,.42-.08*t,.3+t*1.06); drift(D,t)
    V_={'helice':('la doble hélice del ADN girando',(-1.0,-3.6,-.8),(0,0,.05),(.1,-5.8,0),(0,0,.05),2.65,4.85,45,1.0),
        'letras':('las letras del ADN (los pares de bases) muy de cerca',(-.9,-2.5,.6),(.1,0,.3),(.4,-2.4,.2),(.05,0,.1),1.7,1.6,45,1.6)}
    return mover,V_
