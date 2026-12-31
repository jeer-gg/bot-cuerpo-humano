from lib import *
# La orden baja por los nervios hasta dos glándulas con forma de gorro, sobre los riñones; se encienden y sueltan oro a la sangre
def construir():
    reset(**R); world((.012,.035,.045),1); fg=((.015,.05,.065),8,18); g=np.random.default_rng(5); h=.024
    def rin(e):
        lo=V(-.95,-.75,-1.25); P=grid(lo,V(.95,.75,1.25),h); c=curve([(.30,0,.78),(-.10,0,.52),(-.26,0,0),(-.10,0,-.52),(.30,0,-.78)],20); F=None
        for i in range(19): q=cone(P,c[i],c[i+1],.50,.50); F=q if F is None else smin(F,q,.03)
        F=np.maximum(F,-(ball(P,(.62,0,0),(.42,.24,.34)))); F=smin(F,F,.001)+noise3(F.shape,.16/h,3)*.012; v,f=iso(F,lo,h); v=v*[e,1,1]; return v,(f if e>0 else f[:,::-1])
    MR=mat('rin',(.36,.055,.045),var=(3,.25),bump=((26,.2,'n'),(6,.2,'n')),rough=.27,coat=.8,sss=.08,rim=((1,.42,.32),.7,2.3),fog=fg); C={}
    for e,z in((-1,-.18),(1,.05)):   # e=-1 a la izquierda de la imagen = riñón derecho, algo más bajo
        v,f=rin(-e); o=mesh('rinon',v,f,MR); o.location=(1.45*e,0,z-.75); o.rotation_euler=(0,.16*e,0); C[e]=np.array([1.45*e,0,z-.75])
    def luz(N,L,co):
        q=N.new('ShaderNodeValue'); q.name='LUZ'; return q.outputs[0],(1,.48,.06)
    MG=mat('sup',(.80,.46,.10),var=(6,.2),bump=((16,.4,'n'),(44,.25,'n')),rough=.36,coat=.45,rim=((1,.8,.35),.8,2),emit=luz); GL={}
    for e in(-1,1):
        lo=V(-.75,-.5,-.45); P=grid(lo,V(.75,.5,.85),.018); top=C[e]+[-.10*e,0,1.18]
        F=cadena(P,[(-.50,0,-.20),(0,0,.42 if e<0 else .24),(.50,0,-.20)],[.12,.17 if e<0 else .20,.12],14,.06); F=smin(F,cone(P,(0,0,.38 if e<0 else .22),(0,0,-.02),.12,.16),.12)
        F=np.maximum(F,-ball(P,(0,0,-.62),(.56,.8,.60)))+noise3(F.shape,.07/.018,4)*.018; v,f=iso(F,lo,.018); o=mesh('sup',v,f,MG); o.location=tuple(top); o.rotation_euler=(0,.10*e,0); GL[e]=top
    # vena cava, aorta y vasos del riñón
    vas=lambda L,m,n: mesh(n,*join([tube(curve(p,40),r,14) for p,r in L]),m)
    vas([([(-.24,.12,3.4),(-.24,.12,0),(-.24,.12,-3.6)],.23)]+[([(-.24,.05,C[e][2]+.05),(.55*e-.1,-.10,C[e][2]+.10),(1.45*e-.42*e,-.04,C[e][2])],.115) for e in(-1,1)]+[([(-.24,.05,GL[-1][2]+.05),(-.7,-.03,GL[-1][2]+.05),tuple(GL[-1]+[.25,0,.05])],.05),([(.45,-.10,C[1][2]+.12),(.95,-.12,C[1][2]+.7),tuple(GL[1]+[-.18,0,-.05])],.05)],mat('ven',(.08,.10,.34),rough=.28,coat=.7,rim=((.45,.6,1),.6,2.2),fog=fg),'venas')
    vas([([(.27,.22,3.4),(.27,.22,0),(.27,.22,-3.6)],.20)]+[([(.27,.2,C[e][2]+.22),(.7*e+.1,.12,C[e][2]+.2),(1.45*e-.42*e,.08,C[e][2]+.10)],.075) for e in(-1,1)],mat('art',(.55,.03,.025),rough=.28,coat=.7,rim=((1,.35,.2),.6,2.2),fog=fg),'arterias')
    ner=[];ds=[]
    for e in(-1,1):
        for k in range(5): p=curve([(.05*k*e,.75,3.6),(.35*e+.08*k*e,.60,2.4),tuple(GL[e]+[-.35*e+.05*k*e,.35,.75]),tuple(GL[e]+[(.10*k-.2),.05,.12])],60); v,f=tube(p,np.linspace(.030,.013,60),7); ner.append((v,f)); ds.append(np.repeat(np.linspace(0,1,60),7))
    MN=mat('ner',(.62,.50,.16),rough=.4,emit=pulso(3,14,7,(1,.75,.2)),fog=fg); mesh('nervios',*join(ner),MN,attrs={'dist':np.concatenate(ds)})
    v0,f0=ico(2); mo=mat('oro',(1,.6,.1),emit=lambda N,L,co:(5,(1,.58,.10))); base=mesh('oro',v0,f0,mo); base.location=(0,0,-99); oro=[]
    for k in range(150):
        e=-1 if k%2 else 1; fin=np.array([-.24,-.10,GL[-1][2]+.05]) if e<0 else np.array([.45,-.12,C[1][2]+.12]); mid=np.array([-.75,-.12,GL[-1][2]+.1]) if e<0 else np.array([1.0,-.16,C[1][2]+.7]); fin2=np.array([-.24,-.12,3.4])
        oro.append((inst(base.data,(0,0,-99),sc=.022*g.uniform(.6,1.5)),curve([GL[e]+g.normal(0,.10,3)+[0,-.12,0],mid,fin,(fin+fin2)/2,fin2],40)+g.normal(0,.035,3),g.uniform(0,.75),g.uniform(.8,1.3)))
    luzg=[area(GL[e]+[0,-.9,.4],GL[e],.4,0,(1,.6,.2)) for e in(-1,1)]
    area((-3.5,-5,4),(0,0,0),2.2,430,(1,.88,.78)); area((4,3,3),(0,0,0),2,520,(.25,.75,1)); area((0,-5,-4),(0,0,-1),2,60,(.6,.8,1)); D=dust(80,(-4,-3,-3),(4,4,4),.011,(.6,1,1),1.3)
    def mover(t,u,toma):
        MN.node_tree.nodes['T'].outputs[0].default_value=-.15+u*2.6 if u<.45 else 1+.05*math.sin(t*20); k=ss(u,.36,.48); MG.node_tree.nodes['LUZ'].outputs[0].default_value=k*(.30+.18*math.sin(t*16))
        for l in luzg: l.data.energy=32*k
        for o,c,a,w in oro: q=(u-.42)*1.35*w-a*.35; o.location=tuple(c[int(min(39,max(0,q)*52))]) if 0<q<.76 else (0,0,-99)
        drift(D,t)
    return mover,{'t1':vista((-1.6,-8.8,1.5),(0,0,.15),(.6,-6.0,.8),(0,0,.12),lente=44,f=3)}
