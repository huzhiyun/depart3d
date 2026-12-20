"""Physically split reviewed face-coloured meshes and pack printer-limited 3MF beds."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re

import manifold3d as md
import numpy as np
import trimesh

from core3mf import package
from pipeline import require


@dataclass
class Part:
    name: str
    mesh: trimesh.Trimesh
    colors: np.ndarray
    exterior: np.ndarray | None = None

    @property
    def inks(self):
        return set(self.colors.tolist())


def validate(part):
    m = part.mesh
    require(m.is_volume and m.body_count == 1 and np.all(m.area_faces > 0),
            f'{part.name}: expected one closed, oriented solid with nonzero triangles')
    require(part.colors.shape == (len(m.faces),) and
            all(isinstance(c, str) and re.fullmatch('#[0-9A-F]{6}', c) for c in part.inks),
            f'{part.name}: need one #RRGGBB per triangle')
    return part


def load(path):
    with np.load(path, allow_pickle=False) as data:
        v, f, colors = (data[k] for k in ('vertices', 'faces', 'colors'))
    require(v.ndim == f.ndim == 2 and v.shape[1] == f.shape[1] == 3 and
            np.isfinite(v).all() and f.dtype.kind in 'iu' and f.size and
            f.min() >= 0 and f.max() < len(v), 'invalid indexed triangles')
    return validate(Part(path.stem, trimesh.Trimesh(v, f, process=False), colors))


def glb_parts(path, palette):
    """Use explicitly reviewed glTF material names, never quantize a texture implicitly."""
    scene = trimesh.load_scene(path, process=False, merge_primitives=True)
    require(scene.graph.nodes_geometry, 'GLB has no printable geometry')
    result = []
    for index, node in enumerate(sorted(scene.graph.nodes_geometry), 1):
        transform, key = scene.graph[node]
        mesh = scene.geometry[key].copy()
        require(isinstance(mesh, trimesh.Trimesh) and mesh.visual.kind == 'texture',
                f'{node}: missing named material. Use reviewed painted NPZ for vertex colors')
        material = mesh.visual.material
        materials = getattr(material, 'materials', [material])
        names = [mat.name for mat in materials]
        require(all(name and name in palette for name in names),
                f'{node}: supply a filament for each material in {names}')
        ids = mesh.visual.face_materials
        if ids is None:
            require(len(names) == 1, 'missing primitive material assignments')
            ids = np.zeros(len(mesh.faces), dtype=int)
        require(np.min(ids) >= 0 and np.max(ids) < len(names), 'invalid material index')
        colors = np.array([palette[name] for name in names])[ids]
        mesh.apply_transform(transform)
        # glTF metres, Y up -> millimetres, Z up. Keep face order when welding UV seams.
        v = mesh.vertices[:, [0, 2, 1]] * [1000, -1000, 1000]
        v, remap = np.unique(v, axis=0, return_inverse=True)
        welded = trimesh.Trimesh(v, remap.reshape(-1)[mesh.faces], process=False)
        result.append(validate(Part(f'{path.stem}-{index}-{node}', welded, colors)))
    return result


def demo():
    """One solid with six axial colour bands and five permitted seams."""
    palette = ['#079BD4', '#182E47', '#BB7246', '#EFBA36', '#4BA875', '#C02B42']
    n = 32
    vertices, faces, colors = [], [], []
    for i in range(7):
        for angle in np.arange(n) * (2 * np.pi / n):
            vertices.append([12*np.cos(angle), 12*np.sin(angle), 10*i])
    for i, ink in enumerate(palette):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            faces.extend([[a, b, b+n], [a, b+n, a+n]])
            colors.extend([ink, ink])
    for j in range(1, n-1):
        faces.extend([[0, j+1, j], [6*n, 6*n+j, 6*n+j+1]])
        colors.extend([palette[0], palette[-1]])
    return validate(Part('bands', trimesh.Trimesh(vertices, faces, process=False), np.array(colors)))


def divide(part, z):
    """Recover original face provenance separately from newly exposed cap faces."""
    m = part.mesh
    source = md.Manifold.reserve_ids(1)
    solid = md.Manifold(md.Mesh64(
        np.array(m.vertices, dtype=np.float64), np.array(m.faces, dtype=np.uint64),
        run_index=np.array([0, m.faces.size], np.uint64),
        run_original_id=np.array([source], np.uint32),
        face_id=np.arange(len(m.faces), dtype=np.uint64)))
    require(solid.status() == md.Error.NoError, 'manifold rejected input')
    upper, lower = solid.split_by_plane((0, 0, 1), z)
    pieces = []
    for suffix, half in [('lo', lower), ('hi', upper)]:
        require(half.status() == md.Error.NoError and not half.is_empty(), 'invalid plane cut')
        data = half.to_mesh64()
        mesh = trimesh.Trimesh(data.vert_properties[:, :3], data.tri_verts, process=False)
        original = np.repeat(np.asarray(data.run_original_id) == source,
                             np.diff(data.run_index).astype(np.int64) // 3)
        ids = np.asarray(data.face_id, dtype=np.int64)
        require(len(ids) == len(mesh.faces) and original.any() and (~original).any(),
                'missing original face or cut cap')
        require(np.allclose(mesh.triangles[~original, :, 2], z, atol=1e-7, rtol=0),
                'unexpected cap location')
        if part.exterior is not None:
            original[original] = part.exterior[ids[original]]
        require(original.any(), 'no exterior triangles on this piece')
        colors = np.empty(len(ids), dtype=part.colors.dtype)
        colors[original] = part.colors[ids[original]]
        # A hidden glue surface must never introduce another filament.
        inks, groups = np.unique(colors[original], return_inverse=True)
        areas = np.bincount(groups, weights=mesh.area_faces[original])
        colors[~original] = inks[areas.argmax()]
        pieces.append(validate(Part(part.name + '-' + suffix, mesh, colors, original)))
    require(np.isclose(sum(p.mesh.volume for p in pieces), m.volume, rtol=1e-7, atol=1e-9),
            'cut changed solid volume')
    return pieces


def split(part, candidates, limit, max_height):
    """Try the highest approved cut first. Never invent a seam or merge colours."""
    pieces, used = [], []
    lo, hi = part.mesh.bounds[:, 2]
    require(all(lo < z < hi for z in candidates), 'candidate outside the input Z range')
    while len(part.inks) > limit or part.mesh.extents[2] > max_height:
        problems = []
        for z in sorted(set(candidates), reverse=True):
            if z <= lo or z-lo > max_height:
                continue
            try:
                bottom, top = divide(part, z)
            except ValueError as exc:
                problems.append(str(exc))
                continue
            if len(bottom.inks) <= limit:
                pieces.append(bottom)
                used.append(z)
                part, lo = top, z
                break
        else:
            raise ValueError(f'{part.name}: {len(part.inks)} colors, height '
                             f'{part.mesh.extents[2]:g} mm. No feasible next cut. '
                             f'Review seams or palette. {problems[:1]}')
    return pieces + [part], used


def position(items, size, bed, margin, gap):
    xs = {margin} | {r['xy'][0]+r['size'][0]+gap for r in items}
    ys = {margin} | {r['xy'][1]+r['size'][1]+gap for r in items}
    for y in sorted(ys):
        for x in sorted(xs):
            for angle in (0, 90):
                w, h = size[:2] if angle == 0 else size[1::-1]
                if x+w > bed[0]-margin or y+h > bed[1]-margin:
                    continue
                for r in items:
                    u, v = r['xy']
                    a, b = r['size'][:2]
                    if not (x+w+gap <= u or u+a+gap <= x or y+h+gap <= v or v+b+gap <= y):
                        break
                else:
                    return dict(xy=[x, y], size=[w, h, size[2]], rotation_z=angle)
    return None


def pack(parts, bed, limit, margin, gap):
    plates = []
    order = sorted(parts, key=lambda p: (-len(p.inks), -np.prod(p.mesh.extents[:2]), p.name))
    for p in order:
        size = p.mesh.extents.tolist()
        inks = p.inks
        require(len(inks) <= limit and size[2] <= bed[2], f'{p.name}: too tall or too many colors')
        options = []
        for i, plate in enumerate(plates):
            current = set(plate['colors'])
            if len(current | inks) > limit:
                continue
            pos = position(plate['parts'], size, bed, margin, gap)
            if pos:
                options.append((len(inks-current), len(current-inks), i, pos))
        if options:
            _, _, i, pos = min(options)
            plate = plates[i]
        else:
            pos = position([], size, bed, margin, gap)
            require(pos, f'{p.name}: footprint exceeds usable bed')
            plate = dict(file=f'plate-{len(plates)+1:02}.3mf', colors=[], parts=[])
            plates.append(plate)
        plate['colors'] = sorted(set(plate['colors']) | inks)
        plate['parts'].append(dict(name=p.name, colors=sorted(inks), **pos))
    return plates


def build_item(p, row):
    v = p.mesh.vertices.copy()
    if row['rotation_z']:
        v[:, :2] = np.column_stack((-v[:, 1], v[:, 0]))
    v -= v.min(axis=0)
    v[:, :2] += row['xy']
    return p.name, v, p.mesh.faces, p.colors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument('--demo', action='store_true', help='six-band cylinder, 10 mm seams')
    source.add_argument('--input', nargs='+', type=Path, help='reviewed painted NPZ (mm) or GLB with named materials')
    ap.add_argument('--materials', type=Path, help='GLB only: JSON assigning one #RRGGBB per material name')
    ap.add_argument('--out', required=True, type=Path, help='new output folder')
    ap.add_argument('--printer', default='custom', help='label only, set actual limits separately')
    ap.add_argument('--max-colors', type=int, default=4, help='distinct filaments per plate')
    ap.add_argument('--bed', nargs=3, type=float, default=[270, 270, 270], metavar=('X','Y','Z'))
    ap.add_argument('--gap', type=float, default=5)
    ap.add_argument('--margin', type=float, default=5)
    ap.add_argument('--candidates-z', nargs='+', type=float, help='permitted absolute Z cuts, one input only')
    args = ap.parse_args()
    require(args.max_colors > 0 and min(args.bed) > 0 and args.gap >= 0 and args.margin >= 0
            and np.isfinite([*args.bed, args.gap, args.margin]).all(), 'invalid printer limits')
    paths = args.input or []
    require(all(p.suffix.lower() in ('.glb', '.npz') for p in paths), 'expected .glb or .npz')
    require(bool(args.materials) == any(p.suffix.lower() == '.glb' for p in paths),
            'supply --materials exactly when using GLB input')
    palette = json.loads(args.materials.read_text(encoding='utf8')) if args.materials else {}
    require(isinstance(palette, dict), 'expected JSON material mapping')
    inputs = [demo()] if args.demo else []
    for path in paths:
        inputs.extend(glb_parts(path, palette) if path.suffix.lower() == '.glb' else [load(path)])
    candidates = args.candidates_z if args.candidates_z is not None else (
        [10, 20, 30, 40, 50] if args.demo else [])
    require(not candidates or len(inputs) == 1, 'use candidate heights with one solid')
    pieces, cuts = [], []
    for part in inputs:
        result, used = split(part, candidates, args.max_colors, args.bed[2])
        pieces.extend(result)
        cuts.extend(used)
    indexed = {p.name: p for p in pieces}
    require(len(indexed) == len(pieces), 'part names must be unique')
    plates = pack(pieces, args.bed, args.max_colors, args.margin, args.gap)
    plan = dict(printer=args.printer, bed_mm=args.bed, max_colors=args.max_colors,
                gap_mm=args.gap, margin_mm=args.margin, cuts_z_mm=cuts, plates=plates)
    args.out.mkdir(parents=True, exist_ok=False)
    for plate in plates:
        items = [build_item(indexed[r['name']], r) for r in plate['parts']]
        with (args.out / plate['file']).open('xb') as out:
            out.write(package(items).getvalue())
    (args.out / 'plan.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding='utf8')
    print(f'{len(pieces)} parts, {len(plates)} plates, colors per plate '
          f'{[len(p["colors"]) for p in plates]}, cuts Z {cuts}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, FileExistsError) as exc:
        raise SystemExit(str(exc))
