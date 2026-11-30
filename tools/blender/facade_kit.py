"""Reusable, object-agnostic facade geometry modules (meters, no Blender/Godot).

Depend only on an injected geometry sink exposing .w/.d, .box(), .poly(),
.face_point(), and .facade_box(). Faces and groups are authored, not rendered.
The caller supplies building layout, occupancy, materials and style. Keeping
that policy outside the kit avoids cloning a single building around the city.
"""
from dataclasses import dataclass
from inspect import signature
from math import isfinite


@dataclass(frozen=True)
class WindowDetail:
    """Physical dimensions and material slots for a rectangular window bay."""
    glass_depth: float = -0.56
    shell_depth: float = 0.90
    shell_offset: float = -0.45
    frame_group: str = "Metal"
    sill_group: str = "Stone"
    dark_group: str = "UnlitWindows"
    frame_width: float = 0.09
    frame_depth: float = 0.12
    frame_offset: float = -0.50


def glazing_faces(arch, side, left, right, bottom, top, state,
                  *, detail=WindowDetail()):
    """Emit one pane or a three-part deterministic partly-lit pane."""
    if side not in range(4) or not all(isfinite(x) for x in (left,right,bottom,top)):
        raise ValueError("invalid glazing coordinates")
    if right <= left or top <= bottom:
        raise ValueError("invalid glazing dimensions")

    def pane(label, l, r, b, t):
        points = [(l,b),(r,b),(r,t),(l,t)]
        arch.poly(label, [arch.face_point(side,x,detail.glass_depth,z) for x,z in points], [(3,2,1,0)])

    if isinstance(state, str):
        if not state:
            raise ValueError("missing glazing material group")
        pane(state,left,right,bottom,top)
        return
    if not isinstance(state, (tuple,list)) or len(state) != 3:
        raise ValueError("invalid partial glazing state")
    left_label, right_label, shade = state
    if not (isinstance(left_label,str) and left_label and isinstance(right_label,str) and right_label):
        raise ValueError("invalid pane groups")
    if not isinstance(shade,(int,float)) or not isfinite(shade) or not 0 < shade < 1:
        raise ValueError("invalid glazing shade fraction")
    mid = (left+right)/2
    split = top-(top-bottom)*shade
    pane(left_label,left,mid,bottom,split)
    pane(right_label,mid,right,bottom,split)
    pane(detail.dark_group,left,right,split,top)


def rectangular_row(arch, side, low, high, openings, wall="Masonry",
                    *, detail=WindowDetail()):
    """Cut rectangular facade openings with reusable frame and sill geometry."""
    if side not in range(4) or not isfinite(low) or not isfinite(high) or high<=low:
        raise ValueError("invalid facade row")
    if not isinstance(wall,str) or not wall:
        raise ValueError("invalid wall group")
    if not (0 < detail.frame_width < 0.15 and detail.frame_depth > 0
            and detail.shell_depth > 0):
        raise ValueError("invalid window detail")
    half = (arch.w if side < 2 else arch.d) / 2
    edge = -half + .44
    end = half - .44
    for u, bottom, width, height, glass in openings:
        left, right = u - width / 2, u + width / 2
        top = bottom + height
        if not all(isfinite(v) for v in (u,bottom,width,height)):
            raise ValueError("nonfinite facade opening")
        if (width <= .30 or height <= .30 or left < edge - 1e-8
                or right > end + 1e-8 or bottom < low or top > high):
            raise ValueError("invalid or overlapping rectangular opening")

        def fill(l, r, b, t):
            if r-l > 1e-8 and t-b > 1e-8:
                arch.facade_box(wall, side, (l+r)/2, (b+t)/2, r-l, t-b,
                                detail.shell_depth, detail.shell_offset)

        fill(edge, left, low, high)
        fill(left, right, low, bottom)
        fill(left, right, top, high)
        glazing_faces(arch,side,left,right,bottom,top,glass,detail=detail)
        frame = detail.frame_width
        for x in (left+frame/2,right-frame/2):
            arch.facade_box(detail.frame_group,side,x,(bottom+top)/2,
                            frame,height,detail.frame_depth,detail.frame_offset)
        for z in (bottom+frame/2,top-frame/2):
            arch.facade_box(detail.frame_group,side,u,z,width-2*frame,
                            frame,detail.frame_depth,detail.frame_offset)
        arch.facade_box(detail.frame_group,side,u,(bottom+top)/2,
                        .075,height-.18,detail.frame_depth,detail.frame_offset)
        if height > 2.8:
            arch.facade_box(detail.frame_group,side,u,top-.55,width-2*frame,
                            frame,detail.frame_depth,detail.frame_offset)
        if bottom > low+.14:
            arch.facade_box(detail.sill_group,side,u,bottom-.065,width+.12,
                            .13,.94,-.39)
        edge = right
    if end-edge > 1e-8:
        arch.facade_box(wall,side,(edge+end)/2,(low+high)/2,end-edge,high-low,
                        detail.shell_depth,detail.shell_offset)


