from tempfile import TemporaryDirectory
from pathlib import Path
import sys,subprocess,json
import numpy as np
from check import p
def run(*args):
    return subprocess.check_output([sys.executable,'workflow.py',*args],text=True).strip()
with TemporaryDirectory() as folder:
    root=Path(folder)
    src=root/'def.npz';lock=root/'mesh.npz';pal=root/'materials.json'
    np.savez(src,**vars(p))
    key=json.loads(run('inspect',src))['digest']
    sig=run('freeze',src,key,lock)
    for i,values in enumerate([['A','B','C'],['A','A','A'],['A','B','C']]):
        pal.write_text(json.dumps(dict(zip(p.paths,values))))
        run('paint',lock,sig,pal,root/f'{i}.npz')
    a,b,c=[np.load(root/f'{i}.npz') for i in range(3)]
    assert len(np.unique(b['colors']))==1 and len(np.unique(c['colors']))==3
    assert all(np.array_equal(a[k],c[k]) for k in a.files)
    print('PASS')
