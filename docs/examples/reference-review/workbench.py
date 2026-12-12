"""Create an editable workbench and fixed-camera diagnostic A/B previews in Blender."""
import argparse
import hashlib
from html import escape
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from urllib.parse import quote

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from card import load_card

VERSION = 1
VIEWS = {'front': (0, -1, 0), 'rear': (0, 1, 0), 'left': (-1, 0, 0),
         'right': (1, 0, 0), 'top': (0, 0, 1), 'three-quarter': (1, -1, .7), 'street-level': (1, -1, 0)}
COLLECTIONS = ('WF Subject', 'WF Context', 'WF Stage', 'WF Cameras', 'WF Lights')
VIEW_LABELS = {'front': 'Спереди', 'rear': 'Сзади', 'left': 'Слева', 'right': 'Справа',
               'top': 'Сверху', 'three-quarter': 'Три четверти', 'street-level': 'С уровня улицы'}


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def file_info(path):
    p = Path(path).resolve()
    return {'path': str(p), 'sha256': digest(p)}


def collection(scene, name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def make_stage(scene, profile='object'):
    cs = {name: collection(scene, name) for name in COLLECTIONS}
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    # Grid is visible in the viewport but excluded from diagnostic renders.
    curve = bpy.data.curves.new('WF metre grid', 'CURVE')
    curve.dimensions = '3D'
    radius = {'object': 10, 'facade': 30, 'street': 100}[profile]
    step = {'object': 1, 'facade': 2, 'street': 5}[profile]
    for i in range(-radius, radius + 1, step):
        for a, b in (((i, -radius, 0), (i, radius, 0)), ((-radius, i, 0), (radius, i, 0))):
            s = curve.splines.new('POLY'); s.points.add(1)
            s.points[0].co = (*a, 1); s.points[1].co = (*b, 1)
    obj = bpy.data.objects.new('WF metre grid (%s m)' % step, curve)
    obj.hide_render = True
    cs['WF Stage'].objects.link(obj)
    for name, pos, energy, size in [('Key', (4, -6, 8), 1200, 5), ('Fill', (-5, -2, 5), 700, 5), ('Rim', (0, 5, 6), 900, 4)]:
        data = bpy.data.lights.new('WF ' + name, 'AREA'); data.energy = energy; data.shape = 'DISK'; data.size = size
        light = bpy.data.objects.new('WF ' + name, data); cs['WF Lights'].objects.link(light)
        light.location = pos; light.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return cs


def configure(scene, preset):
    scene.render.resolution_x = 800; scene.render.resolution_y = 600; scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'; scene.render.film_transparent = False
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 8 if preset == 'form' else 16
    if preset == 'form':
        clay = bpy.data.materials.new('WF clay override'); clay.diffuse_color = (.65, .65, .65, 1)
        clay.use_nodes = True
        clay.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.65, .65, .65, 1)
        scene.view_layers[0].material_override = clay
    scene.world = bpy.data.worlds.new('WF neutral world')
    scene.world.color = (.08, .08, .08)
    scene.view_settings.view_transform = 'AgX'


def bounds(subject):
    subjects = {obj.original for obj in subject.all_objects}
    deps = bpy.context.evaluated_depsgraph_get()
    low, high = [], []
    for instance in deps.object_instances:
        obj = instance.object
        owner = instance.parent.original if instance.is_instance and instance.parent else obj.original
        if owner not in subjects and obj.original not in subjects:
            continue
        if obj.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT'} or obj.hide_render:
            continue
        mesh = obj.to_mesh()
        if mesh is None:
            continue
        try:
            if not mesh.polygons:
                continue
            coords = np.empty(3 * len(mesh.vertices), dtype=np.float32)
            mesh.vertices.foreach_get('co', coords)
            indices = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.loops.foreach_get('vertex_index', indices)
            matrix = np.asarray(instance.matrix_world, dtype=np.float32)
            world_points = coords.reshape((-1, 3))[indices] @ matrix[:3, :3].T + matrix[:3, 3]
            low.append(world_points.min(axis=0))
            high.append(world_points.max(axis=0))
        finally:
            obj.to_mesh_clear()
    if not low:
        raise ValueError('Subject collection has no renderable surfaces')
    return Vector(np.min(low, axis=0)), Vector(np.max(high, axis=0))


