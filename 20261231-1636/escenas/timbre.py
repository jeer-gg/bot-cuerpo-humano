from lib import *
from humano import *
import humano
from mathutils import Matrix, Euler, Vector

BURDEOS=(.17,.012,.028); CREMA=(.74,.62,.42); CASTANO=(.050,.022,.010); AMARILLO=(.78,.50,.105); NOGAL=(.17,.062,.022); OLIVA=(.105,.115,.022)


def giro3(g):
    a,b,c=(math.radians(x) for x in g); X=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); Y=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]); Z=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]); return Z@X@Y
def eje_giro(g,e):
    """Giro de g grados alrededor de e, en doble precisión y con los ángulos en el orden que usa humano.py."""
    e=np.asarray(e,float)/np.linalg.norm(e); K=np.array([[0,-e[2],e[1]],[e[2],0,-e[0]],[-e[1],e[0],0]]); w=math.radians(g); R_=np.eye(3)+math.sin(w)*K+(1-math.cos(w))*K@K
    return math.degrees(math.asin(np.clip(R_[2,1],-1,1))),math.degrees(math.atan2(-R_[2,0],R_[2,2])),math.degrees(math.atan2(-R_[0,1],R_[1,1]))
uni=lambda v:np.asarray(v,float)/np.linalg.norm(v)


class Persona(Humano):
    """Vera: manga larga burdeos con solapas y blusa crema, pelo con raya al medio y moño bajo."""
    def _alturas(self):
        a=super()._alturas(); return (*a[:3],a[4]+(a[3]-a[4])*2.60,a[4])
    def _recogido(self,r,n,gro,g,ojo):
        from scipy.spatial.transform import Rotation
        fuera=self._choque(False); m=len(r); capa=(.0015+.0050*g.random(m))[:,None]; mono=np.array([0,ojo[1]+.172,ojo[2]-.012]); nn=22; q=r; pt=[r]
        sg=np.where(r[:,0]>.0,1.,-1.); de=ss(ojo[1]+.13-r[:,1],0,.06)*ss(r[:,2],ojo[2]+.03,ojo[2]+.07)
        paso=np.c_[sg*(.062+.012*g.random(m)),np.maximum(r[:,1]+.055,ojo[1]+.075),np.full(m,ojo[2]+.048)]
        for i in range(nn-1):
            k=(de*(1-ss(i,3,11)))[:,None]; meta=paso*k+(mono+g.normal(0,.005,(m,3)))*(1-k); q=q+(meta-q)/(nn-1-i)*(1+.8*k)
            if i<nn-3: q=fuera(q,capa*min(1,(i+1)/3),.4)
            pt.append(q)
        return self._cinta(np.stack(pt,1),gro)
    def vestir(self,ropa=BURDEOS,blusa=CREMA,z0=.30,abre=.24,sol=.034):
        for o,B in self.partes:
            if o.name.split('.')[0]!='camiseta': continue
            p=B@self.v0; d=np.where(p[:,1]<-.02,abre*(p[:,2]-z0)-np.abs(p[:,0]),-.3).astype(np.float32); a=o.data.attributes.new('dv','FLOAT','POINT'); a.data.foreach_set('value',d)
            o.modifiers['arrugas'].strength*=.45; m=o.data.materials[0]; N,L=m.node_tree.nodes,m.node_tree.links; P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); at=N.new('ShaderNodeAttribute'); at.attribute_name='dv'
            r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; c=lambda k:(*[x*k for x in ropa],1); u=lambda x:.5+x*5; L.new(nodo_mat(N,L,'ADD',nodo_mat(N,L,'MULTIPLY',at.outputs['Fac'],5),.5),r.inputs[0])
            e[0].position=u(-sol-.003); e[0].color=c(1); e[1].position=u(.0015); e[1].color=(*blusa,1)
            for x,col in ((-sol-.0012,c(.25)),(-sol+.0012,c(.25)),(-sol+.003,c(1.35)),(-.003,c(1.35)),(-.001,c(.3))): q=e.new(u(x)); q.color=col
            L.new(r.outputs[0],P.inputs['Base Color'])
    def pecas(self):
        for o,us in self.partes:
            if o.name.split('.')[0]!='piel': continue
            z=self.v0[us]; w=np.exp(-((z[:,2]-.642)/.020)**2)*(z[:,1]<-.095); a=o.data.attributes.new('peca','FLOAT','POINT'); a.data.foreach_set('value',w.astype(np.float32))
            m=o.data.materials[0]; N,L=m.node_tree.nodes,m.node_tree.links; M=lambda *x: nodo_mat(N,L,*x); P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); s=P.inputs['Base Color'].links[0].from_socket
            co=N.new('ShaderNodeAttribute'); co.attribute_name='pos0'; vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=250; L.new(co.outputs['Vector'],vo.inputs['Vector']); se=N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'],se.inputs[0])
            q=N.new('ShaderNodeMapRange'); q.inputs[1].default_value=.32; q.inputs[2].default_value=.16; L.new(vo.outputs['Distance'],q.inputs[0]); pe=N.new('ShaderNodeAttribute'); pe.attribute_name='peca'
            x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(M('MULTIPLY',M('MULTIPLY',q.outputs[0],M('GREATER_THAN',se.outputs[0],.45)),M('MULTIPLY',pe.outputs['Fac'],.65)),x.inputs[0]); L.new(s,x.inputs[6]); x.inputs[7].default_value=(.17,.055,.022,1); L.new(x.outputs[2],P.inputs['Base Color'])
    def fk(self,pose):
        R_=np.zeros((len(self.hue),3,3)); t=np.zeros((len(self.hue),3))
        for i,h in enumerate(self.hue):
            pa=self.pad[i]; A,b=(R_[pa],t[pa]) if pa>=0 else (np.eye(3),np.zeros(3)); r=giro3(pose[h]) if h in pose else np.eye(3); R_[i]=r@A; t[i]=A@self.cab[i]+b-R_[i]@self.cab[i]
        d=-(R_[self.ic]@self.cab[self.ic]+t[self.ic]); return lambda n,cola=False:(lambda i:R_[i]@(self.cola if cola else self.cab)[i]+t[i]+d)(self.hue.index(n))


