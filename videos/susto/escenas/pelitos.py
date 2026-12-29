from lib import *
# Células del oído interno: haces de estereocilios en escalera, tres filas en V, doblándose con la ola
def construir():
    reset(**R); world((.015,.03,.05),1); fg=((.015,.045,.075),6.5,15); g=np.random.default_rng(3)
    ver=[];car=[];base=[];alt=[];o_=0; celdas=[]
    for fi in range(4):
        for cx in range(-9,10):
            x=cx*.92+(fi%2)*.46; y=fi*1.02+(.35 if fi==3 else 0)
            if fi==3: puntos=[(x+dx*.085,y-.02+r*.085,.62-.17*r) for r in range(3) for dx in range(-4,5)]     # fila interna: haces casi rectos
            else: puntos=[(x+s*(i+.5*r%1)*.066,y-.27+i*.082+r*.075,.70-.17*r) for r in range(3) for s in(-1,1) for i in range(6)]  # filas externas: V
            celdas.append((x,y))
            for px,py,l in puntos:
                l*=g.uniform(.96,1.04); s=np.linspace(0,1,9); rad=np.interp(s,[0,.12,.9,1],[.016,.032,.031,.012]); v,f=tube(np.c_[np.full(9,px),np.full(9,py),s*l],rad,7)
                ver.append(v);car.append(f+o_);o_+=len(v);alt.append(np.repeat(s,7)*l);base.append(np.tile([px,py],(63,1)))
    v0=np.concatenate(ver);F=np.concatenate(car);z=np.concatenate(alt);b=np.concatenate(base)
    def luz(N,L,co):
        a=N.new('ShaderNodeAttribute'); a.attribute_name='lum'; return nodo_mat(N,L,'MULTIPLY',a.outputs['Fac'],2.2),(1,.55,.12)
    col=V(.50,.27,.08)*(1-ss(z,.1,.7)[:,None])+ss(z,.1,.7)[:,None]*V(.80,.60,.28)
    ci=mesh('cilios',v0,F,mat('ci',attr='Col',bump=((40,.15,'n'),),rough=.42,coat=.2,rim=((1,.82,.5),.8,2.2),fog=fg,emit=luz),attrs={'Col':col,'lum':np.zeros(len(v0))})
    # suelo: cabezas de células encajadas como mosaico
    n=560; X,Y=np.meshgrid(np.linspace(-8,8,n),np.linspace(-3,6,int(n*.6)),indexing='ij'); d,i=cKDTree(np.array(celdas+[(cx*.92+.46*((k+1)%2),k*1.02+.5) for k in(-3,-2,-1,4,5) for cx in range(-9,10)]+[(cx*.92+(f%2)*.46+.46,f*1.02+.04) for f in range(4) for cx in range(-9,10)])).query(np.c_[X.ravel(),Y.ravel()],k=2)
    bo=ss(d[:,1]-d[:,0],.0,.16); Z=(-.10+.10*bo+.018*noise3(X.shape,4,3).ravel()+.05*np.exp(-(d[:,0]/.3)**2)); m=X.shape[1]; i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); Fs=np.stack([i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1],-1).reshape(-1,4)
    cs=V(.03,.13,.16)*(1-bo[:,None])+bo[:,None]*V(.07,.30,.34); mesh('suelo',np.c_[X.ravel(),Y.ravel(),Z],Fs,mat('su',attr='Col',var=(3,.25),bump=((26,.35,'n'),(9,.2,'v')),rough=.38,coat=.4,rim=((.4,.9,1),.45,2.2),fog=fg),attrs={'Col':cs})
    area((-4,-3,4.5),(0,1.4,0),2,330,(1,.86,.66)); area((4,5.5,2.6),(0,1.4,.3),2,560,(.25,.65,1)); area((0,-4,1),(0,1,.2),3,50,(.6,.9,1)); D=dust(90,(-5,-3,0),(5,6,3),.012,(.6,.95,1),1.5)
    def mover(t,u,toma):
        f=b[:,0]*1.05+b[:,1]*.55-t*8.5; k=.25+.75*ss(u,.0,.25); d=k*.62*np.sin(f)*z**1.25; e=np.array(v0); e[:,0]+=d; e[:,1]+=.35*d; e[:,2]-=.55*d*d
        setv(ci,e); ci.data.attributes['lum'].data.foreach_set('value',(k*np.clip(np.sin(f),0,1)**3*ss(z,.25,.7)).astype(np.float32)); drift(D,t,(.5,0,.05))
    return mover,{'t1':vista((-1.8,-3.4,4.6),(-.3,1.0,.2),(.9,-2.9,2.7),(.4,1.0,.25),lente=42,f=1.8)}
