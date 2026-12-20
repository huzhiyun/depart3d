"""Exercise cuts, palette unions, bed limits and the actual on-disk build items."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import trimesh

from core3mf import NS
from pipeline import Partition
from workflow import paint
from split_print import Part, demo, divide, pack, split


def run(folder, name, *args, fail=False):
    out = folder / name
    cmd = [sys.executable, '-B', 'split_print.py', '--out', str(out), *map(str, args)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if fail:
        assert proc.returncode and not out.exists(), proc.stdout
        return
    assert not proc.returncode, proc.stderr
    plan = json.loads((out / 'plan.json').read_text())
    for plate in plan['plates']:
        with zipfile.ZipFile(out / plate['file']) as z:
            root = ET.fromstring(z.read('3D/3dmodel.model'))
        def nodes(tag, parent=root):
            return parent.findall('.//{' + NS + '}' + tag)
        palette = [b.get('displaycolor') for b in nodes('base')]
        assert palette == plate['colors'] and len(palette) <= plan['max_colors']
        assert [o.get('id') for o in nodes('object')] == [i.get('objectid') for i in nodes('item')]
        for obj, row in zip(nodes('object'), plate['parts'], strict=True):
            assert obj.get('name') == row['name']
            vertices = [[float(v.get(k)) for k in 'xyz'] for v in nodes('vertex', obj)]
            triangles = nodes('triangle', obj)
            faces = [[int(t.get(k)) for k in ('v1', 'v2', 'v3')] for t in triangles]
            assert {palette[int(t.get('p1'))] for t in triangles} == set(row['colors'])
            mesh = trimesh.Trimesh(vertices, faces, process=False)
            assert mesh.is_volume and np.allclose(mesh.bounds[0], [*row['xy'], 0])
            assert np.allclose(mesh.extents, row['size'])
            assert (mesh.bounds[1] <= plan['bed_mm']).all()
    return plan


m = demo()
for cap in range(1, 7):
    pieces, zs = split(m, [10, 20, 30, 40, 50], cap, 270)
    assert len(pieces) == (6+cap-1)//cap
    assert np.isclose(sum(p.mesh.volume for p in pieces), m.mesh.volume)
    for p in pieces:
        assert len(p.inks) <= cap
        for c in p.inks:
            source = m.mesh.area_faces[m.colors == c].sum()
            mask = (p.colors == c) & (p.exterior if p.exterior is not None else True)
            assert np.isclose(p.mesh.area_faces[mask].sum(), source)
# A cut through triangles, not on an existing edge loop.
for p in divide(m, 13.5):
    assert p.mesh.is_volume
    for face, ink in zip(p.mesh.triangles_center[p.exterior], p.colors[p.exterior]):
        assert ink == m.colors[min(5, int(face[2] // 10))*64]

A, B, C, D = '#110000', '#223300', '#000044', '#005500'
def box(name, colors, size=(15, 10, 5)):
    return Part(name, trimesh.creation.box(size), np.resize(colors, 12))


ab, bc = box('ab', [A,B]), box('bc', [B,C])
assert len(pack([ab, bc], [60, 50, 50], 2, 5, 3)) == 2
assert len(pack([ab, bc], [20, 25, 10], 3, 5, 3)) == 2
assert pack([ab], [20, 25, 10], 2, 5, 3)[0]['parts'][0]['rotation_z'] == 90
plates = pack([ab, box('cd',[C,D]), box('d',[D])], [80, 80, 50], 3, 5, 3)
assert [r['name'] for r in plates[1]['parts']] == ['cd','d']
with TemporaryDirectory() as td:
    root = Path(td)
    # A single frozen model may already use more than four filaments before splitting.
    palette, labels = np.unique(m.colors, return_inverse=True)
    locked = Partition(m.mesh.vertices, m.mesh.faces, np.arange(len(labels)),
                       np.tile(np.eye(3), (len(labels), 1, 1)), labels,
                       tuple(f'band/{i}' for i in range(6)), 'synthetic')
    np.savez(root/'lock.npz', **vars(locked))
    paint(root/'lock.npz', locked.key(), dict(zip(locked.paths, palette)), root/'painted.npz')
    with np.load(root/'painted.npz') as data:
        assert np.array_equal(data['colors'], m.colors)
    plan = run(root, 'painted', '--input', root/'painted.npz', '--candidates-z', 20, 40,
               '--max-colors', 4)
    assert len(plan['plates']) == 2 and plan['cuts_z_mm'] == [40]
    paths = []
    for obj in (ab, bc):
        paths.append(root / (obj.name + '.npz'))
        np.savez(paths[-1], vertices=obj.mesh.vertices, faces=obj.mesh.faces, colors=obj.colors)
    plan = run(root, 'both', '--input', *paths, '--max-colors', 3)
    rows = plan['plates'][0]['parts']
    assert len(rows) == 2 and rows[1]['xy'][0] >= rows[0]['xy'][0]+rows[0]['size'][0]+5
    run(root, 'overflow', '--input', *paths, '--max-colors', 1, fail=True)
    run(root, 'height', '--input', *paths, '--bed', 40, 40, 4, fail=True)
    run(root, 'width', '--input', *paths, '--bed', 16, 16, 10, fail=True)
    run(root, 'empty', '--demo', '--max-colors', 0, fail=True)
    test = run(root, 'demo', '--demo', '--max-colors', 2)
    assert test['cuts_z_mm'] == [20, 40] and len(test['plates']) == 3
    mesh = trimesh.creation.box([.01, .02, .03])
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(name='Shell', baseColorFactor=[255, 0, 0, 255]))
    mesh.export(root / 'box.glb')
    (root / 'palette.json').write_text(json.dumps({'Shell': A}))
    result = run(root, 'material', '--input', root/'box.glb', '--materials', root/'palette.json')
    assert result['plates'][0]['colors'] == [A]
    assert np.allclose(result['plates'][0]['parts'][0]['size'], [10, 30, 20])
    # Build a real multi-primitive glTF node. Some exporters drop additional materials.
    scene = trimesh.Scene()
    for side, name in enumerate(['Shell', 'Trim']):
        half = mesh.submesh([np.arange(side, 12, 2)], append=True, repair=False)
        half.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=[255, side*255, 0, 255]))
        scene.add_geometry(half)
    def combine(tree):
        first, second = tree['meshes']
        first['primitives'].extend(second['primitives'])
        tree['meshes'] = [first]
        for node in tree['nodes']:
            if node.get('mesh') == 1:
                del node['mesh']
    (root/'multi.glb').write_bytes(trimesh.exchange.gltf.export_glb(scene, tree_postprocessor=combine))
    (root/'palette.json').write_text(json.dumps({'Shell': A, 'Trim': B}))
    result = run(root, 'multi', '--input', root/'multi.glb', '--materials', root/'palette.json')
    assert result['plates'][0]['colors'] == [A, B]
print('PASS split, provenance, plate union, packing, GLB and 3MF')
