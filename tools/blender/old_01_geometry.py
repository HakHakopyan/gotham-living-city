"""S01 R2R27: articulated commercial facade with a recessed attic, in meters; no Blender dependency."""
from architecture import Architecture


# Fixed late-night office occupancy, by facade and floor (bottom to top).
# Each code describes one opening, not an independently randomized pane.
OFFICE_OCCUPANCY = (
    ("..wB...", "....rW.", ".sW....", ".......", "..rB...", ".....c."),
    ("...rW.", "......", ".wB...", "....c.", "..sW..", "......"),
    ("..wB..", "......", "....r.", ".wW...", "..W...", "..c..."),
    ("....wB.", "..c....", ".......", ".sW....", "...rW..", ".....wr"),
)

# Opaque approximation: varied blind heights, lower interior silhouettes and individually lit panes.
# No new materials, transparency, interior meshes or per-window runtime nodes.
PANE_STATES = {
    ".": "UnlitWindows",
    "w": ("WarmWindows", "UnlitWindows", .22),
    "r": ("UnlitWindows", "WarmWindows", .38),
    "W": ("WarmWindows", "WarmWindows", .30),
    "c": ("CoolWindows", "UnlitWindows", .25),
    # Partly lowered blinds and a lower desk/interior silhouette, not actual transparency.
    "B": ("WarmWindows", "WarmWindows", .48, .16),
    "s": ("WarmWindows", "UnlitWindows", .55, .12),
}


def glazing_faces(arch, side, left, right, bottom, top, state):
    def pane(label, l, r, b, t):
        points = [(l,b),(r,b),(r,t),(l,t)]
        arch.poly(label, [arch.face_point(side,x,-.56,z) for x,z in points], [(3,2,1,0)])
    if isinstance(state, str):
        pane(state,left,right,bottom,top)
        return
    left_label, right_label, shade = state[:3]
    lower = state[3] if len(state) == 4 else 0.0
    if len(state) not in (3, 4) or not 0 < shade < 1 or not 0 <= lower < 1-shade:
        raise ValueError("invalid glazing shade fraction")
    mid = (left+right)/2
    split = top-(top-bottom)*shade
    sill = bottom+(top-bottom)*lower
    # Exactly partition the old glazing quad; no coplanar overlap or new depth.
    pane(left_label,left,mid,sill,split)
    pane(right_label,mid,right,sill,split)
    pane("UnlitWindows",left,right,split,top)
    if lower > 0:
        pane("UnlitWindows",left,right,bottom,sill)


def rectangular_row(arch, side, low, high, openings, wall="Masonry", corner_width=.90, commercial=False, entrance_u=None):
    """Cut actual rectangular openings in a 0.9 m shell; glass faces outward."""
    half = (arch.w if side < 2 else arch.d) / 2
    # Corner blocks own the entire 0.90 m return; do not overlap their outer faces.
    if not 0 < corner_width < half:
        raise ValueError("invalid corner width")
    edge = -half + corner_width
    end = half - corner_width
    for u, bottom, width, height, glass in openings:
        left, right = u - width / 2, u + width / 2
        top = bottom + height
        if width <= .30 or height <= .30 or left < edge - 1e-8 or right > end + 1e-8 or bottom < low or top > high:
            raise ValueError("invalid or overlapping rectangular opening")
        def fill(l, r, b, t):
            if r-l > 1e-8 and t-b > 1e-8:
                arch.facade_box(wall, side, (l+r)/2, (b+t)/2, r-l, t-b, .9, -.45)
        fill(edge, left, low, high)
        fill(left, right, low, bottom)
        fill(left, right, top, high)
        # Window is behind the outer facade by 0.56 m, with a metal frame.
        entrance = commercial and u == entrance_u
        if commercial:
            commercial_glazing(arch, side, u, bottom, width, height, glass, entrance)
        else:
            glazing_faces(arch,side,left,right,bottom,top,glass)
        for x in (left+.045,right-.045):
            arch.facade_box("Metal",side,x,(bottom+top)/2,.09,height,.12,-.50)
        for z in (bottom+.045,top-.045):
            arch.facade_box("Metal",side,u,z,width-.18,.09,.12,-.50)
        if not commercial:
            arch.facade_box("Metal",side,u,(bottom+top)/2,.075,height-.18,.12,-.50)
            if height > 2.8:
                arch.facade_box("Metal",side,u,top-.55,width-.18,.09,.12,-.50)
        if bottom > low+.14:
            arch.facade_box("Stone",side,u,bottom-.065,width+.12,.13,.94,-.39)
        edge = right
    if end-edge > 1e-8:
        arch.facade_box(wall,side,(edge+end)/2,(low+high)/2,end-edge,high-low,.9,-.45)


