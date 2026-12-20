"""Surface components behind contrast barriers. Keep light-only evidence distinct."""
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import numpy as np

def islands(m,core,rgb,clear,solo,min_area=.4,chroma=.14,contrast=.38):
    rgb=np.asarray(rgb,float)
    if rgb.shape!=(len(m.faces),3) or not np.isfinite(rgb).all() or rgb.min()<0 or rgb.max()>255 or not np.all((clear>=0)&(solo>=clear)):raise ValueError('invalid measurements')
    n=len(core)
    u,v=m.face_adjacency.T
    lum=rgb.sum(1)
    c=rgb/np.maximum(lum[:,None],1)
    good=(core>=0)&(clear>=2)&(clear>=solo*.45)&(lum>=90)
    eligible=good[u]&good[v]&(core[u]==core[v])&(m.face_adjacency_angles<.25)
    color=np.linalg.norm(c[u]-c[v],axis=1)>=chroma
    light=np.abs(np.log((lum[u]+1)/(lum[v]+1)))>=contrast
    free=eligible&~color&~light
    graph=coo_matrix((np.ones(free.sum()),(u[free],v[free])),shape=(n,n))
    _,group=connected_components(graph,directed=False)
    area=np.bincount(group,weights=m.area_faces*good)
    a,b=group[u],group[v]
    border=a!=b
    unsafe=np.zeros(len(area),bool)
    unsafe[group[(np.bincount(m.edges_unique_inverse)[m.edges_unique_inverse].reshape(-1,3)!=2).any(1)]]=True
    unsafe[group[m.face_adjacency[border&~eligible]]]=True
    edge_ids=np.flatnonzero(border)
    labels=np.r_[a[border],b[border]]
    order=np.argsort(labels)
    keys,idx=np.unique(labels[order],return_index=True)
    rows={}
    for k,edges in zip(keys,np.split(np.tile(edge_ids,2)[order],idx[1:])):
        if area[k]<min_area:continue
        _,degree=np.unique(m.face_adjacency_edges[edges],return_counts=True)
        state='uncertain' if unsafe[k] else 'branch' if (degree!=2).any() else 'chroma' if color[edges].mean()>=.5 else 'light'
        rows[int(k)]=dict(state=state,area=float(area[k]),edges=len(edges))
    return group,rows

def context(m,g,rows,rgb,rings=6):
    """Compare an island to both immediate rim and distant surround."""
    x=np.asarray(rgb,float)
    x=x/np.maximum(x.sum(1,keepdims=True),1)
    u,v=m.face_adjacency.T
    for k,r in rows.items():
        if r['state']!='chroma':continue
        inside=g==k
        seen=inside.copy()
        for j in range(rings):
            edges=seen[u]^seen[v]
            outer=np.unique(np.where(seen[u[edges]],v[edges],u[edges]))
            if j==0:rim=outer
            seen[outer]=True
        if len(outer)<5 or len(rim)<5:
            r['context']='insufficient'
            continue
        center=np.median(x[inside],axis=0)
        near=np.linalg.norm(np.median(x[rim],axis=0)-center)
        far=np.linalg.norm(np.median(x[outer],axis=0)-center)
        r.update(near=float(near),far=float(far),context='possible_hole' if far<.5*near else 'review')
    return rows
