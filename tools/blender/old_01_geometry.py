"""S01 N02: 1920s commercial masonry block, in meters; no Blender dependency."""
from architecture import Architecture
from facade_kit import (glazing_faces, rectangular_row, cornice_bands,
                        vertical_rib, stepped_parapet)
from facade_assembly import load_profiles, assemble


# Fixed late-night office occupancy, by facade and floor (bottom to top).
# Each code describes one opening, not an independently randomized pane.
OFFICE_OCCUPANCY = (
    ("..wW...", "....rW.", ".wW....", ".......", "..rW...", ".....c."),
    ("...rW.", "......", ".wW...", "....c.", "..wW..", "......"),
    ("..wW..", "......", "....r.", ".wW...", "..W...", "..c..."),
    ("....wW.", "..c....", ".......", ".wW....", "...rW..", ".....wr"),
)

# Opaque approximation: a dark upper band and individually lit panes.
# No new materials, transparency, interior meshes or per-window runtime nodes.
PANE_STATES = {
    ".": "UnlitWindows",
    "w": ("WarmWindows", "UnlitWindows", .22),
    "r": ("UnlitWindows", "WarmWindows", .38),
    "W": ("WarmWindows", "WarmWindows", .30),
    "c": ("CoolWindows", "UnlitWindows", .25),
}


def build_geometry(W=23.0,D=25.0,H=29.0, component_metadata=None):
    groups={}
    arch=Architecture(W,D,groups)
    box,fb=arch.box,arch.facade_box
    # Opaque core behind the continuous recessed shell, no wall across the glass.
    box("Masonry",0,0,(.30+28.70)/2,W-1.8,D-1.8,28.40)
    for sx in (-1,1):
        for sy in (-1,1):
            x,y=sx*(W/2-.45),sy*(D/2-.45)
            box("Stone",x,y,2.52,.90,.90,4.44)
            box("Masonry",x,y,16.75,.90,.90,24.0)
    # The heavy base and upper cornice terminate whole facade zones.
    cornice_bands(arch, [( .15,.10,.30),(4.85,.30,.34),(5.15,.12,.20),
                         (25.42,.20,.24),(28.57,.14,.24)])
    for side in range(4):
        if side==0:
            ground=[(-8,.70,2.85,3.35,PANE_STATES["w"]),(-4,.70,2.85,3.35,"UnlitWindows"),(0,.30,2.65,3.80,"UnlitWindows"),(4,.70,2.85,3.35,PANE_STATES["r"]),(8,.70,2.85,3.35,"UnlitWindows")]
            cols=[i*2.8 for i in range(-3,4)]
        elif side==3:
            ground=[(u,.75,2.45,3.20,PANE_STATES["w"] if i in (0,3) else "UnlitWindows") for i,u in enumerate((-9,-5.4,-1.8,1.8,5.4,9))]
            cols=[i*3.1 for i in range(-3,4)]
        else:
            # Less public rear and west elevations: service opening, smaller windows.
            ground=[(-8,.30,2.45,3.10,"UnlitWindows"),(-3.2,1.2,1.45,2.10,"UnlitWindows"),(0,1.2,1.45,2.10,"UnlitWindows"),(3.2,1.2,1.45,2.10,PANE_STATES["r"]),(8,1.2,1.45,2.10,"UnlitWindows")]
            cols=[-8,-4.8,-1.6,1.6,4.8,8]
        rectangular_row(arch,side,.30,4.68,ground,"Stone")
        # Mid-rise office floors: regular vertical rhythm with real spandrels.
        for floor in range(6):
            low=5.25+floor*3.34
            openings=[]
            row=OFFICE_OCCUPANCY[side][floor]
            if len(row)!=len(cols):
                raise ValueError("office occupancy does not match facade bays")
            for i,u in enumerate(cols):
                glass=PANE_STATES[row[i]]
                width=1.65 if side in (0,3) else 1.45
                openings.append((u,low+.55,width,2.24,glass))
            rectangular_row(arch,side,low,low+3.34,openings)
        # Narrower top-floor windows, vertical termination and shallow stone caps.
        rectangular_row(arch,side,25.54,28.46,[(u,26.06,1.22,1.85,"UnlitWindows") for u in cols])
        for left,right in zip(cols,cols[1:]):
            u=(left+right)/2
            vertical_rib(arch,side,u,15.28)
            fb("Stone",side,u,25.24,.57,.45,.43,.13)
        # All elevations reuse the same parapet component, not a bespoke mesh.
        stepped_parapet(arch,side,public=side in (0,3))
    # Building-specific selection and placement; reusable geometry lives in FacadeKit.
    # Building recipe selects common, versioned module profiles. The kit
    # solves named sockets and emits geometry consumed directly by Blender.
    accent_recipe = [{"id":"street_portal_01", "profile":"portal_urban_01",
                      "params":{"side":0}}]
    for side in (1,2):
        for i,u in enumerate((-3.2,3.2)):
            accent_recipe.append({
                "id":"louver_%d_%d" % (side,i),
                "profile":"louver_service_01",
                "params":{"side":side,"u":u}
            })
    assembly = assemble(arch, accent_recipe, load_profiles())
    if component_metadata is not None:
        component_metadata.update(assembly)
    # Flat roof and asymmetric lift/ventilation plant, contained in the footprint.
    box("Roof",0,0,28.48,W-1.0,D-1.0,.20)
    box("Masonry",-3.6,4.8,29.70,5.4,5.0,2.24)
    box("Roof",-3.6,4.8,30.91,5.7,5.3,.18)
    box("Metal",3.7,5.5,29.12,2.5,1.9,1.08)
    box("Metal",3.7,5.5,29.72,2.8,2.2,.12)
    return groups
