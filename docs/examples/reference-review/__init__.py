"""World Factory's local Blender tools for editing against a reference."""

bl_info = {
    "name": "World Factory | Reference Authoring",
    "author": "World Factory",
    "version": (0, 2, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > World Factory",
    "description": "Review Definition parts and compare two revisions with fixed cameras",
    "category": "3D View",
}


def register():
    from . import panel
    panel.register()


def unregister():
    from . import panel
    panel.unregister()
