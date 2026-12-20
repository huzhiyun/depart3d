from continuity import compare
import numpy as np, trimesh as tr
import json
from pathlib import Path
from collections import Counter
results=Counter()
for j in range(40):
    rng=np.random.default_rng(j)
    t=tr.creation.revolve([(0,-10),(12,-10),(12,-5),(12,-3),(14,-3),(14,0),(14,3),(12,3),(12,5),(12,10),(0,10)],sections=rng.integers(30,90))
    c=t.triangles_center
    cut=c[:,0]>0
    raised=np.abs(c[:,2])<=3+1e-6
    t.apply_transform(tr.transformations.random_rotation_matrix(rng.random(3)))
    for label,mode,scope,contrast in [('shadow',cut,'relief',.6),('painted',cut,'printed',.6),('unrelated',cut,'relief',.04),('fold',raised,'relief',.5)]:
        vis=np.clip(.2+contrast*mode+rng.normal(0,.04,len(c)),0,1)
        ans=compare(t,mode,vis,mode,scope)['status']
        results[label+':'+ans]+=1
        if label!='shadow':assert ans!='propose_continuous'
print(results)
