from lib import *
import lib


def construir():
    reset(**R); world((.05,.015,.015),.9); fg=((.075,.018,.018),6,13); g=np.random.default_rng(4)
    fib=[]; rf=.165
    for a in range(-3,4):
        for b in range(-3,4):
            x=(a+b*.5)*rf*2.02; y=b*rf*1.75; d=math.hypot(x,y)
            if d<1.05: fib.append((x,y,.35+1.15*(1-d/1.1)+g.uniform(-.15,.15)))
    mm=mat('fi',attr='Col',bump=((30,.25,'n'),),rough=.33,coat=.5,rim=((1,.35,.25),.45,2.4),fog=fg); vv=[];ff=[];cc=[];o=0; seg=26
    for x,y,top in fib:
        z=np.arange(-2.6,top,.012); w=np.sin(z*2*np.pi/.105+g.uniform(0,.8)); th=np.arange(seg)*2*np.pi/seg; rr=rf*(.94+.028*w); rr=np.r_[rr,rf*.86,rf*.6,rf*.3,.001]; z=np.r_[z,top+.012,top+.016,top+.018,top+.019]
        wob=.02*np.sin(z*2.2+x*5); c=np.stack([x+wob[:,None]+rr[:,None]*np.cos(th),y+rr[:,None]*np.sin(th),np.repeat(z[:,None],seg,1)],-1).reshape(-1,3); vv.append(c)
        k=np.r_[.5+.5*w,.2,.0,.1,.1][:,None]; co=V(.30,.022,.02)*(1-k)+k*V(.74,.17,.12); co[-4:]=V(.80,.30,.24); cc.append(np.repeat(co,seg,0))
        i,j=np.meshgrid(np.arange(len(z)-1),np.arange(seg),indexing='ij'); q=(j+1)%seg; ff.append(np.stack([i*seg+j,i*seg+q,(i+1)*seg+q,(i+1)*seg+j],-1).reshape(-1,4)+o); o+=len(c)
    fv=np.concatenate(vv); fo=mesh('fi',fv,np.concatenate(ff),mm,attrs={'Col':np.concatenate(cc)})
    # puntas: manojo de miofibrillas en cada corte
    mp=[]
    for x,y,top in fib:
        for k in range(19):
            a=k*2.4; rr=rf*.80*math.sqrt((k+.5)/19); zz=top+g.uniform(.05,.16); mp.append(tube(np.array([(x+rr*math.cos(a),y+rr*math.sin(a),top-.05),(x+rr*math.cos(a),y+rr*math.sin(a),zz),(x+rr*math.cos(a),y+rr*math.sin(a),zz+.012)]),np.array([.026,.026,.008]),8))
    pv,pf=join(mp); po=mesh('mp',pv,pf,mat('mp',(.85,.34,.26),rough=.35,coat=.4,rim=((1,.6,.45),.5,2.3),fog=fg))
    # funda abierta
    n,m=120,220; z=np.linspace(-2.6,-.75,n); a=np.linspace(0,2*np.pi,m,endpoint=False); Zz,A=np.meshgrid(z,a,indexing='ij'); bor=-.75+.16*np.sin(A*3+1)+.07*np.sin(A*7); Zz=-2.6+(Zz+2.6)/(1.85)*(bor+2.6); rr=1.24+.02*np.sin(A*18)+.015*np.sin(Zz*9+A*4)+.10*ss(Zz,-1.2,-.7)
    s1=np.stack([rr*np.cos(A),rr*np.sin(A),Zz],-1); s2=np.stack([(rr-.05)*np.cos(A),(rr-.05)*np.sin(A),Zz],-1)[::-1]; sv=np.concatenate([s1,s2]).reshape(-1,3); i,j=np.meshgrid(np.arange(2*n-1),np.arange(m),indexing='ij'); q=(j+1)%m
    so=mesh('fu',sv,np.stack([i*m+j,i*m+q,(i+1)*m+q,(i+1)*m+j],-1).reshape(-1,4),mat('fu',(.80,.52,.46),var=(4,.2),bump=((16,.3,'n'),(50,.2,'n')),rough=.35,coat=.45,rim=((1,.7,.6),.45,2.4),fog=fg))
    cp=[]
    for k in range(9):
        a0=k*.7+g.uniform(0,.3); z=np.linspace(-1.2,.55-.2*g.random(),70); aa=a0+.35*np.sin(z*2.4+k)+.12*np.sin(z*7+k); cp.append(tube(np.c_[1.10*np.cos(aa),1.10*np.sin(aa),z],np.linspace(.032,.010,70),8))
    cv,cf=join(cp); co=mesh('cp',cv,cf,mat('cp',(.55,.012,.012),rough=.25,coat=.8,rim=((1,.15,.08),.4,2.5),fog=fg))
    luces(1.1,con=(.5,.6,1),bor=(1,.3,.2)); D=dust(60,(-3,-3,-3),(3,3,3),.008,(1,.6,.5),1.2)
    def contrae(x,t): e=.5-.5*math.cos(t*4.2); y=x.copy(); y[:,2]=-2.6+(x[:,2]+2.6)*(1-.13*e); y[:,:2]*=1+.09*e*np.exp(-((x[:,2]+.3)/1.0)**2)[:,None]; return y
    def mover(t,u):
        for o,v in((fo,fv),(po,pv),(so,sv),(co,cv)): setv(o,contrae(v,t))
        drift(D,t)
    return mover,{'haz':('un músculo por dentro: cientos de fibras en un manojo que se contrae',orb(-.55,7.0,2.9),(0,0,-.1),orb(.0,5.9,2.5),(0,0,-.05),6.5,5.4,50,2.2),
        'fibras':('las fibras del músculo muy de cerca, con sus rayas, acortándose',(-1.4,-2.7,1.1),(-.1,-.5,.1),(-.5,-2.7,1.0),(0,-.5,.05),2.5,2.25,46,2)}
