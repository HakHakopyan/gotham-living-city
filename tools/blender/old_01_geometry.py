"""S01 building recipe. Pure Python; inspect geometry before starting Blender."""
from architecture import Architecture

def build_geometry(W=23.0,D=25.0,H=29.0):
    groups={}
    arch=Architecture(W,D,groups)
    box,taper,facade_box,shell_row=arch.box,arch.taper,arch.facade_box,arch.shell_row

    # S01: a recessed masonry shell, not a solid block with stickers.
    # A 0.9 m setback core leaves room for actual window reveals.
    box("Masonry",0,0,H/2+0.3,W-1.8,D-1.8,H)

    # Corner buttresses define the silhouette; interior core and shell stay canonical.
    for sx in (-1,1):
        for sy in (-1,1):
            x,y=sx*(W/2-0.45),sy*(D/2-0.45)
            box("Stone",x,y,14.8,0.96,0.96,29.0)
            box("Stone",x,y,29.7,1.3,1.3,1.1)
            taper("Roof",x,y,30.25,1.25,1.25,0.08,0.08,3.8)
    # Horizontal bands are concentrated at floor transitions, not across window panes.
    for z,widen,height in [(0.48,.24,.35),(4.95,.36,.25),(5.19,.15,.16),(25.65,.24,.23),(29.12,.52,.32),(29.34,.25,.12)]:
        box("Stone",0,0,z,W+widen,D+widen,height)
    taper("Roof",0,0,29.34,W*.97,D*.97,W*.66,D*.66,4.35)
    box("Stone",0,0,33.78,W*.67,D*.67,.22)
    # Center pavilion and stepped copper/slate crown.
    box("Masonry",0,0,34.65,7.2,8.4,1.8)
    taper("Roof",0,0,35.55,7.6,8.8,4.1,4.6,2.7)
    taper("Roof",0,0,38.25,4.1,4.6,.18,.18,2.7)
    for side in range(4):
        # Ground floor: arched portal, flanking tall shopfronts.
        ground=[]
        for u in (-8.4,-5.6,-2.8,0,2.8,5.6,8.4):
            width=2.1 if u==0 else 1.72
            ground.append((u,.68,width,2.55,.97,"WarmWindows" if u!=0 else "UnlitWindows"))
        shell_row(side,.3,4.84,ground)
        for floor in range(6):
            low=5.28+floor*3.4
            openings=[]
            for col in range(-3,4):
                u=col*2.8
                key=(floor*19+col*7+side*5)%11
                glass="UnlitWindows" if key<5 else ("CoolWindows" if key<7 else "WarmWindows")
                width=1.48 if col in (-2,0,2) else 1.20
                rise=.82 if floor in (0,5) else .52
                openings.append((u,low+.35,width,1.55,rise,glass))
            shell_row(side,low,low+3.4,openings)
        # Attic openings and uninterrupted vertical ribs between windows.
        openings=[(col*2.8,26.05,1.15,1.35,.72,"UnlitWindows") for col in range(-3,4)]
        shell_row(side,25.68,29.12,openings)
        for u in (-9.8,-4.2,4.2,9.8):
            facade_box("Stone",side,u,16.95,.28,23.05,.43,.09)
            facade_box("Stone",side,u,28.1,.62,.65,.56,.14)
        for u in (-8.4,-5.6,-2.8,2.8,5.6,8.4):
            facade_box("Stone",side,u,4.60,1.82,.16,.28,.10)
        for u in (-9.8,-4.2,4.2,9.8):
            facade_box("Stone",side,u,2.56,.52,4.45,.42,.13)
        # Rooftop dormers are deliberately shallow, inside the footprint.
        for u in (-5.6,5.6):
            if side<2:
                y=(-1 if side==0 else 1)*D*.37
                box("Stone",u,y,31.0,1.6,1.2,2.5)
                taper("Roof",u,y,32.25,2.0,1.6,.12,1.4,1.35)
            else:
                x=(-1 if side==2 else 1)*W*.37
                box("Stone",x,u,31.0,1.2,1.6,2.5)
                taper("Roof",x,u,32.25,1.6,2.0,1.4,.12,1.35)
    return groups
