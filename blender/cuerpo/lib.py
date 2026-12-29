"""Piezas para construir las escenas del cuerpo humano en Blender (geometría por fórmulas, materiales, luz)."""
import bpy, numpy as np, math, warnings
warnings.filterwarnings('ignore',category=DeprecationWarning)
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates, gaussian_filter
rng=np.random.default_rng(7)
V=lambda *a: np.array(a,float)
def reset(w=720,h=1280,spp=16):
    global rng
    rng=np.random.default_rng(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; r=s.render; r.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=spp
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_quality='BALANCED'; c.denoising_prefilter='ACCURATE'; c.use_adaptive_sampling=False
    c.max_bounces=2; c.diffuse_bounces=1; c.glossy_bounces=1; c.transmission_bounces=2; c.transparent_max_bounces=6
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4
    r.use_persistent_data=True; r.resolution_x=w; r.resolution_y=h; r.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'
    try: s.view_settings.look='AgX - Medium High Contrast'
    except Exception as e: print(e)
    s.world=bpy.data.worlds.new('w'); return s
def world(col,st=1):
    w=bpy.context.scene.world
    try: w.use_nodes=True
    except Exception: pass
    b=[n for n in w.node_tree.nodes if n.type=='BACKGROUND'][0]
    b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=st
def mesh(name,v,f,mat=None,smooth=True,attrs={}):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v).tolist() if len(v)<10 else np.asarray(v),[],np.asarray(f)); m.update()
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    for k,a in attrs.items():
        a=np.asarray(a,np.float32)
        if a.ndim==2:
            at=m.attributes.new(k,'FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.c_[a[:,:3],np.ones(len(a))].astype(np.float32).ravel())
        else:
            at=m.attributes.new(k,'FLOAT','POINT'); at.data.foreach_set('value',a)
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def setv(o,v):
    o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
def cam(lens=50,f=None):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_start=.01
    o=bpy.data.objects.new('c',c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o
    if f: c.dof.use_dof=True; c.dof.aperture_fstop=f
    return o
from mathutils import Vector, Matrix
def look(o,p,t,focus=None,roll=0):
    p=Vector(p); t=Vector(t); o.location=p
    q=(t-p).to_track_quat('-Z','Y'); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q@Matrix.Rotation(roll,4,'Z').to_quaternion()
    if o.type=='CAMERA': o.data.dof.focus_distance=focus if focus else (t-p).length
def area(p,t,size,power,col=(1,1,1)):
    l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=power; l.color=col
    o=bpy.data.objects.new('l',l); bpy.context.scene.collection.objects.link(o); look(o,p,t); return o
def mat(name,col=(.8,.2,.15),attr=None,var=None,bump=(),rough=.35,coat=0,sss=0,sssr=(.2,.05,.03),rim=None,fog=None,emit=None,spec=.5):
    """bump: (scale,strength,kind). emit: fn(N,L)->(socket_strength,color)"""
    m=bpy.data.materials.new(name)
    try: m.use_nodes=True
    except Exception: pass
    T=m.node_tree; N=T.nodes; L=T.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); P=N.new('ShaderNodeBsdfPrincipled')
    co=N.new('ShaderNodeTexCoord').outputs['Object']; m['x']=1
    if attr:
        a=N.new('ShaderNodeAttribute'); a.attribute_name=attr; c=a.outputs['Color']
    else:
        a=N.new('ShaderNodeRGB'); a.outputs[0].default_value=(*col,1); c=a.outputs[0]
    if var:
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=var[0]; n.inputs['Detail'].default_value=5; L.new(co,n.inputs['Vector'])
        r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=1-var[1]; r.inputs[4].default_value=1+var[1]; L.new(n.outputs[0],r.inputs[0])
        h=N.new('ShaderNodeVectorMath'); h.operation='SCALE'; L.new(c,h.inputs[0]); L.new(r.outputs[0],h.inputs['Scale']); c=h.outputs[0]
    L.new(c,P.inputs['Base Color'])
    P.inputs['Roughness'].default_value=rough; P.inputs['Coat Weight'].default_value=coat; P.inputs['Coat Roughness'].default_value=.12
    P.inputs['Subsurface Weight'].default_value=sss; P.inputs['Subsurface Radius'].default_value=sssr; P.inputs['Subsurface Scale'].default_value=1
    P.inputs['Specular IOR Level'].default_value=spec
    prev=None
    for sc,st,kind in bump:
        if kind=='v': n=N.new('ShaderNodeTexVoronoi')
        elif kind=='e': n=N.new('ShaderNodeTexVoronoi'); n.feature='DISTANCE_TO_EDGE'
        else: n=N.new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value=6
        n.inputs['Scale'].default_value=sc; L.new(co,n.inputs['Vector'])
        b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=st; b.inputs['Distance'].default_value=.6/sc; L.new(n.outputs[0],b.inputs['Height'])
        if prev: L.new(prev,b.inputs['Normal'])
        prev=b.outputs[0]
    if prev: L.new(prev,P.inputs['Normal']); L.new(prev,P.inputs['Coat Normal'])
    sh=P.outputs[0]
    def add(strength,colr):
        nonlocal sh
        e=N.new('ShaderNodeEmission')
        if isinstance(colr,tuple): e.inputs[0].default_value=(*colr,1)
        else: L.new(colr,e.inputs[0])
        if isinstance(strength,(int,float)): e.inputs[1].default_value=strength
        else: L.new(strength,e.inputs[1])
        A=N.new('ShaderNodeAddShader'); L.new(sh,A.inputs[0]); L.new(e.outputs[0],A.inputs[1]); sh=A.outputs[0]
    if rim:
        lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
        if prev: L.new(prev,lw.inputs['Normal'])
        pw=N.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=rim[2]; L.new(lw.outputs['Facing'],pw.inputs[0])
        mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=rim[1]; L.new(pw.outputs[0],mu.inputs[0]); add(mu.outputs[0],rim[0])
    if emit: add(*emit(N,L,co))
    if fog:
        cd=N.new('ShaderNodeCameraData'); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'
        r.inputs[1].default_value=fog[1]; r.inputs[2].default_value=fog[2]; L.new(cd.outputs['View Distance'],r.inputs[0])
        e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*fog[0],1)
        x=N.new('ShaderNodeMixShader'); L.new(r.outputs[0],x.inputs[0]); L.new(sh,x.inputs[1]); L.new(e.outputs[0],x.inputs[2]); sh=x.outputs[0]
    L.new(sh,out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
# --- geometry
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def grid(lo,hi,h):
    ax=[np.arange(l,u,h,dtype=np.float32) for l,u in zip(lo,hi)]
    return np.stack(np.meshgrid(*ax,indexing='ij'),-1)
def cone(P,a,b,r1,r2):
    a=np.asarray(a,np.float32); d=np.asarray(b,np.float32)-a
    t=np.clip(((P-a)@d)/(d@d),0,1); return np.linalg.norm(P-a-t[...,None]*d,axis=-1)-(r1+(r2-r1)*t)
def ball(P,c,r): 
    r=np.broadcast_to(np.asarray(r,np.float32),(3,)); q=(P-np.asarray(c,np.float32))/r
    return (np.linalg.norm(q,axis=-1)-1)*r.min()
def iso(F,lo,h):
    v,f,n,_=marching_cubes(F,0,spacing=(h,)*3); return v+np.asarray(lo),f[:,::-1]
def noise3(shape,sig,seed=0):
    r=np.random.default_rng(seed).standard_normal(shape).astype(np.float32); g=gaussian_filter(r,sig,mode='wrap'); return g/g.std()
def tube(pts,rad,seg=8):
    pts=np.asarray(pts,float); n=len(pts); rad=np.broadcast_to(rad,(n,))
    T=np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9
    u=np.cross(T[0],[.3,.5,.81]); u/=np.linalg.norm(u); a=np.arange(seg)*2*np.pi/seg; V_=[]
    for i in range(n):
        u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u)+1e-9; w=np.cross(T[i],u)
        V_.append(pts[i]+rad[i]*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*w))
    i,j=np.meshgrid(np.arange(n-1),np.arange(seg),indexing='ij'); k=(j+1)%seg
    F=np.stack([i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j],-1).reshape(-1,4)
    return np.concatenate(V_),F
