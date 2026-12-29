from lib import *
import lib


def construir():
    s=reset(**R); world((.09,.03,.045),.7); fg=((.13,.032,.045),5,13)
    g=np.random.default_rng(4); h=.022 if not Q else .034; lo=V(-1.7,-1.3,-2.3); P=grid(lo,V(1.7,1.5,2.4),h)
    br=[]; sacs=[]
    def b(p,d,L,r,l):
        q=p+d*L; m=(p+q)/2+g.normal(0,.05,3); br.append((p,m,r,r*.95)); br.append((m,q,r*.95,r*.85))
        if l==0: sacs.append((q+d*.24,d)); return
        for sgn in(-1,1):
            ax=np.cross(d,g.normal(0,1,3)); ax/=np.linalg.norm(ax); e=d*.75+sgn*ax*.72; b(q,e/np.linalg.norm(e),L*.8,r*.76,l-1)
    trunk=[(V(0,.2,2.6),V(0,.1,1.1),.2,.17),(V(0,.1,1.1),V(-.35,0,.55),.16,.12),(V(0,.1,1.1),V(.5,.05,.75),.15,.11),(V(-.35,0,.55),V(-.62,-.15,.1),.12,.09),(V(-.35,0,.55),V(.0,-.3,-.25),.12,.09),(V(.5,.05,.75),V(.78,.1,.25),.11,.09),(V(.0,-.3,-.25),V(-.42,-.25,-.75),.09,.075),(V(.0,-.3,-.25),V(.45,-.2,-.6),.09,.075)]; br+=trunk; sacs+=[(V(-.70,-.2,-.12),0),(V(.88,.12,.0),0),(V(-.50,-.28,-1.02),0),(V(.55,-.22,-.88),0),(V(.12,.45,-.35),0)]
    A=np.full(P.shape[:3],9,np.float32); T=A.copy()
    def sub(p,r):
        a=np.maximum(((p-r-lo)/h).astype(int),0); e=np.maximum(((p+r-lo)/h).astype(int)+1,0); return tuple(slice(x,y) for x,y in zip(a,e))
    cen=[]
    for p,d in sacs:
        n=20; k=np.arange(n)+.5; ph=np.arccos(1-2*k/n); th=np.pi*(1+5**.5)*k; dirs=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]
        for u in dirs:
            c=p+u*.27*g.uniform(.9,1.1); r=g.uniform(.145,.185); cen.append(c); S=sub(c,r+.15)
            if min(A[S].shape)==0: continue
            A[S]=smin(A[S],ball(P[S],c,r),.018)
    for p,q,r1,r2 in br: T=smin(T,cone(P,p,q,r1,r2),.05)
    F=smin(A,T,.05)+noise3(A.shape,.05/h,1)*.004; v,f=iso(F,lo,h)
    smp=lambda X,q: map_coordinates(X,((q-lo)/h).T,order=1,mode='nearest'); tw=ss(smp(A,v)-smp(T,v),0,.05)
    col=V(.80,.30,.27)*(1-tw[:,None])+tw[:,None]*V(.72,.42,.36)
    # red capilar: voronoi sobre superficie
    def cap(N,L,co): return 0.0,(1,0,0)
    M=mat('a',attr='Col',var=(4,.2),bump=((60,.12,'n'),(12,.2,'n')),rough=.3,coat=.6,sss=0,rim=((1,.45,.35),.5,2.4),fog=fg)
    Tn=M.node_tree; N_=Tn.nodes; L=Tn.links; Pn=[n for n in N_ if n.type=='BSDF_PRINCIPLED'][0]; src=Pn.inputs['Base Color'].links[0].from_socket
    ats=N_.new('ShaderNodeAttribute'); ats.attribute_name='rest'; at2=N_.new('ShaderNodeAttribute'); at2.attribute_name='sac'
    nz=N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=7; L.new(ats.outputs['Vector'],nz.inputs['Vector'])
    mx=N_.new('ShaderNodeVectorMath'); mx.operation='MULTIPLY_ADD'; mx.inputs[1].default_value=(.09,)*3; L.new(nz.outputs['Color'],mx.inputs[0]); L.new(ats.outputs['Vector'],mx.inputs[2])
    vo=N_.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=11; L.new(mx.outputs[0],vo.inputs['Vector'])
    mr=N_.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=.13; mr.inputs[2].default_value=.05; L.new(vo.outputs[0],mr.inputs[0])
    mm=N_.new('ShaderNodeMath'); mm.operation='MULTIPLY'; L.new(mr.outputs[0],mm.inputs[0]); L.new(at2.outputs['Fac'],mm.inputs[1])
    sp=N_.new('ShaderNodeTexNoise'); sp.inputs['Scale'].default_value=1.3; L.new(ats.outputs['Vector'],sp.inputs['Vector']); cr=N_.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.46; cr.color_ramp.elements[1].position=.54; cr.color_ramp.elements[0].color=(.10,.06,.38,1); cr.color_ramp.elements[1].color=(.55,.012,.015,1); L.new(sp.outputs[0],cr.inputs[0])
    mi=N_.new('ShaderNodeMix'); mi.data_type='RGBA'; L.new(mm.outputs[0],mi.inputs[0]); L.new(src,mi.inputs[6]); L.new(cr.outputs[0],mi.inputs[7]); L.new(mi.outputs[2],Pn.inputs['Base Color'])
    bu=N_.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.9; bu.inputs['Distance'].default_value=.03; L.new(mm.outputs[0],bu.inputs['Height']); L.new(Pn.inputs['Normal'].links[0].from_socket,bu.inputs['Normal']); L.new(bu.outputs[0],Pn.inputs['Normal']); L.new(bu.outputs[0],Pn.inputs['Coat Normal'])
    o=mesh('a',v,f,M,attrs={'Col':col,'rest':v,'sac':1-tw})
    for p,sc,r in(((-2.6,3.5,.5),1.1,1),((2.5,4.2,-.4),1.2,2.4),((0,5.5,-1.6),1.3,4)): inst(o.data,p,(0,0,r),sc)
    area((-2.6,-3,2.5),(0,0,0),1.8,230,(1,.9,.82)); area((2.6,1.5,.5),(0,0,0),1.6,260,(1,.35,.3)); area((-2,2,-2),(0,0,0),1.6,200,(.5,.55,1))
    D=dust(70,(-2,-3,-3),(2,4,3),.006,(.9,.7,.6),1.2)
    sc_=np.array([p for p,_ in sacs]); from scipy.spatial import cKDTree; ix=cKDTree(sc_).query(v)[1]; ctr=sc_[ix]
    def mover(t,u): e=.5-.5*math.cos(t*3.4+.3); k=1+.15*e*(1-tw); setv(o,ctr+(v-ctr)*k[:,None]); drift(D,t,(0,0,-.25))
    V_={'racimos':('los alvéolos del pulmón inflándose, con sus capilares',orb(.45,5.6,-.1),(0,-.1,-.25),orb(-.3,3.9,-.6),(0,-.1,-.45),5.05,3.35,52,1.2),
        'cerca':('un solo racimo de alvéolos muy de cerca, respirando',(-1.6,-2.6,-.7),(-.5,-.3,-.95),(-.9,-2.3,-.8),(-.5,-.3,-.98),2.2,1.65,50,1.6),
        'bronquio':('el tubo del bronquio que se divide y lleva el aire',(1.3,-3.2,1.9),(.05,.05,.75),(.5,-3.0,1.3),(0,.05,.6),3.35,2.95,46,1.4)}
    return mover,V_
