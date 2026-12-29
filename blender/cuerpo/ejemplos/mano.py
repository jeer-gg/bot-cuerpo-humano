from lib import *
import lib


def construir():
    reset(**R); world((.16,.19,.24),.6); fg=((.10,.12,.15),6,15)
    h=.0155 if not Q else .026; lo=V(-1.35,-.75,-2.0); P=grid(lo,V(.85,.55,1.25),h); X,Y,Z=P[...,0],P[...,1],P[...,2]
    pa=smin(caja(P,(0,.0,-.42),(.50,.155,.47),.15),ball(P,(-.27,-.09,-.60),(.24,.19,.33)),.12); pa=smin(pa,ball(P,(.30,-.06,-.55),(.19,.16,.36)),.10); pa=smin(pa,cadena(P,[(0,.02,-.85),(0,.03,-1.3),(0,.04,-2.2)],[.30,.235,.27],8),.16)
    F=pa; jun=[]; nail=[]; pun=[]
    for x,L_,r,ab,cu in((-.385,.80,.118,-.10,.16),(-.125,.93,.125,-.02,.10),(.135,.86,.120,.05,.12),(.375,.66,.103,.14,.18)):
        b=V(x,.0,.02); a1=V(ab,-cu*.5,1); a1/=np.linalg.norm(a1); a2=V(ab*1.0,-cu*1.4,1); a2/=np.linalg.norm(a2); a3=V(ab*.9,-cu*2.2,1); a3/=np.linalg.norm(a3); p1=b+a1*L_*.46; p2=p1+a2*L_*.30; p3=p2+a3*L_*.24; c=curve([b-a1*.25,b,p1,p2,p3],34)
        d=None
        for i in range(33):
            s=i/32; rr=r*(1.06-.16*s)+.010*math.exp(-((s-.55)/.05)**2)+.008*math.exp(-((s-.80)/.04)**2); q=cone(P,c[i],c[i+1],rr,rr); d=q if d is None else smin(d,q,.01)
        F=smin(F,d,.045); jun+=[(b+V(0,0,.05),a1,r),(p1,a2,r),(p2,a3,r)]; nail.append((p3+a3*(-.02),a3,r)); pun.append(p3)
    tc=curve([(-.28,-.06,-.72),(-.56,-.10,-.46),(-.80,-.15,-.16),(-.95,-.20,.10)],26); d=None
    for i in range(25):
        s=i/24; rr=.165-.05*s+.012*math.exp(-((s-.66)/.06)**2); q=cone(P,tc[i],tc[i+1],rr,rr); d=q if d is None else smin(d,q,.01)
    F=smin(F,d,.09); ta=(tc[-1]-tc[-6])/np.linalg.norm(tc[-1]-tc[-6]); jun.append((tc[16],ta,.13)); nail.append((tc[-1]-ta*.02,ta,.118)); pun.append(tc[-1])
    gr=np.zeros_like(F)
    for p,a,r in jun:
        q=P-np.asarray(p,np.float32); al=q@np.asarray(a,np.float32); ce=np.linalg.norm(q,axis=-1)<r*1.9; fr=ss(-q[...,1],-.03,.05)
        gr=np.maximum(gr,ce*fr*(np.exp(-(al/.011)**2)*.020+np.exp(-((al-.035)/.009)**2)*.010)); gr=np.maximum(gr,ce*(1-fr)*.012*np.exp(-(al/.06)**2)*np.abs(np.sin(al*150)))
    def linea(pts,w,k):
        nonlocal gr
        c=curve(pts,40); t=cKDTree(c[:,[0,2]]); m=(Y<.02)&(np.abs(pa)<.05); dd=np.full(F.shape,9.,np.float32); dd[m]=t.query(np.stack([X[m],Z[m]],-1))[0]; gr=np.maximum(gr,k*np.exp(-(dd/w)**2))
    linea([(-.50,0,-.22),(-.18,0,-.30),(-.03,0,-.62),(-.06,0,-.92)],.014,.024); linea([(-.50,0,-.20),(-.10,0,-.28),(.22,0,-.46),(.42,0,-.62)],.013,.020); linea([(.50,0,-.26),(.20,0,-.20),(-.08,0,-.10),(-.22,0,.0)],.013,.022); linea([(-.24,0,-1.02),(0,0,-1.04),(.24,0,-1.0)],.010,.016)
    F=F+gr+noise3(F.shape,.05/h,4)*.0022; v,f=iso(F,lo,h)
    dorso=ss(v[:,1],.02,.12); ve=np.zeros(len(v))
    for p in([(-.10,.2,-1.7),(-.16,.2,-1.0),(-.24,.2,-.45),(-.27,.2,-.02)],[(.12,.2,-1.7),(.06,.2,-1.0),(.14,.2,-.5),(.0,.2,-.05)],[(.06,.2,-1.0),(.24,.2,-.6),(.26,.2,-.05)]): ve=np.maximum(ve,np.exp(-(cKDTree(curve(p,50)[:,[0,2]]).query(v[:,[0,2]])[0]/.024)**2))
    v[:,1]+=.016*ve*dorso; ro=np.exp(-(cKDTree(np.array(pun)).query(v)[0]/.17)**2)[:,None]*.55; g_=samp(gr,v,lo,h); k=np.clip(g_/.02,0,1)[:,None]*.45
    col=PIEL*(1-ro)+ro*V(.72,.27,.20); col=col*(1-k)+k*V(.48,.17,.12); vv=(ve*dorso*.35)[:,None]; col=col*(1-vv)+vv*V(.30,.30,.42)
    mesh('m',v,f,mat('m',attr='Col',var=(5,.12),bump=((70,.32,'v'),(28,.18,'n'),(150,.18,'n')),rough=.45,coat=.08,sss=.25,sssr=(.10,.04,.022),rim=((1,.55,.4),.18,3),fog=fg),attrs={'Col':col})
    un=[]
    for p,a,r in nail:
        w,ff=ico(4); w=w.copy(); s=np.sign(w)*np.abs(w)**.75; ex=np.cross(a,(0,1,0)); ex/=np.linalg.norm(ex); ey=np.cross(ex,a); ey=ey if ey[1]>0 else -ey; q=s*V(r*.72,.03,r*1.0); q[:,1]+=-(q[:,0]**2)*3.6; un.append((p+q[:,:1]*ex+(q[:,1:2]+r*.93)*ey+q[:,2:]*a,ff))
    mesh('un',*join(un),mat('un',(.80,.46,.40),rough=.2,coat=.8,sss=.2,sssr=(.05,.02,.02),rim=((1,.8,.75),.25,3),fog=fg))
    luces(1.0,con=(.6,.75,1),bor=(1,.75,.6),c=(-.1,0,-.2))
    return (lambda t,u: None),{'palma':('una mano humana abierta, vista por la palma con sus líneas',orb(-.55,5.4,.3),(-.18,0,-.18),orb(.15,4.5,.0),(-.18,0,-.18),5.2,4.35,50,3),
        'dorso':('el dorso de la mano con sus venas y uñas',(2.0,4.4,.6),(-.18,0,-.18),(.8,4.5,.4),(-.18,0,-.18),4.75,4.45,50,3),
        'dedos':('las yemas de los dedos muy de cerca',(-1.3,-2.6,1.2),(-.1,-.1,.62),(-.4,-2.7,1.0),(-.05,-.1,.62),2.7,2.5,48,2.4),
        'unas':('las uñas de la mano muy de cerca',(1.2,2.5,1.3),(-.1,0,.62),(.4,2.6,1.2),(-.1,0,.62),2.7,2.6,48,2.4)}
