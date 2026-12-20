"""Compare split vs one continuous material. Occlusion association alone cannot prove semantics."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def compare(mesh,mode,visibility,split,domain='relief'):
    mode=np.asarray(mode,bool);split=np.asarray(split,bool)
    area=mesh.area_faces
    if not np.isfinite(visibility).all() or np.min(visibility)<0 or np.max(visibility)>1:raise ValueError('visibility')
    if domain!='relief' or len(np.unique(mode))!=2:return {'status':'review'}
    u,v=mesh.face_adjacency.T
    length=np.linalg.norm(np.diff(mesh.vertices[mesh.face_adjacency_edges],axis=1)[:,0],axis=1)
    theta=np.where(mesh.face_adjacency_convex,0,mesh.face_adjacency_angles)
    def seam(x):
        mask=x[u]!=x[v]
        return float(length[mask&(theta>.19)].sum()/max(length[mask].sum(),1e-8))
    vis=np.array([np.average(visibility[mode==j],weights=area[mode==j]) for j in (0,1)])
    exposed=int(vis.argmax())
    share=float(area[mode==exposed].sum()/area.sum())
    crossing=mode[u]!=mode[v]
    weights=length[crossing]
    occlusion_delta=abs(visibility[u]-visibility[v])
    transition=float(np.average(occlusion_delta[crossing],weights=weights)) if crossing.any() else 0.
    same=split[u]==split[v]
    _,ids=connected_components(coo_matrix((np.ones(same.sum()),(u[same],v[same])),shape=(len(mode),)*2),directed=False)
    majors=int((np.bincount(ids,weights=area)>.02*area.sum()).sum())
    anchor=float(area[(mode==exposed)&(visibility>.5)].sum()/area.sum())
    raw=seam(mode);candidate=seam(split)
    strong=vis.max()>.38 and np.ptp(vis)>.18 and anchor>.1 and share>.27
    status='review'
    if strong and raw<.23 and (candidate<.40 or majors>2):status='propose_continuous'
    if candidate>.72 and majors==2 and raw>.32:status='retain_split_candidate'
    return dict(status=status,exposed=exposed,vis=vis.tolist(),raw=raw,candidate=candidate,components=majors,anchor=anchor,share=share,transition=transition)
