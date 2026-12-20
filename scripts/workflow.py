"""NPZ boundary definition -> independently reviewed digest -> locked partition -> material IDs."""
from pathlib import Path
import argparse,json
import numpy as np
from pipeline import Proposal,Partition,build,assign,require,verify_export

def proposal(file):
    with np.load(file,allow_pickle=False) as d:
        return Proposal(d['vertices'],d['faces'],tuple(d['paths'].tolist()),d['distance'],tuple(d['pending'].tolist()),str(d['source']))

def freeze(file,key,target):
    p=proposal(file)
    m=build(p,key)
    with open(target,'xb') as stream:
        np.savez_compressed(stream,**vars(m),source=p.source)
    return m.key()

def load(file):
    with np.load(file,allow_pickle=False) as d:
        return Partition(*(d[k] for k in ('vertices','faces','parent','bary','region')),tuple(d['paths'].tolist()),str(d['definition']))

def paint(file,key,palette,target):
    m=load(file)
    ids=assign(m,key,palette,limit=len(m.paths))
    with open(target,'xb') as stream:
        np.savez_compressed(stream,vertices=m.vertices,faces=m.faces,colors=ids,lock=key)
    with np.load(target) as d:verify_export(m,key,palette,d['vertices'],d['faces'],d['colors'],limit=len(m.paths))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest='action',required=True)
    for name,fields in [('inspect',['input']),('freeze',['input','key','output']),('paint',['input','key','palette','output'])]:
        cmd=commands.add_parser(name)
        for field in fields:cmd.add_argument(field)
    a=cli.parse_args()
    if a.action=='inspect':
        p=proposal(a.input)
        print(json.dumps(dict(source=p.source,paths=p.paths,pending=len(p.pending),digest=p.key()),ensure_ascii=False))
    elif a.action=='freeze':print(freeze(a.input,a.key,a.output))
    else:paint(a.input,a.key,json.loads(Path(a.palette).read_text()),a.output)
