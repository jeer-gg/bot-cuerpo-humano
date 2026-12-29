from lib import *
import lib


def construir():
    s=reset(**R); world((.006,.012,.035),1); fg=((.006,.016,.05),7,17)
    from scipy.spatial import cKDTree
    def emit(N,L,co):
        a=N.new('ShaderNodeAttribute'); a.attribute_name='dist'; t=N.new('ShaderNodeValue'); t.name='T'
        def M(op,x,y=None):
            q=N.new('ShaderNodeMath'); q.operation=op
            for k,z in enumerate((x,y)):
                if z is None: continue
                if isinstance(z,(int,float)): q.inputs[k].default_value=z
                else: L.new(z,q.inputs[k])
            return q.outputs[0]
        d=M('SUBTRACT',a.outputs['Fac'],t.outputs[0]); f=M('PINGPONG',d,1.5); g=M('MULTIPLY',M('POWER',M('SUBTRACT',1,M('MULTIPLY',f,.6667)),26),3.2)
        return g,(1,.27,.04)
    mt=mat('n',(.10,.20,.42),var=(3,.4),bump=((9,.5,'n'),(38,.35,'n')),rough=.42,coat=.25,rim=((.25,.62,1),1.15,2.3),fog=fg,emit=emit)
    nuc=[]
    def cell(c,sc,seed,nd=8,hr=.028):
        g=np.random.default_rng(seed); parts=[]; ps=[]; ds=[]
        def grow(p,d,r,n,lvl,s0):
            pts=[p.copy()]; dd=[s0]; bi=g.integers(5,9)
            for i in range(n):
                d=d+g.normal(0,.17,3); d/=np.linalg.norm(d); p=p+d*.085; pts.append(p.copy()); s0+=.085; dd.append(s0)
                if i>2 and i%bi==bi-1 and lvl<3:
                    e=d+g.normal(0,.65,3); grow(p.copy(),e/np.linalg.norm(e),r*(1-.6*i/n)*.72,int((n-i)*.85)+3,lvl+1,s0)
            k=np.linspace(1,.32,len(pts)); q=np.array(pts); rr=np.maximum(r*k,.013)*(1+.16*np.sin(np.arange(len(pts))*1.9+seed)); parts.append(tube(q,rr,10)); ps.append(q); ds.append(np.array(dd))
            # espinas dendriticas
            for z in range(2,len(pts)-1):
                if g.random()<.6 and lvl>0:
                    e=g.normal(0,1,3); e/=np.linalg.norm(e); L_=rr[z]+g.uniform(.03,.06); parts.append(tube(np.array([pts[z],pts[z]+e*L_*.7,pts[z]+e*L_,pts[z]+e*(L_+.02)]),np.array([.006,.006,.015,.004]),6))
        for a in range(nd):
            e=g.normal(0,1,3)*V(1,.8,1.25); e[1]=abs(e[1])-.15; e/=np.linalg.norm(e); grow(e*.2,e,.085 if a else .10,int(g.integers(22,34)),0,.2)
        v,f=ico(5); w=np.ones(len(v))*.29
        for q in ps[:]:
            pass
        roots=[p[1]-0 for p in ps if np.linalg.norm(p[0])<.25]
        for q in roots:
            u=q/np.linalg.norm(q); w+=.20*np.exp((v@u-1)*16)
        w*=1+.05*np.sin(v@V(9,7,-5))
        parts.insert(0,(v*w[:,None],np.c_[f,f[:,2]]))
        vv,ff=join(parts); D=cKDTree(np.concatenate(ps)).query(vv)
        dist=np.concatenate(ds)[D[1]]; dist[:len(v)]=.2+(v@V(.7,.1,.7))*.55
        ff=[tuple(dict.fromkeys(x)) for x in ff.tolist()]
        m=bpy.data.meshes.new('n'); m.from_pydata(vv.tolist(),[],ff); m.update(); m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
        at=m.attributes.new('dist','FLOAT','POINT'); at.data.foreach_set('value',dist.astype(np.float32)); m.materials.append(mt)
        inst(m,c,g.uniform(-.4,.4,3),sc); 
        return parts
    cell((0,0,0),1.25,3,10); cell((1.7,2.0,1.9),1.1,11); cell((-1.7,2.4,-1.6),1.15,12); cell((-1.5,3.6,2.4),1.1,13); cell((1.6,3.2,-2.2),1.1,14); cell((.2,5.5,.3),1.3,15); cell((2.8,6,-.2),1.3,17); cell((-3,6,.6),1.3,18)
    area((-3,-3,3),(0,0,0),2,130,(.6,.8,1)); area((2.5,3,-2),(0,0,0),2,200,(.5,.25,1)); area((2,-1,3),(0,0,0),1,80,(.3,.9,1))
    D=dust(120,(-3,-3,-4),(3,7,4),.012,(.35,.7,1),2.5)
    def mover(t,u): mt.node_tree.nodes['T'].outputs[0].default_value=.2+t*2.26; drift(D,t,(0,0,.05))
    V_={'centro':('una neurona entre muchas, con impulsos eléctricos que recorren sus ramas',orb(-.35,4.4,.5),(0,0,.05),orb(.2,3.0,-.15),(0,0,.05),4.1,2.75,38,1.1),
        'red':('la red de neuronas del cerebro, encendiéndose',(-2.2,-4.6,1.4),(.3,2,.2),(-.6,-4.4,1.0),(.3,2,.1),5.2,4.9,30,1.6),
        'rama':('un impulso eléctrico corriendo por la rama de una neurona, muy cerca',(1.5,-1.9,1.5),(.5,.25,.7),(1.8,-1.7,1.9),(.75,.3,1.0),2.5,2.4,42,1.4)}
    return mover,V_
