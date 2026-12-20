"""Conservative candidate interiors. No color or label propagation across uncertain surfaces."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from alignment import match

def cores(mesh,variants,margin):
    if len(variants)<2 or not np.isfinite(margin) or margin<=0:raise ValueError('variants or margin')
    base=variants[0]
    if any(g.shape!=(len(mesh.faces),) or g.dtype.kind!='i' for g in variants):raise ValueError('face labels')
    valid=base>=0
    for g in variants[1:]:
        pairs=match(base,g,mesh.area_faces)[2]
        ok=np.zeros(len(g),bool)
        for i,j in pairs.items():ok|=(base==i)&(g==j)
        valid&=ok
    adj=mesh.face_adjacency
    edge=np.zeros(len(base),bool)
    edge[adj[np.ptp(base[adj],axis=1)>0]]=True
    counts=np.bincount(mesh.edges_unique_inverse)
    edge|=(counts[mesh.edges_unique_inverse].reshape(-1,3)!=2).any(1)
    seeds=np.flatnonzero(~valid|edge)
    u,v=adj.T
    w=np.linalg.norm(np.diff(mesh.triangles_center[adj],axis=1)[:,0],axis=1)
    G=coo_matrix((w,(u,v)),shape=(len(base),)*2).tocsr()
    dist=dijkstra(G,directed=False,indices=seeds,min_only=True) if len(seeds) else np.full(len(base),np.inf)
    return np.where(valid&(dist>=margin),base,-1),valid,dist

def evidence(mesh,ids,rgb,clear,angle=.25,chroma=.18):
    if rgb.shape!=(len(ids),3) or clear.shape!=ids.shape:raise ValueError('shape')
    color=rgb.astype(float)
    color/=np.maximum(color.sum(1,keepdims=True),1.)
    u,v=mesh.face_adjacency.T
    inside=(ids[u]>=0)&(ids[u]==ids[v])&(clear[u]>=2)&(clear[v]>=2)
    relief=mesh.face_adjacency_angles>=angle
    tone=np.linalg.norm(color[u]-color[v],axis=1)>=chroma
    return np.where(inside,relief.astype(int)+2*tone,-1)
