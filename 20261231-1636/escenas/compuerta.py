from lib import *
from humano import *
import humano

BURDEOS=(.17,.012,.028); CREMA=(.74,.62,.42); CASTANO=(.050,.022,.010)


class Persona(Humano):
    """Vera: chaqueta de manga larga con solapas y blusa crema, pelo con raya al medio y moño bajo."""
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
    def vestir(self,ropa=BURDEOS,blusa=CREMA,z0=.30,abre=.24,sol=.034):
        """Solapas y blusa pintadas con la distancia al borde en V (nítidas aunque la malla sea gruesa)."""
        for o,B in self.partes:
            if o.name!='camiseta': continue
            p=B@self.v0; d=np.where(p[:,1]<-.02,abre*(p[:,2]-z0)-np.abs(p[:,0]),-.3).astype(np.float32); a=o.data.attributes.new('dv','FLOAT','POINT'); a.data.foreach_set('value',d)
            G=o.vertex_groups.new(name='g'); gr=np.round(.35+.65*ss(-d,-.012,.012)-.25*ss(-d,sol-.008,sol+.008),2)
            for x in np.unique(gr): G.add([int(i) for i in np.where(gr==x)[0]],float(x),'REPLACE')
            o.modifiers['fuera'].vertex_group='g'; o.modifiers['arrugas'].strength*=.45
            m=o.data.materials[0]; N,L=m.node_tree.nodes,m.node_tree.links; P=next(n for n in N if n.type=='BSDF_PRINCIPLED'); at=N.new('ShaderNodeAttribute'); at.attribute_name='dv'
            r=N.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='LINEAR'; e=r.color_ramp.elements; c=lambda k:(*[x*k for x in ropa],1); u=lambda x:.5+x*5
            mr=nodo_mat(N,L,'MULTIPLY_ADD',at.outputs['Fac'],5); N[-1].inputs[2].default_value=.5; L.new(mr,r.inputs[0])
            e[0].position=u(-sol-.003); e[0].color=c(1); e[1].position=u(.0015); e[1].color=(*blusa,1)
            for x,col in ((-sol-.0012,c(.25)),(-sol+.0012,c(.25)),(-sol+.003,c(1.35)),(-.003,c(1.35)),(-.001,c(.3))): q=e.new(u(x)); q.color=col
            L.new(r.outputs[0],P.inputs['Base Color'])


