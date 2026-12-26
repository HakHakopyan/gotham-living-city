"""Blender sidebar for fitting and reviewing a wardrobe collection."""

import sys
from pathlib import Path

import bpy
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, PointerProperty, StringProperty

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitting


class WardrobeScene(bpy.types.PropertyGroup):
    catalog: StringProperty(name="Каталог", subtype="FILE_PATH")
    reference: StringProperty(name="Референс", subtype="FILE_PATH")
    rig: PointerProperty(name="Скелет", type=bpy.types.Object)
    body: PointerProperty(name="Тело", type=bpy.types.Object)
    status: StringProperty()
    selected: StringProperty()
    setup: BoolProperty(name="Персонаж и каталог", default=False)


class WardrobeFit(bpy.types.PropertyGroup):
    width: FloatProperty(name="Ширина", default=1., min=.65, max=1.5, update=fitting.update_fit)
    depth: FloatProperty(name="Глубина", default=1., min=.65, max=1.5, update=fitting.update_fit)
    length: FloatProperty(name="Длина", default=1., min=.65, max=1.5, update=fitting.update_fit)
    height: FloatProperty(name="Сдвиг вверх", default=0., min=-.25, max=.25,
                          subtype="DISTANCE", update=fitting.update_fit)
    smooth: FloatProperty(name="Сглаживание ткани", default=0., min=0., max=.5, update=fitting.update_fit)
    tint: FloatVectorProperty(name="Оттенок", subtype="COLOR", size=3, min=0., max=1.,
                              default=(1., 1., 1.), update=fitting.update_fit)


class WARDROBE_OT_equip(bpy.types.Operator):
    bl_idname = "wardrobe.equip"
    bl_label = "Примерить"
    bl_options = {"UNDO"}

    item_id: StringProperty()

    def execute(self, context):
        try:
            if not any(item[fitting.ITEM_KEY] == self.item_id for item in fitting.worn(context.scene)):
                fitting.equip(context.scene, self.item_id)
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        context.scene.wardrobe.status = ""
        context.scene.wardrobe.selected = self.item_id
        return {"FINISHED"}


class WARDROBE_OT_remove(bpy.types.Operator):
    bl_idname = "wardrobe.remove"
    bl_label = "Снять вещь"
    bl_options = {"UNDO"}

    item_id: StringProperty()

    def execute(self, context):
        entry = next((entry for entry in fitting.worn(context.scene)
                      if entry[fitting.ITEM_KEY] == self.item_id), None)
        if entry is None:
            return {"CANCELLED"}
        fitting.remove(entry)
        context.scene.wardrobe.status = ""
        if context.scene.wardrobe.selected == self.item_id:
            context.scene.wardrobe.selected = ""
        return {"FINISHED"}


class WARDROBE_OT_contacts(bpy.types.Operator):
    bl_idname = "wardrobe.contacts"
    bl_label = "Проверить посадку"

    def execute(self, context):
        try:
            result = fitting.contacts(context.scene, context.evaluated_depsgraph_get())
        except ValueError as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        pieces = [mesh for item in result["body"] for mesh in item["meshes"]]
        context.scene.wardrobe.status = (f'Кадр {result["frame"]} · тело {len(pieces)} · слои {len(result["layers"])}')
        pairs = [" / ".join(pair) for pair in result["layers"]]
        if pieces or pairs:
            self.report({"WARNING"}, ", ".join(pieces + pairs))
        return {"FINISHED"}


class WARDROBE_OT_camera(bpy.types.Operator):
    bl_idname = "wardrobe.camera"
    bl_label = "Сменить ракурс"

    camera: StringProperty()

    def execute(self, context):
        context.scene.camera = context.scene.objects[self.camera]
        context.space_data.region_3d.view_perspective = "CAMERA"
        return {"FINISHED"}


class WARDROBE_OT_reference(bpy.types.Operator):
    bl_idname = "wardrobe.reference"
    bl_label = "Открыть референс"

    def execute(self, context):
        image = Path(bpy.path.abspath(context.scene.wardrobe.reference))
        if not image.is_file():
            self.report({"ERROR"}, "Укажите файл референса")
            return {"CANCELLED"}
        return bpy.ops.wm.path_open(filepath=str(image))


class WARDROBE_PT_fitting(bpy.types.Panel):
    bl_label = "Примерочная"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Одежда"

    def draw(self, context):
        scene = context.scene
        layout = self.layout
        configured = scene.wardrobe.catalog and scene.wardrobe.rig and scene.wardrobe.body
        layout.prop(scene.wardrobe, "setup", toggle=True)
        if scene.wardrobe.setup or not configured:
            column = layout.column()
            column.prop(scene.wardrobe, "catalog")
            column.prop(scene.wardrobe, "reference")
            column.prop(scene.wardrobe, "rig")
            column.prop(scene.wardrobe, "body")
        if not configured:
            return
        try:
            _, items = fitting.catalog(scene)
        except (OSError, ValueError, KeyError):
            layout.prop(scene.wardrobe, "catalog")
            layout.label(text="Каталог недоступен", icon="ERROR")
            return

        row = layout.row(align=True)
        for camera in scene.objects:
            if camera.type == "CAMERA" and camera.get("wardrobe_view"):
                row.operator("wardrobe.camera", text=camera["wardrobe_view"]).camera = camera.name
        row = layout.row(align=True)
        row.prop(context.space_data.shading, "type", text="Вид")
        if scene.wardrobe.reference:
            row.operator("wardrobe.reference", text="", icon="IMAGE_DATA")
        worn = {entry[fitting.ITEM_KEY]: entry for entry in fitting.worn(scene)}
        for item_id, item in items.items():
            row = layout.row(align=True)
            row.operator("wardrobe.equip", text=item["name"],
                         icon="CHECKMARK" if item_id in worn else "ADD",
                         depress=scene.wardrobe.selected == item_id).item_id = item_id
            if item_id in worn:
                row.operator("wardrobe.remove", text="", icon="X").item_id = item_id

        entry = worn.get(scene.wardrobe.selected)
        if entry:
            fit = entry.wardrobe_fit
            column = layout.box()
            column.label(text=entry.name)
            row = column.row(align=True)
            row.prop(fit, "width")
            row.prop(fit, "depth")
            row = column.row(align=True)
            row.prop(fit, "length")
            row.prop(fit, "height")
            column.prop(fit, "smooth", slider=True)
            column.prop(fit, "tint")
        layout.operator("wardrobe.contacts", icon="MOD_PHYSICS")
        if scene.wardrobe.status:
            layout.label(text=scene.wardrobe.status)


CLASSES = (WardrobeScene, WardrobeFit, WARDROBE_OT_equip, WARDROBE_OT_remove,
           WARDROBE_OT_contacts, WARDROBE_OT_camera, WARDROBE_OT_reference, WARDROBE_PT_fitting)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.wardrobe = PointerProperty(type=WardrobeScene)
    bpy.types.Collection.wardrobe_fit = PointerProperty(type=WardrobeFit)


def open_sidebar():
    pending = False
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.show_region_ui = True
            region = next(region for region in area.regions if region.type == "UI")
            try:
                region.active_panel_category = "Одежда"
            except RuntimeError:
                pending = True
                continue
            space.shading.type = "RENDERED"
            area.tag_redraw()
    open_sidebar.attempts += 1
    return .35 if pending and open_sidebar.attempts < 5 else None


if __name__ == "__main__":
    register()
    if not bpy.app.background and bpy.context.scene.wardrobe.catalog:
        open_sidebar.attempts = 0
        bpy.app.timers.register(open_sidebar, first_interval=.5)
