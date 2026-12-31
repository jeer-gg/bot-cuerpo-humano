from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector

BURDEOS=(.17,.012,.028); CREMA=(.74,.62,.42); CASTANO=(.050,.022,.010); AMARILLO=(.78,.50,.105); NOGAL=(.17,.062,.022); OLIVA=(.105,.115,.022)


def giro3(g):
    """Lo mismo que Euler(g,'YXZ').to_matrix() pero en doble precisión (si no, el ajuste de los brazos no converge)."""
    a,b,c=(math.radians(x) for x in g); X=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); Y=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); Z=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]); return Z@X@Y


class Persona(Humano):
    """Ropa de manga larga con solapas; pelo con raya al medio y moño bajo."""
    def _alturas(self):
        a=super()._alturas(); return (*a[:3],a[4]+(a[3]-a[4])*2.72,a[4])
    def _recogido(self,r,n,gro,g,ojo):
        from scipy.spatial.transform import Rotation
        fuera=self._choque(False); m=len(r); capa=(.0015+.0050*g.random(m))[:,None]; mono=np.array([0,ojo[1]+.172,ojo[2]-.012]); nn=22; q=r; pt=[r]
        sg=np.where(r[:,0]>.0,1.,-1.); de=ss(ojo[1]+.13-r[:,1],0,.06)*ss(r[:,2],ojo[2]+.03,ojo[2]+.07)
        paso=np.c_[sg*(.062+.012*g.random(m)),np.maximum(r[:,1]+.055,ojo[1]+.075),np.full(m,ojo[2]+.048)]
        for i in range(nn-1):
            k=(de*(1-ss(i,3,11)))[:,None]; meta=paso*k+(mono+g.normal(0,.005,(m,3)))*(1-k); q=q+(meta-q)/(nn-1-i)*(1+.8*k)
            if i<nn-3: q=fuera(q,capa*min(1,(i+1)/3),.4)
            pt.append(q)
        P=[np.stack(pt,1)]; mc=5200; cen=mono+[0,.014,0]; a0,b=g.uniform(0,6.3,(2,mc,1)); ra=.025*np.sqrt(g.uniform(.55,1,(mc,1))); t=np.linspace(0,2.6,nn)[None]
        tor=np.stack([(.022+ra*np.cos(b+t*.8))*np.cos(a0+t),(.022+ra*np.cos(b+t*.8))*np.sin(a0+t),ra*.95*np.sin(b+t*.8)],-1)
        P.append(tor@Rotation.from_euler('x',-85,degrees=True).as_matrix().T+cen); return self._cinta(np.concatenate(P),gro)
    def vestir(self,ropa=BURDEOS,blusa=CREMA,z0=.30,abre=.24,sol=.034,manga=None,corbata=None):
        """Solapas, blusa, mangas y corbata pintadas en el shader con la distancia al borde."""
        ib=[i for i,x in enumerate(self.hue) if x[:-2] in('upperarm01','upperarm02','lowerarm01','lowerarm02','wrist')]; br=(self.w*np.isin(self.wi,ib)).sum(1)
        for o,B in self.partes:
            if o.name.split('.')[0]!='camiseta': continue
            p=B@self.v0; d=np.where(p[:,1]<-.02,abre*(p[:,2]-z0)-np.abs(p[:,0]),-.3).astype(np.float32)
            for nm,x in (('dv',d),('manga',B@br),('px',p[:,0]),('pz',p[:,2])): a=o.data.attributes.new(nm,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(x,np.float32))
            G=o.vertex_groups.new(name='g'); gr=np.round(.35+.65*ss(-d,-.012,.012)-.25*ss(-d,sol-.008,sol+.008),2)
            for x in np.unique(gr): G.add([int(i) for i in np.where(gr==x)[0]],float(x),'REPLACE')
            o.modifiers['fuera'].vertex_group='g'; o.modifiers['arrugas'].strength*=.45
            m=o.data.materials[0]; N,L=m.node_tree.nodes,m.node_tree.links; M=lambda *x: nodo_mat(N,L,*x); P=next(n for n in N if n.type=='BSDF_PRINCIPLED')
            def at(n): a=N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs['Fac']
            def mezcla(f,a,b):
                x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(f,x.inputs[0]); L.new(a,x.inputs[6]); x.inputs[7].default_value=(*b,1); return x.outputs[2]
            r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; c=lambda k:(*[x*k for x in ropa],1); u=lambda x:.5+x*5
            L.new(M('ADD',M('MULTIPLY',at('dv'),5),.5),r.inputs[0])
            e[0].position=u(-sol-.003); e[0].color=c(1); e[1].position=u(.0015); e[1].color=(*blusa,1)
            for x,col in ((-sol-.0012,c(.25)),(-sol+.0012,c(.25)),(-sol+.003,c(1.35)),(-.003,c(1.35)),(-.001,c(.3))): q=e.new(u(x)); q.color=col
            s=r.outputs[0]
            if corbata: s=mezcla(M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',at('px')),M('ADD',.011,M('MULTIPLY',M('SUBTRACT',.52,at('pz')),.11))),M('GREATER_THAN',at('dv'),.001)),s,corbata)
            if manga: s=mezcla(M('GREATER_THAN',at('manga'),.62),s,manga)
            L.new(s,P.inputs['Base Color'])
    def pecas(self):
        v0=self.v0
        for o,us in self.partes:
            if o.name.split('.')[0]!='piel': continue
            z=v0[us]; w=np.exp(-((z[:,2]-.642)/.020)**2)*(z[:,1]<-.095); a=o.data.attributes.new('peca','FLOAT','POINT'); a.data.foreach_set('value',w.astype(np.float32))
            m=o.data.materials[0]; N,L=m.node_tree.nodes,m.node_tree.links; M=lambda *x: nodo_mat(N,L,*x); P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); s=P.inputs['Base Color'].links[0].from_socket
            f=None
            for esc,um in((260,.30),(430,.24)):
                co=N.new('ShaderNodeAttribute'); co.attribute_name='pos0'; vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=esc; L.new(co.outputs['Vector'],vo.inputs['Vector']); q=N.new('ShaderNodeMapRange'); q.inputs[1].default_value=um; q.inputs[2].default_value=um*.5; L.new(vo.outputs['Distance'],q.inputs[0])
                se=N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'],se.inputs[0]); k=M('MULTIPLY',q.outputs[0],M('GREATER_THAN',se.outputs[0],.45)); f=k if f is None else M('MAXIMUM',f,k)
            pe=N.new('ShaderNodeAttribute'); pe.attribute_name='peca'; x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(M('MULTIPLY',M('MULTIPLY',f,pe.outputs['Fac']),.62),x.inputs[0]); L.new(s,x.inputs[6]); x.inputs[7].default_value=(.17,.055,.022,1)
            # cordones del cuello (esternocleidomastoideos): dos líneas de detrás de la oreja al esternón, en relieve y con sombra a los lados
            sp=N.new('ShaderNodeSeparateXYZ'); L.new(co.outputs['Vector'],sp.inputs[0]); X_,Y_,Z_=sp.outputs; h_=M('DIVIDE',M('SUBTRACT',Z_,.466),.134); eje=M('ADD',.0085,M('MULTIPLY',M('POWER',M('MAXIMUM',h_,.001),1.15),.050)); dd=M('SUBTRACT',M('ABSOLUTE',X_),eje)
            ga=lambda a,w_:M('EXPONENT',M('MULTIPLY',M('POWER',M('ABSOLUTE',M('DIVIDE',a,w_)),2),-1)); kv=N.new('ShaderNodeValue'); kv.name='CUELLO'; kv.outputs[0].default_value=0
            zona=M('MULTIPLY',M('MULTIPLY',M('MINIMUM',M('MAXIMUM',M('MULTIPLY',h_,9),0),1),M('MINIMUM',M('MAXIMUM',M('MULTIPLY',M('SUBTRACT',.93,h_),7),0),1)),M('LESS_THAN',Y_,.005)); zona=M('MULTIPLY',zona,kv.outputs[0])
            bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=1; bu.inputs['Distance'].default_value=.016; L.new(M('MULTIPLY',ga(dd,.0052),zona),bu.inputs['Height']); pr=P.inputs['Normal'].links[0].from_socket; L.new(pr,bu.inputs['Normal']); L.new(bu.outputs[0],P.inputs['Normal'])
            so=M('MULTIPLY',M('ADD',M('MULTIPLY',ga(M('ADD',dd,.0085),.0048),.62),M('MULTIPLY',ga(M('SUBTRACT',dd,.0085),.0048),.42)),zona); y=N.new('ShaderNodeMix'); y.data_type='RGBA'; L.new(so,y.inputs[0]); L.new(x.outputs[2],y.inputs[6]); y.inputs[7].default_value=(.13,.035,.018,1); L.new(y.outputs[2],P.inputs['Base Color'])
    # --- brazos y manos por objetivo
    def fk(self,pose):
        R_=np.zeros((len(self.hue),3,3)); t=np.zeros((len(self.hue),3))
        for i,h in enumerate(self.hue):
            pa=self.pad[i]; A,b=(R_[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3)); r=giro3(pose[h]) if h in pose else np.eye(3); R_[i]=r@A; t[i]=A@self.cab[i]+b-R_[i]@self.cab[i]
        return R_,t,-(R_[self.ic]@self.cab[self.ic]+t[self.ic])
    def donde(self,pose,hueso):
        R_,t,d=self.fk(pose); i=self.hue.index(hueso); return R_[i]@self.cab[i]+t[i]+d
    def alcanzar(self,pose,lado,muneca,codo,dire,palma,dobla=(20,25,15),pulgar=(0,0,0),abre=0):
        """Lleva la muñeca y el codo a un punto (metros desde el centro), orienta la mano y dobla los dedos."""
        from scipy.optimize import least_squares
        pose=dict(pose); a,b,w=f'upperarm01.{lado}',f'lowerarm01.{lado}',f'wrist.{lado}'; x0=np.r_[pose.get(a,(0,0,0)),pose.get(b,(0,0,0))]
        hu=self.hue; sig={a,b}
        def res(x):
            p={**pose,a:tuple(x[:3]),b:tuple(x[3:])}; R_,t,d=self.fk(p); q=lambda n:(lambda i:R_[i]@self.cab[i]+t[i]+d)(hu.index(n)); return np.r_[(q(w)-muneca)*40,(q(b)-codo)*2.5,(x-x0)*.0004]
        x=least_squares(res,x0,max_nfev=40).x; pose[a],pose[b]=tuple(x[:3]),tuple(x[3:]); self.error=np.linalg.norm(self.donde(pose,w)-muneca)
        c=lambda n:self.cab[hu.index(f'{n}.{lado}')]; marco=lambda d,n:(lambda d,n:np.stack([d,n,np.cross(d,n)],1))(d/np.linalg.norm(d),(lambda n:n/np.linalg.norm(n))(n-d*(n@d)/(d@d)))
        d0=c('finger3-1')-c('wrist'); tr=c('finger2-1')-c('finger5-1'); n0=np.cross(d0,tr); pu=self.cola[hu.index(f'finger3-3.{lado}')]-c('finger3-1'); n0=n0*np.sign(n0@(pu/np.linalg.norm(pu)-d0/np.linalg.norm(d0)))
        dire,palma=np.array(dire,float),np.array(palma,float); H=marco(dire,palma)@marco(d0,n0).T; pa=self.fk(pose)[0][hu.index(f'lowerarm02.{lado}')]; gr=lambda r:tuple(math.degrees(v) for v in Matrix(r.tolist()).to_euler('YXZ')); pose[w]=gr(H@pa.T)
        d=dire/np.linalg.norm(dire); n=palma-d*(palma@d); n/=np.linalg.norm(n); eje=np.cross(d,n); giro=lambda g,e:gr(np.array(Matrix.Rotation(math.radians(g),3,Vector(e))))
        for k,f in enumerate((2,3,4,5)):
            q=dobla[k] if np.ndim(dobla[0]) else dobla
            for j,g in enumerate(q): pose[f'finger{f}-{j+1}.{lado}']=giro(g,eje)
        lat=np.cross(n,d)*np.sign((H@tr)@np.cross(n,d))        # hacia el índice
        for j,g in enumerate(pulgar): pose[f'finger1-{j+1}.{lado}']=giro(g,(d*.55-lat*.0+n*.0+np.cross(d,n)*0) if j==0 and abre else np.cross(H@(self.cola[hu.index(f'finger1-3.{lado}')]-c('finger1-2')),n*.4-lat))
        return pose
    def padre(self,E):
        for o in [o for o,_ in self.partes]+self.ojos+[self.pelo]: o.parent=E