def vidrio():
    """Vidrio soplado grueso: casi transparente de frente, borde verdeagua oscuro con filo claro y reflejos de ventana."""
    m=bpy.data.materials.new('vidrio'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear(); M=lambda *x: nodo_mat(N,L,*x)
    at=lambda n:(lambda a:(setattr(a,'attribute_name',n),a)[1])(N.new('ShaderNodeAttribute'))
    out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; F=lw.outputs['Facing']
    tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.94,.98,.96,1)
    r=N.new('ShaderNodeValToRGB'); L.new(F,r.inputs[0]); e=r.color_ramp.elements; e[0].position=.0; e[0].color=(.80,.86,.80,1); e[1].position=1; e[1].color=(.70,.92,.88,1)
    for x,c in ((.45,(.55,.76,.72,1)),(.74,(.10,.36,.37,1)),(.9,(.05,.20,.23,1))): q=e.new(x); q.color=c
    la=at('labio'); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(la.outputs['Fac'],mx.inputs[0]); L.new(r.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.62,.17,.17,1)
    vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=230; L.new(at('pos0').outputs['Vector'],vo.inputs['Vector']); pe=M('MULTIPLY',M('LESS_THAN',vo.outputs['Distance'],.30),at('peca').outputs['Fac'])
    m2=N.new('ShaderNodeMix'); m2.data_type='RGBA'; L.new(pe,m2.inputs[0]); L.new(mx.outputs[2],m2.inputs[6]); m2.inputs[7].default_value=(.36,.13,.05,1)
    val=lambda n,x:(lambda v:(setattr(v,'name',n),setattr(v.outputs[0],'default_value',x),v.outputs[0])[2])(N.new('ShaderNodeValue')); tapa,apr=val('TAPA',0),val('APR',0)
    sx=N.new('ShaderNodeSeparateXYZ'); L.new(at('pos0').outputs['Vector'],sx.inputs[0]); nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=90; L.new(at('pos0').outputs['Vector'],nz.inputs['Vector'])
    onda=M('POWER',M('ADD',.5,M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',sx.outputs[0],2100),M('MULTIPLY',nz.outputs[0],9))),.5)),1.6); surco=M('MULTIPLY',M('MULTIPLY',onda,at('arru').outputs['Fac']),apr)
    m3=N.new('ShaderNodeMix'); m3.data_type='RGBA'; L.new(M('MULTIPLY',M('MULTIPLY',at('zona').outputs['Fac'],tapa),M('SUBTRACT',.55,M('MULTIPLY',la.outputs['Fac'],.55))),m3.inputs[0]); L.new(m2.outputs[2],m3.inputs[6]); m3.inputs[7].default_value=(.60,.26,.19,1)
    m4=N.new('ShaderNodeMix'); m4.data_type='RGBA'; L.new(M('MULTIPLY',surco,M('ADD',.08,M('MULTIPLY',la.outputs['Fac'],.70))),m4.inputs[0]); L.new(m3.outputs[2],m4.inputs[6]); m4.inputs[7].default_value=(.36,.05,.06,1)
    P=N.new('ShaderNodeBsdfPrincipled'); L.new(m4.outputs[2],P.inputs['Base Color']); P.inputs['Roughness'].default_value=.24; P.inputs['Coat Weight'].default_value=.12
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=420; L.new(at('pos0').outputs['Vector'],n.inputs['Vector']); bu=N.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.02; L.new(M('MULTIPLY',la.outputs['Fac'],.5),bu.inputs['Strength']); L.new(n.outputs[0],bu.inputs['Height']); b2=N.new('ShaderNodeBump'); b2.invert=True; b2.inputs['Distance'].default_value=.03; b2.inputs['Strength'].default_value=.45; L.new(surco,b2.inputs['Height']); L.new(bu.outputs[0],b2.inputs['Normal']); L.new(b2.outputs[0],P.inputs['Normal'])
    P.inputs['Emission Color'].default_value=(.62,.70,.60,1); P.inputs['Emission Strength'].default_value=.10
    op=M('ADD',M('ADD',M('ADD',M('ADD',.09,M('MULTIPLY',at('frente').outputs['Fac'],.20)),M('MULTIPLY',M('MULTIPLY',at('zona').outputs['Fac'],tapa),.66)),M('MULTIPLY',la.outputs['Fac'],.80)),M('ADD',M('MULTIPLY',M('POWER',F,2.0),.80),M('MULTIPLY',pe,.35)))
    ve=N.new('ShaderNodeValue'); ve.name='VENTANA'; fu=M('MULTIPLY',at('fuera').outputs['Fac'],M('SUBTRACT',1,M('MULTIPLY',ve.outputs[0],at('ventana').outputs['Fac']))); x=N.new('ShaderNodeMixShader'); L.new(M('MINIMUM',M('MULTIPLY',op,fu),.96),x.inputs[0]); L.new(tr.outputs[0],x.inputs[1]); L.new(P.outputs[0],x.inputs[2])
    gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.12; y=N.new('ShaderNodeMixShader'); L.new(M('MULTIPLY',M('ADD',.07,M('MULTIPLY',M('POWER',F,3),.3)),fu),y.inputs[0]); L.new(x.outputs[0],y.inputs[1]); L.new(gl.outputs[0],y.inputs[2])
    L.new(y.outputs[0],out.inputs[0]); m.cycles.emission_sampling='NONE'; return m


def fantasma(m):
    """Permite volver casi invisible la mitad cercana (x>0) para ver la lengua de perfil. Nodo CORTE 0..1."""
    N,L=m.node_tree.nodes,m.node_tree.links; M=lambda *x: nodo_mat(N,L,*x); out=next(n for n in N if n.type=='OUTPUT_MATERIAL'); s=out.inputs[0].links[0].from_socket
    a=N.new('ShaderNodeAttribute'); a.attribute_name='lado'; v=N.new('ShaderNodeValue'); v.name='CORTE'; v.outputs[0].default_value=0
    lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; k=M('MULTIPLY',M('MULTIPLY',a.outputs['Fac'],v.outputs[0]),M('SUBTRACT',.985,M('MULTIPLY',M('POWER',lw.outputs['Facing'],4),.10)))
    t=N.new('ShaderNodeBsdfTransparent'); x=N.new('ShaderNodeMixShader'); L.new(k,x.inputs[0]); L.new(s,x.inputs[1]); L.new(t.outputs[0],x.inputs[2]); L.new(x.outputs[0],out.inputs[0]); return m


# --- dientes, mandíbula y lengua, en centímetros del modelo (y=-14 delante, z=60 altura de los labios)
SUP=dict(a=2.80,b=4.80,y=-14.10,w=(.85,.65,.76,.70,.68,1.0,.95),al=(1.05,.92,1.05,.85,.82,.75,.70)); INF=dict(a=2.62,b=4.62,y=-13.78,w=(.53,.60,.70,.70,.71,1.08,1.02),al=(.90,.92,1.05,.86,.82,.76,.70))
def arco(A,s):
    t=np.linspace(0,np.pi/2,500); x,y=A['a']*np.sin(t),A['y']+A['b']*(1-np.cos(t)); l=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]; s=np.asarray(s); q=np.interp(np.abs(s),l,t); ex=np.maximum(np.abs(s)-l[-1],0)
    return A['a']*np.sin(q)*np.sign(s),A['y']+A['b']*(1-np.cos(q))+ex,q
def dientes(A,sup,z0):
    piezas=[]; h=.035
    for lado in(-1,1):
        s=.01
        for k,(w,al) in enumerate(zip(A['w'],A['al'])):
            x0,y0,q=arco(A,lado*(s+w/2)); s+=w+.012; P=grid((-.65,-.72,-.25),(.65,.72,1.55),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
            cu=ss(Z,al*.45,al*1.15); an=w/2*(1-.26*cu); mol=k>2; gr=(.14+.20*ss(Z,0,al)) if not mol else (.44 if k<5 else .50)*(1-.10*cu)
            punta=0*X
            if k==2: punta=.42*np.abs(X)                       # canino: una sola cúspide
            if k in(0,1): punta=.05*(X/w*2)**2+(.10 if k==1 else .05)*ss(X*lado,.0,w*.5)
            if k in(3,4): punta=.13*(1-np.exp(-((np.abs(Y)-.26)/.17)**2))
            if k>4: punta=.13*(1-np.exp(-((np.abs(Y)-.27)/.16)**2)*np.exp(-((np.abs(X)-.24)/.16)**2))
            cx=Y+(.0 if mol else .10*(X/w*2)**2*-1)
            a_=np.abs(X)-an+.11; b_=np.abs(cx)-gr+.11; c_=np.maximum(punta-Z,Z-1.35)+.11
            F=np.sqrt(np.maximum(a_,0)**2+np.maximum(b_,0)**2+np.maximum(c_,0)**2)+np.minimum(np.maximum(np.maximum(a_,b_),c_),0)-.11
            v,f=iso(F,(-.65,-.72,-.25),h); zz=z0+(.06 if k==1 else 0)*(1 if sup else -1)
            if not sup: v=v*[1,1,-1]; f=f[:,::-1]
            t=V(math.cos(q)*A['a'],lado*math.sin(q)*A['b']); t/=np.linalg.norm(t); piezas.append((np.c_[x0+v[:,0]*t[0]-v[:,1]*t[1],y0+v[:,0]*t[1]+v[:,1]*t[0],zz+v[:,2]],f))
    return join(piezas)
def suave(P,A,B,r,k=.12):
    d=None
    for a,b in zip(A,B):
        q=cone(P,a,b,*r); d=q if d is None else smin(d,q,k)
    return d
def mandibula(h):
    lo=V(-6,-14.6,55.6); P=grid(lo,V(6,-5.2,65),h); s=np.linspace(-5.7,5.7,46); x,y,_=arco(INF,s); u=np.abs(s)/5.7
    al=np.c_[x,y+.05,np.full(46,59.35)]; ba=np.c_[np.sign(s)*np.interp(u,[0,.2,.45,.75,1],[0,1.5,2.9,4.0,4.6]),np.interp(u,[0,.2,.45,.75,1],[-12.9,-12.4,-10.9,-8.8,-7.3]),np.interp(u,[0,.2,.45,.75,1],[57.55,57.6,57.9,58.3,58.8])]
    F=suave(P,ba,al,(.40,.38),.2); F=smin(F,ball(P,(0,-13.1,57.65),(.9,.40,.45)),.4)
    for sg in(-1,1):
        n=11; q=np.linspace(0,1,n)[:,None]; A_=V(sg*4.55,-7.0,58.9)*(1-q)+V(sg*3.7,-9.7,59.4)*q; B_=V(sg*5.0,-6.9,62.6)*(1-q)+V(sg*4.5,-9.0,62.5)*q; B_[:,2]-=.55*np.sin(q[:,0]*np.pi)
        r=suave(P,A_,B_,(.33,.24)); r=smin(r,cone(P,(sg*5.0,-6.9,62.4),(sg*5.15,-6.75,63.4),.26,.24),.2); r=smin(r,ball(P,(sg*5.15,-6.75,63.55),(.55,.32,.28)),.15); r=smin(r,cone(P,(sg*4.5,-9.0,62.3),(sg*4.6,-8.9,63.7),.26,.13),.2); F=smin(F,r,.35)
    return iso(F+noise3(F.shape,.25/h,3)*.012,lo,h)
def maxilar(h):
    lo=V(-3.9,-14.9,60.2); P=grid(lo,V(3.9,-7.8,65),h); s=np.linspace(-5.6,5.6,30); x,y,_=arco(SUP,s); al=np.c_[x,y+.05,np.full(30,61.5)]; su=np.c_[x*.90,y+.45,63.0+.0*x]
    F=suave(P,al,su,(.44,.42)); X,Y,Z=P[...,0],P[...,1],P[...,2]; dom=63.05-.28*(X/1.9)**2-.5*ss(-Y,12.2,13.4); hoja=np.maximum(np.abs(Z-dom)-.13,np.maximum((X/2.3)**2+((Y+9.6)/3.9)**2-1,Y+8.6)); return iso(smin(F,hoja,.2),lo,h)
def lengua(h):
    k=.52; lo=V(-2.7,-13.9,55.6); P=grid(lo,V(2.7,-5.8,63),h); S=P.copy(); S[...,0]*=k; X,Y,Z=P[...,0],P[...,1],P[...,2]
    F=cadena(S,[(0,-13.0,59.85),(0,-12.2,60.15),(0,-10.8,60.55),(0,-9.2,60.40),(0,-7.9,59.3),(0,-7.6,57.9),(0,-8.2,56.4)],[.36,.72,1.05,1.20,1.08,.90,.50],26,.05)
    F=smin(F,cone(S,(0,-11.7,58.9),(0,-9.0,58.6),.75,1.05),.35)
    F+=.20*np.exp(-(X/.15)**2)*ss(Z,59.9,60.6)*ss(Y,-13.0,-12.0)+.035*np.exp(-(X/.45)**2)*ss(Z,60,60.8); return iso(F+noise3(F.shape,.10/h,4)*.012,lo,h)


def construir():
    reset(**R); world((.62,.46,.20),.62); g=np.random.default_rng(4); bpy.context.scene.cycles.transparent_max_bounces=18; E=10
    h=Persona(genero=0,edad=.32,rasgos=(.55,.25,.2),tono='trigueno',pelo='recogido',color_pelo=CASTANO,iris=(.13,.06,.02),ropa=BURDEOS,centro='head',escala=E,piel=vidrio()); h.vestir()
    D=humano._datos(); v0=h.v0; _datos_boca=D['m_boca'].astype(float)
    for o,us in h.partes:
        if o.name=='piel':
            pv=v0[us]; ven=np.exp(-(((pv[:,1]+.103)/.040)**2+((pv[:,2]-.602)/.036)**2)**1.5)*ss(np.abs(pv[:,0]),.012,.026); fre=ss(-pv[:,1],.02,.08)
            zona=np.exp(-((pv[:,0]/.066)**2+((pv[:,2]-.598)/.040)**2)**1.6)*fre; arru=np.exp(-((pv[:,0]/.024)**4+((pv[:,2]-.603)/.0120)**4))*(pv[:,1]<-.12)
            for n,a in (('ventana',ven),('frente',fre*(1+1.4*ss(.560-pv[:,2],0,.03))),('zona',zona),('arru',arru),('labio',np.clip(D['m_labios'][us]*(1-np.clip(D['m_boca'][us]*2,0,1)),0,1)),('peca',.9*np.exp(-((v0[us,2]-.642)/.017)**2)*(v0[us,1]<-.10))): at=o.data.attributes.new(n,'FLOAT','POINT'); at.data.foreach_set('value',a.astype(np.float32))
        if o.name.startswith(('dientes','lengua')): o.hide_render=True
    # gestos propios: mejillas hinchadas y labios apretados con arrugas
    bul=np.zeros_like(v0); ap=np.zeros_like(v0); baj=np.zeros_like(v0); baj[:,2]=-.0055*np.exp(-((v0[:,2]-.592)/.010)**2-(v0[:,0]/.018)**2)*(v0[:,1]<-.125); h.x['labio_baja']=baj.astype(np.float32)
    for sg in(-1,1):
        w=np.exp(-(np.linalg.norm((v0-[sg*.045,-.122,.609])*[1,.75,.92],axis=1)/.0205)**2); bul+=w[:,None]*[sg*.0125,-.0190,.0020]
        w=np.exp(-(np.linalg.norm((v0-[sg*.022,-.146,.586])*[1,1,1.3],axis=1)/.012)**2); bul+=w[:,None]*[sg*.002,-.0045,0]
    dz=v0[:,2]-.603; pl=(1-ss(np.abs(dz),.010,np.where(dz>0,.021,.026)))*(1-ss(np.abs(v0[:,0]),.024,.036))*(v0[:,1]<-.105)   # los labios enteros se pliegan sobre su línea y arrastran la piel de alrededor
    ap[:,2]=-dz*.66*pl;ap[:,1]=.0060*pl*np.exp(-(dz/.012)**2)
    h.x['mofletes']=bul.astype(np.float32); h.x['apretar']=ap.astype(np.float32)
    # huesos de porcelana y lengua
    por=lambda n,c: fantasma(mat(n,c,var=(1.2,.06),bump=((26,.05,'n'),),rough=.42,coat=.15,sss=.12,sssr=(.05,.04,.03),rim=((1,.93,.8),.12,3)))
    q=.10 if not Q else .14; mp,mh,mg=por('esmalte',(.90,.85,.72)),por('hueso',(.50,.38,.25)),mat('goma',(.56,.045,.028),var=(3,.14),bump=((36,.30,'v'),(11,.12,'n')),rough=.42,coat=.25,sss=.14,sssr=(.08,.03,.02),rim=((1,.42,.32),.22,2.6)); piezas=[]
    def pieza(n,vf,m,hue,corte=.25):
        v,f=vf; o=mesh(n,v,f,m,attrs={'lado':ss(v[:,0],corte-.15,corte+.15)}); piezas.append((o,v/100,hue)); return o
    hi=curve([(-2.0,-6.9,56.5),(-1.5,-7.9,56.0),(0,-8.7,55.8),(1.5,-7.9,56.0),(2.0,-6.9,56.5)],30)
    pieza('di_a',dientes(SUP,True,60.18),mp,'head',1.65); pieza('di_b',dientes(INF,False,60.42),mp,'jaw',1.55); pieza('mand',mandibula(q),mh,'jaw'); maxi=pieza('maxi',maxilar(q),mh,'head'); pieza('hioides',tube(hi,.22+.10*np.exp(-np.linspace(-2,2,30)**2),12),mh,'head',9)
    lv,lf=lengua(q*.9); lv=lv/100; lo_=mesh('lengua1',lv,lf,mg)
    P=grid(V(-2.4,-13.4,55.6),V(2.4,-7.6,59),.09); S=P*np.float32([.27,1,1]); sue_=cadena(S,[(0,-12.7,58.2),(0,-11.4,58.1),(0,-9.8,57.6),(0,-8.5,56.4)],[.28,.42,.60,.45],12); pieza('suelo',iso(sue_,(-2.4,-13.4,55.6),.09),mat('suelo',(.62,.30,.17),bump=((9,.2,'n'),),rough=.4,coat=.3),'jaw',99)   # suelo de la boca: une mandíbula, lengua e hioides
    P=grid(V(-3.4,-14,58),V(-1.2,-5.6,64),.10); hueco=pieza('hueco',iso(ball(P,(-1.75,-10.0,60.95),(.30,3.45,1.75)),(-3.4,-14,58),.10),mat('hueco',(.035,.006,.012),rough=.9,spec=.05),'head',99)   # fondo oscuro de la boca: el vacío que deja la lengua
    # garganta: tubo melocotón por detrás de la lengua, con el velo y la úvula
    fa=np.array([(0,-6.7,64.3),(0,-6.3,62.4),(0,-6.0,60),(0,-6.1,58),(0,-6.6,56),(0,-6.4,53.5),(0,-5.8,50)]); tv,tf=tube(curve(fa,50),np.interp(np.linspace(0,1,50),[0,.3,.6,1],[1.0,1.05,.9,.75]),30); tv=tv*[1.35,.85,1]+[0,-.95,0]
    gm=mat('garganta',(.80,.30,.17),bump=((3,.15,'n'),),rough=.35,coat=.4,rim=((1,.55,.35),.25,2)); N,L=gm.node_tree.nodes,gm.node_tree.links; ou=next(n for n in N if n.type=='OUTPUT_MATERIAL'); s=ou.inputs[0].links[0].from_socket; lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; x=N.new('ShaderNodeMixShader'); L.new(nodo_mat(N,L,'ADD',.16,nodo_mat(N,L,'MULTIPLY',nodo_mat(N,L,'POWER',lw.outputs['Facing'],2),.6)),x.inputs[0]); t_=N.new('ShaderNodeBsdfTransparent'); L.new(t_.outputs[0],x.inputs[1]); L.new(s,x.inputs[2]); L.new(x.outputs[0],ou.inputs[0])
    pieza('garganta',(tv,tf),gm,'head',99)
    P=grid(V(-2.2,-9.4,59.6),V(2.2,-6,63.6),.08); S=P*np.float32([.35,1,1]); vel=np.minimum(cadena(S,[(0,-8.9,63.0),(0,-7.9,62.8),(0,-7.3,62.1)],[.20,.26,.20],10),9); vel=smin(vel,cadena(P,[(0,-7.4,62.2),(0,-7.15,61.5),(0,-7.1,61.0)],[.30,.24,.20],6),.15); pieza('velo',iso(vel,(-2.2,-9.4,59.6),.08),mat('velo',(.62,.17,.12),rough=.3,coat=.5,rim=((1,.5,.4),.2,2.5)),'head',99)
    # lágrimas: una cinta de agua en el párpado de abajo; pendientes de perla
    ag=mat('agua',(.85,.95,1),rough=.03,coat=1,emit=lambda N,L,c:(.10,(.8,.95,1))); iv,if_=ico(4); lag=[(mesh('lag',iv,if_,ag),o) for o in h.ojo]
    # una lágrima por ojo que rueda pegada a la piel: sigue a los vértices de la mejilla aunque se infle
    pio,pus=next((o,us) for o,us in h.partes if o.name=='piel'); pr=v0[pus]; rie=[]
    for o in h.ojo:
        ks=[]
        for a in np.linspace(0,1,7): q_=o+np.array([math.copysign(.004+.004*a,o[0]),0,-h.ro*.95-.030*a]); d_=np.hypot(pr[:,0]-q_[0],pr[:,2]-q_[2])+9*(pr[:,1]>-.095)+9*(_datos_boca[pus]>.1); ks.append(int(np.argmin(d_)))
        rie.append((mesh('gota',iv,if_,ag),ks))
    pm=mat('perla',(.86,.80,.70),rough=.16,coat=1,rim=((1,.85,.8),.3,2)); per=[mesh('perla',iv,if_,pm) for _ in(0,1)]; ore=[np.array([s*(np.abs(v0[D['m_orejas']>.5][:,0]).max()-.012),-.064,.609]) for s in(-1,1)]
    # sala: dos paredes mantequilla y la luz de la ventana con persiana
    pa=mat('pared',(.78,.50,.105),var=(.25,.05),bump=((22,.05,'n'),),rough=.9,spec=.1)
    mesh('p1',[(-14,7,-9),(14,7,-9),(14,7,12),(-14,7,12)],[(0,1,2,3)],pa,False); mesh('p2',[(-8,-14,-9),(-8,14,-9),(-8,14,12),(-8,-14,12)],[(0,1,2,3)],pa,False)
    area((-4.6,-4.2,3.4),(0,0,0),2.4,430,(1,.84,.60)); area((4.4,-2.8,1.0),(0,0,.2),1.6,120,(.80,.92,1)); area((2.6,3.6,2.8),(0,0,.2),1.6,260,(1,.90,.72)); area((0,-6.5,-.6),(0,0,-.3),2,55,(1,.93,.85)); area((-5,-1,5),(-2,7,1),2.5,420,(1,.80,.50)); area((3.5,-4,4),(-8,0,0),2.5,520,(1,.82,.52))
    for o in [o for o in bpy.data.objects if o.type=='LIGHT']: o.visible_glossy=False   # sin parches blancos sobre las mejillas
    area((-3.4,-3.2,3.0),(0,0,.2),.5,16,(1,.93,.8)); area((0,-3.4,-.5),(0,-.6,-.3),.4,14,(1,.9,.8)).visible_glossy=False; po=dust(60,(-2.6,-1.6,-2),(2.0,3,3),.010,(1,.86,.55),1.6)
    ij=h.hue.index('jaw'); ih=h.hue.index('head'); fij=np.clip((-.066-lv[:,1])/.03,0,1)*.65+.35*ss(lv[:,2],.565,.585)*0+.35*np.clip((-.066-lv[:,1])/.03,0,1)
    pone=lambda p,i:(p@h.R[i].T+h.t[i]+h.des)*h.s
    def mover(t,u,toma):
        cie=ss(t,.42,.74); reb=math.exp(-max(0,t-.74)*9)*math.sin(max(0,t-.74)*30)*(t>.74); ab=(30+1.2*math.sin(t*16))*(1-cie)+1.0*max(0,reb); ap_=ss(t,.62,.95); inf=ss(t,.72,1.25)*(1+.07*math.sin(t*26)*ss(t,1.1,1.5)); tem=ss(t,.9,1.6)
        ret=sum(.333*(ss(t,a,a+.17)+.16*math.sin(np.pi*np.clip((t-a-.13)/.30,0,1))) for a in(2.92,3.52,4.12)); pan=ss(t,3.0,3.5)
        tir=sum(math.exp(-((t-a-.08)/.07)**2) for a in(2.92,3.52,4.12))
        pose={**POSES['de_pie'],'jaw':(ab,0,0),'head':(-3*(1-cie)+1.0*tem*math.sin(t*31)*.5+1.2*tir,.7*tem*math.sin(t*37),.8*tem*math.sin(t*29))}
        nv=next(o for o,_ in h.partes if o.name=='piel').data.materials[0].node_tree.nodes; nv['VENTANA'].outputs[0].default_value=.92 if toma=='t2' else 0.
        nv['TAPA'].outputs[0].default_value=float(cie if toma=='t1' else .25); nv['APR'].outputs[0].default_value=float(ap_); maxi.hide_render=toma=='t1'; hueco.hide_render=toma=='t1'
        ge={'labio_baja':1-cie,'eyebrows-left-down':.55*ap_*(1-pan),'eyebrows-right-down':.55*ap_,'mouth-pursing':.30*(1-cie),'mouth-compression':.35*ap_,'apretar':ap_,'mofletes':1.08*inf,'eye-left-opened-up':.9*pan,'eye-right-opened-up':.75*pan,'eye-left-closure':.12*(1-cie),'eye-right-closure':.12*(1-cie),'eye-left-slit':(.55*(1-cie)+.30*ap_)*(1-pan),'eye-right-slit':(.55*(1-cie)+.30*ap_)*(1-pan),
            'eyebrows-left-inner-up':.7*ap_,'eyebrows-right-inner-up':.7*ap_,'eyebrows-left-up':1.15*pan,'nose-left-dilatation':.6*ap_,'nose-right-dilatation':.6*ap_}
        h.poner(pose,ge,mirada=(0,-9,.5) if toma=='t1' else (2.2*pan,-9,1.2),mover=(.0009*tem*math.sin(t*41),0,.0006*tem*math.sin(t*47)))
        for o,v,b in piezas: setv(o,pone(v,ij if b=='jaw' else ih))
        for m in(mp,mh): m.node_tree.nodes['CORTE'].outputs[0].default_value=1. if toma=='t2' else 0.
        p=lv.copy(); y,z=p[:,1].copy(),p[:,2].copy(); fr=np.maximum(-.080-y,0); sue=ss(z,.566,.588)   # la lengua se acorta como un puño: la punta viaja hacia la garganta y el cuerpo engorda
        p[:,1]+=ret*(.50*fr+.004)*sue; p[:,2]+=ret*sue*(-.0035+.10*(z-.590)); p[:,0]*=1+.12*ret*sue
        setv(lo_,pone(p,ij)*fij[:,None]+pone(p,ih)*(1-fij[:,None]))
        hu=.55+.45*ss(t,.9,2.2)
        for (o,c) in lag: setv(o,pone(c+np.array([0,-h.ro*.90,-h.ro*(.50-.06*hu)])+iv*[h.ro*.60,.0022,.0004+.0016*hu],ih))
        for i_,(o,ks) in enumerate(rie):
            a=min(5.999,6*(.10+.80*ss(t,.0,3.2+.5*i_))); k_=int(a); c0,c1=(np.array(pio.data.vertices[ks[k_+j]].co) for j in(0,1)); lar=.055+.03*ss(t,.2,1.5)
            q_=iv*[.030,.020,lar]; q_[:,0]*=1-.45*np.clip(iv[:,2],0,1); setv(o,q_+c0+(c1-c0)*(a-k_))
        for o,c in zip(per,ore): setv(o,pone(c+iv*.0052,ih))
        drift(po,t)
    return mover,{'t1':vista((0,-2.92,-.21),(0,0,-.19),(0,-4.7,-.08),(0,0,-.06),foco=(0,-1.0,-.2),lente=50,f=4),'t2':vista((6.0,-.18,-.14),(0,-.18,-.10),(3.7,-.62,-.36),(0,-.62,-.34),foco=(.1,-.6,-.2),foco2=(.1,-.6,-.2),lente=50,f=4)}