def commercial_transom(width, height, entrance=False):
    """Clear leaf/display height and wide-bay split, in metres above sill."""
    if width < 2.0 or height < 3.0:
        raise ValueError("commercial bay too small")
    return (2.35 if entrance else 2.45), (entrance or width >= 3.5)


def commercial_glazing(arch, side, u, bottom, width, height, state, entrance=False):
    """Partition glass at the actual transom and lower meeting stile."""
    rise, split = commercial_transom(width, height, entrance)
    left, right, head = u-width/2, u+width/2, bottom+rise
    labels = (state, state) if isinstance(state, str) else state[:2]
    if split:
        glazing_faces(arch, side, left, u, bottom, head, labels[0])
        glazing_faces(arch, side, u, right, bottom, head, labels[1])
    else:
        label = next((name for name in labels if name != "UnlitWindows"), labels[0])
        glazing_faces(arch, side, left, right, bottom, head, label)
    glazing_faces(arch, side, left, right, head, bottom+height, "UnlitWindows")


def commercial_joinery(arch, side, u, bottom, width, height, entrance=False):
    """Human-scale paired doors or wide display glass with a stone stallriser."""
    rise, split = commercial_transom(width, height, entrance)
    fb = arch.facade_box
    fb("Metal", side, u, bottom+rise, width-.18, .10, .12, -.50)
    if split:
        fb("Metal", side, u, bottom+(rise+.04)/2, .075, rise-.14, .12, -.50)
    if entrance:
        for sign in (-1, 1):
            centre = u+sign*width/4
            fb("Metal", side, centre, bottom+.28, width/2-.16, .40, .075, -.39)
            fb("Metal", side, u+sign*.17, bottom+.91, .052, .33, .11, -.28)
        fb("Stone", side, u, bottom+.045, width-.18, .09, .22, -.36)
    else:
        # Continuous stone stallriser instead of two identical opaque brown leaves.
        fb("Stone", side, u, bottom+.30, width-.18, .42, .16, -.43)
        fb("Metal", side, u, bottom+.55, width-.18, .08, .11, -.41)


def restrained_piers(arch, side, columns, public=False, min_gap=0.0, pier_width=.42, stepped=False):
    """Structural rhythm; optional masonry shaft with restrained stone collars."""
    if side not in range(4) or any(b <= a for a,b in zip(columns,columns[1:])):
        raise ValueError("invalid pier layout")
    if not 0 <= min_gap or not 0 < pier_width <= 1.0:
        raise ValueError("invalid pier dimensions")
    if not public:
        return
    for left,right in zip(columns,columns[1:]):
        if right-left >= min_gap:
            u = (left+right)/2
            if not stepped:
                arch.facade_box("Masonry",side,u,15.28,pier_width,20.06,.18,.04)
                continue
            # A continuous pilaster between the base and upper cornice.
            # Stone collars and projecting shaft occupy distinct vertical intervals.
            low, high = 5.25, 25.31
            foot, head = .48, .44
            arch.facade_box("Stone",side,u,low+foot/2,pier_width+.24,foot,.42,.17)
            arch.facade_box("Masonry",side,u,(low+foot+high-head)/2,
                            pier_width,high-head-low-foot,.32,.12)
            arch.facade_box("Stone",side,u,high-head/2,pier_width+.24,head,.42,.17)


def entrance_steps(arch, side, u, width, threshold=.30):
    """Two solid risers connect the public door threshold to grade, under the canopy."""
    if side not in range(4) or width <= 0 or not .24 <= threshold <= .36:
        raise ValueError("invalid entrance stair")
    riser = threshold/2
    # Plinth projects .05 m. Adjacent solid treads do not overlap.
    arch.facade_box("Stone",side,u,threshold/2,width,threshold,.32,.21)
    arch.facade_box("Stone",side,u,riser/2,width,riser,.32,.53)


