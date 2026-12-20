"""Blender background. Require both faces to be the first hits from the same camera."""
from mathutils.bvhtree import BVHTree
import numpy as np
import sys

def visible(v,f,pairs,edges,directions,weight=.45):
    assert 0<weight<=1 and np.allclose(np.linalg.norm(directions,axis=1),1)
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    t=v[f[pairs]]
    assert np.all((f[pairs][...,None]==edges[:,None,None,:]).any(axis=2))
    mid=v[edges].mean(1)
    samples=mid[:,None,:]*(1-weight)+weight*t.mean(2)
    normals=np.cross(t[:,:,1]-t[:,:,0],t[:,:,2]-t[:,:,0])
    norm=np.linalg.norm(normals,axis=-1)
    assert (norm>0).all()
    normals/=norm[:,:,None]
    dist=float(np.linalg.norm(np.ptp(v,axis=0))*1.1)
    seen=np.zeros((len(pairs),len(directions)),bool)
    for j,ray in enumerate(directions):
        ids=np.flatnonzero(((normals@ray)>.1).all(1))
        starts=(samples[ids]+dist*ray).tolist()
        direction=(-ray).tolist()
        for i,(a,b) in zip(ids,starts):
            seen[i,j]=tree.ray_cast(a,direction)[2]==pairs[i,0] and tree.ray_cast(b,direction)[2]==pairs[i,1]
    return seen

def test():
    v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,.5],[1,0,.5],[1,1,.5]],float)
    f=np.array([[0,1,2],[0,2,3],[4,5,6]])
    for scale in (.8,1,100):
        for count in (2,3):
            seen=visible(v*scale,f[:count],np.array([[0,1]]),np.array([[0,2]]),np.array([[0,0,1],[0,0,-1]],float))
            assert seen.tolist()==[[count==2,False]]
    print('occlusion fixtures PASS')

if __name__=='__main__':
    test()
    if '--' in sys.argv:
        source,query,dest=sys.argv[sys.argv.index('--')+1:]
        d=np.load(source);q=np.load(query)
        result=visible(d['a'],d['f'],q['pairs'],q['edges'],q['directions'])
        np.savez_compressed(dest,seen=result,pairs=q['pairs'],edges=q['edges'],directions=q['directions'])
        print('two views',np.mean(result.sum(1)>=2))