def cornice_bands(arch, bands, *, material="Stone"):
    """Build horizontal bands around any rectangular building envelope."""
    for z, projection, height in bands:
        if not all(isfinite(v) for v in (z,projection,height)) or height <= 0 or min(arch.w+projection, arch.d+projection) <= 0:
            raise ValueError("invalid cornice band")
        arch.box(material,0,0,z,arch.w+projection,arch.d+projection,height)


def vertical_rib(arch, side, u, z, *, width=.42, height=20.06,
                 depth=.30, offset=.09, material="Masonry"):
    """One local facade rib, independent of building type or occupancy."""
    if width<=0 or height<=0 or depth<=0:
        raise ValueError("invalid rib dimensions")
    arch.facade_box(material,side,u,z,width,height,depth,offset)


def stepped_parapet(arch, side, *, top=28.76, public=False, material="Stone"):
    """Flat parapet and optional two-step street-facing centerpiece."""
    if side not in range(4) or not isfinite(top):
        raise ValueError("invalid parapet")
    length=(arch.w if side<2 else arch.d)-.90
    if length <= 0:
        raise ValueError("building too narrow for parapet")
    arch.facade_box(material,side,0,top,length,.48,.36,-.18)
    if public:
        arch.facade_box(material,side,0,top+.30,8.4,.28,.42,-.19)
        arch.facade_box(material,side,0,top+.52,5.0,.16,.46,-.20)


def entrance_portal(arch, side=0, *, center=0.0, material="Stone",
                    canopy_material="Metal", pier_gap=1.62, pier_z=2.44,
                    pier_height=4.30, lintel_z=4.37, canopy_z=3.86):
    """Reusable urban entrance accent with a stone frame and metal canopy."""
    if side not in range(4) or pier_gap<=0 or pier_height<=0:
        raise ValueError("invalid portal")
    for u in (center-pier_gap,center+pier_gap):
        arch.facade_box(material,side,u,pier_z,.46,pier_height,.66,.23)
    arch.facade_box(material,side,center,lintel_z,3.90,.38,.76,.30)
    arch.facade_box(canopy_material,side,center,canopy_z,3.55,.14,1.55,.64)


def service_vent(arch, side, u, *, metal="Metal", stone="Stone",
                 center_z=4.01):
    """Small service louver; same component can be installed on other walls."""
    if side not in range(4) or not isfinite(u) or not isfinite(center_z):
        raise ValueError("invalid ventilation placement")
    arch.facade_box(metal,side,u,center_z,1.0,.36,.15,.07)
    for z in (center_z-.10,center_z,center_z+.10):
        arch.facade_box(stone,side,u,z,.87,.035,.08,.17)


# A small declarative API: project-specific recipes choose positions, modules and
# dimensions, while the kit owns the geometry. Only whitelisted modules execute.
MODULES = {
    "window_row": rectangular_row,
    "cornice_bands": cornice_bands,
    "vertical_rib": vertical_rib,
    "stepped_parapet": stepped_parapet,
    "entrance_portal": entrance_portal,
    "service_vent": service_vent,
}


def compose(arch, recipe):
    """Apply ordered component specifications: {"type": id, "params": {...}}."""
    if not isinstance(recipe,(list,tuple)) or len(recipe)>1024:
        raise ValueError("invalid facade recipe")
    prepared=[]
    for item in recipe:
        if not isinstance(item,dict) or set(item)!={"type","params"}:
            raise ValueError("invalid facade component descriptor")
        kind=item["type"]
        params=item["params"]
        if not isinstance(kind,str) or kind not in MODULES or not isinstance(params,dict):
            raise ValueError("unknown facade component")
        if any(not isinstance(key,str) for key in params):
            raise ValueError("invalid facade parameter name")
        method=MODULES[kind]
        try:
            signature(method).bind(arch, **params)
        except TypeError as e:
            raise ValueError("invalid facade component arguments") from e
        prepared.append((method,params))
    for method,params in prepared:
        method(arch,**params)
    return arch.groups
