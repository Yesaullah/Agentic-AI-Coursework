import numpy as np
np.set_printoptions(precision=6, suppress=True)
zt=np.array([5.,3.,2.,0.]); zs=np.array([3.,2.5,1.,.5]); y=np.array([1.,0,0,0]); T=2.; a=.5; eta=.5
sm=lambda z:np.exp(z-z.max())/np.exp(z-z.max()).sum()
def parts(zs):
    p1=sm(zt); q1=sm(zs); pT=sm(zt/T); qT=sm(zs/T)
    kl=(pT*np.log(pT/qT)).sum(); ce=-np.log(q1[0]); L=a*T*T*kl+(1-a)*ce
    return p1,q1,pT,qT,kl,ce,L
p1,q1,pT,qT,kl,ce,L=parts(zs)
print("teacher T1",p1,"\nstudent T1",q1,"\npT",pT,"\nqT",qT)
print("exps teacher",np.exp(zt),np.exp(zt).sum()); print("exps student",np.exp(zs),np.exp(zs).sum())
print("exps tT2",np.exp(zt/2),np.exp(zt/2).sum()); print("exps sT2",np.exp(zs/2),np.exp(zs/2).sum())
print("terms",pT*np.log(pT/qT))
print("KL",kl,"CE",ce,"T2KL",T*T*kl,"alphaT2KL",a*T*T*kl,"half CE",.5*ce,"L",L)
g_kd=a*T*(qT-pT); g_ce=(1-a)*(q1-y); g=g_kd+g_ce
print("gkd",g_kd,"gce",g_ce,"g",g,"sum",g.sum())
def f(z): return parts(z)[-1]
num=np.array([(f(zs+1e-6*np.eye(4)[i])-f(zs-1e-6*np.eye(4)[i]))/2e-6 for i in range(4)]); print("numeric",num)
zn=zs-eta*g; print("new logits",zn); r=parts(zn); print("new q1",r[1],"qT",r[3],"KL",r[4],"CE",r[5],"L",r[6],"delta",L-r[6])
print("lnp teacher",np.log(pT),"ln qT",np.log(qT))
