"""S01 R2R18: articulated commercial facade with bronze spandrels, in meters; no Blender dependency."""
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


def rectangular_row(arch, side, low, high, openings, wall="Masonry", corner_width=.90):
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
        glazing_faces(arch,side,left,right,bottom,top,glass)
        for x in (left+.045,right-.045):
            arch.facade_box("Metal",side,x,(bottom+top)/2,.09,height,.12,-.50)
        for z in (bottom+.045,top-.045):
            arch.facade_box("Metal",side,u,z,width-.18,.09,.12,-.50)
        arch.facade_box("Metal",side,u,(bottom+top)/2,.075,height-.18,.12,-.50)
        if height > 2.8:
            arch.facade_box("Metal",side,u,top-.55,width-.18,.09,.12,-.50)
        if bottom > low+.14:
            arch.facade_box("Stone",side,u,bottom-.065,width+.12,.13,.94,-.39)
        edge = right
    if end-edge > 1e-8:
        arch.facade_box(wall,side,(edge+end)/2,(low+high)/2,end-edge,high-low,.9,-.45)


def commercial_joinery(arch, side, u, bottom, width, height, entrance=False):
    """Public ground floor: bronze/steel shop base and paired entrance leaves.

    Add only opaque joinery in front of recessed glazing. Keep the existing
    window groups, shell cutouts and material contract. Dimensions in meters.
    """
    if width < 2.0 or height < 3.0:
        raise ValueError("commercial bay too small")
    fb = arch.facade_box
    # Inset panels avoid the existing perimeter and centre mullion.
    for sign in (-1, 1):
        centre = u + sign * width / 4
        panel_width = width / 2 - .16
        panel_height = .48 if entrance else .62
        fb("Metal", side, centre, bottom + .12 + panel_height / 2,
           panel_width, panel_height, .075, -.39)
        # A shallow raised rail: visible metalwork, not an emissive stripe.
        fb("Metal", side, centre, bottom + .12 + panel_height + .045,
           panel_width, .09, .11, -.365)
        if entrance:
            # Pair of vertical pull handles near the meeting stile.
            fb("Metal", side, u + sign * .17, bottom + .91,
               .052, .33, .11, -.28)
        else:
            # Slender secondary mullion makes each shop display a readable bay.
            fb("Metal", side, centre, bottom + (height + .84) / 2 - .28,
               .052, height - 1.40, .10, -.43)
    if entrance:
        fb("Stone", side, u, bottom + .045, width - .18, .09, .22, -.36)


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


def public_office_opening(floor, bay):
    """Lower offices have taller glazing; the upper termination is quieter."""
    if floor not in range(6) or bay not in range(7):
        raise ValueError("invalid public office index")
    if floor < 2:
        return .43, 1.80 if bay in (0,1,5,6) else 1.75, 2.48
    if floor == 5:
        return .66, 1.55, 2.08
    return .55, 1.65, 2.24


def public_spandrels(arch, side, columns):
    """Opaque bronze cladding links the central office bays between floors.

    The masonry shell remains intact. Panels are attached to the facade,
    clear of both adjoining rectangular openings and the upper stone sill.
    The public recipe uses the central three of its seven ordered bays.
    """
    if side not in (0, 3) or len(columns) != 7 or any(
            b <= a for a, b in zip(columns, columns[1:])):
        raise ValueError("invalid public spandrel layout")
    for bay in (2, 3, 4):
        for floor in range(5):
            sill0, width0, height0 = public_office_opening(floor, bay)
            sill1, width1, _ = public_office_opening(floor + 1, bay)
            lower_top = 5.25 + floor * 3.34 + sill0 + height0
            upper_bottom = 5.25 + (floor + 1) * 3.34 + sill1
            low, high = lower_top + .08, upper_bottom - .15
            width = min(width0, width1) - .14
            if high <= low or width <= 0:
                raise ValueError("invalid inter-floor spandrel clearance")
            arch.facade_box("Metal", side, columns[bay], (low + high) / 2,
                            width, high - low, .08, .02)


