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
        # Strong vertical center bay, carved plinth and projecting entry canopy.
        # Ground floor: arched portal, flanking tall shopfronts.
        ground=[]
        for u in (-8.4,-5.6,-2.8,0,2.8,5.6,8.4):
            width=2.26 if u==0 else 1.72
            ground.append((u,.68,width,2.55,.97,"WarmWindows" if u!=0 else "UnlitWindows"))
        shell_row(side,.3,4.84,ground)
        for floor in range(6):
            low=5.28+floor*3.4
            openings=[]
            for col in range(-3,4):
                u=col*2.8
                key=(floor*19+col*7+side*5)%17
                glass="UnlitWindows" if key<10 else ("CoolWindows" if key==16 else "WarmWindows")
                width=1.54 if col==0 else (1.42 if col in (-2,2) else 1.18)
                rise=.90 if floor in (0,5) and col==0 else (.74 if floor in (0,5) else .42)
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
        # Large readable features before miniature ornament: paired center piers,
        # two belt cornices, a recessed entrance and rhythmically placed balconies.
        for u in (-1.40,1.40):
            facade_box("Stone",side,u,16.9,.38,23.1,.60,.24)
            facade_box("Stone",side,u,5.55,.65,.42,.80,.24)
            facade_box("Stone",side,u,28.90,.74,.50,.92,.28)
        for u in (-1.52,1.52):
            facade_box("Stone",side,u,2.38,.50,3.8,.85,.30)
            facade_box("Stone",side,u,4.30,.78,.35,1.10,.35)
        facade_box("Stone",side,0,4.64,4.20,.32,1.65,.58)
        facade_box("Roof",side,0,4.86,3.85,.16,1.44,.52)
        # Repeated horizontal shadows at major storey divisions.
        for z in (12.08,22.28):
            facade_box("Stone",side,0,z, (W if side<2 else D)-1.0,.22,.52,.16)
        # Two shallow central balconies per face with solid plinth and dark rails.
        for z in (8.82,19.02):
            facade_box("Stone",side,0,z,2.66,.25,1.08,.40)
            facade_box("Metal",side,0,z+.70,2.50,.075,.09,.91)
            for u in (-1.15,-.58,0,.58,1.15):
                facade_box("Metal",side,u,z+.37,.065,.66,.08,.91)
        # Sculptural roof parapet and central pediment; readable against the sky.
        facade_box("Stone",side,0,29.52,8.0,.52,.63,.18)
        arch.profile_prism("Stone",side,[(-2.8,29.72),(2.8,29.72),(0,32.0)],-.34,.24)
        facade_box("Metal",side,0,30.23,.14,.95,.20,.30)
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
