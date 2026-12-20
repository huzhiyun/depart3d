"""Constrained B-spline fitting for previously reviewed open contours."""
import numpy as np
from scipy.interpolate import splprep,splev
from scipy.optimize import lsq_linear
from scipy.sparse import diags,eye,vstack

def smooth_curve(vertices,chain,edge_endpoints,amount=.095,max_shift=.13):
    if (not isinstance(vertices,np.ndarray) or vertices.dtype!=np.float64 or
            vertices.ndim!=2 or vertices.shape[1]!=3 or not np.isfinite(vertices).all()):
        raise ValueError('finite float64 XYZ required')
    chain=np.asarray(chain)
    edge_endpoints=np.asarray(edge_endpoints)
    if (chain.ndim!=1 or len(chain)<4 or chain.dtype.kind not in 'iu' or
            len(np.unique(chain))!=len(chain) or chain.min()<0 or chain.max()>=len(vertices)):
        raise ValueError('expected unique ordered open chain')
    if edge_endpoints.shape!=(len(vertices),2) or edge_endpoints.dtype.kind not in 'iu':
        raise ValueError('expected two source-edge vertex IDs per point')
    source=edge_endpoints[chain[1:-1]]
    if source.min()<0 or source.max()>=len(vertices) or np.isin(source,chain[1:-1]).any():
        raise ValueError('source edge missing or mutable')
    if not (np.isfinite(amount) and amount>=0 and np.isfinite(max_shift) and max_shift>0):
        raise ValueError('invalid fit bounds')
    # Only slide existing crossings along their own original mesh edges.
    p=vertices[chain]; d=np.linalg.norm(np.diff(p,axis=0),axis=1)
    if d.min()<=1e-10:raise ValueError('repeated point')
    s=np.r_[0,d.cumsum()]
    u=np.linspace(0,s[-1],max(4,int(s[-1]/.055)+1))
    res=np.array([np.interp(u,s,c) for c in p.T])
    w=np.ones(len(u));w[[0,-1]]=1000
    tck,_=splprep(res,u=u,w=w,s=len(u)*amount**2)
    target=np.array(splev(s,tck)).T
    T=np.array(splev(s,tck,der=1)).T
    T/=np.linalg.norm(T,axis=1,keepdims=True)
    j=np.asarray(chain[1:-1]); a,b=vertices[edge_endpoints[j]].transpose(1,0,2)
    direction=b-a
    span=np.linalg.norm(direction,axis=1)
    if span.min()<=1e-10:raise ValueError("zero length source edge")
    direction/=span[:,None]
    offset=((p[1:-1]-a)*direction).sum(1)
    if np.max(np.linalg.norm(p[1:-1]-a-offset[:,None]*direction,axis=1))>1e-7 or (offset<0).any() or (offset>span).any():
        raise ValueError("crossing does not lie on source segment")
    # Optimize perpendicular distance to spline and local curvature, keep endpoints fixed.
    tang=T[1:-1]
    N=direction-(direction*tang).sum(1)[:,None]*tang
    rel=(target-p)[1:-1]
    rel-=tang*(rel*tang).sum(1)[:,None]
    frac=d[:-1]/(d[1:]+d[:-1])
    R=diags([1-frac,-np.ones(len(j)),frac],[0,1,2],shape=(len(j),len(chain))).tocsr()
    A=[];Y=[]
    for q in range(3):
        A.extend([diags(N[:,q]),2*R[:,1:-1]@diags(direction[:,q])])
        Y.extend([rel[:,q],-2*(R@p[:,q])])
    A.append(.10*eye(len(j)));Y.append(np.zeros(len(j)))
    sol=lsq_linear(vstack(A).tocsr(),np.concatenate(Y),bounds=(np.maximum(-max_shift,.018*span-offset),np.minimum(max_shift,.982*span-offset)),tol=1e-7)
    if not sol.success or not np.isfinite(sol.x).all() or np.max(abs(sol.x))>max_shift+1e-9:
        raise ValueError("bounded fit failed")
    vertices[j]+=direction*sol.x[:,None]
    return dict(knots=tck[0].tolist(),controls=np.array(tck[1]).T.tolist(),degree=tck[2],max_slide=float(abs(sol.x).max()))
