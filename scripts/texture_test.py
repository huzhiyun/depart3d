from texture_layer import trace
import trimesh as tr,numpy as np
for seed in range(20):
    rng=np.random.default_rng(seed)
    m=tr.creation.icosphere(subdivisions=3,radius=rng.uniform(6,15))
    m.apply_transform(tr.transformations.random_rotation_matrix(rng.random(3)))
    x=m.triangles_center[:,0]
    marked=(x>0)&(x<2)
    color=np.where(marked[:,None],[200,120,18],[15,120,180])+rng.normal(0,2,(len(x),3))
    full=np.full(len(x),8);core=np.zeros(len(x),int)
    truth=np.any(np.diff(marked[m.face_adjacency],axis=1),axis=1)
    for rgb,vis,expected in [(color,full,5),(color*.1,full,1),(color,np.where(marked,2,8),2)]:
        status,ids=trace(m,core,rgb,vis,full)
        assert np.array_equal(status==expected,truth)
        if expected!=5:assert not (status==5).any()
    assert not trace(m,marked.astype(int),color,full,full)[0].any()
    assert not trace(m,core,np.where(marked[:,None],.5,1)*np.array([50,110,200]),full,full)[0].any()
print('20 rotations x 5 checks PASS')
