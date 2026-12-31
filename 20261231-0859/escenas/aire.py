from lib import *
# La boca abierta vista desde la garganta, como un teatro vacío: las tijeras doradas saltan sobre el charco y cortan aire.
# Cámara en y=+6 mirando hacia -Y (los labios): la derecha de ella (-X) cae a la derecha del cuadro.
ZA=-.94                      # nivel del charco
SAL=((.12,.42),(.44,.74)); CORTE=(.27,.59); FIN=.76       # dos saltos con tijeretazo sobre el charco
VUELO=(.84,1.10); ASOMA=(1.00,1.34); YL=-2.09           # salto por encima de los incisivos hasta el labio de abajo; allí se asoman a la mesa
CAM=(0,6.,.50)
def nl(m): return m.node_tree.nodes,m.node_tree.links
def mezcla(N,L,f,a,b):
    x=N.new('ShaderNodeMixShader'); L.new(a,x.inputs[1]); L.new(b,x.inputs[2])
    if isinstance(f,(int,float)): x.inputs[0].default_value=f
    else: L.new(f,x.inputs[0])
    return x.outputs[0]
def malla(X,Y,Z):
    a,b=X.shape; i,j=np.meshgrid(np.arange(a-1),np.arange(b-1),indexing='ij'); return np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([i*b+j,(i+1)*b+j,(i+1)*b+j+1,i*b+j+1],-1).reshape(-1,4)