def caja3(c,b,m,r=.01,n='caja',rot=None):
    bpy.ops.mesh.primitive_cube_add(size=2); o=bpy.context.object; o.name=n; o.scale=b; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.location=c
    if rot: o.rotation_euler=rot
    k=o.modifiers.new('b','BEVEL'); k.width=min(r,min(b)*.9); k.segments=2; o.data.materials.append(m); return o
def torno(perfil,m,c=(0,0,0),seg=48,n='torno'):
    p=np.asarray(perfil,float); a=np.arange(seg)*2*np.pi/seg; v=np.stack([p[:,:1]*np.cos(a),p[:,:1]*np.sin(a),np.repeat(p[:,1:],seg,1)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(len(p)-1),np.arange(seg),indexing='ij'); k=(j+1)%seg
    o=mesh(n,v,np.stack([i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j],-1).reshape(-1,4),m); o.location=c; return o
def madera(n,c=NOGAL,esc=1.):
    m=mat(n,c,rough=.38,coat=.35); N,L=m.node_tree.nodes,m.node_tree.links; P=next(x for x in N if x.type=='BSDF_PRINCIPLED'); co=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.8*esc,9*esc,9*esc); L.new(co.outputs['Object'],mp.inputs[0])
    t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=8; t.inputs['Distortion'].default_value=1.2; L.new(mp.outputs[0],t.inputs['Vector']); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.33; e[0].color=(*[x*.42 for x in c],1); e[1].position=.68; e[1].color=(*[x*1.7 for x in c],1); L.new(t.outputs[0],r.inputs[0]); L.new(r.outputs[0],P.inputs['Base Color']); return m