def torno(perfil,m,c=(0,0,0),seg=64,n='torno'):
    p=np.asarray(perfil,float); a=np.arange(seg)*2*np.pi/seg; v=np.stack([p[:,:1]*np.cos(a),p[:,:1]*np.sin(a),np.repeat(p[:,1:],seg,1)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(len(p)-1),np.arange(seg),indexing='ij'); k=(j+1)%seg
    o=mesh(n,v,np.stack([i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j],-1).reshape(-1,4),m); o.location=c; return o
def madera(n,c=NOGAL,esc=1.):
    m=mat(n,c,rough=.30,coat=.45); N,L=m.node_tree.nodes,m.node_tree.links; P=next(x for x in N if x.type=='BSDF_PRINCIPLED'); co=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35*esc,3.6*esc,3.6*esc); L.new(co.outputs['Object'],mp.inputs[0])
    t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=9; t.inputs['Distortion'].default_value=1.3; L.new(mp.outputs[0],t.inputs['Vector']); r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.33; e[0].color=(*[x*.40 for x in c],1); e[1].position=.68; e[1].color=(*[x*1.8 for x in c],1); L.new(t.outputs[0],r.inputs[0]); L.new(r.outputs[0],P.inputs['Base Color'])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.25; b.inputs['Distance'].default_value=.02; L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],P.inputs['Normal']); return m


