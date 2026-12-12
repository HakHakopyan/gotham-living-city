"""Build an editable material studio: blender -b --python this.py -- --job JOB --out NEW_DIR."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/blender'))
from material_adapter import srgb


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def direction(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def socket(group, name, kind, value):
    s = group.interface.new_socket(name=name, in_out='INPUT', socket_type=kind)
    s.default_value = value
    return s


def set_sample_uv(obj, size_m, fabric=False):
    """Use physical coordinates on the front, ledges and sides of a sample."""
    mesh = obj.data
    uv = mesh.uv_layers.active or mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        normal = face.normal
        axes = (0, 2)
        if not fabric and abs(normal.z) > .5:
            axes = (0, 1)
        elif not fabric and abs(normal.x) > .5:
            axes = (1, 2)
        for loop_index in face.loop_indices:
            position = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            uv.data[loop_index].uv = tuple(position[axis] / tile for axis, tile in zip(axes, size_m))


def make_group():
    g = bpy.data.node_groups.new('Studio | pigment, wear and weather', 'ShaderNodeTree')
    for name, kind, value in [
        ('Base color', 'NodeSocketColor', (0.5, 0.5, 0.5, 1)),
        ('Wear color', 'NodeSocketColor', (0.5, 0.5, 0.5, 1)),
        ('Wear strength', 'NodeSocketFloat', 0), ('Wear zone', 'NodeSocketFloat', 0),
        ('Roughness', 'NodeSocketFloat', 0.8), ('Metallic', 'NodeSocketFloat', 0),
        ('Wet amount', 'NodeSocketFloat', 0), ('Wet darkening', 'NodeSocketFloat', 0.3),
        ('Wet roughness', 'NodeSocketFloat', 0.4), ('Snow amount', 'NodeSocketFloat', 0),
        ('Snow retention', 'NodeSocketFloat', 0.7),
        ('Normal', 'NodeSocketVector', (0, 0, 0)),
    ]: socket(g, name, kind, value)
    g.interface.new_socket(name='Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    n, l = g.nodes, g.links
    i = n.new('NodeGroupInput'); i.location=(-900, 0)
    o = n.new('NodeGroupOutput'); o.location=(900, 0)
    def mathnode(op, a, b=None):
        x=n.new('ShaderNodeMath'); x.operation=op
        if hasattr(a, 'node'): l.new(a,x.inputs[0])
        else: x.inputs[0].default_value=a
        if b is not None:
            if hasattr(b,'node'): l.new(b,x.inputs[1])
            else: x.inputs[1].default_value=b
        return x.outputs[0]
    tex=n.new('ShaderNodeTexCoord'); sep=n.new('ShaderNodeSeparateXYZ'); l.new(tex.outputs['Generated'],sep.inputs[0])
    # zone: 0 edge, 1 upper, 2 lower; broad, deterministic masks.
    z=sep.outputs['Z']; edge=mathnode('MAXIMUM', mathnode('LESS_THAN',sep.outputs['X'],0.08), mathnode('GREATER_THAN',sep.outputs['X'],0.92))
    edge=mathnode('MAXIMUM',edge,mathnode('LESS_THAN',z,0.08)); edge=mathnode('MAXIMUM',edge,mathnode('GREATER_THAN',z,0.92))
    upper=mathnode('MULTIPLY', mathnode('GREATER_THAN',i.outputs['Wear zone'],0.5), mathnode('LESS_THAN',i.outputs['Wear zone'],1.5))
    lower=mathnode('GREATER_THAN',i.outputs['Wear zone'],1.5)
    mask=mathnode('ADD',mathnode('MULTIPLY',edge,mathnode('LESS_THAN',i.outputs['Wear zone'],0.5)),mathnode('MULTIPLY',upper,z))
    mask=mathnode('ADD',mask,mathnode('MULTIPLY',lower,mathnode('SUBTRACT',1,z)))
    noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=5; noise.inputs['Detail'].default_value=2; l.new(tex.outputs['Generated'],noise.inputs['Vector'])
    mask=mathnode('MULTIPLY',mask,noise.outputs['Fac'])
    wear=n.new('ShaderNodeMixRGB'); wear.blend_type='MIX'; l.new(mathnode('MULTIPLY',mask,i.outputs['Wear strength']),wear.inputs[0]); l.new(i.outputs['Base color'],wear.inputs[1]); l.new(i.outputs['Wear color'],wear.inputs[2])
    wet=n.new('ShaderNodeMixRGB'); wet.blend_type='MULTIPLY'; wet.inputs[2].default_value=(0,0,0,1); l.new(mathnode('MULTIPLY',i.outputs['Wet amount'],i.outputs['Wet darkening']),wet.inputs[0]); l.new(wear.outputs[0],wet.inputs[1])
    geo=n.new('ShaderNodeNewGeometry'); normal=n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Normal'],normal.inputs[0])
    coverage=mathnode('MULTIPLY',mathnode('MAXIMUM',normal.outputs['Z'],0),mathnode('MULTIPLY',i.outputs['Snow amount'],i.outputs['Snow retention']))
    snow=n.new('ShaderNodeMixRGB'); snow.inputs[2].default_value=(0.9,0.94,1,1); l.new(coverage,snow.inputs[0]); l.new(wet.outputs[0],snow.inputs[1])
    rough=n.new('ShaderNodeMixRGB'); l.new(i.outputs['Wet amount'],rough.inputs[0]); l.new(i.outputs['Roughness'],rough.inputs[1]); l.new(i.outputs['Wet roughness'],rough.inputs[2])
    p=n.new('ShaderNodeBsdfPrincipled'); l.new(snow.outputs[0],p.inputs['Base Color']); l.new(rough.outputs[0],p.inputs['Roughness']); l.new(i.outputs['Metallic'],p.inputs['Metallic']); l.new(i.outputs['Normal'],p.inputs['Normal']); l.new(p.outputs[0],o.inputs[0])
    return g


def main():
    lights = {'day': 'neutral', 'dusk': 'warm', 'night': 'night'}
    surfaces = ('dry', 'wet', 'snow')
    parser = argparse.ArgumentParser()
    parser.add_argument('--job', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--light', choices=lights, help='render only the selected light')
    parser.add_argument('--surface', choices=surfaces, help='render only the selected surface state')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]); jobpath=Path(args.job).resolve(); out=Path(args.out).resolve()
    job=json.loads(jobpath.read_text()); assert job['schema']==1 and job['samples']
    out.mkdir(parents=True,exist_ok=False)
    specpath=ROOT/'tools/materials/lab_spec.json'; spec=json.loads(specpath.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene
    group=make_group(); mats=[]; records=[]
    for row,s in enumerate(job['samples']):
        familypath=(jobpath.parent/s['family']).resolve(); f=json.loads(familypath.read_text()); assert f['schema']==1
        assert s['geometry'] in ('brick','fabric','stone')
        baked=s.get('baked'); image_data={}
        if baked:
            assert len(baked['size_m'])==2 and all(v>0 for v in baked['size_m'])
            for k in ('albedo','normal','orm'):
                path=(jobpath.parent/baked[k]['path']).resolve(); digest=sha(path); assert digest==baked[k]['sha256'], f'{k} SHA mismatch: {path}'
                im=bpy.data.images.load(str(path),check_existing=True); im.colorspace_settings.name='sRGB' if k=='albedo' else 'Non-Color'; im.pack(); image_data[k]=(im,digest,str(path))
        for col,state in enumerate(('clean','aged')):
            variant = f['variants'][s[state]]
            defaults = {**f['defaults'], **f['finishes'][variant['finish']]}
            shade_id = variant['shade']
            if shade_id is None and not baked:
                raise ValueError(f"{s[state]} requires a donor albedo map")
            shade = '#FFFFFF' if shade_id is None else f['shades'][shade_id]
            wear = defaults.get('wear', {})
            weather = defaults.get('weather_response', {})
            mat=bpy.data.materials.new(s['label']+' | '+state); mat.use_nodes=True; nodes=mat.node_tree.nodes; nodes.clear(); links=mat.node_tree.links
            gn=nodes.new('ShaderNodeGroup'); gn.node_tree=group; gn.label='EDIT PIGMENT / WEAR / WEATHER'; gn.location=(0,0)
            values={'Base color':(*srgb(shade),1),'Wear color':(*srgb(wear.get('tint_srgb',shade)),1),'Wear strength':wear.get('amount',0),'Wear zone':{'edge':0,'upper':1,'lower':2}[wear.get('zone','edge')], 'Roughness':defaults['roughness'],'Metallic':defaults.get('metallic',0),'Wet darkening':weather.get('wet_darkening',0),'Wet roughness':weather.get('wet_roughness',defaults['roughness']),'Snow retention':weather.get('snow_retention',0)}
            for k,v in values.items(): gn.inputs[k].default_value=v
            output=nodes.new('ShaderNodeOutputMaterial'); output.location=(300,0); links.new(gn.outputs['Shader'],output.inputs['Surface'])
            if not baked:
                geometry = nodes.new('ShaderNodeNewGeometry'); geometry.location=(-400,-300)
                links.new(geometry.outputs['Normal'], gn.inputs['Normal'])
            if baked:
                for j,k in enumerate(('albedo','normal','orm')):
                    tex=nodes.new('ShaderNodeTexImage'); tex.image=image_data[k][0]; tex.location=(-800,-j*300)
                    if k=='albedo': links.new(tex.outputs['Color'],gn.inputs['Base color'])
                    elif k=='normal':
                        normal=nodes.new('ShaderNodeNormalMap'); normal.location=(-400,-300); links.new(tex.outputs['Color'],normal.inputs['Color']); links.new(normal.outputs['Normal'],gn.inputs['Normal'])
                    else:
                        sep=nodes.new('ShaderNodeSeparateColor'); sep.location=(-400,-600); links.new(tex.outputs['Color'],sep.inputs[0]); links.new(sep.outputs['Green'],gn.inputs['Roughness'])
                        links.new(sep.outputs['Blue'], gn.inputs['Metallic'])
            mats.append(gn)
            x=(col-.5)*3.2; z=(len(job['samples'])-1-row)*2.6
            # A tessellated folded cloth or slightly projecting masonry blocks: geometry remains editable.
            if s['geometry']=='fabric':
                verts=[]; faces=[]; n=24
                for iy in range(n+1):
                    for ix in range(n+1):
                        xx=2.35*ix/n-1.175; zz=1.65*iy/n-.825; verts.append((xx,0.38*zz+0.12*math.cos(xx*8),zz))
                for iy in range(n):
                    for ix in range(n):
                        a=iy*(n+1)+ix; faces.append((a,a+1,a+n+2,a+n+1))
                mesh=bpy.data.meshes.new('Folded canvas'); mesh.from_pydata(verts,[],faces); mesh.update(); obj=bpy.data.objects.new(s['label']+' '+state,mesh); scene.collection.objects.link(obj); obj.location=(x,0,z); obj.data.materials.append(mat)
                for poly in mesh.polygons: poly.use_smooth=True
                if baked:
                    set_sample_uv(obj, baked['size_m'], fabric=True)
            elif baked:
                # The texture carries the pattern. A continuous slab avoids adding a second set of joints.
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, z))
                obj = bpy.context.object
                obj.name = f'{s["label"]} {state} slab'
                obj.dimensions = (2.35, .24, 1.65)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
                obj.data.materials.append(mat)
                set_sample_uv(obj, baked['size_m'])
            else:
                # Separate blocks create visible joints and upward-facing surfaces for snow.
                for iy in range(3):
                    count=4 if s['geometry']=='brick' else 3
                    width=2.36/count
                    for ix in range(count):
                        offset=(0.10 if iy%2 else -0.10) if s['geometry']=='brick' else 0
                        bpy.ops.mesh.primitive_cube_add(size=1,location=(x+(ix-(count-1)/2)*width+offset,0,z+(iy-1)*.55)); obj=bpy.context.object; obj.name=f'{s["label"]} {state} block {iy}-{ix}'; obj.dimensions=(width-.03,.24,.52); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); obj.data.materials.append(mat)
            bpy.ops.object.text_add(location=(x-1.15,-.22,z-1.12),rotation=(math.pi/2,0,0)); t=bpy.context.object; t.name='Label '+s['label']+' '+state; t.data.body=s['label']+' / '+state; t.data.size=.22
            records.append({'label':s['label'],'state':state,'variant':s[state],'family':str(familypath),'family_sha256':sha(familypath),'roughness':defaults['roughness'],'wear':wear,'weather_response':weather,'baked':{k:{'path':v[2],'sha256':v[1]} for k,v in image_data.items()}})
    def sun(name,pos):
        data=bpy.data.lights.new(name,'SUN'); obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj); obj.location=pos; direction(obj,(0,0,0)); return obj
    key=sun('Key - rotate to direct',spec['light_vectors']['key']); fill=sun('Fill - rotate to direct',spec['light_vectors']['fill'])
    control=bpy.data.objects.new('Weather - Wet and Snow',None); scene.collection.objects.link(control)
    control['Wet']=0.0; control['Snow']=0.0
    for name in ('Wet','Snow'):
        control.id_properties_ui(name).update(min=0.0,max=1.0,description='Shared weather control for all samples')
    for gn in mats:
        for socket_name, prop in [('Wet amount','Wet'),('Snow amount','Snow')]:
            driver=gn.inputs[socket_name].driver_add('default_value').driver
            variable=driver.variables.new(); variable.name='weather'; variable.targets[0].id=control; variable.targets[0].data_path='["'+prop+'"]'; driver.expression='weather'
    center = (0, 0, (len(job['samples']) - 1) * 1.3)
    camdata = bpy.data.cameras.new('Studio Camera')
    camdata.type = 'ORTHO'
    camdata.ortho_scale = max(7.5, len(job['samples']) * 2.6 * 1.35)
    cam = bpy.data.objects.new('Studio Camera', camdata)
    scene.collection.objects.link(cam)
    # Show ledges as well as façades so snow coverage can be read in the same frame.
    cam.location = (0, -20, center[2] + 6.5)
    direction(cam, center)
    scene.camera = cam
    world=bpy.data.worlds.new('Studio World'); world.use_nodes=True; scene.world=world; bg=world.node_tree.nodes.get('Background')
    scene.render.engine='CYCLES'; scene.cycles.samples=8; scene.cycles.use_denoising=True; scene.render.resolution_x=1000; scene.render.resolution_y=800; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.view_settings.view_transform='Standard'
    frames=[]
    for light_index, (light, profile) in enumerate(lights.items()):
        p=spec['profiles'][profile]
        for surface_index, surface in enumerate(surfaces):
            frame = 1 + 10 * (light_index * len(surfaces) + surface_index)
            scene.frame_set(frame)
            scene.timeline_markers.new(light.title()+' / '+surface.title(),frame=frame)
            bg.inputs['Color'].default_value=(*srgb(p['ambient']),1); bg.inputs['Strength'].default_value=p['ambient_energy']
            bg.inputs['Color'].keyframe_insert('default_value',frame=frame); bg.inputs['Strength'].keyframe_insert('default_value',frame=frame)
            for light_obj, color, energy in ((key,p['key'],p['key_energy']),(fill,p['fill'],p['fill_energy'])):
                light_obj.data.color=srgb(color); light_obj.data.energy=energy
                light_obj.data.keyframe_insert('color',frame=frame); light_obj.data.keyframe_insert('energy',frame=frame)
            control['Wet']=float(surface=='wet'); control['Snow']=float(surface=='snow')
            control.keyframe_insert(data_path='["Wet"]',frame=frame); control.keyframe_insert(data_path='["Snow"]',frame=frame)
            if args.light not in (None, light) or args.surface not in (None, surface):
                continue
            scene.frame_set(frame)
            scene.render.filepath=str(out/f'{light}-{surface}.png'); bpy.ops.render.render(write_still=True)
            path=Path(scene.render.filepath); frames.append({'light':light,'surface':surface,'frame':frame,'path':path.name,'sha256':sha(path)})
    for animated in (world.node_tree,key.data,fill.data,control):
        if animated.animation_data and animated.animation_data.action:
            for curve in animated.animation_data.action.fcurves:
                for point in curve.keyframe_points: point.interpolation='CONSTANT'
    scene.frame_start = 1
    scene.frame_end = frame
    scene.frame_set(1)
    scene.render.filepath = '//preview.png'
    bpy.ops.object.select_all(action='DESELECT')
    control.select_set(True)
    bpy.context.view_layer.objects.active = control
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'material-studio.blend'))
    receipt={'schema':1,'job':str(jobpath),'job_sha256':sha(jobpath),'lab_spec_sha256':sha(specpath),'samples':records,'frames':frames,'blend_sha256':sha(out/'material-studio.blend'),'blender':bpy.app.version_string}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__': main()
