from islands import islands
import numpy as np,trimesh as tr
for scale in (1,.8):
    m=tr.creation.icosphere(subdivisions=3,radius=10*scale)
    z=m.triangles_center[:,2];cap=z>5*scale
    clear=np.full(len(z),8)
    for color,name in [([180,120,40],'chroma'),([40,60,80],'light')]:
        rgb=np.where(cap[:,None],color,[80,120,160])
        for hide in (False,True):
            vis=np.where(hide&(m.triangles[:, :,2].min(1)<5*scale)&cap,0,clear)
            g,r=islands(m,clear,rgb,vis,clear)
            if hide:assert all(x['state']=='uncertain' for x in r.values())
            else:
                assert len(r)==2 and all(x['state']==name for x in r.values())
                assert np.array_equal(g==g[z.argmax()],cap)
print('islands PASS')
from islands import context
for hollow in (True,False):
    mark=(z>0)&((z<scale*2) if hollow else True)
    rgb=np.where(mark[:,None],[190,90,25],[20,110,200])
    g,r=islands(m,clear,rgb,clear,clear)
    context(m,g,r,rgb,10)
    assert r[g[z.argmax()]]['context']==('possible_hole' if hollow else 'review')
print('context PASS')
