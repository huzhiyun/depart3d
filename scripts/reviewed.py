"""Connect source face review to an existing candidate on the same mesh."""
import numpy as np
from region_review import semantic_ids
from pipeline import Proposal,require,digest

def bind(vertices,faces,origin,regions,book,source,distance,pending=()):
    require(book['source']==source and bool(source),'source mismatch')
    paths,labels=semantic_ids(regions,book,faces,origin)
    require(distance.shape==(len(vertices),len(paths)) and np.isfinite(distance).all(),'bad field')
    scores=distance[faces].mean(axis=1)
    mismatch=np.flatnonzero((scores.argmin(axis=1)!=labels) | ((scores==scores.min(axis=1)[:,None]).sum(axis=1)!=1))
    return Proposal(vertices,faces,tuple(paths),distance,tuple(sorted(set(pending).union(map(int,mismatch)))),digest(source,book['key'],labels))
