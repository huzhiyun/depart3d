from consensus import *
import trimesh as tr
m=tr.creation.icosphere(subdivisions=3,radius=10)
x,y,z=m.triangles_center.T
a=(x>0).astype(int);b=(x>1).astype(int)+2
c,ok,d=cores(m,[a,b],.5)
assert np.array_equal(ok,(a==b-2)) and np.all(c[~ok]<0)
assert (c>=0).any() and np.all(c[d<.5]<0)
assert np.array_equal(c,cores(m,[a,7-b],.5)[0])
assert (cores(m,[a,np.full_like(a,-1)],.5)[0]<0).all()
rgb=np.where((y>0)[:,None],[100,20,10],[10,20,100])
assert (evidence(m,c,rgb,np.full(len(c),2))==2).any()
assert (evidence(m,c,rgb,np.ones(len(c)))==-1).all()
print('consensus PASS')
