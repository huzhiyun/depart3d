"""Run from a fresh unpacked skill. Pass --blender /path/to/blender for visibility tests."""
import argparse,subprocess,sys
from pathlib import Path
from importlib.metadata import version
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--blender')
opts=p.parse_args()
folder=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Disable Python optimization to run assertions')
for package in ['numpy','scipy','trimesh','networkx','lxml','manifold3d']:print(package,version(package),flush=True)
for name in ['hierarchy','edge_curve','uv','alignment','consensus','continuity','islands','texture','reviewed','replay','sample','split_print']:
    print(name,flush=True)
    subprocess.run([sys.executable,'-B',name+'_test.py'],cwd=folder,check=True)
if opts.blender:
    subprocess.run([opts.blender,'-b','--factory-startup','--python-exit-code','1','-P','seam_rays.py'],cwd=folder,check=True)
else:print('Blender occlusion tests skipped')
