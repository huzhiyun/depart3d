from pipeline import *
import json
from pathlib import Path
report={}
def rejects(name,fn):
    try: fn()
    except ValueError as ex:report[name]=str(ex);return
    raise AssertionError(name)
def exercise(p):
    m=build(p,p.key())
    lock=m.key()
    colors=dict(zip(m.paths,['brown','blue','gold']))
    original=assign(m,lock,colors)
    merged=assign(m,lock,dict.fromkeys(p.paths,'blue'))
    assert len(np.unique(merged))==1 and np.array_equal(original,assign(m,lock,colors))
    verify_export(m,lock,colors,m.vertices.astype('f'),m.faces,original)
    return m
V=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)
F=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
paths=('身体/服装/上衣','身体/皮具/背带','身体/扣件/外框')
p=Proposal(V,F,paths,np.array([[0,4,5],[4,0,6],[4,5,0],[0,3,2.]],float))
m=exercise(p)
report['triple']=len(m.faces)
s=suggest(V,F,{paths[0]:[0,1],paths[1]:[2,3]})
exercise(s)
rejects('pending',lambda:build(replace(p,pending=(0,)),p.key()))
rejects('stale',lambda:build(replace(p,distance=p.distance+.01),p.key()))
r=m.region.copy();r[0]=(r[0]+1)%3
rejects('wrong_side',lambda:audit(p,replace(m,region=r)))
pal=dict.fromkeys(paths,'blue')
rejects('relabel_after_lock',lambda:assign(replace(m,region=r),m.key(),pal))
rejects('missing_color',lambda:assign(m,m.key(),{}))
rejects('changed_paint',lambda:verify_export(m,m.key(),pal,m.vertices,m.faces,np.full(len(r),'red')))
rejects('hole',lambda:build(replace(p,faces=F[:-1]),replace(p,faces=F[:-1]).key()))
# Interior zone absent at all corners
p2=replace(p,distance=np.array([[0,4,1],[4,0,1],[4,0,1],[0,4,1]],float))
exercise(p2)
