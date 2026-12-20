import numpy as np
from edge_curve import smooth_curve
for scale in (1., .8):
    for angle in (0., .37, 1.21):
        x = np.linspace(-5,5,51)
        y = .12*np.sin(x)+.045*(-1.)**np.arange(len(x))
        p = np.c_[x,y,np.zeros_like(x)]*scale
        offset=np.array([0.,.5,0.])*scale
        c,s=np.cos(angle),np.sin(angle)
        v = np.vstack([p,p+offset,p-offset]) @ np.array([[c,s,0],[-s,c,0],[0,0,1]])
        before=v.copy()
        n=len(x)
        chain = np.arange(n)
        edges = np.full((len(v),2),-1,int)
        edges[chain] = np.c_[chain+n,chain+2*n]
        fit = smooth_curve(v,chain,edges,max_shift=.13*scale)
        delta = v-before
        assert 0<fit["max_slide"]<=.13*scale+1e-8
        assert not np.any(delta[np.r_[0,n-1:3*n]])
        assert np.max(abs(np.cross(delta[:n],before[n:2*n]-before[2*n:])))<1e-9
        assert np.linalg.norm(np.diff(v[:n],n=2,axis=0))<np.linalg.norm(np.diff(before[:n],n=2,axis=0))
        for invalid in (chain[:3],np.r_[chain,chain[0]],chain.astype(float)):
            try: smooth_curve(v,invalid,edges)
            except ValueError: continue
            raise AssertionError("invalid chain")
        assert np.array_equal(edges[chain,0],chain+n)
print("PASS constrained spline, 2 scales x 3 orientations, fixed endpoints, edge containment, displacement bound")