def join(parts):
    v=[];f=[];o=0
    for a,b in parts: v.append(a); f.append(np.asarray(b)+o); o+=len(a)
    return np.concatenate(v),np.concatenate(f)
def curve(pts,n=40):
    from scipy.interpolate import CubicSpline
    p=np.asarray(pts,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return CubicSpline(s,p)(np.linspace(0,s[-1],n))
def ico(sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub); o=bpy.context.object; m=o.data
    v=np.zeros(len(m.vertices)*3,np.float32); m.vertices.foreach_get('co',v); f=np.array([p.vertices[:] for p in m.polygons]); bpy.data.objects.remove(o); return v.reshape(-1,3),f
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def inst(me,loc,rot=None,sc=1,name='i'):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=loc
    if rot is not None: o.rotation_euler=rot
    o.scale=(sc,)*3 if np.isscalar(sc) else sc; return o
def dust(n,lo,hi,r,col,st,fog=None,seed=1):
    g=np.random.default_rng(seed); v,f=ico(2); m=mat('dust',col,emit=lambda N,L,c:(st,col)); me=mesh('d',v,f,m); me.location=(0,0,-999)
    return [inst(me.data,g.uniform(lo,hi),sc=float(r*g.uniform(.4,1.5))) for _ in range(n)]

def drift(D,t,v=(0,0,.12),w=.05):
    """Polvo en suspensión: posición según el segundo (así da igual qué máquina dibuja cada cuadro)."""
    for k,q in enumerate(D):
        if 'p0' not in q: q['p0']=tuple(q.location)
        a=q['p0']; q.location=(a[0]+v[0]*t+w*math.sin(k+t*2),a[1]+v[1]*t,a[2]+v[2]*t+w*math.cos(k*2+t))
# --- ayudas de más nivel
from scipy.spatial import cKDTree
R=dict(w=540,h=960,spp=6); Q=0   # los fija render.py: tamaño, muestras y modo rápido (Q=1)
PIEL=V(.66,.36,.25)
def orb(a,d,z): return (d*math.sin(a),-d*math.cos(a),z)
def samp(A,q,lo,h): return map_coordinates(A,((q-lo)/h).T,order=1,mode='nearest')
def banda(shape,s,h,seed): 
    r=np.random.default_rng(seed).standard_normal(shape).astype(np.float32); g=gaussian_filter(r,s/h)-gaussian_filter(r,s*1.6/h); return g/g.std()
def nodo_mat(N,L,op,x,y=None):
    q=N.new('ShaderNodeMath'); q.operation=op
    for k,z in enumerate((x,y)):
        if z is None: continue
        if isinstance(z,(int,float)): q.inputs[k].default_value=z
        else: L.new(z,q.inputs[k])
    return q.outputs[0]
def pulso(periodo,fino,fuerza,color):
    """Luz que corre por el atributo 'dist' (nodo T = posición)."""
    def e(N,L,co):
        a=N.new('ShaderNodeAttribute'); a.attribute_name='dist'; t=N.new('ShaderNodeValue'); t.name='T'; M=lambda *x: nodo_mat(N,L,*x)
        f=M('PINGPONG',M('SUBTRACT',a.outputs['Fac'],t.outputs[0]),periodo/2)
        return M('MULTIPLY',M('POWER',M('SUBTRACT',1,M('MULTIPLY',f,2/periodo)),fino),fuerza),color
    return e
def luces(k=1,cal=(1,.92,.84),con=(.45,.65,1),bor=(1,.4,.3),c=(0,0,0)):
    area((-2.8,-3.6,3.2),c,2,240*k,cal); area((3.0,1.6,1.6),c,1.6,330*k,con); area((-2.6,1.8,-1.4),c,1.6,200*k,bor)
def cadena(P,pts,r,n=22,k=.02):
    c=curve(pts,n); r=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(np.atleast_1d(r))),np.atleast_1d(r)); d=None
    for i in range(n-1):
        q=cone(P,c[i],c[i+1],r[i],r[i+1]); d=q if d is None else smin(d,q,k)
    return d