def public_office_columns(side):
    """Recipe rhythm: two outer pairs flank a three-opening centre."""
    if side == 0:
        return [-8.4,-6.0,-2.4,0,2.4,6.0,8.4]
    if side == 3:
        return [-9.3,-6.9,-2.8,0,2.8,6.9,9.3]
    raise ValueError("not a public elevation")


def public_ground_openings(side):
    """Shop bays align with the upper structural rhythm; only the main side has an entry."""
    if side == 0:
        return [(-7.3,.45,4.50,3.60,PANE_STATES["w"]),
                (-2.65,.45,2.00,3.60,"UnlitWindows"),
                (0,.30,2.65,3.80,"UnlitWindows"),
                (2.65,.45,2.00,3.60,"UnlitWindows"),
                (7.3,.45,4.50,3.60,PANE_STATES["r"])]
    if side == 3:
        return [(u,.45,width,3.50,PANE_STATES["w"] if i in (0,2) else "UnlitWindows")
                for i,(u,width) in enumerate(((-8.2,4.65),(-2.4,3.65),(2.4,3.65),(8.2,4.65)))]
    raise ValueError("not a public elevation")


def public_ground_piers(arch, side, columns, openings):
    """Carry upper pilasters to the stone base without crossing the actual glazing."""
    for left,right in zip(columns,columns[1:]):
        if right-left < 3.25:
            continue
        u = (left+right)/2
        if any(abs(u-x) < (width+1.08)/2 for x,_,width,_,_ in openings):
            raise ValueError("ground pier crosses storefront")
        arch.facade_box("Stone",side,u,.52,1.08,.44,.34,.15)
        arch.facade_box("Stone",side,u,2.54,.94,3.60,.28,.12)
        arch.facade_box("Stone",side,u,4.52,1.08,.36,.34,.15)


def public_office_opening(floor, bay):
    """Lower offices have taller glazing; the upper termination is quieter."""
    if floor not in range(6) or bay not in range(7):
        raise ValueError("invalid public office index")
    if floor < 2:
        return .43, 1.80 if bay in (0,1,5,6) else 1.75, 2.48
    if floor == 5:
        return .66, 1.55, 2.08
    return .55, 1.65, 2.24


ATTIC_SETBACK_M = 1.25
ATTIC_BASE_Z = 25.54


def recessed_attic(arch, side, columns):
    """Top storey on its own recessed envelope; usable terrace outside.

    Keep original upper opening centers, use the same seven material batches,
    and keep the roof/plant height. No front-only false silhouette.
    """
    if side not in range(4):
        raise ValueError("invalid attic side")
    rectangular_row(arch, side, ATTIC_BASE_Z, 28.46,
                    [(u,26.06,1.22,1.85,"UnlitWindows") for u in columns],
                    wall="Stone")
    length=(arch.w if side<2 else arch.d)-.90
    arch.facade_box("Stone",side,0,28.76,length,.48,.36,-.18)
    if side in (0,3):
        arch.facade_box("Stone",side,0,29.06,11.0,.28,.42,-.19)
        arch.facade_box("Stone",side,0,29.28,6.8,.16,.46,-.20)


