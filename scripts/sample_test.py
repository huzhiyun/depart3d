from pipeline import Proposal,build,assign
from core3mf import export,readback
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import trimesh as tr,numpy as np,sys
def sample(scale,dest):
    mesh=tr.creation.cylinder(radius=12,height=30,sections=96)
    v=(mesh.vertices+[12,12,15])*scale
    z=v[:,2]/scale
    paths=('fixture/lower','fixture/band','fixture/upper')
    p=Proposal(v,mesh.faces,paths,np.column_stack((z-10,np.zeros_like(z),18-z)),source='analytic-cylinder')
    for pending in [(0,),(1,2)]:
        q=replace(p,pending=pending)
        try:build(q,q.key())
        except ValueError as e:assert 'unresolved' in str(e)
        else:raise AssertionError
    m=build(p,p.key())
    colors=dict(zip(paths,['#127CAE','#874821','#17314C']))
    export(m,m.key(),colors,dest)
    a,b,c=readback(dest)
    t=tr.Trimesh(a,b,process=False)
    assert t.is_volume and np.isclose(t.volume,mesh.volume*scale**3)
    for path,lo,hi in zip(paths,[0,10,18],[10,18,30]):
        h=a[b[c==colors[path]],2]/scale
        assert np.allclose([h.min(),h.max()],[lo,hi])
    loaded=tr.load(str(dest),force='mesh')
    assert loaded.is_volume and np.isclose(loaded.volume,t.volume)
    print(scale,len(b),len(set(c)),round(t.volume,4),'PASS')
with TemporaryDirectory() as temp:
    root=Path(sys.argv[1] if len(sys.argv)>1 else temp)
    for s in (100,80):sample(s/100,root/f'band-{s}.3mf')
