import numpy as np

try:
 from numba import njit, prange
 NUMBA_AVAILABLE=True
 @njit(parallel=True,cache=True)
 def terminal_gbm_kernel(s0,mu,sigma,chol,z,dt):
  n,steps,m=z.shape; out=np.empty((n,m))
  for p in prange(n):
   logp=np.zeros(m)
   for t in range(steps):
    for j in range(m):
     shock=0.0
     for k in range(m): shock+=z[p,t,k]*chol[j,k]
     logp[j]+=(mu[j]-.5*sigma[j]*sigma[j])*dt+sigma[j]*np.sqrt(dt)*shock
   for j in range(m): out[p,j]=s0[j]*np.exp(logp[j])
  return out
except Exception:
 NUMBA_AVAILABLE=False
 def terminal_gbm_kernel(s0,mu,sigma,chol,z,dt):
  correlated=z@chol.T; return s0[None,:]*np.exp(np.sum((mu-.5*sigma**2)*dt+sigma*np.sqrt(dt)*correlated,axis=1))