def bolas(n_mesh,pts,mt,sub=3):
    """Muchas esferas en una sola malla. pts: (x,y,z,r)."""
    v,f=ico(sub); p=np.asarray(pts,float); vv=(p[:,None,:3]+v[None]*p[:,None,3:]).reshape(-1,3); ff=(f[None]+np.arange(len(p))[:,None,None]*len(v)).reshape(-1,3)
    return mesh(n_mesh,vv,ff,mt)
def caja(P,c,b,r): 
    q=np.abs(P-np.asarray(c,np.float32))-(np.asarray(b,np.float32)-r); return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
def rbcmesh(M,seg=48,rings=20):
    r=np.linspace(0,1,rings); z=.5*np.sqrt(np.clip(1-r*r,0,1))*(.207+2.003*r*r-1.123*r**4)*.78
    pr=np.r_[np.c_[r,z],np.c_[r,-z][::-1][1:]]; a=np.arange(seg)*2*np.pi/seg
    v=np.stack([pr[:,0,None]*np.cos(a),pr[:,0,None]*np.sin(a),np.repeat(pr[:,1,None],seg,1)],-1).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(pr)-1),np.arange(seg),indexing='ij'); k=(j+1)%seg
    return mesh('rbc',v,np.stack([i*seg+j,(i+1)*seg+j,(i+1)*seg+k,i*seg+k],-1).reshape(-1,4)[:, ::-1],M)
def vista(desde,mira,hasta=None,mira2=None,foco=None,foco2=None,lente=50,f=2.0):
    """Cámara de una toma: va de `desde` a `hasta` mirando de `mira` a `mira2`. foco = punto que se ve nítido."""
    hasta=desde if hasta is None else hasta; mira2=mira if mira2 is None else mira2; foco=mira if foco is None else foco; foco2=(mira2 if foco2 is None and foco is mira else foco) if foco2 is None else foco2
    d=lambda a,b: float(np.linalg.norm(np.asarray(a,float)-np.asarray(b,float)))
    return ('',desde,mira,hasta,mira2,d(desde,foco),d(hasta,foco2),lente,f)
