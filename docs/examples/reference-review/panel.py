"""Local Blender sidebar for inspecting a Definition reference card."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from textwrap import wrap
import uuid
import webbrowser

import bpy
from mathutils import Vector

try:
    from .card import digest, load_card
    from .palette import prepare_material
except ImportError:
    from card import digest, load_card
    from palette import prepare_material

_JOB = None
_ENUM_CACHE = {}


@lru_cache(maxsize=8)
def _load_display_card(path, modified_ns, size):
    return load_card(path)


def _card(context, *, fresh=False):
    if not context.scene.wf_reference_card:
        raise ValueError("Choose a reference card")
    path = Path(bpy.path.abspath(context.scene.wf_reference_card)).expanduser().resolve()
    if fresh:
        return load_card(path)
    stat = path.stat()
    return _load_display_card(path, stat.st_mtime_ns, stat.st_size)


def _items(context, kind):
    try:
        card = _card(context)
        if kind == "part":
            values = [(p["id"], p["label"], p["id"]) for p in card["parts"]]
        else:
            part = _part(context, card)
            values = [(r, r, str(v.get("id", ""))) for r, v in part["materials"].items()]
    except (ValueError, KeyError, OSError, TypeError):
        values = []
    # Blender retains references to dynamic enum strings.
    key = (kind, tuple(values))
    return _ENUM_CACHE.setdefault(key, values or [("", "None", "No items available")])


def _parts(self, context):
    return _items(context, "part") if context else [("", "None", "")]


def _roles(self, context):
    return _items(context, "role") if context else [("", "None", "")]


def _select_default_role(scene, context):
    try:
        roles = _part(context, _card(context))["materials"]
    except (ValueError, KeyError, OSError, TypeError):
        return
    if roles:
        scene.wf_reference_role = next(iter(roles))


def _part(context, card):
    return next((p for p in card["parts"] if p["id"] == context.scene.wf_reference_part),
                card["parts"][0] if card["parts"] else None)


def _overrides(scene):
    value = json.loads(scene.get("wf_reference_bindings", "{}"))
    if not isinstance(value, dict):
        raise ValueError("Invalid scene binding data")
    return value


def _objects(context, card, part):
    override = _overrides(context.scene).get(card["definition_node"], {})
    return override.get(part["id"], part.get("objects", []))


def _mapped(context, names):
    if not names:
        raise ValueError("No objects are bound to this part")
    objects = []
    for name in names:
        obj = context.view_layer.objects.get(name)
        if obj is None:
            raise ValueError(f"Object is missing from this view layer: {name}")
        objects.append(obj)
    return objects


def _fail(operator, error):
    operator.report({'ERROR'}, str(error))
    return {'CANCELLED'}


class WF_OT_bind(bpy.types.Operator):
    bl_idname = "wf_reference.bind"
    bl_label = "Bind Selected Objects"
    bl_options = {'REGISTER', 'UNDO'}
    clear: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        try:
            card = _card(context)
            part = _part(context, card)
            if not part:
                raise ValueError("No part selected")
            names = [obj.name for obj in context.selected_objects]
            if not self.clear and not names:
                raise ValueError("Select one or more objects first")
            data = _overrides(context.scene)
            node = data.setdefault(card["definition_node"], {})
            if self.clear:
                node.pop(part["id"], None)
            else:
                node[part["id"]] = names
            context.scene["wf_reference_bindings"] = json.dumps(data, ensure_ascii=False)
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError) as error:
            return _fail(self, error)


class WF_OT_select(bpy.types.Operator):
    bl_idname = "wf_reference.select"
    bl_label = "Select and Frame Objects"
    bl_options = {'REGISTER', 'UNDO'}
    isolate: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        try:
            area = context.area
            if (area is None or area.type != 'VIEW_3D') and context.screen:
                area = next((a for a in context.screen.areas if a.type == 'VIEW_3D'), None)
            region = next((r for r in area.regions if r.type == 'WINDOW'), None) if area else None
            if self.isolate:
                if not area or not region:
                    raise ValueError("Open a 3D View to isolate the part")
                if area.spaces.active.local_view:
                    with context.temp_override(area=area, region=region):
                        return bpy.ops.view3d.localview()
            card = _card(context)
            objects = _mapped(context, _objects(context, card, _part(context, card)))
            for obj in objects:
                if not obj.visible_get() or obj.hide_select:
                    raise ValueError(f"Object cannot be selected in this view: {obj.name}")
            for obj in context.selected_objects:
                obj.select_set(False)
            for obj in objects:
                obj.select_set(True)
            context.view_layer.objects.active = objects[0]
            if area and region:
                with context.temp_override(area=area, region=region):
                    if self.isolate:
                        return bpy.ops.view3d.localview(frame_selected=True)
                    bpy.ops.view3d.view_selected()
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError, RuntimeError) as error:
            return _fail(self, error)


class WF_OT_apply_material(bpy.types.Operator):
    bl_idname = "wf_reference.apply_material"
    bl_label = "Apply Material to Mapped Slots"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            card = _card(context, fresh=True)
            part = _part(context, card)
            role = context.scene.wf_reference_role
            reference = part["materials"][role]["id"]
            material = context.scene.wf_reference_material
            if not material or material.get("definition_ref") != reference or "@" not in reference:
                raise ValueError(f"Choose an existing material tagged with versioned definition_ref {reference}")
            catalog = part["materials"][role].get("catalog_sha256")
            tagged_catalog = material.get("definition_catalog_sha256")
            if tagged_catalog is not None and tagged_catalog != catalog:
                raise ValueError("Material catalog hash does not match the card")
            names = set(_objects(context, card, part))
            entries = part.get("material_slots", {}).get(role, [])
            if not entries:
                raise ValueError("No slots explicitly mapped for this role")
            targets = []
            for entry in entries:
                name, index = entry["object"], entry["slot"]
                if name not in names:
                    raise ValueError(f"Slot object is not bound to this part: {name}")
                obj = context.view_layer.objects.get(name)
                if obj is None or not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= len(obj.material_slots):
                    raise ValueError(f"Invalid mapped slot: {name}[{index}]")
                slot = obj.material_slots[index]
                if obj.library or not obj.is_editable or (slot.link == 'DATA' and (not obj.data.is_editable or obj.data.users > 1)):
                    raise ValueError(f"Slot is read-only or uses shared object data: {name}[{index}]")
                targets.append(slot)
            for slot in targets:
                slot.material = material
            self.report({'INFO'}, f"Updated {len(targets)} mapped slot(s)")
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError, RuntimeError, AttributeError) as error:
            return _fail(self, error)


class WF_OT_prepare_swatch(bpy.types.Operator):
    bl_idname = "wf_reference.prepare_swatch"
    bl_label = "Prepare Procedural Swatch (No Textures)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        try:
            card = _card(context, fresh=True)
            material_card = _part(context, card)["materials"][context.scene.wf_reference_role]
            context.scene.wf_reference_material = prepare_material(material_card)
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError, RuntimeError) as error:
            return _fail(self, error)


class WF_OT_reload(bpy.types.Operator):
    bl_idname = "wf_reference.reload"
    bl_label = "Reload Card"

    def execute(self, context):
        _load_display_card.cache_clear()
        try:
            _card(context)
        except (ValueError, KeyError, OSError, TypeError) as error:
            return _fail(self, error)
        return {'FINISHED'}


def _poll_job():
    global _JOB
    if not _JOB or _JOB["process"].poll() is None:
        return 0.5 if _JOB else None
    job = _JOB
    _JOB = None
    job["log"].close()
    report = job["out"] / "index.html"
    status = "Review failed"
    if job["process"].returncode == 0 and report.is_file():
        try:
            receipt = json.loads((job["out"] / "review.json").read_text(encoding="utf-8"))
            if digest(job["candidate"]) != receipt["scenes"]["candidate"]:
                raise ValueError("Rendered revision does not match the saved snapshot")
            job["candidate"].replace(job["out"] / "candidate.blend")
            status = "Review complete"
        except (OSError, KeyError, ValueError) as error:
            with job["log_path"].open("a", encoding="utf-8") as log:
                print(error, file=log)
    job["scratch"].cleanup()
    for scene in bpy.data.scenes:
        if scene.get("wf_review_job_id") == job["id"]:
            scene.wf_review_status = status
            if status == "Review complete":
                scene.wf_review_report = str(report)
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
    return None


class WF_OT_review(bpy.types.Operator):
    bl_idname = "wf_reference.review"
    bl_label = "Snapshot and Compare"

    def execute(self, context):
        global _JOB
        scratch = None
        try:
            if _JOB:
                raise ValueError("A review is already running")
            card = _card(context, fresh=True)
            if not bpy.data.filepath:
                raise ValueError("Save the working scene once to locate its relative assets")
            if not context.scene.wf_review_output:
                raise ValueError("Choose an output parent directory")
            root = Path(bpy.path.abspath(context.scene.wf_review_output)).expanduser().resolve()
            if not root.is_dir():
                raise ValueError("Output parent directory does not exist")
            out = root / ("reference-review-" + uuid.uuid4().hex)
            log_path = root / (out.name + ".log")
            scratch = TemporaryDirectory(prefix=".wf-reference-", dir=root)
            candidate = Path(scratch.name) / "candidate.blend"
            saved = bpy.ops.wm.save_as_mainfile(filepath=str(candidate), copy=True, relative_remap=True)
            if saved != {'FINISHED'} or not candidate.is_file():
                raise ValueError("Could not save an independent snapshot of the current scene")
            command = [bpy.app.binary_path, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                       "--python", str(Path(__file__).resolve().with_name("render.py")), "--",
                       "--breakdown", card["breakdown"], "--cameras", card["cameras"],
                       "--baseline", card["baseline"], "--candidate", str(candidate), "--out", str(out)]
            if card["geometry_checks"]:
                command.extend(("--check-job", card["action_source"]))
            log = log_path.open("x", encoding="utf-8")
            try:
                process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            except OSError:
                log.close()
                raise
            job_id = uuid.uuid4().hex
            _JOB = {"process": process, "out": out, "log": log, "log_path": log_path, "id": job_id,
                    "scratch": scratch, "candidate": candidate}
            context.scene["wf_review_job_id"] = job_id
            context.scene.wf_review_status = "Review in progress"
            context.scene.wf_review_log = str(log_path)
            context.scene.wf_review_report = ""
            bpy.app.timers.register(_poll_job, first_interval=0.5)
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError, RuntimeError) as error:
            if scratch:
                scratch.cleanup()
            return _fail(self, error)


class WF_OT_open_report(bpy.types.Operator):
    bl_idname = "wf_reference.open_report"
    bl_label = "Open Report"

    reference: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        try:
            path = Path(_card(context, fresh=True)["reference_path"] if self.reference
                        else context.scene.wf_review_report)
            if not path.is_file() or not webbrowser.open(path.resolve().as_uri()):
                raise ValueError(f"Could not open {path}")
            return {'FINISHED'}
        except (ValueError, KeyError, OSError, TypeError) as error:
            return _fail(self, error)


class WF_PT_reference(bpy.types.Panel):
    bl_label = "Reference Review"
    bl_idname = "WF_PT_reference"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "World Factory"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        row = layout.row(align=True)
        row.prop(scene, "wf_reference_card", text="")
        row.operator("wf_reference.reload", text="", icon='FILE_REFRESH')
        columns = max(17, int(context.region.width / 16) - 2)

        def wrapped(owner, text):
            for line in wrap(text, width=columns):
                owner.label(text=line)

        try:
            card = _card(context)
            layout.label(text=card["label"])
            wrapped(layout, card["reference_status"].replace("-", " ").title())
            layout.operator("wf_reference.open_report", text="Open Reference").reference = True
            layout.prop(scene, "wf_reference_part")
            part = _part(context, card)
            actions = {"keep": "Keep", "change": "Change", "add": "Add", "remove": "Remove", "unmapped": "Unreviewed"}
            box = layout.box()
            box.label(text=actions[part["action"]])
            wrapped(box, part.get("action_note", ""))
            wrapped(box, part.get("visible", ""))
            notes = [item["visible"] for item in card["lighting_observations"] if part["id"] in item.get("parts", ())]
            if notes:
                box.label(text="Light and reflections")
                for note in notes:
                    wrapped(box, note)
            observation = part.get("reference_observation")
            if observation:
                box.label(text="Observed Color Transition")
                colors = [band["srgb_median_hex"] for band in observation["spatial_bands"]
                          if band.get("srgb_median_hex")]
                wrapped(box, " → ".join(colors))
                wrapped(box, observation["observation"])
            if part["dimensions_cm"]:
                box.label(text="Definition measurements")
                for name, value in part["dimensions_cm"].items():
                    box.label(text=f'{name.replace("_cm", "").replace("_", " ")}: {value:g} cm')
            names = _objects(context, card, part)
            if names:
                try:
                    objects = _mapped(context, names)
                    points = [obj.matrix_world @ Vector(corner) for obj in objects
                              if obj.type in {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'} for corner in obj.bound_box]
                    if points:
                        size = [(max(p[i] for p in points) - min(p[i] for p in points)) * 100 for i in range(3)]
                        box.label(text="World XYZ: " + " × ".join(f"{v:.1f}" for v in size) + " cm")
                except ValueError as error:
                    wrapped(box, str(error))
            box.label(text=f"Bound objects: {len(names)}")
            row = layout.row(align=True)
            row.operator("wf_reference.bind", text="Bind Selection")
            row.operator("wf_reference.bind", text="", icon='LOOP_BACK').clear = True
            if names:
                layout.operator("wf_reference.select", text="Select and Frame")
            local = context.area.spaces.active.local_view
            if names or local:
                layout.operator("wf_reference.select", text="Exit Isolation" if local else "Isolate Part").isolate = True
            if part["materials"]:
                layout.prop(scene, "wf_reference_role")
                role = part["materials"].get(scene.wf_reference_role)
                if role:
                    wrapped(layout, role["label"])
                layout.operator("wf_reference.prepare_swatch", text="Prepare Swatch")
                layout.prop(scene, "wf_reference_material")
                row = layout.row()
                row.enabled = bool(part["material_slots"].get(scene.wf_reference_role))
                row.operator("wf_reference.apply_material", text="Apply to Mapped Slots")
            layout.prop(scene, "wf_reference_show_plan", text="Show all parts")
            if scene.wf_reference_show_plan:
                for item in card["parts"]:
                    wrapped(layout, f"{actions[item['action']]} · {item['label']}")
        except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
            wrapped(layout, str(error))
        layout.separator()
        layout.prop(scene, "wf_review_output")
        row = layout.row()
        row.enabled = _JOB is None
        row.operator("wf_reference.review")
        if scene.wf_review_status:
            layout.label(text=scene.wf_review_status)
        if scene.wf_review_report:
            layout.operator("wf_reference.open_report")
        elif scene.wf_review_status == "Review failed" and scene.wf_review_log:
            wrapped(layout, scene.wf_review_log)


_CLASSES = (WF_OT_bind, WF_OT_select, WF_OT_apply_material, WF_OT_prepare_swatch, WF_OT_reload,
            WF_OT_review, WF_OT_open_report, WF_PT_reference)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.wf_reference_card = bpy.props.StringProperty(name="Card", subtype='FILE_PATH')
    bpy.types.Scene.wf_reference_part = bpy.props.EnumProperty(name="Part", items=_parts, update=_select_default_role)
    bpy.types.Scene.wf_reference_role = bpy.props.EnumProperty(name="Role", items=_roles)
    bpy.types.Scene.wf_reference_material = bpy.props.PointerProperty(name="Material", type=bpy.types.Material)
    bpy.types.Scene.wf_review_output = bpy.props.StringProperty(name="Output Parent", subtype='DIR_PATH')
    bpy.types.Scene.wf_reference_show_plan = bpy.props.BoolProperty(name="Show plan")
    bpy.types.Scene.wf_review_log = bpy.props.StringProperty(name="Review log", options={'SKIP_SAVE'})
    bpy.types.Scene.wf_review_status = bpy.props.StringProperty(name="Review Status", options={'SKIP_SAVE'})
    bpy.types.Scene.wf_review_report = bpy.props.StringProperty(name="Report", options={'SKIP_SAVE'})


def unregister():
    for name in ("wf_reference_card", "wf_reference_part", "wf_reference_role", "wf_reference_material", "wf_review_output", "wf_reference_show_plan", "wf_review_status", "wf_review_log", "wf_review_report"):
        delattr(bpy.types.Scene, name)
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
