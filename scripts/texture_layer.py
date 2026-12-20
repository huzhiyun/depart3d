"""Candidate traces, never change geometry labels. RGB range 0..255."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def trace(m,core,rgb,clear,solo,min_length=1.,min_sum=90,min_ratio=.45):
    n=len(m.faces)
    if not (core.shape==clear.shape==solo.shape==(n,) and rgb.shape==(n,3) and np.isfinite(rgb).all() and rgb.min()>=0 and rgb.max()<=255 and np.all((clear>=0)&(clear<=solo))):raise ValueError('input')
    u,v=m.face_adjacency.T
    bright=rgb.astype(float).sum(1)
    c=rgb/np.maximum(bright[:,None],1.)
    diff=np.linalg.norm(c[u]-c[v],axis=1)
    raw=(core[u]>=0)&(core[u]==core[v])&(diff>=.18)
    light=bright>=min_sum
    visible=(clear>=2)&(clear>=solo*min_ratio)
    status=np.zeros(len(u),np.int8)
    status[raw]=1
    status[raw&light[u]&light[v]]=2
    status[raw&light[u]&light[v]&visible[u]&visible[v]]=3
    ok=(status==3)&(m.face_adjacency_angles<.25)
    status[ok]=4
    ids=np.full(len(u),-1,int)
    if ok.any():
        a,b=m.face_adjacency_edges[ok].T
        # Edges touching at a vertex but belonging to different cores cannot join.
        h=np.stack((core[u[ok]],core[u[ok]]),1)
        _,inv=np.unique(np.column_stack((h.ravel(),np.column_stack((a,b)).ravel())),axis=0,return_inverse=True)
        i,j=inv.reshape(-1,2).T
        graph=coo_matrix((np.ones(len(i)),(i,j)),shape=(inv.max()+1,)*2)
        _,cc=connected_components(graph,directed=False)
        _,label=np.unique(cc[i],return_inverse=True)
        length=np.bincount(label,weights=np.linalg.norm(m.vertices[a]-m.vertices[b],axis=1))
        ids[ok]=label
        status[ok]=np.where(length[label]>=min_length,5,4)
    return status,ids
