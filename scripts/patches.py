"""Appearance-independent seeds from eroded smooth surface interiors."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,dijkstra

def regions(mesh,threshold=.25,rings=3,min_fraction=.00025):
    u,v=mesh.face_adjacency.T;n=len(mesh.faces)
    angle=mesh.face_adjacency_angles
    valley=np.where(mesh.face_adjacency_convex,angle*.34,angle)
    border=np.zeros(n,bool)
    border[u[valley>threshold]]=True;border[v[valley>threshold]]=True
    for _ in range(rings):
        hit=border[u]|border[v]
        border[u[hit]]=True;border[v[hit]]=True
    hit=~(border[u]|border[v])
    net=coo_matrix((np.ones(hit.sum()),(u[hit],v[hit])),shape=(n,n))
    _,ids=connected_components(net,directed=False)
    area=np.bincount(ids,weights=mesh.area_faces*(~border))
    seeds=np.flatnonzero((~border)&(area[ids]>=mesh.area*min_fraction))
    if not len(seeds):raise ValueError('no reliable interiors')
    dist=np.linalg.norm(mesh.triangles_center[u]-mesh.triangles_center[v],axis=1)
    cost=dist/np.median(dist)+15*valley**2
    graph=coo_matrix((cost,(u,v)),shape=(n,n)).tocsr()
    length,_,source=dijkstra(graph,directed=False,indices=seeds,min_only=True,return_predecessors=True)
    valid=source>=0
    out=np.full(n,-1,int)
    out[valid]=np.unique(ids[source[valid]],return_inverse=True)[1]
    return out,length
