"""Distance along neighboring edge midpoints on the same surface to alternate boundaries."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

def drift(m,source_edges,alt):
    def keys(edges):return np.sort(edges,axis=1)@np.array([len(m.vertices),1],np.int64)
    all_edges=m.edges_unique
    order=np.argsort(keys(all_edges))
    lookup=keys(all_edges)[order]
    def find(edges):
        k=keys(edges)
        ids=order[np.searchsorted(lookup,k)]
        assert np.array_equal(keys(all_edges[ids]),k)
        return ids
    seeds=find(m.face_adjacency_edges[np.ptp(alt[m.face_adjacency],axis=1)>0])
    mid=m.vertices[all_edges].mean(1)
    tri=m.edges_unique_inverse.reshape(-1,3)
    a=tri.ravel();b=np.roll(tri,1,axis=1).ravel()
    w=np.linalg.norm(mid[a]-mid[b],axis=1)
    graph=coo_matrix((w,(a,b)),shape=(len(mid),)*2).tocsr()
    return dijkstra(graph,directed=False,indices=seeds,min_only=True)[find(source_edges)]