def build_geometry(W=23.0,D=25.0,H=29.0):
    groups={}
    arch=Architecture(W,D,groups)
    box,fb=arch.box,arch.facade_box
    # Opaque core behind the continuous recessed shell, no wall across the glass.
    box("Masonry",0,0,(.30+ATTIC_BASE_Z)/2,W-1.8,D-1.8,ATTIC_BASE_Z-.30)
    # The upper core must not occupy the exposed terrace; keep the first
    # lower core box identifiable for the offline glazing cavity.
    attic=Architecture(W-2*ATTIC_SETBACK_M,D-2*ATTIC_SETBACK_M,groups)
    box("Masonry",0,0,(ATTIC_BASE_Z+28.70)/2,
        attic.w-1.8,attic.d-1.8,28.70-ATTIC_BASE_Z)
    for sx in (-1,1):
        for sy in (-1,1):
            x,y=sx*(W/2-.45),sy*(D/2-.45)
            box("Stone",x,y,2.52,.90,.90,4.44)
            box("Masonry",x,y,(4.74+ATTIC_BASE_Z)/2,.90,.90,ATTIC_BASE_Z-4.74)
            box("Stone",sx*(attic.w/2-.45),sy*(attic.d/2-.45),
                (ATTIC_BASE_Z+28.75)/2,.90,.90,28.75-ATTIC_BASE_Z)
    # The heavy base and upper cornice terminate whole facade zones.
    for z,projection,height in [( .15,.10,.30),(4.85,.50,.34),(5.15,.12,.20),(25.36,.34,.12),(25.48,.60,.12)]:
        box("Stone",0,0,z,W+projection,D+projection,height)
    box("Stone",0,0,28.57,attic.w+.14,attic.d+.14,.24)
    # The terrace edge is a low solid parapet, with no change to lower
    # windows or existing main-envelope footprint.
    for side in range(4):
        length=(W if side<2 else D)-.90
        fb("Stone",side,0,25.79,length,.50,.22,-.11)
    for side in range(4):
        if side in (0,3):
            ground=public_ground_openings(side)
            cols=public_office_columns(side)
        else:
            # Less public rear and west elevations: service opening, smaller windows.
            ground=[(-8,.30,2.45,3.10,"UnlitWindows"),(-3.2,1.2,1.45,2.10,"UnlitWindows"),(0,1.2,1.45,2.10,"UnlitWindows"),(3.2,1.2,1.45,2.10,PANE_STATES["r"]),(8,1.2,1.45,2.10,"UnlitWindows")]
            cols=[-8,-4.8,-1.6,1.6,4.8,8]
        rectangular_row(arch,side,.30,4.68,ground,"Stone",
                        commercial=side in (0,3), entrance_u=0 if side==0 else None)
        if side in (0,3):
            for u, bottom, width, height, _ in ground:
                commercial_joinery(arch,side,u,bottom,width,height,entrance=(side==0 and u==0))
            public_ground_piers(arch,side,cols,ground)
        # Mid-rise office floors: regular vertical rhythm with real spandrels.
        for floor in range(6):
            low=5.25+floor*3.34
            openings=[]
            row=OFFICE_OCCUPANCY[side][floor]
            if len(row)!=len(cols):
                raise ValueError("office occupancy does not match facade bays")
            for i,u in enumerate(cols):
                glass=PANE_STATES[row[i]]
                sill,width,height = public_office_opening(floor,i) if side in (0,3) else (.55,1.45,2.24)
                openings.append((u,low+sill,width,height,glass))
            rectangular_row(arch,side,low,low+3.34,openings)
        # A true setback on every elevation replaces the applied bronze strips.
        recessed_attic(attic,side,cols)
        # Only major breaks between grouped bays receive broad structural piers.
        restrained_piers(arch, side, cols, public=side in (0,3), min_gap=3.25, pier_width=.94, stepped=True)
 
    # Only the main street gets the oversized central portal and canopy.
    for u in (-1.48,1.48):
        fb("Stone",0,u,2.44,.30,4.30,.66,.23)
    fb("Stone",0,0,4.37,3.30,.38,.76,.30)
    fb("Metal",0,0,3.86,3.30,.14,1.55,.64)
    entrance_steps(arch,0,0,2.65)
    # Small service-side vents above the ground-floor openings.
    for side in (1,2):
        for u in (-3.2,3.2):
            fb("Metal",side,u,4.01,1.0,.36,.15,.07)
            for z in (3.91,4.01,4.11):
                fb("Stone",side,u,z,.87,.035,.08,.17)
    # Flat roof and asymmetric lift/ventilation plant, contained in the footprint.
    box("Roof",0,0,28.48,attic.w-1.0,attic.d-1.0,.20)
    box("Masonry",-3.6,4.8,29.70,5.4,5.0,2.24)
    box("Roof",-3.6,4.8,30.91,5.7,5.3,.18)
    box("Metal",3.7,5.5,29.12,2.5,1.9,1.08)
    box("Metal",3.7,5.5,29.72,2.8,2.2,.12)
    return groups
