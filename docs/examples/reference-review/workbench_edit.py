"""Preview or apply one pinned, local Blender edit; run via blender -b --python ... -- arguments.

Plan JSON uses scene_sha256, object_id, selection, and operation. Selection is
{kind: object}, {kind: faces, selection_path, selection_sha256, anchors}, or
{kind: face_attribute, name, indices_sha256}. Index fingerprints are SHA-256
of the UTF-8 compact JSON array of sorted indices. Operations are translate
(vector_m) or scale (factors and pivot_m), in world coordinates/metres.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import face_mask, index_objects, object_by_id


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def index_hash(indices):
    return hashlib.sha256(json.dumps(sorted(indices), separators=(',', ':')).encode()).hexdigest()


def vec(value, name, *, positive=False):
    if (not isinstance(value, list) or len(value) != 3 or
            any(type(x) not in (int, float) or not math.isfinite(x) or (positive and x <= 0) for x in value)):
        raise ValueError(f'{name}: expected three finite {"positive " if positive else ""}numbers')
    return Vector(value)


def descendants(obj):
    result = []
    for child in obj.children:
        result.append(child)
        result.extend(descendants(child))
    return result


def bounds(obj, scale):
    if obj.type != 'MESH' or not obj.data.vertices:
        return None
    points = [obj.matrix_world @ v.co * scale for v in obj.data.vertices]
    return {'min_m': [min(p[i] for p in points) for i in range(3)],
            'max_m': [max(p[i] for p in points) for i in range(3)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, plan_path, out = (p.resolve() for p in (args.source, args.plan, args.out))
    if out.exists() or out.is_symlink():
        raise ValueError('Output directory must not exist')
    source_hash, plan_hash = digest(source), digest(plan_path)
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    if plan['scene_sha256'] != source_hash:
        raise ValueError('Source SHA-256 does not match plan')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scale = scene.unit_settings.scale_length
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('Invalid scene unit scale')
    by_id = index_objects(bpy.data.objects)
    duplicates = [key for key, objects in by_id.items() if len(objects) != 1]
    if duplicates:
        raise ValueError(f'Duplicate stable object IDs: {duplicates}')
    obj = object_by_id(by_id, plan['object_id'])
    if obj.name not in scene.objects or obj.type != 'MESH' or obj.library or obj.data.library:
        raise ValueError('Target must be a local mesh in the active scene')
    selection = plan['selection']
    kind = selection['kind']
    indices = None
    selection_pin = None
    if kind == 'faces':
        path = Path(selection['selection_path']).expanduser()
        if not path.is_absolute():
            path = plan_path.parent / path
        path = path.resolve()
        selection_pin = digest(path)
        if selection_pin != selection['selection_sha256']:
            raise ValueError('Selection file SHA-256 mismatch')
        data = json.loads(path.read_text(encoding='utf-8'))
        if data['scene_sha256'] != source_hash or data['object_id'] != plan['object_id']:
            raise ValueError('Selection belongs to another scene or object')
        anchors = selection['anchors']
        if not isinstance(anchors, list) or not anchors or len(set(map(str, anchors))) != len(anchors):
            raise ValueError('Selection anchors must be a nonempty unique list')
        indices = set()
        for anchor in anchors:
            indices.update(data['faces_by_anchor'][str(anchor)])
    elif kind == 'face_attribute':
        mask = face_mask(obj.data, selection['name'])
        indices = {i for i, selected in enumerate(mask) if selected}
        if index_hash(indices) != selection['indices_sha256']:
            raise ValueError('Face attribute index fingerprint mismatch')
    elif kind != 'object':
        raise ValueError('Unknown selection kind')
    affected = [obj] + (descendants(obj) if indices is None else [])
    for item in affected:
        if item.library or item.constraints or item.animation_data:
            raise ValueError(f'{item.name}: linked, constrained or animated objects are unsupported')
    ancestor = obj.parent
    while ancestor:
        if ancestor.constraints or ancestor.animation_data:
            raise ValueError('Constrained or animated ancestor is unsupported')
        ancestor = ancestor.parent
    if indices is not None:
        if not indices or any(type(i) is not int or i < 0 or i >= len(obj.data.polygons) for i in indices):
            raise ValueError('Invalid or empty face selection')
        if obj.modifiers or obj.data.shape_keys:
            raise ValueError('Face edits do not support modifiers or shape keys')
        selected_vertices = {v for i in indices for v in obj.data.polygons[i].vertices}
        other_vertices = {v for p in obj.data.polygons if p.index not in indices for v in p.vertices}
        if selected_vertices & other_vertices:
            raise ValueError('Selected faces share boundary vertices with unselected faces')
    operation = plan['operation']
    if operation['kind'] == 'translate':
        transform = Matrix.Translation(vec(operation['vector_m'], 'vector_m') / scale)
    elif operation['kind'] == 'scale':
        factors = vec(operation['factors'], 'factors', positive=True)
        pivot = vec(operation['pivot_m'], 'pivot_m') / scale
        transform = Matrix.Translation(pivot) @ Matrix.Diagonal((*factors, 1.0)) @ Matrix.Translation(-pivot)
    else:
        raise ValueError('Unknown operation')
    bpy.context.view_layer.update()
    before = {item.name: bounds(item, scale) for item in affected}
    outside = {item: item.matrix_world.copy() for item in scene.objects if item not in affected}
    parent_chain = []
    parent = obj.parent
    while parent:
        parent_chain.append({'name': parent.name, 'object_id': parent.get('wf_object_id')})
        parent = parent.parent
    shared_users = obj.data.users
    if indices is None:
        desired = transform @ obj.matrix_world
        obj.matrix_world = desired
        bpy.context.view_layer.update()
        if any(abs(obj.matrix_world[r][c] - desired[r][c]) > 1e-5 for r in range(4) for c in range(4)):
            raise ValueError('Transform cannot be represented without shear')
    else:
        if shared_users > 1:
            obj.data = obj.data.copy()
        inverse = obj.matrix_world.inverted()
        for i in selected_vertices:
            vertex = obj.data.vertices[i]
            vertex.co = inverse @ transform @ obj.matrix_world @ vertex.co
        obj.data.update()
    bpy.context.view_layer.update()
    shifted_outside = [item.name for item, matrix in outside.items()
                       if any(abs(item.matrix_world[r][c] - matrix[r][c]) > 1e-5
                              for r in range(4) for c in range(4))]
    if shifted_outside:
        raise ValueError(f'Unselected scene objects would move: {", ".join(sorted(shifted_outside))}')
    after = {item.name: bounds(item, scale) for item in affected}
    receipt = {'mode': 'apply' if args.apply else 'preview', 'scene_sha256': source_hash,
               'plan_sha256': plan_hash, 'selection_sha256': selection_pin,
               'object_id': plan['object_id'], 'selection': selection, 'operation': operation,
               'selected_indices_sha256': index_hash(indices) if indices is not None else None,
               'selected_faces': len(indices) if indices is not None else None,
               'mesh_users_before': shared_users, 'mesh_localized': indices is not None and shared_users > 1,
               'parents': parent_chain, 'affected_objects': [
                   {'name': item.name, 'object_id': item.get('wf_object_id'),
                    'before_bounds': before[item.name], 'after_bounds': after[item.name]}
                   for item in affected], 'blender': bpy.app.version_string,
               'bounds_scope': 'base_mesh_world_coordinates', 'physics_checks': 'not_run'}
    if digest(source) != source_hash or digest(plan_path) != plan_hash:
        raise ValueError('Source or plan changed during operation')
    if selection_pin and digest(path) != selection_pin:
        raise ValueError('Selection file changed during operation')
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix='.' + out.name + '-', dir=out.parent))
    try:
        if args.apply:
            result = temp / 'result.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(result), check_existing=False)
            receipt['result_sha256'] = digest(result)
        (temp / 'receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
        if out.exists() or out.is_symlink():
            raise ValueError('Output directory appeared during operation')
        os.rename(temp, out)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    print(f'Workbench {receipt["mode"]}: {out}')


if __name__ == '__main__':
    main()
