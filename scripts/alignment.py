"""Match both sides of seams via mutual area majorities, compare on surface."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

def match(a,b,area):
    if not (len(a)==len(b)==len(area) and np.all(area>0)):raise ValueError('area')
    def best(x,y):
        out={}
        for k in np.unique(x[x>=0]):
            ids=x==k
            vals,w=np.unique(y[ids],return_inverse=True)
            mass=np.bincount(w,weights=area[ids])
            j=mass.argmax()
            if vals[j]>=0 and mass[j]>.5*mass.sum():out[int(k)]=int(vals[j])
        return out
    ab,ba=best(a,b),best(b,a)
    return ab,ba,{i:j for i,j in ab.items() if ba.get(j)==i}

def compare(m,a,b,limit=.4):
    ab,ba,mutual=match(a,b,m.area_faces)
    mid=m.vertices[m.edges_unique].mean(1)
    tri=m.edges_unique_inverse.reshape(-1,3)
    i=tri.ravel();j=np.roll(tri,1,axis=1).ravel()
    graph=coo_matrix((np.linalg.norm(mid[i]-mid[j],axis=1),(i,j)),shape=(len(mid),)*2).tocsr()
    def groups(x):
        p=x[m.face_adjacency]
        idx=np.flatnonzero(p[:,0]!=p[:,1])
        uv=m.face_adjacency_edges[idx]
        ids=m.edges_unique_inverse.reshape(-1,3)[m.face_adjacency[idx,0]]
        ok=(m.edges_unique[ids]==np.sort(uv,axis=1)[:,None,:]).all(2)
        assert np.all(ok.sum(1)==1)
        lookup={}
        for k,pair in enumerate(np.sort(p[idx],axis=1)):lookup.setdefault(tuple(pair),[]).append(k)
        return idx,ids[ok],lookup
    def side(src,dst,dominant,paired):
        idx,ids,lookup=src
        status=np.full(len(ids),3,'i')
        for (x,y),rows in lookup.items():
            if x in dominant and dominant[x]==dominant.get(y):status[rows]=2
            if x not in paired or y not in paired:continue
            key=tuple(sorted((paired[x],paired[y])))
            status[rows]=1
            if key not in dst[2]:continue
            target=dst[1][dst[2][key]]
            dist=dijkstra(graph,directed=False,indices=target,min_only=True,limit=limit)
            status[np.asarray(rows)[np.isfinite(dist[ids[rows]])]]=0
        return idx,status
    left,right=groups(a),groups(b)
    return mutual,side(left,right,ab,mutual),side(right,left,ba,{v:k for k,v in mutual.items()})