def neutro(m,c):
    """El mismo material, pero de otro color cuando se ve reflejado."""
    N,L=m.node_tree.nodes,m.node_tree.links; P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); i=P.inputs['Base Color']; s=i.links[0].from_socket; x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(N.new('ShaderNodeLightPath').outputs['Is Glossy Ray'],x.inputs[0]); L.new(s,x.inputs[6]); x.inputs[7].default_value=(*c,1); L.new(x.outputs[2],i)


def construir():
    reset(**R); world((.60,.44,.20),.55); s_=bpy.context.scene; s_.cycles.glossy_bounces=2; s_.cycles.max_bounces=3; g=np.random.default_rng(5)
    # --- mesa, pared y ventana de la sala
    mesh('mesa',[(-9,-9,0),(9,-9,0),(9,4.6,0),(-9,4.6,0)],[(0,1,2,3)],madera('nogal'),False); mesh('canto',[(-9,4.6,0),(9,4.6,0),(9,4.6,-1),(-9,4.6,-1)],[(0,1,2,3)],madera('n3'),False)
    pa=mat('pared',AMARILLO,rough=.9,spec=.1); mesh('fondo',[(-16,13,-8),(16,13,-8),(16,13,16),(-16,13,16)],[(0,1,2,3)],pa,False); mesh('zoc',[(-16,12.9,-8),(16,12.9,-8),(16,12.9,.9),(-16,12.9,.9)],[(0,1,2,3)],madera('n4',(.13,.045,.016),.3),False)
    for s in(-1,1): mesh('lado',[(s*13,-14,-8),(s*13,13,-8),(s*13,13,16),(s*13,-14,16)],[(0,1,2,3)],pa,False)
    mesh('atras',[(-16,-14,-8),(16,-14,-8),(16,-14,16),(-16,-14,16)],[(0,1,2,3)],pa,False); mesh('techo',[(-16,-14,15),(16,-14,15),(16,13,15),(-16,13,15)],[(0,1,2,3)],mat('techo',(.62,.50,.28),rough=.9),False)
    neutro(pa,(.50,.49,.47)); neutro(bpy.data.materials['techo'],(.40,.42,.45))   # en el cromo la sala se refleja plateada, con techo oscuro
    luzv=mat('ventana',(1,.85,.55),emit=lambda N,L,c:(3.2,(1,.82,.52)))
    for k in range(9): z=3.0+k*.62; mesh('v',[(-4.6,12.8,z),(-1.5,12.8,z),(-1.5,12.8,z+.40),(-4.6,12.8,z+.40)],[(0,1,2,3)],luzv,False)   # la persiana, muy desenfocada
    for k in range(7): z=2.2+k*1.05; mesh('v2',[(-12.8,-3.5,z),(-12.8,3.8,z),(-12.8,3.8,z+.72),(-12.8,-3.5,z+.72)],[(0,1,2,3)],luzv,False)  # la que se refleja alargada en el cromo
    # --- timbre: base, cúpula y pulsador
    cr=mat('cromo',(.80,.85,.92),rough=.03); cr.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1; cr2=mat('cromo2',(.74,.79,.86),rough=.10); cr2.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
    # el centro del cromo refleja como un espejo menos curvo: la cara sale grande y se sigue comprimiendo hacia el canto
    N,L=cr.node_tree.nodes,cr.node_tree.links; ge_=N.new('ShaderNodeNewGeometry'); F_=uni((0,-.84,.54)); vm=lambda op,a,b,k=None:(lambda q:(setattr(q,'operation',op),L.new(a,q.inputs[0]),setattr(q.inputs[1],'default_value',b) if isinstance(b,tuple) else L.new(b,q.inputs[1]),q)[3])(N.new('ShaderNodeVectorMath'))
    do_=vm('DOT_PRODUCT',ge_.outputs['Normal'],tuple(F_)); mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'
    for i_,x_ in enumerate((.05,.95,0.,.62)): mr.inputs[i_+1].default_value=x_
    L.new(do_.outputs['Value'],mr.inputs[0]); es=N.new('ShaderNodeVectorMath'); es.operation='SCALE'; es.inputs[0].default_value=tuple(F_); L.new(mr.outputs[0],es.inputs['Scale']); su=vm('ADD',ge_.outputs['Normal'],es.outputs[0]); no=N.new('ShaderNodeVectorMath'); no.operation='NORMALIZE'; L.new(su.outputs[0],no.inputs[0]); L.new(no.outputs[0],cr.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    RD,ZB=1.18,.24; a=np.linspace(np.pi/2,0,60); torno([(.0,ZB+1.10)]+[(max(.001,RD*math.cos(x)),ZB+1.10*math.sin(x)) for x in a]+[(RD+.03,ZB-.02),(RD+.03,ZB-.055),(RD-.03,ZB-.07),(.6,ZB-.07)],cr,seg=160,n='cupula')
    torno([(.0,.20),(1.16,.20),(1.22,.17),(1.24,.10),(1.32,.075),(1.34,.03),(1.32,0),(0,0)],mat('base',(.035,.022,.016),rough=.25,coat=.7),seg=96,n='base'); bot=torno([(0,.30),(.10,.292),(.155,.25),(.165,.20),(.14,.165),(.065,.15),(.06,-.05)],cr2,(0,0,ZB+1.10),n='pulsador'); torno([(.20,-.02),(.20,.02),(.13,.045),(.07,.05)],cr2,(0,0,ZB+1.10),n='collar')
    # lo que el cromo refleja de la sala: zócalo de nogal con moldura y un marco de puerta a la espalda de Vera
    zo,mo=madera('n5',(.13,.045,.016),.3),mat('mold',(.60,.50,.32),rough=.6)
    for s in(-1,1): mesh('zl',[(s*12.9,-14,-8),(s*12.9,13,-8),(s*12.9,13,2.6),(s*12.9,-14,2.6)],[(0,1,2,3)],zo,False); mesh('ml',[(s*12.8,-14,2.6),(s*12.8,13,2.6),(s*12.8,13,3.1),(s*12.8,-14,3.1)],[(0,1,2,3)],mo,False)
    mesh('za',[(-16,-13.9,-8),(16,-13.9,-8),(16,-13.9,2.6),(-16,-13.9,2.6)],[(0,1,2,3)],zo,False); mesh('ma',[(-16,-13.8,2.6),(16,-13.8,2.6),(16,-13.8,3.1),(-16,-13.8,3.1)],[(0,1,2,3)],mo,False); mesh('pu',[(8.4,-13.7,-8),(12.4,-13.7,-8),(12.4,-13.7,11),(8.4,-13.7,11)],[(0,1,2,3)],zo,False)
    # --- taza oliva
    ta=mat('taza',(.070,.078,.012),var=(3,.12),rough=.16,coat=.8); torno([(0,.03),(.42,.0),(.50,.05),(.55,.30),(.57,1.05),(.55,1.09),(.52,1.05),(.50,.35),(.40,.12),(0,.10)],ta,(1.42,2.5,0)); q=curve([(0,.0,.86),(.36,0,.88),(.44,0,.58),(.30,0,.28),(-.03,0,.24)],24)+V(1.42+.54,2.5,0); mesh('asa',*tube(q,.07,12),ta)
    # --- Vera inclinada sobre la mesa: solo existe para el reflejo (la cámara no la ve), así el cromo la deforma de verdad
    E=72.; v=Persona(genero=0,edad=.32,rasgos=(.55,.25,.2),tono='trigueno',pelo='recogido',color_pelo=CASTANO,iris=(.13,.06,.02),ropa=BURDEOS,centro='head',escala=E); v.vestir(); v.pecas(); v0=v.v0; D=humano._datos()
    el=math.radians(55); di=V(0,math.cos(el),-math.sin(el)); up=V(0,math.sin(el),math.cos(el)); cen=V(0,0,ZB+.45); cara=cen-di*4.4; Ro=np.stack([V(-1,0,0),-di,up],1); Ev=bpy.data.objects.new('Ev',None); bpy.context.scene.collection.objects.link(Ev); Ev.rotation_euler=Matrix(Ro.tolist()).to_euler(); Se=V(1.06,.72,1.0); Ev.scale=Se; Ev.location=cara-Ro@(Se*V(0,-.111*E,.008*E))   # menos fondo: así la nariz no tapa el resto y la cara llena la cúpula
    ore=[np.array([s*(np.abs(v0[D['m_orejas']>.5][:,0]).max()-.012),-.064,.609]) for s in(-1,1)]; iv,if_=ico(4); per=[mesh('perla',iv,if_,mat('perla',(.86,.80,.70),rough=.16,coat=1)) for _ in ore]
    for o in [o for o,_ in v.partes]+v.ojos+[v.pelo]+per: o.parent=Ev; o.visible_camera=False; o.visible_shadow=False; o.visible_diffuse=False
    for o,_ in v.partes:
        if o.name.startswith(('dientes','lengua')): o.hide_render=True   # labios sellados: que no asome nada
    bul=np.zeros_like(v0); ap=np.zeros_like(v0); dien=np.unique(np.r_[D['f_dientes_a'].ravel(),D['f_dientes_b'].ravel(),D['f_lengua'].ravel()]).astype(int)
    for s in(-1,1):
        w=np.exp(-(np.linalg.norm((v0-[s*.045,-.122,.609])*[1,.75,.92],axis=1)/.0205)**2); bul+=w[:,None]*[s*.0135,-.0200,.0020]
    dz=v0[:,2]-.603; pl=(1-ss(np.abs(dz),.010,np.where(dz>0,.021,.026)))*(1-ss(np.abs(v0[:,0]),.024,.036))*(v0[:,1]<-.105); ap[:,2]=-dz*.76*pl; ap[:,1]=.0100*pl*np.exp(-(dz/.012)**2)   # los labios se pliegan hacia dentro hasta ser una línea
    bul[dien]=0; ap[dien]=0; v.x['mofletes']=bul.astype(np.float32); v.x['apretar']=ap.astype(np.float32)
    # --- la mano derecha de Vera con el lápiz
    EM=10.; m=Persona(genero=0,edad=.32,rasgos=(.55,.25,.2),tono='trigueno',pelo=None,ropa=BURDEOS,centro='finger3-1.R',escala=EM); hu=m.hue; c=lambda n:m.cab[hu.index(n+'.R')]; co=lambda n:m.cola[hu.index(n+'.R')]
    ib=[i for i,x in enumerate(hu) if x.endswith('.R') and (x[:-2] in('lowerarm01','lowerarm02','wrist') or 'finger' in x or 'metacarpal' in x)]; br=(m.w*np.isin(m.wi,ib)).sum(1)
    for o,us in m.partes:
        n=o.name.split('.')[0]
        if n not in('piel','camiseta'): o.hide_render=True; continue
        w=br[us] if us.ndim==1 else us@br; G=o.vertex_groups.new(name='brazo'); G.add([int(i) for i in np.where(w>.5)[0]],1.,'REPLACE'); k=o.modifiers.new('solo','MASK'); k.vertex_group='brazo'; o.modifiers.move(len(o.modifiers)-1,0)
    for o in m.ojos+[m.pelo]: o.hide_render=True
    d0=uni(c('finger3-1')-c('wrist')); tr=c('finger2-1')-c('finger5-1'); n0=np.cross(d0,tr); n0=uni(n0*np.sign(n0@(uni(co('finger3-3')-c('finger3-1'))-d0))); lat=uni(tr-d0*(tr@d0)); eje=np.cross(d0,n0)
    from scipy.optimize import least_squares
    # las yemas de los cuatro dedos se apoyan en una misma recta (el lápiz) y el pulgar lo empuja por el lado contrario
    rm=.0052; la_e=lat
    def dedo(f,q1,q2): return {f'finger{f}-{j+1}.R':eje_giro(x,eje) for j,x in enumerate((q1,q2,.5*q2))}
    def apoyo(f,q1,q2):
        q=m.fk(dedo(f,q1,q2)); th=math.radians(q1+1.5*q2); return .45*q(f'finger{f}-3.R')+.55*q(f'finger{f}-3.R',True)+(n0*math.cos(th)-d0*math.sin(th))*(rm+.0065)
    ref=apoyo(3,55,47); pd=n0*math.cos(math.radians(125))-d0*math.sin(math.radians(125)); empuje=uni(-pd); cen_p=ref+la_e*(np.mean([apoyo(f,55,47)@la_e for f in(2,3)])-ref@la_e); dobs=(0,.18,.36,.54); agarre=[]
    comba=lambda x,k:-k*(np.sqrt(x*x+.04)-.2)+.055*k        # flecha del lápiz (unidades de escena) según la distancia al pulgar
    for k in dobs:   # los dedos tiran de los extremos: siguen al lápiz mientras se curva
        b_={}
        for f in(2,3,4,5):
            pr=cen_p+empuje*comba((apoyo(f,55,47)-cen_p)@la_e*EM,k)/EM; so=least_squares(lambda x:np.r_[(lambda w:w-la_e*(w@la_e))(apoyo(f,*x)-pr)*300,(x-[55,47])*.01],[55.,47.],max_nfev=12).x; b_.update(dedo(f,*so))
        agarre.append(b_)
    base=agarre[0]
    blanco=cen_p-empuje*(rm+.0050)
    ta_=uni(co('finger1-3')-c('finger1-2')); ej2=uni(np.cross(ta_,n0*.6-lat*.8))
    def pulgar(x): e2=giro3(x[:3])@ej2; return {**base,'finger1-1.R':tuple(x[:3]),'finger1-2.R':eje_giro(x[3],e2),'finger1-3.R':eje_giro(x[4],e2)}
    fp_=lambda x:np.r_[(m.fk(pulgar(x))('finger1-3.R',True)-blanco)*60,x[:3]*.004,(x[3:]-[14,22])*.008]; sol=min((least_squares(fp_,x0,max_nfev=30,bounds=([-90]*3+[-8,-8],[90]*3+[60,62])) for x0 in([5.,5.,5.,14.,22.],[40.,0.,-40.,20.,30.],[-40.,20.,30.,20.,30.],[10.,45.,-20.,30.,30.],[-20.,-45.,20.,30.,30.])),key=lambda r_:r_.cost); mano=pulgar(sol.x); print('pulgar',np.linalg.norm(m.fk(mano)('finger1-3.R',True)-blanco).round(4),sol.x.round(1))
    dT,nT=uni((-.50,.84,.10)),V(-.10,-.50,.86); nT=uni(nT-dT*(nT@dT)); Rm=np.stack([dT,nT,np.cross(dT,nT)],1)@np.stack([d0,n0,np.cross(d0,n0)],1).T; Em=bpy.data.objects.new('Em',None); bpy.context.scene.collection.objects.link(Em); Em.rotation_euler=Matrix(Rm.tolist()).to_euler(); pos=V(.075,-2.80,.50); Em.location=pos-Rm@(cen_p*EM)
    for o,_ in m.partes: o.parent=Em
    # lápiz: hexagonal, con goma, virola y mordiscos; s = a lo largo, centrado en el pulgar
    LP,rp=1.75,.054; ns,nc=150,24; s=np.linspace(-LP*.56,LP*.44,ns); an=np.arange(nc)*2*np.pi/nc; hexa=1/np.cos((an+np.pi/6)%(np.pi/3)-np.pi/6)*.93; S_,A_=np.meshgrid(s,an,indexing='ij'); fin=s[-1]-S_; ini=S_-s[0]
    r=rp*np.where(fin<.30,1.02,hexa[None]); r=np.where((fin<.30)&(fin>.13),rp*(1.05+.05*np.sin(fin*150)),r); r=np.where(fin<.05,rp*np.sqrt(np.clip(1-((.05-fin)/.055)**2,.02,1)),r); r=np.where(ini<.26,rp*np.clip(ini/.26,.03,1)*.98,r)
    mor=np.zeros_like(r)
    for k in range(16): mor+=np.exp(-((fin-g.uniform(.33,.60))/.018)**2-((np.angle(np.exp(1j*(A_-g.uniform(0,6.28)))))/.45)**2)
    r=r*(1-.26*np.clip(mor,0,1)); col=np.tile(V(.66,.33,.015),(ns,nc,1)); col[(np.abs(A_%(np.pi/3)-np.pi/6)>.44)]*=.75; col=np.where((mor>.45)[...,None],V(.50,.30,.14),col); col=np.where((fin<.30)[...,None],V(.55,.45,.25),col); col=np.where((fin<.13)[...,None],V(.62,.16,.14),col); col=np.where((ini<.26+.03*np.abs(np.sin(A_*3)))[...,None],V(.62,.42,.22),col); col=np.where((ini<.085)[...,None],V(.02,.02,.022),col)
    i,j=np.meshgrid(np.arange(ns-1),np.arange(nc),indexing='ij'); k=(j+1)%nc; lf=np.stack([i*nc+j,i*nc+k,(i+1)*nc+k,(i+1)*nc+j],-1).reshape(-1,4); lap=mesh('lapiz',np.zeros((ns*nc,3)),lf,mat('lapiz',attr='Col',rough=.32,coat=.4,bump=((40,.08,'n'),)),attrs={'Col':col.reshape(-1,3)})
    aL,bL=uni(Rm@la_e),uni(Rm@empuje); cL=np.cross(aL,bL)
    def curva(k):
        w_=.20; z=-k*(np.sqrt(s*s+w_*w_)-w_); L_=np.r_[0,np.cumsum(np.hypot(np.diff(s),np.diff(z)))]; f_=(s[-1]-s[0])/L_[-1]; return s*(1-.35*k*k*.5)*min(1,f_*1.0),z
    ast=[mesh('astilla',V((0,0,0),(.05,.008,0),(.045,-.008,.006),(0,-.004,.010))if 0 else np.array([(0,0,0),(.05,.008,0),(.045,-.008,.006),(0,-.004,.010)]),[(0,1,2),(0,2,3),(0,3,1),(1,3,2)],mat('ast',(.62,.40,.16) if k%2 else (.66,.33,.015),rough=.6),False) for k in range(16)]; va=np.c_[g.uniform(-.7,.7,16),g.uniform(-.5,.3,16),g.uniform(.2,1.1,16)]; ga_=g.uniform(-9,9,(16,3))
    # fibras levantadas en el punto de rotura, por el lado que se estira (opuesto al pulgar)
    fib=[]; fa=g.uniform(-1.25,1.25,26); fs=g.uniform(-.06,.06,26); fd=np.where(g.random(26)<.5,-1.,1.); fl=g.uniform(.07,.19,26); fu=g.uniform(.25,.95,26); fibra=mesh('fibras',np.zeros((26*4,3)),np.concatenate([np.array([(0,1,3),(1,2,3),(2,0,3)])+4*k for k in range(26)]),mat('fibra',(.62,.40,.17),rough=.7),False)
    # --- luces: ventana a la izquierda, contraluz y relleno para la mano
    area((-5.0,-1.6,4.2),(0,-.8,.8),2.2,900,(1,.88,.68)); area((3.6,-4.4,3.0),(.2,-2,.6),1.8,220,(1,.90,.76)); area((2.6,3.4,3.6),(0,-1,.5),1.6,230,(1,.82,.54)); rel=[area((-7.5,1.6,5.0),tuple(cara),2.6,1250,(1,.94,.85)),area((6.5,1.2,2.6),tuple(cara),2.0,380,(1,.88,.74))]; area((-6,5,10),(0,13,5),4,1100,(1,.82,.55))
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.visible_glossy=False   # en el cromo solo se refleja la ventana, no los focos
    for o in [o for o,_ in m.partes]+[lap,fibra]+ast: o.visible_glossy=False   # la mano reflejada taparía justo los labios
    po=dust(60,(-1.8,-3.2,.3),(1.8,3,3.6),.010,(1,.86,.55),1.4); ih=v.hue.index('head')
    def mover(t,u,toma):
        a_=ss(t,.0,.55); f=ss(t,.10,1.25); tem=ss(t,.4,1.0)*(1-.5*ss(t,1.3,1.4)); cru=ss(t,1.27,1.33); par=math.exp(-((t-1.40)/.07)**2)
        ge={'mouth-depression':.55*a_,'mouth-compression':.5*a_,'apretar':a_,'mofletes':1.15*f*(1+.04*math.sin(t*23)),'eye-left-slit':.35*a_,'eye-right-slit':.35*a_,'eyebrows-left-down':.8*a_,'eyebrows-right-down':.8*a_,'eyebrows-left-inner-up':.35*f,'eyebrows-right-inner-up':.35*f,'nose-left-dilatation':.5*f,'nose-right-dilatation':.5*f,'cerrar_ojos':.9*par}
        v.poner({**POSES['de_pie'],'head':(1.2*tem*math.sin(t*33),1.0*tem*math.sin(t*27),2*math.sin(t*2.2))},ge,mirada=(1.,-70,-9),mover=(.0012*tem*math.sin(t*41),0,.0012*tem*math.sin(t*37)))
        for o,c_ in zip(per,ore): setv(o,((c_+iv*.0052)@v.R[ih].T+v.t[ih]+v.des)*E)
        dob=.17*ss(t,.15,1.27)**1.2+.06*cru; te=.006*tem*V(math.sin(t*47),math.sin(t*39),math.sin(t*53)); em=dob*.055; Em.location=Vector(pos-Rm@(cen_p*EM)+te)
        kk=min(dob/.18,2.999); i0=int(kk); pu={**mano,**mezclar(agarre[i0],agarre[i0+1],kk-i0)}; m.poner(pu)
        x,z=curva(dob); p=pos+te+x[:,None]*aL+(z+em)[:,None]*bL; T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; B=np.cross(T,cL); B/=np.linalg.norm(B,axis=1)[:,None]
        setv(lap,(p[:,None]+r[...,None]*(np.cos(A_)[...,None]*B[:,None]+np.sin(A_)[...,None]*cL)).reshape(-1,3))
        c0=p[int(ns*.56)]; q_=[]; cr_=.12*ss(t,.95,1.27)+.88*cru
        for a1,s1,d1,l1,u1 in zip(fa,fs,fd,fl,fu):
            ra=bL*math.cos(a1)+cL*math.sin(a1); b0=c0+aL*s1+ra*rp*.86; di_=uni(aL*d1+ra*u1*cr_); la_=np.cross(di_,ra); q_+=[b0-la_*.010,b0+la_*.010,b0-ra*.012,b0+di_*l1*(.15+.85*cr_)*(cr_>.001)]
        setv(fibra,np.array(q_)); dt=max(0,t-1.29)
        for k,o in enumerate(ast): o.location=Vector(p[int(ns*.56)]+bL*.07+va[k]*dt+V(0,0,-3.2*dt*dt)) if dt>0 else (0,0,-999); o.rotation_euler=tuple(ga_[k]*dt)
        drift(po,t)
    return mover,{'t1':vista((-.10,-7.3,1.75),(0,-.4,.30),(.10,-6.1,1.62),(0,-.4,.42),foco=(0,-1.25,.75),foco2=(0,-1.25,.75),lente=50,f=2.8)}