def agua(nombre,velo=.30,fz=.62,brillo=.55,tinte=(.50,.97,.95),canto=.45):
    """Saliva transparente con un leve tinte turquesa: se ve lo de debajo, el borde se enciende y la superficie brilla."""
    m=bpy.data.materials.new(nombre); m.use_nodes=True; N,L=nl(m); N.clear(); M=lambda *x: nodo_mat(N,L,*x); out=N.new('ShaderNodeOutputMaterial'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; p=M('POWER',lw.outputs['Facing'],2.)
    e=N.new('ShaderNodeEmission'); e.inputs[0].default_value=(.0,.62,.60,1); e.inputs[1].default_value=fz; tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*tinte,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.09; g.inputs[0].default_value=(.75,1,.98,1)
    a=mezcla(N,L,M('MINIMUM',M('ADD',M('MULTIPLY',p,canto),velo),.8),tr.outputs[0],e.outputs[0]); L.new(mezcla(N,L,M('MULTIPLY',M('ADD',.12,p),brillo),a,g.outputs[0]),out.inputs[0]); m.cycles.emission_sampling='NONE'; return m
# --- tijeras (las mismas de todo el video)
def media_tijera(h=.018):
    lo=V(-1.12,-.66,-.12); P=grid(lo,V(1.12,.30,.12),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    lomo=.17*np.sqrt(np.clip(1-(np.clip(X,0,1.02)/1.04)**2.4,0,1)); d=np.maximum(np.maximum(-Y-.045-.03*(X<0),Y-lomo+.02),np.maximum(X-1.03,-X-.10))
    esp=.050-.022*ss(X,.1,1)-.030*ss(-Y,-.05,.05)*ss(X,.12,.2); hoja=np.maximum(d,np.abs(Z)-esp)
    mango=cadena(P,[(.0,.02,0),(-.18,-.03,0),(-.36,-.12,0),(-.50,-.20,0)],[.085,.075,.066,.066],10,.03)      # el mango cruza el eje: al abrir las hojas, los ojos se separan
    q=np.sqrt((X+.72)**2*.80+(Y+.33)**2*1.25); an=np.sqrt((q-.235)**2+Z**2)-.068
    return iso(gaussian_filter(smin(smin(hoja,mango,.05),an,.05),.6),lo,h)
def tijeras(M):
    v,f=media_tijera(); e=bpy.data.objects.new('tij',None); bpy.context.scene.collection.objects.link(e); a=mesh('tij_a',v+V(0,0,.030),f,M); b=mesh('tij_b',v*V(1,-1,1)-V(0,0,.030),f[:,::-1],M); iv,fi=ico(4); t=mesh('tij_t',np.c_[iv[:,:2]/np.maximum(np.linalg.norm(iv[:,:2],axis=1)[:,None],1e-6)*np.minimum(1,1.5*np.linalg.norm(iv[:,:2],axis=1)[:,None]),np.sign(iv[:,2])*np.abs(iv[:,2])**.5]*V(.115,.115,.135),fi,mat('eje',(.95,.62,.16),rough=.14,coat=.8,spec=1,emit=lambda N,L,c:(.28,(1,.66,.20)))); r=mesh('tij_r',*tube(np.c_[np.linspace(-.075,.075,6),np.linspace(-.05,.05,6),np.full(6,.137)],.016,8),mat('ranura',(.10,.035,.006),rough=.5)); r2=inst(r.data,(0,0,-.274))
    for o in(a,b,t,r,r2): o.parent=e
    va,vb=v+V(0,0,.030),v*V(1,-1,1)-V(0,0,.030)
    def abrir(k):
        """Gira las dos hojas y devuelve los puntos de cada una en ejes de la tijera."""
        g=.04+.38*k; a.rotation_euler=(0,0,g); b.rotation_euler=(0,0,-g); c,s=math.cos(g),math.sin(g); G=np.array([[c,-s,0],[s,c,0],[0,0,1]]); return va@G.T,vb@G
    return e,abrir
# --- la arcada: planta en herradura
def arco(s,an,fr,fo):
    """s en [-1,1] a lo largo de la arcada; an = semiancho, fr = y del centro, fo = fondo."""
    t=s*1.45; return np.stack([an*np.sin(t),fr+fo*(1-np.cos(t))],-1)
YS=[-2.6,-2.32,-2.10,-1.86,-1.5,-.8,0,.9,1.38,1.52,1.72,1.95,2.12,2.4,3.1]
W_=[.95,.79,.73,.80,.92,.95,.86,.62,.45,.455,.62,.60,.52,.72,1.0]
ZT=[.90,.68,.60,.72,1.00,1.22,1.20,1.00,.80,.79,.84,.86,.84,1.0,1.1]
ZB=[-1.0,-.80,-.71,-.80,-1.20,-1.25,-1.25,-1.2,-1.1,-1.1,-1.1,-1.1,-1.1,-1.1,-1.2]
def lengua(X,Y):
    """Altura del dorso: ancho, con surco central, y la punta recogida para dejar sitio al charco."""
    z=np.interp(Y,[-.85,-.72,-.5,-.1,.5,1.1,1.8,2.5],[-1.25,-1.04,-.93,-.85,-.77,-.72,-.78,-1.0]); an=np.interp(Y,[-.85,-.7,-.45,0,.6,1.3,2.5],[.05,.28,.44,.53,.56,.50,.55]); u=np.abs(X)/an
    return z-.13*u**2.6-.35*np.clip(u-1,0,1)-.050*np.exp(-(X/.045)**2)*ss(Y,-.6,-.2)
def construir():
    reset(**R); world((.10,.010,.012),.45); sc=bpy.context.scene; sc.cycles.transparent_max_bounces=12; g=np.random.default_rng(5)
    # --- mucosa: un túnel tallado, con labios, encías, paladar, pliegues, amígdalas y campanilla
    h=.025 if not Q else .036; lo=V(-1.25,-2.62,-1.45); P=grid(lo,V(1.25,3.0,1.45),h); X,Y,Z=P[...,0],P[...,1],P[...,2]; y=Y[0,:,0]; I=lambda T: gaussian_filter(np.interp(y,YS,T),1.6)[None,:,None]
    w,zt,zb=I(W_),I(ZT),I(ZB); c=(zt+zb)/2; hh=(zt-zb)/2; d=((np.abs(X)/w)**2.5+(np.abs(Z-c)/hh)**2.5)**(1/2.5)-1; F=-d*np.minimum(w,hh)
    F=-smin(-F,Y+2.40,.16)                                                                                # borde redondo de los labios
    F=F+.022*np.abs(np.sin(Y*13))*ss(Z,.55,.95)*ss(Y,-1.4,-1.0)*(1-ss(Y,.0,.5))                              # rugosidades del paladar duro
    F=F+.045*np.exp(-(X/.035)**2)*ss(Z,.6,.8)*ss(Y,-.9,-.5)*(1-ss(Y,1.0,1.4))*0
    q=np.stack(np.meshgrid(np.arange(lo[0],1.25,h),y,indexing='ij'),-1); s=np.linspace(-1,1,160); A=[(1,.63,-1.66,1.15,.90),(-1,.60,-1.58,1.15,-1.10)]
    for sg,an,fr,fo,zr in A:                                                                              # encía por debajo y por encima de los dientes
        dd=cKDTree(arco(s,an,fr,fo)).query(q.reshape(-1,2))[0].reshape(q.shape[:2])[...,None]; e=np.sqrt(dd**2+((Z-zr)*.8)**2)-.165; F=smin(F,e,.07)
    for sx in(-1,1): F=smin(F,ball(P,(sx*.535,1.80,-.02),(.155,.17,.25))+.026*np.exp(-(banda(X.shape,.032,h,4 if sx>0 else 6)/.35)**2),.028)      # amígdalas con criptas
    uv=cadena(P,[(0,1.72,.96),(0,1.74,.76),(.006,1.72,.63),(.0,1.70,.57)],[.17,.074,.060,.074],14); F=smin(F,uv,.09)
    F=F+noise3(X.shape,.09/h,2)*.006+noise3(X.shape,.035/h,3)*.0028; v,f=iso(F,lo,h); n1=samp(noise3(X.shape,.16/h,7),v,lo,h)[:,None]
    col=V(.25,.016,.028)*(1+.14*n1); lab=ss(-v[:,1],1.86,2.10)[:,None]; col=col*(1-lab)+V(.52,.085,.080)*lab; pal=(ss(v[:,2],.55,.95)*ss(v[:,1],-1.4,-.8)*(1-ss(v[:,1],.3,.9)))[:,None]; col=col*(1-pal*.6)+V(.56,.13,.12)*pal*.6; am=np.clip(sum(ss(np.linalg.norm((v-V(sx*.50,1.82,-.02))/V(.18,.2,.28),axis=1),1.15,.8) for sx in(-1,1)),0,1)[:,None]; col=col*(1-am)+V(.70,.20,.15)*am
    ma=mat('mucosa',attr='Col',var=(5,.18),bump=((26,.22,'n'),(60,.14,'v')),rough=.24,coat=.7,sss=.12,sssr=(.10,.025,.02),rim=((1,.22,.16),.22,2.4)); mesh('mucosa',v,f,ma,attrs={'Col':np.clip(col,0,1)})
    # vasos finos sobre el velo del paladar, pegados a la pared del arco
    # --- dientes vistos por detrás: cara cóncava, borde fino delante y muelas anchas detrás
    iv,fi=ico(4); di=[]
    for sg,an,fr,fo,zr in A:
        ws=[.165,.138,.145,.140,.145,.19] if sg>0 else [.105,.112,.125,.128,.135,.18]; cu=arco(np.linspace(-1,1,600),an,fr,fo); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cu,axis=0),axis=1))]; mid=L_[-1]/2
        for sx in(-1,1):
            a=0
            for k,wt in enumerate(ws):
                sL=mid+sx*(a+wt/2); a+=wt
                if sL<0 or sL>L_[-1]: continue
                p=V(np.interp(sL,L_,cu[:,0]),np.interp(sL,L_,cu[:,1])); p2=V(np.interp(sL+.01,L_,cu[:,0]),np.interp(sL+.01,L_,cu[:,1])); tx=(p2-p)/np.linalg.norm(p2-p); nr=V(-tx[1],tx[0]); al=(.36 if sg>0 else .30)-.03*(k==1)+.02*(k==2)-.05*(k>2); gr=.075 if k<3 else .13
                u=np.sign(iv)*np.abs(iv)**.55; u/=np.maximum(np.linalg.norm(u,axis=1)[:,None]**.35,1e-6); zz=u[:,2]; bo=ss(zz,-.2,1.)                    # zz=+1 es el borde que corta
                lx=u[:,0]*wt*.50*(1-.16*ss(-zz,-.1,1)); ly=u[:,1]*gr*(1-(.55 if k<3 else .08)*bo); cen=np.exp(-(u[:,0]/.5)**2-((zz-.25)/.5)**2)*(u[:,1]>0); ly-=.028*cen*(k<3);
                lz=zz*al/2+(.014*np.exp(-(u[:,0]/.5)**2)*bo if k==2 else 0)-(.045*np.exp(-(u[:,0]/.25)**2)*bo+.03*np.exp(-(u[:,1]/.3)**2)*bo if k>2 else 0)
                di.append((np.stack([p[0]+lx*tx[0]+ly*nr[0],p[1]+lx*tx[1]+ly*nr[1],(zr-sg*(.10+al/2))-sg*lz],-1),fi))
    v,f=join(di); mesh('dientes',v,f,mat('esmalte',(.80,.70,.56),var=(4,.10),bump=((12,.06,'n'),),rough=.16,coat=.8,sss=.25,sssr=(.06,.045,.03),rim=((1,.55,.35),.35,2.2)))
    # --- lengua: patio de butacas con miles de papilas
    n=(170,300) if not Q else (110,190); Xg,Yg=np.meshgrid(np.linspace(-.68,.68,n[0]),np.linspace(-.86,2.6,n[1]),indexing='ij'); Zg=lengua(Xg,Yg)+noise3(Xg.shape,3.5,3)*.0045; ml=mat('lengua',(.50,.075,.070),var=(6,.22),bump=((40,.45,'v'),(75,.2,'n')),rough=.30,coat=.6,sss=.12,sssr=(.08,.02,.02),rim=((1,.30,.22),.25,2.4)); mesh('lengua',*malla(Xg,Yg,Zg),ml)
    k=5200 if not Q else 2600; a=g.uniform(-.56,.56,k); b=g.uniform(-.70,2.2,k); z=lengua(a,b); ok=(z>-.98); a,b,z=a[ok],b[ok],z[ok]; gd=g.random(len(a))<.05; bolas('papilas',np.c_[a,b,z+.001,g.uniform(.008,.013,len(a))][~gd],mat('pap',(.60,.14,.125),rough=.35,coat=.6,rim=((1,.40,.30),.3,2.2)),2); bolas('papilas2',np.c_[a,b,z+.004,g.uniform(.018,.024,len(a))][gd],mat('pap2',(.62,.06,.055),rough=.25,coat=.8,rim=((1,.35,.28),.3,2.2)),2)
    # --- el charco
    mq=agua('charco',velo=.085,fz=.55,brillo=.20,tinte=(.62,.95,.94),canto=.16); nx,ny=120,150; Xc,Yc=np.meshgrid(np.linspace(-.80,.80,nx),np.linspace(-1.62,.35,ny),indexing='ij'); ch=mesh('charco',*malla(Xc,Yc,0*Xc+ZA),mq); vc=np.stack([Xc,Yc,0*Xc+ZA],-1).reshape(-1,3)
    mg=agua('gota',velo=.42,fz=.85,brillo=.6); got=mesh('gotita',*ico(4),mg); sal=[mesh('salp',*ico(3),mg) for _ in range(14)]; ga=np.arange(14)*2.4; gv=g.uniform(.6,1.2,14)
    # --- fuera: la mesa vacía y la luz tomate de la trattoria
    def pared(N,L,c):
        x=N.new('ShaderNodeVectorMath'); x.operation='DISTANCE'; L.new(c,x.inputs[0]); x.inputs[1].default_value=(0,-13,.9); r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=0; r.inputs[2].default_value=3.4; r.inputs[3].default_value=.62; r.inputs[4].default_value=.16; L.new(x.outputs['Value'],r.inputs[0]); return r.outputs[0],(.90,.050,.020)
    m=mat('sala',(.10,.006,.004),emit=pared); mesh('sala',[(-9,-13,-6),(9,-13,-6),(9,-13,8),(-9,-13,8)],[(0,1,2,3)],m,False)
    tel=mat('mantel',(.62,.022,.012),var=(1,.12),bump=((60,.2,'n'),),rough=.8,emit=lambda N,L,c:(.16,(.85,.040,.018))); mesh('mesa',[(-7,-11,-.86),(7,-11,-.86),(7,-3.4,-.86),(-7,-3.4,-.86)],[(0,1,2,3)],tel,False)
    pr=np.array([(0,.04),(.95,.04),(1.05,.07),(1.30,.15),(1.33,.13),(1.0,.0)]); an=np.arange(80)*2*np.pi/80; pv=np.stack([pr[:,0,None]*np.cos(an),pr[:,0,None]*np.sin(an),np.repeat(pr[:,1,None],80,1)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(5),np.arange(80),indexing='ij'); kk=(j+1)%80; pl=mesh('plato',pv,np.stack([i*80+j,i*80+kk,(i+1)*80+kk,(i+1)*80+j],-1).reshape(-1,4),mat('loza',(.70,.60,.48),rough=.2,coat=.6,emit=lambda N,L,c:(.30,(1,.62,.42)))); pl.location=(0,-7.4,-.85); pl.scale=(.74,.74,.8); l=area((0,-8.5,2.6),(0,-7.4,-.86),1.4,170,(1,.66,.42)); l.visible_camera=False; bolas('migas',[(g.normal(0,.35),-7.4+g.normal(0,.3),-.79,g.uniform(.02,.045)) for _ in range(16)],mat('miga',(.35,.14,.05)),1)
    bolas('focos',[(x_,-12.5,z_,r_) for x_,z_,r_ in((-1.05,-.05,.10),(1.10,.10,.12))],mat('foco',(1,.6,.35),emit=lambda N,L,c:(3.2,(1,.58,.30))),3)
    # --- luces: la que entra por los labios manda; un poco de relleno granate desde la garganta
    for p,t,s_,w_,c_ in(((0,-3.3,.9),(0,.4,-.5),1.5,62,(1,.40,.22)),((0,-3.1,-.4),(0,1.5,.9),1.2,30,(1,.30,.16)),((.55,5.2,.95),(-.25,1.2,-.2),.6,58,(1,.56,.46)),((-.6,5.0,.1),(.5,1.7,.0),.5,34,(1,.42,.34)),((.6,5.0,.1),(-.5,1.7,.0),.5,34,(1,.42,.34)),((0,.2,1.05),(0,-.9,-.8),.35,9,(1,.70,.50))):
        l=area(p,t,s_,w_,c_); l.visible_camera=False
    # --- tijeras de pie sobre sus anillas
    oro=mat('oro',(.80,.42,.045),rough=.18,coat=.7,spec=1,rim=((1,.80,.30),.45,1.8),emit=lambda N,L,c:(.11,(1,.56,.08))); tj,abrir=tijeras(oro); E=.42; tj.scale=(E,)*3; tj.rotation_mode='QUATERNION'
    X0=V(0,-1.02,0)
    ex=bpy.data.collections.new('sin_tijeras'); [ex.objects.link(o) for o in bpy.data.objects if o.name.startswith('tij_')]      # las luces de los labios no blanquean las hojas al asomarse: siguen doradas contra el plato
    for q in ex.collection_objects: q.light_linking.link_state='EXCLUDE'
    for o in bpy.data.objects:
        if o.type=='LIGHT' and -3.4<o.location[1]<-3.0: o.light_linking.receiver_collection=ex
    def labio(x): return -.71+.10*(abs(x)/.73)**2.5
    def mover(t,u,toma):
        # dos saltos con tijeretazo en lo más alto; luego se paran y se asoman hacia la salida
        z=0.; ab=1.
        for (a,b),c in zip(SAL,CORTE):
            if a<=t<b: k=(t-a)/(b-a); z=.30*4*k*(1-k)
            ab-=float(ss(t,c-.07,c)*(1-ss(t,c+.05,c+.17)))
        vu=float(np.clip((t-VUELO[0])/(VUELO[1]-VUELO[0]),0,1)); ase=.42*float(ss(vu,.15,.8))+.58*float(ss(t,*ASOMA)); ab=ab*(1-.45*float(ss(t,FIN-.05,FIN+.15))); pa_,pb_=abrir(ab)
        aplas=sum(math.exp(-((t-b)/.045)**2) for b in(SAL[0][1],SAL[1][1],VUELO[0]-.02,VUELO[1]+.01))
        ladeo=.06*math.sin(t*7)*(1-float(ss(t,FIN-.1,FIN))); ad=math.radians(58)*ase; gir=math.radians(-14+11*math.sin((t-ASOMA[1]+.1)*15)*float(ss(t,ASOMA[1]-.1,ASOMA[1]+.05)))*ase      # otea a un lado y a otro
                 # ase: con los ojos en el labio, las puntas caen hacia fuera (-Y), hacia el plato vacío
        ej=V(math.sin(ladeo),-math.sin(ad)*math.cos(ladeo),math.cos(ad)*math.cos(ladeo)); ej/=np.linalg.norm(ej); nz=V(0,1,0)-ej*ej[1]; nz/=np.linalg.norm(nz); yy=np.cross(nz,ej); M=np.array(Matrix.Rotation(gir,3,'Z'))@np.stack([ej,yy,nz],1); esc=V(E*(1-.08*aplas),E*(1+.05*aplas),E)
        tj.rotation_quaternion=Matrix(M.tolist()).to_quaternion(); tj.scale=tuple(esc); qa,qb=(pa_*esc)@M.T,(pb_*esc)@M.T; ia,ib=qa[:,2].argmin(),qb[:,2].argmin(); bajo=min(qa[ia,2],qb[ib,2])      # el punto más bajo de los ojos toca el agua
        cy=(qa[ia,1]+qb[ib,1])/2; yc=X0[1]+(YL-X0[1])*vu; base=(ZA-.022)*(1-float(ss(vu,0,1)))+(labio(.2)-.012)*float(ss(vu,0,1)); pos=V(X0[0],yc-cy,base+z+.29*4*vu*(1-vu)-bajo); tj.location=pos
        if vu>0: z=9.                      # ya no toca el agua
        # contacto: menisco bajo cada ojo y ondas que se abren al caer y mientras se apoya
        w=vc.copy(); w[:,2]+=.004*np.sin(vc[:,0]*9+t*4)*np.cos(vc[:,1]*7-t*3); toca=float(ss(-z,-.05,0))
        for q_ in(qa[ia],qb[ib]):
            r=np.hypot(vc[:,0]-pos[0]-q_[0],vc[:,1]-pos[1]-q_[1]); w[:,2]+=toca*(.022*np.exp(-(r/.055)**2)+.007*np.exp(-r/.22)*np.cos(r*34-t*16))
            for b in(-.10,SAL[0][1],SAL[1][1])*(vu==0):
                e=t-b
                if e>0: w[:,2]+=.028*np.exp(-((r-.08-.95*e)/.09)**2)*np.cos((r-.08-.95*e)*24)*math.exp(-e*2.6)
        setv(ch,w)
        for k,o in enumerate(sal):
            b=SAL[k%2][1]; e=t-b
            if not 0<e<.34: o.location=(0,0,-99); continue
            rr=.20+gv[k]*.55*e; o.location=(X0[0]+rr*math.cos(ga[k]),X0[1]+rr*math.sin(ga[k])*.6,ZA+gv[k]*1.35*e-4.6*e*e); o.scale=(.026*gv[k]*(1-.4*e/.34),)*3
        # la gotita resbala por el labio de abajo hacia el centro y se descuelga por fuera
        e=float(np.clip((t-.62)/.96,0,1)); x=-.60+.19*float(ss(e,0,.80)); y=-2.02-.26*float(ss(e,.45,1)); o=got; caida=float(ss(e,.72,1)); zl=labio(x)-.045*float(ss(e,.55,.95)); rg=.078*float(ss(t,.35,.75)); o.location=(x,y+.10,zl+.085-.045*caida**2); o.scale=(rg*(1+.35*(1-caida)*float(ss(e,.02,.3))),rg,rg*(.85+.45*caida))
    return mover,{'t1':vista(CAM,(0,-1.0,-.10),(0,5.88,.50),(0,-1.0,-.10),foco=(0,-1.1,-.4),foco2=(0,-2.2,-.4),lente=80,f=.95)}
