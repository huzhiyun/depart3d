import trimesh as tr,numpy as np
from alignment import compare,match
m=tr.creation.icosphere(subdivisions=3)
x,y,z=m.triangles_center.T
a=(x>0).astype(int)
for b in [1-a,10+a]:
    links,l,r=compare(m,a,b)
    assert len(links)==2 and (l[1]==0).all() and (r[1]==0).all()
b=a.copy();b[x>.75]=3
links,l,r=compare(m,a,b)
assert (r[1]==2).any() and not (l[1]==2).any()
assert not match(np.array([1,1]),np.array([2,3]),np.ones(2))[2]
assert not match(np.array([1,1]),np.array([-1,-1]),np.ones(2))[2]
links,l,r=compare(m,a,(x>.25).astype(int),.05)
assert (l[1]==1).any() and (r[1]==1).any()
print('alignment PASS')