def brillo(n,col,fu):
    """Luz pintada en el aire: transparencia por vértice (atributo a)."""
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); a=N.new('ShaderNodeAttribute'); a.attribute_name='a'; e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); L.new(nodo_mat(N,L,'MULTIPLY',a.outputs['Fac'],fu),e.inputs[1]); t=N.new('ShaderNodeBsdfTransparent'); s=N.new('ShaderNodeAddShader'); L.new(e.outputs[0],s.inputs[0]); L.new(t.outputs[0],s.inputs[1]); o=N.new('ShaderNodeOutputMaterial'); L.new(s.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'; return m


S=2.0   # metros a unidades
def construir():
    reset(**R); world((.60,.46,.24),.55); bpy.context.scene.cycles.transparent_max_bounces=16
    v=Persona(genero=0,edad=.32,rasgos=(.55,.25,.2),tono='trigueno',pelo='recogido',color_pelo=CASTANO,iris=(.13,.06,.02),ropa=BURDEOS,pantalon=BURDEOS,centro='spine05',escala=S); v.vestir(); v.pecas()
    e=Persona(genero=1,edad=1.,rasgos=(1,0,0),peso=.25,tono=(.60,.33,.23),pelo=None,color_pelo=(.42,.40,.37),iris=(.07,.12,.16),ropa=(.016,.060,.030),pantalon=(.09,.075,.05),centro='spine05',escala=S); e.vestir((.016,.060,.030),(.72,.68,.58),z0=.24,abre=.17,sol=.004,manga=(.72,.68,.58),corbata=(.55,.27,.02))
    for h in(v,e):
        for o,_ in h.partes:
            if o.name.startswith('zapatos'): o.data.materials[0]=mat('cuero',(.045,.018,.010),rough=.25,coat=.5)
    base={k:x for k,x in POSES['sentado'].items() if 'arm' not in k}; HC=.545; ME=.745   # altura de la cadera y de la mesa
    # --- Vera: manos cruzadas sobre la mesa
    d=ME-HC; g=(-30,25,-40); print('giro',np.abs(giro3(g)-np.array(Euler([math.radians(x) for x in g],'YXZ').to_matrix())).max().round(4))
    bv_={**base,'upperleg01.L':(-76,0,0),'upperleg01.R':(-74,0,0),'lowerleg01.L':(80,0,0),'lowerleg01.R':(68,0,0)}
    pv=v.alcanzar({**bv_,'upperarm01.R':(-30,-40,0),'lowerarm01.R':(-40,0,20)},'R',np.array([-.105,-.335,d+.040]),np.array([-.235,-.115,d+.020]),(.80,-.55,-.12),(0,0,-1),(12,22,14),(6,8,6)); ev=[v.error]
    pv=v.alcanzar({**pv,'upperarm01.L':(-30,40,0),'lowerarm01.L':(-40,0,-20)},'L',np.array([.095,-.335,d+.062]),np.array([.235,-.115,d+.020]),(-.80,-.50,-.14),(-.05,0,-1),(18,30,18),(6,8,6)); ev.append(v.error)
    # --- entrevistador: una mano en la mesa, la otra alza el currículum girado hacia la cámara
    pe=e.alcanzar({**base,'upperarm01.R':(-30,-40,0),'lowerarm01.R':(-40,0,20)},'R',np.array([-.10,-.335,d+.035]),np.array([-.27,-.11,d+.030]),(.55,-.8,-.08),(0,0,-1),(10,14,10),(4,6,4)); ev.append(e.error)
    pe={**pe,'upperarm01.L':(-40,45,0),'lowerarm01.L':(-60,0,0)}; claves=[]
    for wr,co,di,pa in (((.16,-.34,d+.09),(.30,-.11,d+.03),(-.1,-.93,.36),(.25,.35,.90)),((.18,-.32,d+.17),(.30,-.11,d+.03),(-.1,-.70,.70),(.55,.45,.62)),((.19,-.29,d+.245),(.29,-.12,d+.035),(-.08,-.34,.94),(.86,.40,.22))):
        pe=e.alcanzar(pe,'L',np.array(wr),np.array(co),di,pa,(32,28,16),(18,26,16)); claves.append(pe); ev.append(e.error)
    print('errores ik',np.round(ev,3))
    Ev=bpy.data.objects.new('Ev',None); Ee=bpy.data.objects.new('Ee',None); XV=.62
    for E,x,g in((Ev,-XV,90),(Ee,XV,-90)): bpy.context.scene.collection.objects.link(E); E.location=(x*S,0,HC*S); E.rotation_euler=(0,0,math.radians(g))
    v.padre(Ev); e.padre(Ee); print('hombro',v.donde(pv,'upperarm01.L').round(3),e.donde(pe,'upperarm01.L').round(3),'pie',v.donde(pv,'foot.L').round(3),e.donde(pe,'foot.L').round(3))
    # --- la hoja: pegada a la mano izquierda del entrevistador
    pe=claves[-1]; Rf,tf,df=e.fk(pe); iw=e.hue.index('wrist.L'); q=lambda n:(lambda i:Rf[i]@e.cab[i]+tf[i]+df)(e.hue.index(n)); n_=V(.86,.40,.22); n_/=np.linalg.norm(n_); up=V(-.05,-.22,.97); up-=n_*(up@n_); up/=np.linalg.norm(up); ri=np.cross(up,n_)
    pie=(q('finger2-3.L')+q('finger3-3.L')+q('finger1-3.L')*1.)/3; cen=pie+up*.115+ri*.0
    def hoja(x,y,z=0): return cen+ri*x+up*y+n_*z
    m_=9; gx,gy=np.meshgrid(np.linspace(-.105,.105,m_),np.linspace(-.1485,.1485,m_),indexing='ij'); hv=np.array([hoja(a,b,.10*a*a*8-.02*(b/.15)**2) for a,b in zip(gx.ravel(),gy.ravel())]); i,j=np.meshgrid(np.arange(m_-1),np.arange(m_-1),indexing='ij'); hf=np.stack([i*m_+j,(i+1)*m_+j,(i+1)*m_+j+1,i*m_+j+1],-1).reshape(-1,4)
    tv=[];g=np.random.default_rng(3)
    def raya(x0,x1,y,al):
        xs=np.linspace(x0,x1,7); a=np.array([hoja(x,y+s*al/2,.10*x*x*8-.02*(y/.15)**2+.0014) for x in xs for s in(-1,1)]); k=np.arange(6)*2; tv.append((a,np.stack([k,k+2,k+3,k+1],1)))
    for k in range(11): raya(-.085,-.085+g.uniform(.10,.165),.045-.0165*k,.0045)
    raya(-.02,.06,.118,.009); raya(-.02,.035,.098,.005); raya(-.02,.045,.084,.005); raya(-.085,-.038,.100,.052)
    rv,rf=join(tv); inv=lambda p:(p-df-tf[iw])@Rf[iw]; hojas=[(mesh('hoja',hv,hf,mat('papel',(.86,.82,.72),rough=.8,emit=lambda N,L,c:(.08,(.86,.82,.72)))),inv(hv)),(mesh('rayas',rv,rf,mat('tinta',(.10,.075,.06),rough=.8),False),inv(rv))]
    for o,_ in hojas: o.parent=Ee
    # --- bigote y gafas (pegados al cráneo)
    ih=e.hue.index('head'); fp=humano._datos()['f_piel'].astype(int); c=e.v0[fp].mean(1); lz=e.v0[humano._datos()['m_labios']>.5]; zl=lz[:,2].max(); w=(np.abs(c[:,0])<.034)*(c[:,1]<lz[:,1].min()+.030)*(c[:,2]>zl-.004+.0)*(c[:,2]<zl+.013)
    r,n=e._muestrear(fp,w+1e-12,2600,g); s=np.sign(r[:,0]); di=np.c_[s*(.35+18*np.abs(r[:,0])),-.10+0*s,-.75+0*s]+g.normal(0,.14,(len(r),3)); di/=np.linalg.norm(di,axis=1)[:,None]; bv,bf=e._hebra(r,n*.75,di,g.uniform(.010,.016,len(r)),.00042,g)
    gaf=[]; an=np.linspace(0,2*np.pi,49); yo=[]
    for o in e.ojo: yo.append(o[1]-e.ro-.013); gaf.append(tube(np.c_[o[0]+.0235*np.cos(an),np.full(49,yo[-1])+.006*np.cos(an)**2,o[2]+.0235*np.sin(an)],.0016,8))
    a,b=e.ojo; gaf.append(tube(curve([(-.006,yo[0]-.0005,a[2]+.006),(0,yo[0]-.003,a[2]+.009),(.006,yo[0]-.0005,a[2]+.006)],9),.0015,8)); ox=np.abs(e.v0[humano._datos()['m_orejas']>.5][:,0]).max()
    for o in e.ojo: s=np.sign(o[0]); gaf.append(tube(curve([(s*(abs(o[0])+.024),yo[0]+.005,o[2]+.004),(s*(ox-.012),yo[0]+.045,o[2]+.006),(s*(ox-.010),yo[0]+.095,o[2]-.002),(s*(ox-.010),yo[0]+.112,o[2]-.022)],16),.0014,8))
    cab_=[(mesh('bigote',bv,bf,mat('bigote',(.55,.52,.47),rough=.5,var=(300,.3))),bv),(mesh('gafas',*join(gaf),mat('montura',(.05,.03,.02),rough=.2,coat=.6)),join(gaf)[0])]
    for o,_ in cab_: o.parent=Ee
    D=humano._datos(); ore=[np.array([s*(np.abs(v.v0[D['m_orejas']>.5][:,0]).max()-.012),-.064,.609]) for s in(-1,1)]; iv,if_=ico(3); per=[mesh('perla',iv,if_,mat('perla',(.86,.80,.70),rough=.16,coat=1)) for _ in ore]
    for o in per: o.parent=Ev
    # --- gestos propios de Vera
    x0=v.v0; dien=np.isin(np.arange(len(x0)),np.unique(np.r_[D['f_dientes_a'].ravel(),D['f_dientes_b'].ravel(),D['f_lengua'].ravel()]).astype(int)); son,al,cor,lab=(np.zeros_like(x0) for _ in range(4)); cz=lz=x0[D['m_labios']>.5]; zc=(cz[:,2].min()+cz[:,2].max())/2; xc=cz[:,0].max()
    for s in(-1,1):
        q=np.exp(-(np.linalg.norm((x0-[s*xc,-.140,zc])*[1,.7,1],axis=1)/.013)**2); son+=q[:,None]*[s*.0060,.0030,.0085]
        q=np.exp(-(np.linalg.norm((x0-[s*.043,-.125,zc+.028])*[1,.8,1],axis=1)/.017)**2); son+=q[:,None]*[s*.0030,-.0050,.0045]          # pómulos que suben
        q=np.exp(-(np.linalg.norm((x0-[s*.0175,-.145,.6275])*[1,.6,1],axis=1)/.0062)**2); al+=q[:,None]*[s*.0072,0,.0012]            # aletas de la nariz
        a,b=V(s*.064,-.040,.600),V(s*.010,-.052,.468); k=np.clip(((x0-a)@(b-a))/((b-a)@(b-a)),0,1); cu=a+k[:,None]*(b-a)+np.c_[s*.006*np.sin(k*np.pi),-.016*np.sin(k*np.pi),0*k]; dx=np.hypot(x0[:,0]-cu[:,0],.35*(x0[:,1]-cu[:,1])); q=np.exp(-(dx/.0075)**2)*ss(k,.0,.12)*(1-ss(k,.96,1.0))*(x0[:,1]<.0)*(np.abs(x0[:,0])<.075)*(x0[:,2]>.455); cor+=q[:,None]*[s*.0045,-.0105,0]
    q=np.exp(-((x0[:,2]-(zc-.004))/.0085)**2-(x0[:,0]/.028)**4)*(x0[:,1]<-.12)*(x0[:,2]<zc+.0015); lab[:,2]=.0085*q
    son[dien]=0; lab[dien]=0; e.x['nada']=np.zeros_like(x0)
    for nm,a in(('sonrie',son),('aletas',al),('cordones',cor),('labio_sube',lab)): v.x[nm]=a.astype(np.float32)
    # --- la sala
    pa=mat('pared',AMARILLO,var=(.5,.05),bump=((30,.05,'n'),),rough=.9,spec=.1); no=madera('nogal'); mo=mat('moqueta',OLIVA,var=(6,.25),bump=((160,.6,'n'),(30,.3,'n')),rough=1,spec=.05); bl=mat('blanco',(.80,.72,.55),rough=.5); la_=mat('laton',(.55,.33,.09),rough=.22); la_.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
    XP,YP,ZT=3.5,2.9,6.6
    mesh('suelo',[(-XP,-9,0),(XP,-9,0),(XP,YP,0),(-XP,YP,0)],[(0,1,2,3)],mo,False); mesh('fondo',[(-XP,YP,0),(XP,YP,0),(XP,YP,ZT),(-XP,YP,ZT)],[(0,1,2,3)],pa,False)
    for s in(-1,1): mesh('lado',[(s*XP,-3.2,0),(s*XP,YP,0),(s*XP,YP,ZT),(s*XP,-3.2,ZT)],[(0,1,2,3)],pa,False)
    caja3((0,YP-.03,.95),(XP,.03,.95),no,n='zocalo'); caja3((0,YP-.07,1.92),(XP,.07,.035),no); caja3((0,YP-.08,.12),(XP,.05,.12),no)
    for k in range(-3,5): caja3((k*.95-.475,YP-.075,1.02),(.05,.03,.82),no)
    for s in(-1,1): caja3((s*(XP-.03),0,.95),(.03,3.2,.95),no); caja3((s*(XP-.07),0,1.92),(.07,3.2,.035),no)
    xw,zw,aw,hw=-1.16,3.62,.74,1.20   # ventana a la izquierda y cartel gemelo a la derecha
    mesh('cielo',[(xw-aw,YP-.02,zw-hw),(xw+aw,YP-.02,zw-hw),(xw+aw,YP-.02,zw+hw),(xw-aw,YP-.02,zw+hw)],[(0,1,2,3)],mat('cielo',(1,.85,.55),emit=lambda N,L,c:(2.6,(1,.80,.48))),False)
    for x,mm in((xw,bl),(-xw,no)):
        for s in(-1,1): caja3((x+s*(aw+.03),YP-.08,zw),(.07,.09,hw+.10),mm); caja3((x,YP-.085,zw+s*(hw+.03)),(aw+.11,.095,.075),mm)
    for k in range(22): caja3((xw,YP-.10,zw+hw-.08-k*.108),(aw-.04,.040,.006),bl,.002,rot=(math.radians(38),0,0))
    caja3((xw,YP-.06,zw),(.03,.02,hw),bl)
    # cartel abstracto: colinas y sol, sin letras
    mesh('cartel',[(-xw-aw,YP-.03,zw-hw),(-xw+aw,YP-.03,zw-hw),(-xw+aw,YP-.03,zw+hw),(-xw-aw,YP-.03,zw+hw)],[(0,1,2,3)],mat('cp',(.78,.66,.42),rough=.8),False)
    for k,(cz_,r_,co) in enumerate(((.45,.46,(.62,.10,.03)),(.45,.32,(.80,.38,.05)),(.45,.18,(.84,.62,.20)))): an_=np.linspace(0,2*np.pi,65)[:-1]; mesh('d',np.c_[-xw+r_*np.cos(an_),np.full(64,YP-.034-.003*k),zw+cz_+r_*np.sin(an_)],[tuple(range(63,-1,-1))],mat('d',co,rough=.8),False)
    for k,(h0,am,co) in enumerate(((-.35,.16,(.20,.20,.04)),(-.65,-.14,(.09,.12,.03)),(-.95,.10,(.17,.012,.028)))): xs=np.linspace(-aw,aw,30); to=h0+am*np.sin(xs*2.6+k); mesh('c',np.r_[np.c_[-xw+xs,np.full(30,YP-.045-.003*k),zw+to],np.c_[-xw+xs,np.full(30,YP-.045-.003*k),np.full(30,zw-hw)]],[(i_,i_+1,i_+31,i_+30) for i_ in range(29)],mat('c',co,rough=.8),False)
    # lámpara colgante, escritorio, sillas y cosas de la mesa
    zl_=3.75; torno([(.02,.50),(.03,.42),(.10,.40),(.30,.28),(.44,.06),(.46,0),(.44,.0),(.28,.25),(.05,.36)],mat('pantalla',OLIVA,rough=.35,coat=.4),(0,.3,zl_)); caja3((0,.3,zl_+2.0),(.008,.008,1.6),la_); b_=mesh('bombilla',iv*.13,if_,mat('bomb',(1,.9,.7),emit=lambda N,L,c:(5,(1,.80,.45)))); b_.location=(0,.3,zl_+.10)
    M2=ME*S; caja3((0,.10,M2-.035),(.86,.74,.035),no,.02,n='mesa'); caja3((0,.36,M2-.19),(.76,.40,.12),no,.01)
    for sx in(-1,1):
        for sy in(-.50,.70): torno([(.030,0),(.034,.05),(.058,M2-.08)],no,(sx*.74,sy,0),16)
    caja3((0,-.045,M2-.19),(.26,.012,.075),madera('n2',(.22,.085,.032)),.008); torno([(.0,.03),(.022,.028),(.026,.012),(.012,0)],la_,(0,-.075,M2-.19),20).rotation_euler=(math.radians(90),0,0)
    cr=mat('cromo',(.86,.85,.82),rough=.05); cr.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1; t_=np.linspace(np.pi/2,0,14); torno([(0,.112),(.014,.110),(.016,.092),(.006,.088)]+[(.082*math.cos(a),.022+.064*math.sin(a)) for a in t_]+[(.092,.018),(.096,0)],cr,(.02,-.32,M2))
    ta=mat('taza',(.13,.15,.03),rough=.2,coat=.7); torno([(0,.01),(.052,.0),(.060,.02),(.066,.17),(.060,.17),(.054,.03),(0,.025)],ta,(.42,.02,M2));
    si=mat('tapizado',(.105,.115,.022),bump=((60,.3,'n'),),rough=.7)
    for s in(-1,1):
        cx=s*XV*S; caja3((cx-s*.05,0,.44*S),(.44,.44,.07),si,.06); caja3((cx+s*.44,0,.80*S),(.055,.40,.44),si,.05,rot=(0,s*math.radians(9),0))
        for a in(-1,1):
            for b in(-1,1): torno([(.020,0),(.032,.42*S)],no,(cx+a*.34,b*.34,0),12)
        caja3((cx+s*.44,0,.52*S),(.030,.05,.25),no,.01,rot=(0,s*math.radians(9),0))
    # haces de sol que entran por la persiana y rayas de luz en la pared de detrás de Vera
    hv_,ha=[],[]
    for k in range(5):
        z0=zw+hw-.25-k*.55; a=np.array([(xw-.7,YP-.2,z0),(xw+.7,YP-.2,z0),(xw+2.9,-1.0,z0-3.0),(xw+1.3,-1.0,z0-3.0)]); n1,n2=14,10; U,W=np.meshgrid(np.linspace(0,1,n1),np.linspace(0,1,n2),indexing='ij'); p=(1-W)[...,None]*((1-U)[...,None]*a[0]+U[...,None]*a[1])+W[...,None]*((1-U)[...,None]*a[3]+U[...,None]*a[2]); i,j=np.meshgrid(np.arange(n1-1),np.arange(n2-1),indexing='ij'); hv_.append((p.reshape(-1,3),np.stack([i*n2+j,(i+1)*n2+j,(i+1)*n2+j+1,i*n2+j+1],-1).reshape(-1,4))); ha.append((np.sin(U*np.pi)**1.5*(1-W)**1.2*ss(W,0,.08)).ravel())
    haz=mesh('haz',*join(hv_),brillo('haz',(1,.78,.42),.20),attrs={'a':np.concatenate(ha)}); haz.visible_shadow=False
    rv=[];
    for k in range(9): z0=2.45+k*.17; rv.append((np.array([(-XP+.02,-1.3,z0),(-XP+.02,.2,z0+.30),(-XP+.02,.2,z0+.39),(-XP+.02,-1.3,z0+.09)]),np.array([(0,1,2,3)])))
    ry=mesh('rayas_sol',*join(rv),brillo('rs',(1,.72,.30),.30),False,attrs={'a':np.ones(36)}); ry.visible_shadow=False
    P_=mat('planta',(.06,.13,.035),var=(3,.3),rough=.4); torno([(.0,.0),(.17,.0),(.23,.40),(.20,.40),(.19,.34),(0,.34)],mat('maceta',(.55,.20,.09),rough=.7),(-XP+.42,1.15,0))
    for k in range(11): an_=k*2.4; h_=1.5+.5*math.sin(k*1.7); q=curve([(0,0,.3),(.05*math.cos(an_),.05*math.sin(an_),.3+h_*.5),(.16*math.cos(an_),.16*math.sin(an_),.3+h_)],14); w=.055*np.sin(np.linspace(.35,np.pi,14)); l_=V(-math.sin(an_),math.cos(an_),0); vv=np.r_[q-l_*w[:,None],q+l_*w[:,None]]; o=mesh('hoja_p',vv,[(i_,i_+1,i_+15,i_+14) for i_ in range(13)],P_); o.location=(-XP+.42,1.15,0)
    # luces: ventana cálida a la izquierda, relleno suave y borde desde la ventana del fondo
    area((-3.0,-5.6,4.4),(0,0,2.0),2.6,560,(1,.84,.60)); area((3.2,-5.8,3.2),(0,0,2.0),3,210,(1,.90,.76)); area((xw+.2,2.2,4.6),(0,-.2,2.0),1.4,190,(1,.80,.50)); area((0,.3,5.2),(0,.2,0),.8,60,(1,.80,.5))
    kc=area((.15,-1.5,3.1),(-1.3,0,2.35),.9,0,(1,.92,.80)); kr=area((-2.5,1.3,3.0),(-1.3,0,2.4),.7,0,(1,.80,.52)); kf=area((.35,1.3,2.2),(-1.3,0,2.3),1.1,0,(.86,.92,1))
    po=dust(90,(-1.8,-1.4,1.2),(1.8,2.2,4.8),.0065,(1,.86,.55),1.5); perf=[o for o,_ in e.partes]+e.ojos+[e.pelo]+[o for o,_ in hojas+cab_]
    lugar=lambda p,E,g:(lambda a:np.array([p[0]*math.cos(a)-p[1]*math.sin(a),p[0]*math.sin(a)+p[1]*math.cos(a),p[2]]))(math.radians(g))+np.array(E.location)
    v.poner({**pv,'neck01':(-2,0,0)}); cara=lugar(v.punto('ojo')*[0,1,1],Ev,90); print('cara',cara.round(3)); v_ih=v.hue.index('head'); piel_v=v.partes[0][0].data.materials[0].node_tree
    def mover(t,u,toma):
        k=ss(t,.10,.85); a,b,f=(claves[0],claves[1],k*2) if k<.5 else (claves[1],claves[2],k*2-1); pose=mezclar(a,b,f); hab=ss(t,.9,1.1)*(.5+.5*math.sin((t-.9)*15))*(1-ss(t,2.1,2.4)); as_=math.sin(max(0,t-.75)*7.5)*ss(t,.75,.95)*(1-ss(t,1.9,2.3)); t2=toma=='t2'
        for o in perf: o.hide_render=t2
        haz.hide_render=t2
        for o in po: o.hide_render=t2 and abs(o.location[1])<.5 and o.location[0]>-2.1
        kc.data.energy,kr.data.energy,kf.data.energy=(20,60,9) if t2 else (0,0,0)
        if not t2:
            e.poner({**pose,'spine03':(3-5*k,0,0),'neck01':(6-4*k,0,0),'head':(8*(1-k)+3*math.sin(t*4)*hab,0,3*k),'jaw':(7*hab,0,0)},{'eyebrows-left-up':.7*k,'eyebrows-right-up':.7*k,'mouth-depression':.3},mirada=(0,-9,1.6))
            for o,p in hojas: setv(o,(p@e.R[iw].T+e.t[iw]+e.des)*S)
            for o,p in cab_: setv(o,(p@e.R[ih].T+e.t[ih]+e.des)*S)
        w=ss(t,2.45,3.15); w2=ss(t,2.75,3.7); tem=w2*math.sin(t*43); par=math.exp(-((t-1.35)/.06)**2)
        ge={'sonrie':1.0,'mouth-corner-puller':.45,'eye-left-slit':.40*(1-w),'eye-right-slit':.40*(1-w),'cerrar_ojos':par,'eye-left-opened-up':1.15*w,'eye-right-opened-up':1.15*w,'eyebrows-left-up':.75*w,'eyebrows-right-up':.75*w,'eyebrows-left-inner-up':.5*w2,'eyebrows-right-inner-up':.5*w2,
            'nose-left-dilatation':.45*w,'nose-right-dilatation':.45*w,'aletas':w*(1+.12*math.sin(t*22)),'cordones':1.15*w,'neck-platysma':.35*w,'labio_sube':1.1*w2}
        v.poner({**pv,'spine03':(-2+.5*math.sin(t*2),0,0),'neck01':(-2-2*w,0,0),'head':(5*max(0,as_)-1*w+.25*tem,0,.25*tem),'jaw':(5.2*w2,0,0)},ge,mirada=(0,-9,1.4 if t2 else 1.7),mover=(0,0,.002*math.sin(t*2)+.004*w))
        piel_v.nodes['CUELLO'].outputs[0].default_value=w*(1+.08*math.sin(t*19))
        for o,c in zip(per,ore): setv(o,((c+iv*.0052)@v.R[v_ih].T+v.t[v_ih]+v.des)*S)
        drift(po,t,(0,0,.05),.03)
    cx,cy,cz2=cara
    return mover,{'t1':vista((0,-9.4,1.95),(0,0,1.92),(0,-7.9,1.95),(0,0,1.86),foco=(0,-.05,2.2),foco2=(0,-.05,2.2),lente=50,f=2.8),
        't2':vista((cx+1.08,cy,cz2-.36),(cx,cy,cz2-.27),(cx+.92,cy,cz2+.01),(cx,cy,cz2-.085),foco=(cx+.06,cy,cz2-.1),foco2=(cx+.06,cy,cz2),lente=50,f=6)}