def camera_spec(low, high, view):
    center = (low + high) / 2
    if view == 'street-level':
        direction = Vector(VIEWS[view]).normalized()
        distance = max((high - low).length * 1.3, 10)
        location = Vector((center.x + direction.x * distance, center.y + direction.y * distance, low.z + 1.7))
        rotation = (center - location).to_track_quat('-Z', 'Y')
        return {'location': list(location), 'rotation_quaternion': list(rotation), 'lens_mm': 35, 'resolution': [800, 600], 'type': 'PERSP'}
    direction = Vector(VIEWS[view]).normalized()
    rotation = (-direction).to_track_quat('-Z', 'Y')
    corners = [Vector((x, y, z)) - center for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
    inv = rotation.inverted()
    projected = [inv @ p for p in corners]
    width = max(p.x for p in projected) - min(p.x for p in projected)
    height = max(p.y for p in projected) - min(p.y for p in projected)
    scale = max(width, height * 800 / 600, .1) * 1.25
    distance = max((high - low).length * 3, 10)
    return {'location': list(center + direction * distance), 'rotation_quaternion': list(rotation), 'ortho_scale': scale,
            'resolution': [800, 600], 'type': 'ORTHO'}


def setup_source(source, subject_name, context_name, preset, template, profile):
    bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
    source_scene = bpy.context.scene
    if abs(source_scene.unit_settings.scale_length - 1.0) > 1e-8:
        raise ValueError('Source scale_length must be 1 metre per Blender unit')
    def lookup(name):
        return source_scene.collection if name == source_scene.collection.name else bpy.data.collections.get(name)
    subject = lookup(subject_name)
    context = lookup(context_name) if context_name else None
    if not subject or (context_name and not context):
        raise ValueError('Subject or context collection not found in ' + str(source))
    scene = bpy.data.scenes.new('WF Authoring')
    bpy.context.window.scene = scene
    if template:
        with bpy.data.libraries.load(str(template), link=False) as (src, dst):
            missing = set(COLLECTIONS) - set(src.collections)
            if missing: raise ValueError('Template lacks collections: ' + ', '.join(sorted(missing)))
            dst.collections = list(COLLECTIONS)
        cs = dict(zip(COLLECTIONS, dst.collections))
        for c in dst.collections: scene.collection.children.link(c)
        scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.0
        for obj in cs['WF Stage'].objects:
            if obj.name.startswith('WF metre grid'):
                obj.scale = (1, 1, 1) if profile == 'object' else ((2, 2, 1) if profile == 'facade' else (5, 5, 1))
    else:
        cs = make_stage(scene, profile)
    def attach(source_collection, target):
        objects = set(source_collection.all_objects)
        # Preserve transform parents and modifier targets even when outside the selected collection.
        for obj in list(objects):
            parent = obj.parent
            while parent:
                objects.add(parent); parent = parent.parent
            for mod in obj.modifiers:
                dependency = getattr(mod, 'object', None)
                if dependency: objects.add(dependency)
        for obj in objects:
            if obj.type not in {'LIGHT', 'CAMERA', 'LIGHT_PROBE'} and obj.name not in target.objects:
                target.objects.link(obj)
    attach(subject, cs['WF Subject'])
    if context and context != subject: attach(context, cs['WF Context'])
    configure(scene, preset)
    bpy.context.view_layer.update()
    return scene, cs, subject


def add_cameras(scene, cs, specs):
    for existing in list(cs['WF Cameras'].objects):
        bpy.data.objects.remove(existing, do_unlink=True)
    cameras = {}
    for view, spec in specs.items():
        data = bpy.data.cameras.new('WF ' + view); data.type = spec['type']; data.ortho_scale = spec.get('ortho_scale', 1); data.lens = spec.get('lens_mm', 50)
        data.clip_end = 100000
        camera = bpy.data.objects.new('WF ' + view, data); cs['WF Cameras'].objects.link(camera)
        cameras[view] = camera
        camera.location = spec['location']; camera.rotation_mode = 'QUATERNION'; camera.rotation_quaternion = spec['rotation_quaternion']
    scene.camera = cameras[next(iter(specs))]
    return cameras


def render_report(folder, output, label, preset, views, previews, reference, reference_report, checks, silhouettes=None):
    rows = []
    for view in views:
        name = escape(VIEW_LABELS[view])
        images = []
        for stage, caption in (('baseline', 'Исходник'), ('candidate', 'Рабочая копия')):
            filename = escape(previews[stage + ':' + view], quote=True)
            outside = checks[stage]['views'][view]['bounds_outside_frame']
            warning = '<p class="warning">Габариты выходят за рамку</p>' if outside else ''
            mask = ''
            if silhouettes:
                mask = f'<p><a href="{escape(silhouettes[stage + chr(58) + view], quote=True)}">Силуэт объекта</a></p>'
            images.append(f'<figure><figcaption>{caption}</figcaption>'
                          f'<img src="{filename}" alt="{caption} · {name}">{warning}{mask}</figure>')
        rows.append(f'<section><h2>{name}</h2><div class="pair">{"".join(images)}</div></section>')
    link = ''
    if reference_report:
        url = quote(os.path.relpath(reference_report['index']['path'], output), safe='/')
        link = f'<a href="{url}">Референс, группы и замечания</a> · '
    title = escape(label)
    mode = {'draft': 'Черновой набросок', 'form': 'Форма', 'material': 'Нейтральный свет'}[preset]
    page = f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — рабочий стенд</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;max-width:1260px;padding:24px;
background:#191d25;color:#edf0f5;font:16px/1.5 system-ui,sans-serif}}h1,h2,p{{margin:0 0 12px}}
a{{color:#ffd39e}}section,details{{margin:20px 0;padding:16px;background:#232934;border-radius:6px}}
summary{{cursor:pointer}}.pair{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}}
figure{{margin:0}}img{{display:block;max-width:100%;height:auto;margin-top:8px}}
.reference{{max-width:min(100%,720px)}}.warning{{color:#ffd39e;margin-top:8px}}
@media(max-width:650px){{body{{padding:12px}}.pair{{grid-template-columns:1fr}}}}
</style>
<h1>{title}</h1>
<p>{mode}. Камеры зафиксированы по исходнику. Стандартные виды предназначены для диагностики.</p>
<p>{link}<a href="workbench.json">Параметры съёмки</a></p>
<details><summary>Исходный референс</summary><img class="reference" src="{escape(reference, quote=True)}" alt="Референс"></details>
{''.join(rows)}
"""
    (folder / 'index.html').write_text(page, encoding='utf-8')


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--template', action='store_true'); parser.add_argument('--out', required=True)
    parser.add_argument('--job'); parser.add_argument('--baseline'); parser.add_argument('--candidate')
    parser.add_argument('--subject-collection'); parser.add_argument('--context-collection'); parser.add_argument('--template-file')
    parser.add_argument('--reference-report'); parser.add_argument('--reuse-baseline')
    parser.add_argument('--profile', choices=('object', 'facade', 'street')); parser.add_argument('--preset', choices=('draft', 'form', 'material'))
    parser.add_argument('--view', action='append', choices=VIEWS)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    start = time.monotonic(); out = Path(args.out).resolve()
    if out.exists(): raise ValueError('Output already exists: ' + str(out))
    if not out.parent.is_dir(): raise ValueError('Output parent must exist')
    if args.template and args.reuse_baseline: raise ValueError('Baseline reuse is only available for draft previews')
    if args.template:
        if out.suffix != '.blend': raise ValueError('Template output must end in .blend')
        bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
        cs = make_stage(scene); configure(scene, 'form')
        add_cameras(scene, cs, {v: camera_spec(Vector((-1, -1, 0)), Vector((1, 1, 2)), v) for v in ('front', 'three-quarter')})
        temp = out.parent / ('.' + out.stem + '.tmp.blend')
        if temp.exists(): raise ValueError('Temporary output exists')
        try:
            bpy.ops.wm.save_as_mainfile(filepath=str(temp)); os.link(temp, out)
        finally:
            if temp.exists(): temp.unlink()
        return
    if not all((args.job, args.baseline, args.candidate, args.subject_collection, args.profile, args.preset)):
        parser.error('job, baseline, candidate, subject-collection, profile and preset are required')
    defaults = {'object': ['left', 'three-quarter'], 'facade': ['front', 'three-quarter'], 'street': ['top', 'street-level']}
    views = list(dict.fromkeys(args.view or defaults[args.profile]))
    inputs = {k: file_info(v) for k, v in [('job', args.job), ('baseline', args.baseline), ('candidate', args.candidate)]}
    if args.template_file: inputs['template'] = file_info(args.template_file)
    if args.reuse_baseline and args.preset != 'draft':
        raise ValueError('Baseline reuse is only available for draft previews')
    frozen = None
    if args.reuse_baseline:
        receipt = file_info(args.reuse_baseline)
        previous = json.loads(Path(receipt['path']).read_text(encoding='utf-8'))
        expected = {'schema_version': VERSION, 'profile': args.profile, 'preset': 'draft',
                    'subject_collection': args.subject_collection, 'context_collection': args.context_collection,
                    'script': file_info(__file__), 'blender_version': bpy.app.version_string}
        for key, value in expected.items():
            if previous.get(key) != value: raise ValueError('Frozen baseline %s mismatch' % key)
        for key in ('job', 'baseline', 'template'):
            if previous['inputs'].get(key) != inputs.get(key): raise ValueError('Frozen baseline input %s mismatch' % key)
        draft = previous['draft']
        if draft.get('helper') != file_info(Path(__file__).with_name('workbench_draft.py')) or draft.get('resolution_px') != [384, 288]:
            raise ValueError('Frozen baseline draft helper or resolution mismatch')
        if not all(v in previous['cameras'] and v in previous['frame_checks']['baseline']['views'] for v in views):
            raise ValueError('Frozen baseline is missing requested cameras or frame checks')
        low = Vector(previous['bounds']['min_m']); high = Vector(previous['bounds']['max_m'])
        if any(previous['cameras'][v] != camera_spec(low, high, v) for v in views):
            raise ValueError('Frozen baseline camera fields mismatch')
        if draft.get('method') != 'CPU BVH ray casting of evaluated scene geometry; grayscale camera-facing normals' or 'baseline' not in draft.get('statistics', {}):
            raise ValueError('Frozen baseline draft fields mismatch')
        files = {}
        for view in views:
            for mapping, suffix in ((previous['previews'], '.png'), (draft['silhouettes'], '-silhouette.png')):
                name = mapping['baseline:' + view]
                if name != 'baseline-' + view + suffix: raise ValueError('Invalid frozen baseline PNG name')
                path = (Path(receipt['path']).parent / name).resolve()
                if path.parent != Path(receipt['path']).parent or not path.is_file() or digest(path) != previous['output_sha256'].get(name):
                    raise ValueError('Frozen baseline PNG missing, outside result directory, or changed: ' + name)
                files[name] = file_info(path)
        frozen = (receipt, previous, files)
    card = load_card(args.job)
    reference = file_info(card['reference_path'])
    if reference['sha256'] != card['reference_sha256']: raise ValueError('Reference hash mismatch')
    if frozen and (frozen[1]['reference']['path'] != reference['path'] or frozen[1]['reference']['sha256'] != reference['sha256'] or frozen[1]['definition_node'] != card['definition_node']):
        raise ValueError('Frozen baseline reference or definition mismatch')
    reference_report = None
    if args.reference_report:
        report_path = Path(args.reference_report).resolve()
        report = json.loads(report_path.read_text(encoding='utf-8'))
        pinned = report['inputs_sha256']
        for key, expected in [('job', inputs['job']['sha256']), ('candidate', inputs['candidate']['sha256']), ('reference_path', reference['sha256'])]:
            if pinned.get(key) != expected: raise ValueError('Reference report %s hash mismatch' % key)
        index = report_path.parent / 'index.html'
        if not index.is_file(): raise ValueError('Reference report index.html missing')
        reference_report = {'report': file_info(report_path), 'index': file_info(index)}
    scratch = Path(tempfile.mkdtemp(prefix='.' + out.name + '-', dir=out.parent))
    try:
        reference_name = 'reference' + Path(reference['path']).suffix.lower()
        shutil.copyfile(reference['path'], scratch / reference_name)
        reference['output'] = reference_name
        timings = {}; specs = None; previews = {}; frame_checks = {}; lights = None
        silhouettes = {}; draft_stats = {}
        if frozen:
            receipt, previous, files = frozen
            specs = {v: previous['cameras'][v] for v in views}
            subject_bounds = previous['bounds']
            frame_checks['baseline'] = previous['frame_checks']['baseline']
            draft_stats['baseline'] = previous['draft']['statistics']['baseline']
            for view in views:
                for mapping, target in ((previous['previews'], previews), (previous['draft']['silhouettes'], silhouettes)):
                    name = mapping['baseline:' + view]
                    shutil.copyfile(files[name]['path'], scratch / name)
                    target['baseline:' + view] = name
        for label in (('candidate',) if frozen else ('baseline', 'candidate')):
            started = time.monotonic()
            scene, cs, subject = setup_source(inputs[label]['path'], args.subject_collection, args.context_collection, args.preset, args.template_file, args.profile)
            check_low, check_high = bounds(subject)
            if specs is None:
                specs = {v: camera_spec(check_low, check_high, v) for v in views}
                subject_bounds = {'min_m': list(check_low), 'max_m': list(check_high)}
            cameras = add_cameras(scene, cs, specs)
            bpy.context.view_layer.update()
            corners = [Vector((x, y, z)) for x in (check_low.x, check_high.x) for y in (check_low.y, check_high.y) for z in (check_low.z, check_high.z)]
            frame_checks[label] = {'bounds_m': {'min': list(check_low), 'max': list(check_high)}, 'views': {}}
            for view, camera in cameras.items():
                points = [world_to_camera_view(scene, camera, p) for p in corners]
                outside = any(not (0 <= p.x <= 1 and 0 <= p.y <= 1
                                   and camera.data.clip_start <= p.z <= camera.data.clip_end) for p in points)
                frame_checks[label]['views'][view] = {
                    'bounds_outside_frame': outside, 'basis': 'projected world-space surface bounds',
                }
            # Relocate the neutral lights around the baseline; same transforms in both files.
            center = (Vector(subject_bounds['min_m']) + Vector(subject_bounds['max_m'])) / 2
            extent = max((Vector(subject_bounds['max_m']) - Vector(subject_bounds['min_m'])).length, 1)
            for light in cs['WF Lights'].objects:
                light.location = center + light.location * extent
                light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
                light.data.energy *= extent * extent
                light.data.size *= extent
            if lights is None:
                lights = [{'name': light.name, 'location': list(light.location), 'rotation_euler': list(light.rotation_euler), 'energy': light.data.energy, 'size': light.data.size, 'type': light.data.type} for light in cs['WF Lights'].objects if light.type == 'LIGHT']
            if not frozen: bpy.ops.wm.save_as_mainfile(filepath=str(scratch / (label + '.blend')))
            if args.preset == 'draft' and not (not frozen and label == 'candidate' and inputs['candidate']['path'] == inputs['baseline']['path']):
                from workbench_draft import build as build_draft
                tree, categories, draft_stats[label] = build_draft(scene, cs)
                draft_stats[label]['views'] = {}
            for view in views:
                scene.camera = cameras[view]
                filename = label + '-' + view + '.png'; scene.render.filepath = str(scratch / filename)
                reused = not frozen and label == 'candidate' and inputs['candidate']['path'] == inputs['baseline']['path']
                if reused:
                    shutil.copyfile(scratch / previews['baseline:' + view], scratch / filename)
                if args.preset == 'draft':
                    silhouette = label + '-' + view + '-silhouette.png'
                    if reused:
                        shutil.copyfile(scratch / silhouettes['baseline:' + view], scratch / silhouette)
                    else:
                        from workbench_draft import render as render_draft
                        duration = render_draft(scene, cameras[view], tree, categories, scratch / filename, scratch / silhouette)
                        draft_stats[label]['views'][view] = {'seconds': duration}
                    silhouettes[label + ':' + view] = silhouette
                elif not reused:
                    bpy.ops.render.render(write_still=True)
                previews[label + ':' + view] = filename
            if args.preset == 'draft' and label == 'candidate' and reused:
                draft_stats[label] = {'reused_from': 'baseline'}
            timings[label + '_seconds'] = round(time.monotonic() - started, 3)
        render_report(scratch, out, card['label'], args.preset, views, previews,
                      reference_name, reference_report, frame_checks, silhouettes)
        checked = [*inputs.values(), reference]
        if frozen: checked.extend([frozen[0], *frozen[2].values()])
        if reference_report:
            checked.extend(reference_report.values())
        if any(digest(row['path']) != row['sha256'] for row in checked):
            raise ValueError('A pinned input changed during workbench preparation')
        if digest(scratch / reference_name) != reference['sha256']:
            raise ValueError('Copied reference differs from pinned input')
        data = {'schema_version': VERSION, 'inputs': inputs, 'definition_node': card['definition_node'], 'profile': args.profile, 'preset': args.preset,
                'subject_collection': args.subject_collection, 'context_collection': args.context_collection,
                'bounds': subject_bounds, 'frame_checks': frame_checks, 'cameras': specs, 'lighting': {'rig': 'neutral area lights and world', 'lights': lights, 'world_color': [.08, .08, .08], 'samples': 8 if args.preset == 'form' else 16},
                'color_transform': 'AgX', 'reference': reference, 'reference_report': reference_report, 'script': file_info(__file__), 'blender_version': bpy.app.version_string, 'previews': previews, 'editable_blends': [] if frozen else ['baseline.blend', 'candidate.blend'],
                'reference_alignment': 'not performed', 'timings': {**timings, 'total_seconds': round(time.monotonic() - start, 3)}}
        if args.preset == 'draft':
            data['draft'] = {'helper': file_info(Path(__file__).with_name('workbench_draft.py')), 'resolution_px': [384, 288], 'silhouettes': silhouettes, 'statistics': draft_stats,
                             'method': 'CPU BVH ray casting of evaluated scene geometry; grayscale camera-facing normals',
                             'limitations': ['No materials, textures, transparency, lighting, subdivision at render-only level, or anti-aliasing', 'Visible subject silhouette only; context occludes subject', 'Not a reference-camera alignment']}
            if frozen:
                data['draft']['frozen_baseline'] = {'receipt': frozen[0], 'guarantee': 'Historical baseline frames and cameras pinned to the recorded inputs and tool identities; candidate rendered now.'}
            data['lighting'] = {'rig': 'none; CPU draft uses surface normals'}
            data['color_transform'] = 'none; 8-bit grayscale'
        data['output_sha256'] = {p.name: digest(p) for p in scratch.iterdir() if p.is_file()}
        (scratch / 'workbench.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        if out.exists(): raise ValueError('Output appeared during rendering')
        os.rename(scratch, out)
    finally:
        if scratch.exists(): shutil.rmtree(scratch)


if __name__ == '__main__':
    try: run()
    except Exception as exc:
        print('workbench error: ' + str(exc), file=sys.stderr)
        sys.exit(1)
