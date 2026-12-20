"""Bilinear RGB samples on a UV triangle. Reject unsupported texture wrapping."""
import numpy as np

def sample(uv,tex):
    h,w=tex.shape[:2]
    def rgb(q):
        u,v=(q*np.array([w,h])-.5).T
        if not ((u>=0)&(u<w-1)&(v>=0)&(v<h-1)).all():raise ValueError('UV wrapping required')
        x=np.floor(u).astype(int);y=np.floor(v).astype(int)
        U=(u-x)[:,None];V=(v-y)[:,None]
        return (tex[y,x]*(1-U)+tex[y,x+1]*U)*(1-V)+(tex[y+1,x]*(1-U)+tex[y+1,x+1]*U)*V
    mid=uv.mean(1)
    coarse=np.stack([rgb(mid),*[rgb(.58*mid+.42*uv[:,k]) for k in range(3)]],1)
    dense=np.stack([rgb((uv*np.array([i+1,j+1,6-i-j])[None,:,None]).sum(1)/8) for i in range(6) for j in range(6-i)],1)
    return coarse,dense

def spread(x):
    s=x.sum(2,keepdims=True)
    c=x/np.maximum(s,1.)
    return np.linalg.norm(np.ptp(c,axis=1),axis=1),s.min((1,2))
