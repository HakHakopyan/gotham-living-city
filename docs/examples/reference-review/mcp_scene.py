"""Blender-side, read-only inspection used by mcp_server.py."""
import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from card import digest, load_card
from geometry import bounds_cm, extract_surface, index_objects, object_by_id, resolve_part, run_checks

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['scene', 'islands', 'checks'])
parser.add_argument('--candidate', type=Path, required=True)
parser.add_argument('--job', type=Path)
parser.add_argument('--parts', default='[]')
parser.add_argument('--object-id')
parser.add_argument('--limit', type=int, default=20)
parser.add_argument('--min-faces', type=int, default=1)
parser.add_argument('--bounds', default='null')
parser.add_argument('--out', type=Path, required=True)
a = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
identity = digest(a.candidate)
bpy.ops.wm.open_mainfile(filepath=str(a.candidate), use_scripts=False)
bpy.context.view_layer.update()
by_id = index_objects(bpy.context.scene.objects)


def box(points):
    if not points:
        return None
    low = [min(p[i] for p in points) * 100 for i in range(3)]
    high = [max(p[i] for p in points) * 100 for i in range(3)]
    return {'min_cm': low, 'max_cm': high, 'size_cm': [high[i] - low[i] for i in range(3)]}


def islands():
    obj = object_by_id(by_id, a.object_id)
    if obj.type != 'MESH':
        raise ValueError('Object is not a mesh')
    mesh = obj.data
    parent = list(range(len(mesh.vertices)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for edge in mesh.edges:
        x, y = map(root, edge.vertices)
        parent[x] = y
    components = {}
    for face in mesh.polygons:
        key = root(face.vertices[0])
        item = components.setdefault(key, {'faces': [], 'vertices': set()})
        item['faces'].append(face.index)
        item['vertices'].update(face.vertices)
    results = []
    full_selections = {}
    bounds = json.loads(a.bounds)
    for component in components.values():
        faces = component['faces']
        if len(faces) < a.min_faces:
            continue
        points = [obj.matrix_world @ mesh.vertices[i].co for i in component['vertices']]
        world_bounds = box(points)
        if bounds and any(world_bounds['max_cm'][i] < bounds[0][i] or world_bounds['min_cm'][i] > bounds[1][i] for i in range(3)):
            continue
        anchor = min(faces)
        full_selections[str(anchor)] = faces
        material_counts = {}
        for face_id in faces:
            index = mesh.polygons[face_id].material_index
            slot = obj.material_slots[index].name if index < len(obj.material_slots) else ''
            key = f'{index}:{slot}'
            material_counts[key] = material_counts.get(key, 0) + 1
        results.append({'anchor_face_index': anchor, 'materials': material_counts, 'face_count': len(faces), 'vertex_count': len(component['vertices']),
                        'face_index_min': min(faces), 'face_index_max': max(faces),
                        'face_indices': faces if len(faces) <= 100 else None,
                        'world_bounds_cm': world_bounds})
    selection_path = a.out.with_name('island-selections.json')
    selection_path.write_text(json.dumps({'scene_sha256': identity, 'object_id': a.object_id, 'faces_by_anchor': full_selections}) + '\n', encoding='utf-8')
    results.sort(key=lambda i: (-i['face_count'], i['face_index_min']))
    return {'object_id': a.object_id, 'object_name': obj.name, 'total_islands': len(components),
            'matching_islands': len(results), 'islands': results[:a.limit],
            'selection_path': str(selection_path), 'scope': 'base_mesh_connected_by_edges', 'truncated': len(results) > a.limit}


def scene(card):
    wanted = set(json.loads(a.parts))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    parts = []
    for part in card['parts']:
        if part['id'] not in wanted:
            continue
        row = {'id': part['id'], 'label': part['label'], 'action': part['action'], 'bindings': [],
               'physical_bounds_cm': None}
        if part['geometry']:
            try:
                for obj, object_id, attribute, count in resolve_part(part, by_id, allow_curves=True):
                    entry = next(g for g in part['geometry'] if g['object_id'] == object_id and g.get('face_attribute') == attribute)
                    row['bindings'].append({'object_id': object_id, 'object_name': obj.name, 'face_attribute': attribute,
                        'base_faces': count, 'appearance_only': entry.get('appearance_only', False),
                        'hide_render': obj.hide_render, 'visible_viewport': obj.visible_get()})
                if any(not entry.get('appearance_only') for entry in part['geometry']):
                    triangles, sources = extract_surface(part, by_id, depsgraph)
                    row['physical_bounds_cm'] = box([v for triangle in triangles for v in triangle])
                    row['evaluated_sources'] = sources
            except (ValueError, KeyError) as error:
                row['error'] = str(error)
        parts.append(row)
    cameras = json.loads(Path(card['cameras']).read_text(encoding='utf-8'))
    anchors = {}
    for view, camera in cameras.items():
        anchors[view] = {}
        for name, binding in camera.get('landmarks', {}).items():
            if isinstance(binding, dict):
                matches = by_id.get(binding.get('object_id'), [])
                obj = matches[0] if len(matches) == 1 else None
            elif isinstance(binding, str):
                obj = bpy.context.scene.objects.get(binding)
            else:
                anchors[view][name] = {'kind': 'world_coordinate', 'position_m': binding}
                continue
            anchors[view][name] = {'kind': 'object', 'binding': binding, 'found': bool(obj),
                'hide_render': obj.hide_render if obj else None,
                'visible_viewport': obj.visible_get() if obj else None}
    boxes = [row['physical_bounds_cm'] for row in parts if row['physical_bounds_cm']]
    aggregate = None
    if boxes:
        low = [min(b['min_cm'][i] for b in boxes) for i in range(3)]
        high = [max(b['max_cm'][i] for b in boxes) for i in range(3)]
        aggregate = {'min_cm': low, 'max_cm': high, 'size_cm': [high[i] - low[i] for i in range(3)]}
    return {'scope': 'evaluated_surfaces_current_pose', 'frame': bpy.context.scene.frame_current,
            'definition_node': card['definition_node'], 'aggregate_physical_bounds_cm': aggregate, 'camera_anchors': anchors,
            'anchor_visibility_scope': 'object flags only; no camera occlusion test', 'parts': parts}


if a.mode == 'islands':
    result = islands()
else:
    card = load_card(a.job)
    if a.mode == 'scene':
        result = scene(card)
    else:
        result = run_checks(card, json.loads(a.parts))
if digest(a.candidate) != identity:
    raise ValueError('Candidate changed during inspection')
result['scene_sha256'] = identity
result['blender'] = bpy.app.version_string
a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