def build_geometry(W=23.0,D=25.0,H=29.0):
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
    for z,projection,height in [( .15,.10,.30),(4.85,.50,.34),(5.15,.12,.20),(25.36,.34,.12),(25.48,.60,.12),(28.57,.14,.24)]:
        box("Stone",0,0,z,W+projection,D+projection,height)
    for side in range(4):
        if side==0:
            ground=[(-8,.45,2.85,3.60,PANE_STATES["w"]),(-4,.45,2.85,3.60,"UnlitWindows"),(0,.30,2.65,3.80,"UnlitWindows"),(4,.45,2.85,3.60,PANE_STATES["r"]),(8,.45,2.85,3.60,"UnlitWindows")]
            cols=public_office_columns(side)
        elif side==3:
            ground=[(u,.45,2.45,3.50,PANE_STATES["w"] if i in (0,3) else "UnlitWindows") for i,u in enumerate((-9,-5.4,-1.8,1.8,5.4,9))]
            cols=public_office_columns(side)
        else:
            # Less public rear and west elevations: service opening, smaller windows.
            ground=[(-8,.30,2.45,3.10,"UnlitWindows"),(-3.2,1.2,1.45,2.10,"UnlitWindows"),(0,1.2,1.45,2.10,"UnlitWindows"),(3.2,1.2,1.45,2.10,PANE_STATES["r"]),(8,1.2,1.45,2.10,"UnlitWindows")]
            cols=[-8,-4.8,-1.6,1.6,4.8,8]
        rectangular_row(arch,side,.30,4.68,ground,"Stone")
        if side in (0,3):
            for u, bottom, width, height, _ in ground:
                commercial_joinery(arch,side,u,bottom,width,height,entrance=(side==0 and u==0))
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
        if side in (0,3):
            public_spandrels(arch, side, cols)
        # Narrower top-floor windows, vertical termination and shallow stone caps.
        rectangular_row(arch,side,25.54,28.46,[(u,26.06,1.22,1.85,"UnlitWindows") for u in cols])
        # Only major breaks between grouped bays receive broad structural piers.
        restrained_piers(arch, side, cols, public=side in (0,3), min_gap=3.25, pier_width=.94, stepped=True)
        # Flat parapet with stepped public-side center, no spires or pitched roof.
        length=(W if side<2 else D)-.90
        fb("Stone",side,0,28.76,length,.48,.36,-.18)
        if side in (0,3):
            fb("Stone",side,0,29.06,11.0,.28,.42,-.19)
            fb("Stone",side,0,29.28,6.8,.16,.46,-.20)
    # Only the main street gets the oversized central portal and canopy.
    for u in (-1.62,1.62):
        fb("Stone",0,u,2.44,.46,4.30,.66,.23)
    fb("Stone",0,0,4.37,3.90,.38,.76,.30)
    fb("Metal",0,0,3.86,3.55,.14,1.55,.64)
    entrance_steps(arch,0,0,2.65)
    # Small service-side vents above the ground-floor openings.
    for side in (1,2):
        for u in (-3.2,3.2):
            fb("Metal",side,u,4.01,1.0,.36,.15,.07)
            for z in (3.91,4.01,4.11):
                fb("Stone",side,u,z,.87,.035,.08,.17)
    # Flat roof and asymmetric lift/ventilation plant, contained in the footprint.
    box("Roof",0,0,28.48,W-1.0,D-1.0,.20)
    box("Masonry",-3.6,4.8,29.70,5.4,5.0,2.24)
    box("Roof",-3.6,4.8,30.91,5.7,5.3,.18)
    box("Metal",3.7,5.5,29.12,2.5,1.9,1.08)
    box("Metal",3.7,5.5,29.72,2.8,2.2,.12)
    return groups
