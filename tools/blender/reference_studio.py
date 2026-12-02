"""Reusable offline photographic reference profile; never modifies exported GLB."""
from math import isfinite, sqrt

PROFILES = {
    "day": {"horizon": (0.50, 0.58, 0.66), "zenith": (0.18, 0.28, 0.42), "strength": 0.8},
    "night": {"horizon": (0.12, 0.17, 0.25), "zenith": (0.015, 0.028, 0.065), "strength": 0.35},
}
GLASS = {"roughness": 0.12, "metallic": 0.0, "ior": 1.5, "transmission": 1.0, "thickness_m": 0.006, "backing_depth_m": 0.28, "backing_roughness": 0.78, "emission_noise_scale_per_m": 2.0, "emission_min_factor": 0.35}
QUALITY = {"samples": 48, "seed": 19, "adaptive_threshold": 0.03, "denoise": True, "view_transform": "AgX"}

def profile(mode):
    p = PROFILES[mode]
    if not isfinite(p["strength"]) or not 0 < p["strength"] <= 1:
        raise ValueError("invalid environment strength")
    for color in (p["horizon"], p["zenith"]):
        if len(color) != 3 or not all(isfinite(x) and 0 <= x <= 1 for x in color):
            raise ValueError("invalid environment color")
    return dict(p)

def local_practical(position, target, watts, color, diameter_m):
    """Bounded single-source entrance-light candidate, in local meters and watts."""
    for vector in (position, target, color):
        if len(vector) != 3 or not all(isfinite(x) for x in vector):
            raise ValueError("invalid practical vector")
    if not all(0 <= x <= 1 for x in color) or not any(color):
        raise ValueError("invalid practical color")
    if not isfinite(watts) or not 0 < watts <= 500:
        raise ValueError("local practical power outside candidate range")
    if not isfinite(diameter_m) or not 0 < diameter_m <= 1:
        raise ValueError("local practical diameter outside candidate range")
    distance = sqrt(sum((a-b)**2 for a,b in zip(position,target)))
    if not .1 < distance <= 8:
        raise ValueError("local practical needs a nearby target")
    return {"position": tuple(position), "target": tuple(target),
            "watts": watts, "color": tuple(color), "diameter_m": diameter_m}


def apply_world(world, mode):
    """Directional environment radiance, not a screen overlay or city light bake."""
    p = profile(mode)
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    coords = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    magnitude = nodes.new("ShaderNodeMath")
    magnitude.operation = "ABSOLUTE"
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*p["horizon"], 1.0)
    ramp.color_ramp.elements[1].color = (*p["zenith"], 1.0)
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = p["strength"]
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(coords.outputs["Normal"], separate.inputs["Vector"])
    links.new(separate.outputs["Z"], magnitude.inputs[0])
    links.new(magnitude.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], background.inputs["Color"])
    links.new(background.outputs[0], output.inputs["Surface"])

def apply_glazing(materials):
    """Operate only on explicitly supplied dielectric reference materials."""
    for material in materials:
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = GLASS["roughness"]
        shader.inputs["Metallic"].default_value = GLASS["metallic"]
        shader.inputs["IOR"].default_value = GLASS["ior"]

def apply_quality(scene):
    scene.cycles.samples = QUALITY["samples"]
    scene.cycles.seed = QUALITY["seed"]
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = QUALITY["adaptive_threshold"]
    scene.cycles.use_denoising = QUALITY["denoise"]
    scene.view_settings.view_transform = QUALITY["view_transform"]



def inset_face(vertices, normal, depth_m, clearance_m):
    """Pure geometry: translate a planar outward-facing polygon into its opening."""
    if not all(isfinite(x) for x in (*normal, depth_m, clearance_m)):
        raise ValueError("nonfinite reference glazing geometry")
    if len(normal) != 3 or abs(sqrt(sum(x*x for x in normal))-1.0) > 1e-5:
        raise ValueError("glazing requires a unit outward normal")
    if not GLASS["thickness_m"] < depth_m < clearance_m:
        raise ValueError("backing must fit inside the available opening")
    if len(vertices) < 3 or any(len(v)!=3 or not all(isfinite(x) for x in v) for v in vertices):
        raise ValueError("invalid pane polygon")
    origin = vertices[0]
    if any(abs(sum((v[i]-origin[i])*normal[i] for i in range(3))) > 1e-5 for v in vertices):
        raise ValueError("nonplanar pane")
    return [tuple(v[i]-normal[i]*depth_m for i in range(3)) for v in vertices]



# R2R04: vertical interior radiance gradient on the existing diffuser.
# No extra blind geometry: the architecture recipe already partitions openings.
BACKING_LIGHT = {"bottom": 0.22, "middle": 0.60, "top": 1.0, "middle_v": 0.55}

def backing_uv(points, normal):
    """Pane-local UVs (Z-up), independent of world position and facade axis."""
    if len(points) < 3 or len(normal) != 3 or not all(isfinite(x) for x in normal):
        raise ValueError("invalid backing UV input")
    if abs(normal[2]) > 1e-5 or abs(sqrt(sum(x*x for x in normal))-1) > 1e-5:
        raise ValueError("backing must be a vertical pane")
    if any(len(p) != 3 or not all(isfinite(x) for x in p) for p in points):
        raise ValueError("invalid backing vertices")
    tangent = (-normal[1], normal[0], 0)
    us = [sum(p[i]*tangent[i] for i in range(3)) for p in points]
    vs = [p[2] for p in points]
    u0, v0 = min(us), min(vs)
    du, dv = max(us)-u0, max(vs)-v0
    if min(du, dv) <= 1e-6:
        raise ValueError("degenerate backing UV extent")
    return [((u-u0)/du, (v-v0)/dv) for u, v in zip(us, vs)]

def vary_backing(material):
    """Use the original occupancy material as an interior diffuser, not glowing glass."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bs = nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = GLASS["backing_roughness"]
    bs.inputs["Metallic"].default_value = 0.0
    if bs.inputs["Emission Strength"].default_value <= 0.0:
        return
    tint = tuple(bs.inputs["Emission Color"].default_value)
    geometry = nodes.new("ShaderNodeNewGeometry")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = GLASS["emission_noise_scale_per_m"]
    noise.inputs["Detail"].default_value = 1.5
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (GLASS["emission_min_factor"],)*3+(1.0,)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1.0,)*4
    multiply = nodes.new("ShaderNodeMixRGB")
    multiply.blend_type = "MULTIPLY"
    multiply.inputs[0].default_value = 1.0
    multiply.inputs[1].default_value = tint
    links.new(geometry.outputs["Position"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], multiply.inputs[2])
    # A ceiling-lit room is brighter towards the top than the sill.
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "ReferenceBackingUV"
    separate = nodes.new("ShaderNodeSeparateXYZ")
    vertical = nodes.new("ShaderNodeValToRGB")
    vertical.color_ramp.elements[0].color = (BACKING_LIGHT["bottom"],)*3+(1.0,)
    vertical.color_ramp.elements[1].color = (BACKING_LIGHT["top"],)*3+(1.0,)
    vertical.color_ramp.elements.new(BACKING_LIGHT["middle_v"]).color = (BACKING_LIGHT["middle"],)*3+(1.0,)
    interior = nodes.new("ShaderNodeMixRGB")
    interior.blend_type = "MULTIPLY"
    interior.inputs[0].default_value = 1.0
    links.new(uv.outputs["UV"], separate.inputs["Vector"])
    links.new(separate.outputs["Y"], vertical.inputs["Fac"])
    links.new(multiply.outputs[0], interior.inputs[1])
    links.new(vertical.outputs["Color"], interior.inputs[2])
    links.new(interior.outputs[0], bs.inputs["Emission Color"])



# R2R12: offline-only spatial interior bays, not textured emission on the window.
INTERIOR = {"core_inset_m": 0.80, "depth_m": 1.04, "wall_start_m": 0.35,
            "fixture_scale": 18.0, "wall_color": (0.36, 0.32, 0.27),
            "recessed_fixture": True, "downstand_fraction": 0.16}

def inset_core_corners(points, half_x, half_y, z_min, z_max, inset_m):
    """Guard the explicit source core box; preserve Z and every non-core vertex."""
    if len(points) != 8 or not all(isfinite(x) for x in (half_x, half_y, z_min, z_max, inset_m)):
        raise ValueError("invalid reference core")
    if not 0 < inset_m < min(half_x, half_y) or not z_min < z_max:
        raise ValueError("invalid reference core inset")
    expected = {(sx*half_x, sy*half_y, z) for sx in (-1,1) for sy in (-1,1) for z in (z_min,z_max)}
    found = set()
    result = []
    for p in points:
        if len(p) != 3 or not all(isfinite(x) for x in p):
            raise ValueError("invalid core vertex")
        near = [q for q in expected if max(abs(a-b) for a,b in zip(p,q)) < 1e-4]
        if len(near) != 1 or near[0] in found:
            raise ValueError("source core no longer matches explicit box")
        q = near[0]
        found.add(q)
        result.append((q[0] * (half_x-inset_m)/half_x,
                       q[1] * (half_y-inset_m)/half_y, p[2]))
    return result


def inset_reference_core(obj, half_x, half_y, z_min, z_max, inset_m):
    mesh = obj.data
    # The architecture recipe emits the core box first; fail rather than move other masonry.
    core_faces = [p for p in mesh.polygons if any(i < 8 for i in p.vertices)]
    if len(core_faces) != 6 or any(len(p.vertices) != 4 or any(i >= 8 for i in p.vertices) for p in core_faces):
        raise ValueError("source core topology changed")
    new = inset_core_corners([tuple(v.co) for v in mesh.vertices[:8]], half_x, half_y, z_min, z_max, inset_m)
    for vertex, point in zip(mesh.vertices[:8], new):
        vertex.co = point
    mesh.update()


def interior_bay(points, normal, wall_start_m, depth_m, clearance_m, downstand_fraction=0.0):
    """Return five matte room surfaces and a ceiling emitter behind a vertical rectangular pane."""
    if not all(isfinite(x) for x in (wall_start_m, depth_m, clearance_m)) or not 0 < wall_start_m < depth_m < clearance_m:
        raise ValueError("interior bay exceeds available cavity")
    if not isfinite(downstand_fraction) or not 0.0 <= downstand_fraction <= 0.24:
        raise ValueError("invalid interior downstand")
    uv = backing_uv(points, normal)
    if len(points) != 4 or set(uv) != {(0,0),(1,0),(1,1),(0,1)}:
        raise ValueError("interior bay needs a rectangular pane")
    # inset_face also validates planarity and outward unit normal.
    inset_face(points, normal, depth_m, clearance_m)
    by_uv = dict(zip(uv, points))
    def at(u, v, d):
        a,b,c = by_uv[(0,0)], by_uv[(1,0)], by_uv[(0,1)]
        return tuple(a[i]+u*(b[i]-a[i])+v*(c[i]-a[i])-d*normal[i] for i in range(3))
    def ring(d):
        return [at(u,v,d) for u,v in ((0,0),(1,0),(1,1),(0,1))]
    a,b = ring(wall_start_m),ring(depth_m)
    # Back, floor, ceiling, two sides. No front emission surface.
    walls = [b, [a[0],a[1],b[1],b[0]], [a[2],a[3],b[3],b[2]],
             [a[3],a[0],b[0],b[3]], [a[1],a[2],b[2],b[1]]]
    span = depth_m-wall_start_m
    if downstand_fraction:
        # A matte ceiling bulkhead blocks the view of a recessed luminaire from below.
        # Preserve its original emitting area; move the fixture deeper, not brighter.
        d0, d1 = wall_start_m + .55*span, wall_start_m + .80*span
        lip = wall_start_m + .46*span
        bottom = 1.0-downstand_fraction
        walls.append([at(u,v,lip) for u,v in ((0,bottom),(1,bottom),(1,1),(0,1))])
        walls.append([at(u,bottom,d) for u,d in ((0,wall_start_m),(1,wall_start_m),(1,lip),(0,lip))])
    else:
        d0 = wall_start_m + .15*span
        d1 = wall_start_m + .40*span
    # Just below the ceiling, facing into the room; never coplanar with the glass.
    emitter = [at(u,.97,d) for u,d in ((.22,d0),(.78,d0),(.78,d1),(.22,d1))]
    return walls, emitter


def _reference_quads(name, quads, material, collection, matrix):
    import bpy
    if not quads:
        return
    verts,faces = [],[]
    for quad in quads:
        faces.append(tuple(range(len(verts),len(verts)+len(quad))))
        verts.extend(quad)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    if mesh.validate(verbose=False):
        raise RuntimeError("invalid reference interior geometry")
    mesh.update()
    if any(p.area < 1e-8 for p in mesh.polygons):
        raise RuntimeError("degenerate reference interior surface")
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.matrix_world = matrix.copy()

def build_glazing_layers(objects, collection, clearance_m, interior=None):
    """Offline reference only, after export. Inputs are explicit pane batches.

    Keep original opening partitions and occupancy; place a nonemissive, thin
    dielectric pane in front of a recessed, softly varying opaque diffuser.
    The existing backing material references still control day/night emission.
    """
    import bpy
    objects = list(objects)
    if not objects or not GLASS["thickness_m"] < GLASS["backing_depth_m"] < clearance_m:
        raise ValueError("invalid glazing batches or clearance")
    glass = bpy.data.materials.new("Reference thin dielectric")
    glass.use_nodes = True
    apply_glazing([glass])
    bs = glass.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    bs.inputs["Transmission Weight"].default_value = GLASS["transmission"]
    counts = {}
    seen_materials = set()
    wall_mat = None
    if interior is not None:
        wall_mat = bpy.data.materials.new("Reference interior matte plaster")
        wall_mat.use_nodes = True
        wall_bs = wall_mat.node_tree.nodes["Principled BSDF"]
        wall_bs.inputs["Base Color"].default_value = (*interior["wall_color"],1.0)
        wall_bs.inputs["Roughness"].default_value = .85
    for obj in objects:
        mesh = obj.data
        if len(mesh.materials) != 1 or not mesh.polygons:
            raise ValueError("expected single-material pane batch")
        material = mesh.materials[0]
        lit = interior is not None and material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value > 0.0
        if material.name not in seen_materials:
            if not lit:
                vary_backing(material)
            seen_materials.add(material.name)
        verts, faces, uv_values = [], [], []
        room_faces, fixtures = [], []
        for face in mesh.polygons:
            points = [tuple(mesh.vertices[i].co) for i in face.vertices]
            if lit:
                walls, fixture = interior_bay(points, tuple(face.normal), interior["wall_start_m"], interior["depth_m"], clearance_m,
                                              interior["downstand_fraction"] if interior.get("recessed_fixture") else 0.0)
                room_faces.extend(walls)
                fixtures.append(fixture)
                continue
            moved = inset_face(points, tuple(face.normal), GLASS["backing_depth_m"], clearance_m)
            faces.append(tuple(range(len(verts), len(verts)+len(moved))))
            verts.extend(moved)
            uv_values.extend(backing_uv(moved, tuple(face.normal)))
        if lit:
            surfaces_per_bay = 7 if interior.get("recessed_fixture") and interior["downstand_fraction"] else 5
            if len(fixtures) != len(mesh.polygons) or len(room_faces) != surfaces_per_bay*len(fixtures):
                raise RuntimeError("reference interior coverage changed")
            _reference_quads(obj.name + "_reference_rooms", room_faces, wall_mat, collection, obj.matrix_world)
            _reference_quads(obj.name + "_reference_ceiling_lights", fixtures, material, collection, obj.matrix_world)
        if not lit:
            backing_mesh = bpy.data.meshes.new(obj.name + "_reference_backing")
            backing_mesh.from_pydata(verts, [], faces)
            if backing_mesh.validate(verbose=False):
                raise RuntimeError("invalid reference backing mesh")
            backing_mesh.update()
            if len(backing_mesh.polygons) != len(mesh.polygons):
                raise RuntimeError("reference pane coverage changed")
            uv_layer = backing_mesh.uv_layers.new(name="ReferenceBackingUV")
            for loop in backing_mesh.loops:
                uv_layer.data[loop.index].uv = uv_values[loop.vertex_index]
            backing_mesh.materials.append(material)
            backing = bpy.data.objects.new(obj.name + "_reference_backing", backing_mesh)
            collection.objects.link(backing)
            backing.matrix_world = obj.matrix_world.copy()
        mesh.materials[0] = glass
        solidify = obj.modifiers.new("Reference pane thickness", "SOLIDIFY")
        solidify.thickness = GLASS["thickness_m"]
        solidify.offset = -1.0
        counts[obj.name] = len(fixtures) if lit else len(faces)
    return counts

# R2R03: offline curated finish candidates; not catalog revisions or runtime state.
FINISHES = {
    "limestone": (
        ("base", (1.0, 1.0, 1.0), 1.0, 60),
        ("aged", (0.94, 0.88, 0.80), 1.08, 28),
        ("soiled", (0.72, 0.70, 0.67), 1.16, 12),
    ),
    "brick": (
        ("base", (1.0, 1.0, 1.0), 1.0, 60),
        ("aged", (0.94, 0.86, 0.79), 1.08, 28),
        ("soiled", (0.72, 0.68, 0.63), 1.16, 12),
    ),
}
FINISH_SEED = 23
FINISH_SPAN_LIMIT_M = 8.0


def finish_assignments(vertices, faces, family, seed=FINISH_SEED, span_limit_m=FINISH_SPAN_LIMIT_M):
    """Select one curated finish per connected source element, never per face.

    Quantized local bounding-box centers make selection independent of mesh face
    and vertex ordering. Long continuous trim stays base to preserve rhythm.
    """
    from hashlib import sha256
    if family not in FINISHES or not isinstance(seed, int):
        raise ValueError("invalid finish family or seed")
    if not isfinite(span_limit_m) or span_limit_m <= 0:
        raise ValueError("invalid finish span limit")
    if not vertices or not faces or any(len(v) != 3 or not all(isfinite(x) for x in v) for v in vertices):
        raise ValueError("invalid finish mesh")
    owners = {}
    parent = list(range(len(faces)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, face in enumerate(faces):
        if len(face) < 3 or len(set(face)) != len(face):
            raise ValueError("invalid finish face")
        for v in face:
            if not isinstance(v, int) or not 0 <= v < len(vertices):
                raise ValueError("invalid finish vertex index")
            if v in owners:
                parent[root(i)] = root(owners[v])
            else:
                owners[v] = i
    components = {}
    for i in range(len(faces)):
        components.setdefault(root(i), []).append(i)
    choices = ["base"] * len(faces)
    counts = {name: 0 for name, _, _, _ in FINISHES[family]}
    for indices in components.values():
        points = [vertices[v] for i in indices for v in faces[i]]
        lo = [min(v[a] for v in points) for a in range(3)]
        hi = [max(v[a] for v in points) for a in range(3)]
        name = "base"
        if max(b-a for a,b in zip(lo,hi)) <= span_limit_m:
            center_mm = tuple(round((a+b)*500) for a,b in zip(lo,hi))
            key = repr((family, seed, center_mm)).encode("ascii")
            pick = int.from_bytes(sha256(key).digest()[:8], "big") % 100
            for candidate, _, _, weight in FINISHES[family]:
                if pick < weight:
                    name = candidate
                    break
                pick -= weight
        counts[name] += 1
        for i in indices:
            choices[i] = name
    return choices, counts


def _finish_material(base, name, tint, roughness_factor):
    """Copy the existing PBR graph, sharing all image datablocks and normals."""
    material = base.copy()
    material.name = base.name + "_reference_" + name
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bs = nodes["Principled BSDF"]
    color, roughness = bs.inputs["Base Color"], bs.inputs["Roughness"]
    if len(color.links) != 1 or len(roughness.links) != 1:
        raise ValueError("reference finish needs existing albedo and roughness maps")
    source_color, source_roughness = color.links[0].from_socket, roughness.links[0].from_socket
    tint_node = nodes.new("ShaderNodeMixRGB")
    tint_node.blend_type = "MULTIPLY"
    tint_node.inputs[0].default_value = 1.0
    tint_node.inputs[2].default_value = (*tint, 1.0)
    links.new(source_color, tint_node.inputs[1])
    links.new(tint_node.outputs[0], color)
    factor = nodes.new("ShaderNodeMath")
    factor.operation = "MULTIPLY"
    factor.use_clamp = True
    factor.inputs[1].default_value = roughness_factor
    links.new(source_roughness, factor.inputs[0])
    links.new(factor.outputs[0], roughness)
    return material


def apply_reference_finishes(batches):
    """Explicit (mesh object, finish family) pairs, after mobile GLB export."""
    reports = {}
    for obj, family in batches:
        mesh = obj.data
        if len(mesh.materials) != 1 or not mesh.polygons or obj.name in reports:
            raise ValueError("expected unique single-material reference batch")
        vertices = [tuple(v.co) for v in mesh.vertices]
        faces = [tuple(p.vertices) for p in mesh.polygons]
        choices, counts = finish_assignments(vertices, faces, family)
        slots = {"base": 0}
        for name, tint, factor, _ in FINISHES[family]:
            if name != "base" and counts[name]:
                slots[name] = len(mesh.materials)
                mesh.materials.append(_finish_material(mesh.materials[0], name, tint, factor))
        for polygon, choice in zip(mesh.polygons, choices):
            polygon.material_index = slots[choice]
        if len(mesh.polygons) != len(choices) or sum(counts.values()) == 0:
            raise RuntimeError("reference finish coverage changed")
        reports[obj.name] = {
            "family": family, "element_counts": counts,
            "face_counts": {name: choices.count(name) for name in counts},
        }
    if not reports:
        raise ValueError("no reference finish batches")
    return {"seed": FINISH_SEED, "span_limit_m": FINISH_SPAN_LIMIT_M,
            "profiles": FINISHES, "batches": reports}


# R2R10: ground-contact soiling is a spatial reference derivative, not a catalog change.
def ground_soiling_profile(ground_z, height_m, min_factor, noise_scale):
    """Bounded world-space splash/capillary zone on explicitly supplied materials."""
    if not all(isfinite(x) for x in (ground_z, height_m, min_factor, noise_scale)):
        raise ValueError("nonfinite ground soiling parameters")
    if not 0.1 <= height_m <= 3.0 or not 0.5 <= min_factor <= 1.0 or not 0.1 <= noise_scale <= 5.0:
        raise ValueError("ground soiling outside candidate range")
    return {"ground_z": ground_z, "height_m": height_m,
            "min_factor": min_factor, "noise_scale_per_m": noise_scale}


def apply_ground_soiling(materials, ground_z, height_m, min_factor, noise_scale):
    """Multiply existing PBR color near grade; retain roughness, normals and UVs.

    Must run after GLB export and finish variants. The world-position ramp is
    continuous across masonry/stone elements; noise only modulates its strength.
    Above the splash zone the multiplier is exactly one.
    """
    p = ground_soiling_profile(ground_z, height_m, min_factor, noise_scale)
    unique = {mat.name: mat for mat in materials}
    if not unique:
        raise ValueError("no ground soiling materials")
    for mat in unique.values():
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        color = nodes["Principled BSDF"].inputs["Base Color"]
        if len(color.links) != 1:
            raise ValueError("ground soiling needs an existing PBR color source")
        source = color.links[0].from_socket
        geometry = nodes.new("ShaderNodeNewGeometry")
        split = nodes.new("ShaderNodeSeparateXYZ")
        height = nodes.new("ShaderNodeMapRange")
        height.clamp = True
        height.interpolation_type = "SMOOTHSTEP"
        height.inputs["From Min"].default_value = ground_z
        height.inputs["From Max"].default_value = ground_z + height_m
        height.inputs["To Min"].default_value = min_factor
        height.inputs["To Max"].default_value = 1.0
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 1.5
        blend = nodes.new("ShaderNodeMixRGB")
        blend.blend_type = "MULTIPLY"
        links.new(geometry.outputs["Position"], split.inputs["Vector"])
        links.new(split.outputs["Z"], height.inputs["Value"])
        links.new(geometry.outputs["Position"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], blend.inputs[0])
        links.new(source, blend.inputs[1])
        links.new(height.outputs["Result"], blend.inputs[2])
        links.new(blend.outputs[0], color)
    return {**p, "materials": sorted(unique), "offline_only": True}


# R2R14: co-registered road maps with a continuous, world-space macro repair pattern.
def road_macro_profile(tile_m, warp_m, scale_per_m, color_min, roughness_min):
    """Bounded reference-only derivative of a physically tiled road surface."""
    values = (tile_m, warp_m, scale_per_m, color_min, roughness_min)
    if not all(isfinite(x) for x in values):
        raise ValueError("nonfinite road macro profile")
    if not .5 <= tile_m <= 6 or not 0 <= warp_m <= .25 * tile_m:
        raise ValueError("road warp outside physical tile range")
    if not .05 <= scale_per_m <= .5 or warp_m * scale_per_m > .15:
        raise ValueError("road warp too steep")
    if not .5 <= color_min <= 1 or not .35 <= roughness_min <= 1:
        raise ValueError("road macro surface outside dielectric range")
    return {"tile_m": tile_m, "warp_m": warp_m, "scale_per_m": scale_per_m,
            "color_min_factor": color_min, "roughness_min_factor": roughness_min}


def apply_road_macro(material, tile_m, warp_m, scale_per_m, color_min, roughness_min):
    """Retain the original albedo/roughness/normal maps and shared UV transform.

    Low-frequency, bounded coordinate offsets dephase obvious repeating repair
    marks. A separate world-space patch mask modulates albedo and roughness
    together. No new images, mesh, wetness state or exported mobile material.
    """
    p = road_macro_profile(tile_m, warp_m, scale_per_m, color_min, roughness_min)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bs = nodes["Principled BSDF"]
    color, roughness = bs.inputs["Base Color"], bs.inputs["Roughness"]
    images = [n for n in nodes if n.type == "TEX_IMAGE"]
    if (len(images) != 3 or any(n.inputs["Vector"].is_linked for n in images)
            or len(color.links) != 1 or len(roughness.links) != 1):
        raise ValueError("road macro expects the unmodified three-map PBR adapter")
    color_source, rough_source = color.links[0].from_socket, roughness.links[0].from_socket
    uv = nodes.new("ShaderNodeTexCoord")
    geometry = nodes.new("ShaderNodeNewGeometry")
    warp_noise = nodes.new("ShaderNodeTexNoise")
    warp_noise.inputs["Scale"].default_value = scale_per_m
    warp_noise.inputs["Detail"].default_value = 0.0
    links.new(geometry.outputs["Position"], warp_noise.inputs["Vector"])
    centered = nodes.new("ShaderNodeVectorMath")
    centered.operation = "SUBTRACT"
    centered.inputs[1].default_value = (.5, .5, .5)
    links.new(warp_noise.outputs["Color"], centered.inputs[0])
    offset = nodes.new("ShaderNodeVectorMath")
    offset.operation = "MULTIPLY"
    offset.inputs[1].default_value = (2 * warp_m / tile_m, 2 * warp_m / tile_m, 0)
    links.new(centered.outputs["Vector"], offset.inputs[0])
    warped = nodes.new("ShaderNodeVectorMath")
    warped.operation = "ADD"
    links.new(uv.outputs["UV"], warped.inputs[0])
    links.new(offset.outputs["Vector"], warped.inputs[1])
    for image in images:
        links.new(warped.outputs["Vector"], image.inputs["Vector"])
    patch = nodes.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = scale_per_m * .73
    patch.inputs["Detail"].default_value = 2.0
    links.new(geometry.outputs["Position"], patch.inputs["Vector"])
    for socket, source, floor in ((color, color_source, color_min),
                                  (roughness, rough_source, roughness_min)):
        ramp = nodes.new("ShaderNodeMapRange")
        ramp.clamp = True
        ramp.interpolation_type = "SMOOTHSTEP"
        ramp.inputs["From Min"].default_value = .25
        ramp.inputs["From Max"].default_value = .75
        ramp.inputs["To Min"].default_value = floor
        ramp.inputs["To Max"].default_value = 1.0
        links.new(patch.outputs["Fac"], ramp.inputs["Value"])
        if socket == color:
            multiply = nodes.new("ShaderNodeMixRGB")
            multiply.blend_type = "MULTIPLY"
            multiply.inputs[0].default_value = 1.0
            links.new(source, multiply.inputs[1])
            links.new(ramp.outputs["Result"], multiply.inputs[2])
        else:
            multiply = nodes.new("ShaderNodeMath")
            multiply.operation = "MULTIPLY"
            links.new(source, multiply.inputs[0])
            links.new(ramp.outputs["Result"], multiply.inputs[1])
        links.new(multiply.outputs[0], socket)
    return {**p, "offline_only": True, "shared_uv": True}


def street_camera_profile(position, target, lens_mm, sensor_height_mm):
    """Bounded pedestrian camera, in local meters; independent of asset identity."""
    from math import atan, atan2, degrees
    for v in (position, target):
        if len(v) != 3 or not all(isfinite(x) for x in v):
            raise ValueError("invalid photographic camera vector")
    if not 1.4 <= position[2] <= 2.0:
        raise ValueError("expected pedestrian eye height")
    distance = sqrt(sum((target[i] - position[i]) ** 2 for i in (0, 1)))
    if not 5 <= distance <= 80:
        raise ValueError("photographic target distance out of range")
    pitch = degrees(atan2(target[2] - position[2], distance))
    if not 0 <= pitch <= 30:
        raise ValueError("excessive camera tilt")
    if not (isfinite(lens_mm) and 24 <= lens_mm <= 50 and
            isfinite(sensor_height_mm) and 24 <= sensor_height_mm <= 36):
        raise ValueError("invalid photographic optics")
    return {"position": tuple(position), "target": tuple(target),
            "lens_mm": lens_mm, "sensor_height_mm": sensor_height_mm,
            "vertical_fov_degrees": degrees(2 * atan(sensor_height_mm / (2 * lens_mm))),
            "pitch_degrees": pitch, "offline_only": True, "matched_control": False}

# R2R32: geometry-driven rain runoff, permanent offline reference material derivative.
# Coordinates are Blender Z-up metres. Nothing here is applied before GLB export.
from math import ceil, floor, isfinite, sin, pi
from hashlib import sha256

RUNOFF_PPM = 32
RUNOFF_UV = "ReferenceRunoffUV"


def runoff_side(normal):
    if len(normal) != 3 or not all(isfinite(x) for x in normal):
        raise ValueError("invalid runoff normal")
    axis = 0 if abs(normal[0]) > abs(normal[1]) else 1
    if abs(normal[axis]) < .99 or abs(normal[2]) > .01:
        return None
    return axis*2 + int(normal[axis] > 0)


def runoff_openings(panes):
    """Merge pane partitions, including transoms, but never gaps or different planes."""
    groups = {}
    for points, normal in panes:
        side = runoff_side(normal)
        if side is None or len(points) < 3 or any(len(p) != 3 or not all(isfinite(x) for x in p) for p in points):
            raise ValueError("runoff needs vertical glazing")
        axis, sign = side//2, 1 if side%2 else -1
        depth = [p[axis]*sign for p in points]
        if max(depth)-min(depth) > .001:
            raise ValueError("nonplanar runoff pane")
        us = [round(p[1-axis]*1000) for p in points]
        zs = [round(p[2]*1000) for p in points]
        rect = min(us), max(us), min(zs), max(zs)
        if rect[0] == rect[1] or rect[2] == rect[3]:
            raise ValueError("degenerate runoff pane")
        groups.setdefault((side, round(sum(depth)/len(depth)*1000)), set()).add(rect)
    result = []
    for (side, depth), rects in sorted(groups.items()):
        pending = sorted(rects)
        while pending:
            l, r, b, t = pending.pop(0)
            # Exact architectural panes form a rectangle. Merge only adjacent
            # rectangles whose matching full span preserves that rectangle.
            changed = True
            while changed:
                changed = False
                for i, (L,R,B,T) in enumerate(pending):
                    if (l == L and r == R and max(b,B) <= min(t,T)+1) or (b == B and t == T and max(l,L) <= min(r,R)+1):
                        l,r,b,t = min(l,L),max(r,R),min(b,B),max(t,T)
                        pending.pop(i); changed = True; break
            result.append((side, depth/1000, l/1000,r/1000,b/1000,t/1000))
    if not result:
        raise ValueError("no runoff openings")
    return sorted(result)


def runoff_atlas(openings, ppm=RUNOFF_PPM):
    """Linear grayscale deposition field; 2x2 side tiles with black margins.

    No baked lighting: only narrow gravity-directed mineral/dirt streaks below
    actual sill ends. Bounded max 0.40 color attenuation, no texture warping.
    """
    if not isinstance(ppm,int) or not 8 <= ppm <= 64 or not openings:
        raise ValueError("invalid runoff sampling")
    if any(side not in range(4) or not all(isfinite(x) for x in (d,l,r,b,t)) or not l < r or not b < t for side,d,l,r,b,t in openings):
        raise ValueError("invalid runoff opening")
    u0 = floor(min(x[2] for x in openings))-2
    u1 = ceil(max(x[3] for x in openings))+2
    z0 = floor(min(x[4] for x in openings))-2
    z1 = ceil(max(x[5] for x in openings))+2
    tw, th = (u1-u0)*ppm, (z1-z0)*ppm
    w,h = 2*tw,2*th
    if not 0 < w*h <= 8_000_000:
        raise ValueError("runoff atlas outside reference budget")
    pixels = bytearray(w*h)
    for side,d,l,r,b,t in openings:
        digest = sha256(repr((side,d,l,r,b,t)).encode("ascii")).digest()
        # Broad, weaker wash immediately below the sill, with irregular depth.
        # The two stronger edge streaks below carry the concentrated runoff.
        top = b-.14
        wash_depth = .18 + .16*digest[6]/255
        wash_strength = .10 + .07*digest[7]/255
        for x in range(max(1,floor((l-u0)*ppm)), min(tw-1,ceil((r-u0)*ppm))):
            u = u0+(x+.5)/ppm
            s = (u-l)/(r-l)
            if not 0 < s < 1:
                continue
            wave = .75+.25*sin(17*u+digest[8]/17)*sin(6*u+digest[9]/19)
            depth = wash_depth*wave
            for y in range(max(1,floor((top-depth-z0)*ppm)), min(th-1,ceil((top-z0)*ppm))):
                f = (top-(z0+(y+.5)/ppm))/depth
                if 0 <= f < 1:
                    idx = (y+(side//2)*th)*w+x+(side%2)*tw
                    v = round(255*wash_strength*wave*sin(pi*s)**.4*(1-f)**2)
                    pixels[idx] = max(pixels[idx],v)
        for k, u in enumerate((l,r)):
            # Asymmetric sill-end flow; not an identical band below each opening.
            length = .35 + .70*digest[3*k]/255
            width = .08 + .10*digest[3*k+1]/255
            strength = .20 + .20*digest[3*k+2]/255
            top = b-.14
            cx = u + (-.045 if k==0 else .045)
            x0,x1 = max(1,floor((cx-width-u0)*ppm)), min(tw-1,ceil((cx+width-u0)*ppm))
            y0,y1 = max(1,floor((top-length-z0)*ppm)), min(th-1,ceil((top-z0)*ppm))
            for y in range(y0,y1):
                f = (top-(z0+(y+.5)/ppm))/length
                if not 0 <= f < 1:
                    continue
                for x in range(x0,x1):
                    q = abs(u0+(x+.5)/ppm-cx)/width
                    if q >= 1:
                        continue
                    # Smooth lateral edges; finite vertical tail.
                    v = round(255*strength*(1-q*q)**2*(1-f)**2)
                    idx = (y+(side//2)*th)*w+x+(side%2)*tw
                    pixels[idx] = max(pixels[idx],v)
    return (w,h,tw,th,u0,z0,ppm),bytes(pixels)


def runoff_uv(point, side, layout):
    w,h,tw,th,u0,z0,ppm = layout
    if side is None:
        return (.5/w,.5/h)
    x = (point[1-side//2]-u0)*ppm
    y = (point[2]-z0)*ppm
    # Clamp to the black tile margin; preserve the other coordinate on long faces.
    x,y = max(.5,min(tw-.5,x)),max(.5,min(th-.5,y))
    return ((x+(side%2)*tw)/w,(y+(side//2)*th)/h)


def runoff_png(layout, pixels):
    """Deterministic lossless grayscale PNG; atlas rows use Blender bottom-up UV."""
    import struct, zlib
    w,h = layout[:2]
    if len(pixels) != w*h:
        raise ValueError("invalid runoff pixels")
    def chunk(tag, data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    raw = b"".join(b"\0"+pixels[y*w:(y+1)*w] for y in range(h-1,-1,-1))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")


def apply_sill_runoff(batches, panes, mask_path):
    """Blender-only adapter after export and finish variants; retain existing PBR."""
    import bpy
    import numpy as np
    openings = runoff_openings((([tuple(obj.data.vertices[i].co) for i in p.vertices], tuple(p.normal))
                                for obj in panes for p in obj.data.polygons))
    layout, pixels = runoff_atlas(openings)
    w,h = layout[:2]
    png = runoff_png(layout,pixels)
    mask_path.write_bytes(png)
    image = bpy.data.images.new("Reference sill runoff",width=w,height=h,alpha=True,is_data=True)
    image.colorspace_settings.name = "Non-Color"
    values = np.frombuffer(pixels,dtype=np.uint8).astype(np.float32)/255
    rgba = np.ones((w*h,4),dtype=np.float32)
    rgba[:,:3] = values[:,None]
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    materials = {}
    for obj in batches:
        mesh = obj.data
        if not mesh.uv_layers or mesh.uv_layers.get(RUNOFF_UV) is not None:
            raise ValueError("runoff expects an original material UV map")
        active_index = mesh.uv_layers.active_index
        render_name = next((layer.name for layer in mesh.uv_layers if layer.active_render), mesh.uv_layers.active.name)
        original_uv = [tuple(loop.uv) for loop in mesh.uv_layers[render_name].data]
        uv = mesh.uv_layers.new(name=RUNOFF_UV,do_init=False)
        for p in mesh.polygons:
            side = runoff_side(tuple(p.normal))
            if side is not None:
                axis,sign = side//2,1 if side%2 else -1
                depth = p.center[axis]*sign
                # Reject back faces and internal reveals, not just horizontal faces.
                if not any(s==side and -.08 <= depth-d <= 1.12 for s,d,*_ in openings):
                    side = None
            for i in p.loop_indices:
                uv.data[i].uv = runoff_uv(mesh.vertices[mesh.loops[i].vertex_index].co,side,layout)
        mesh.uv_layers.active_index = active_index
        mesh.uv_layers[render_name].active_render = True
        if [tuple(loop.uv) for loop in mesh.uv_layers[render_name].data] != original_uv:
            raise RuntimeError("reference runoff changed original material UV")
        for mat in mesh.materials:
            materials[mat.name] = mat
    controls = []
    for mat in materials.values():
        nodes,links = mat.node_tree.nodes,mat.node_tree.links
        color = nodes["Principled BSDF"].inputs["Base Color"]
        if len(color.links)!=1:
            raise ValueError("runoff requires existing PBR color")
        source = color.links[0].from_socket
        uv = nodes.new("ShaderNodeUVMap"); uv.uv_map=RUNOFF_UV
        tex = nodes.new("ShaderNodeTexImage"); tex.image=image; tex.extension="CLIP"
        links.new(uv.outputs["UV"],tex.inputs["Vector"])
        blend = nodes.new("ShaderNodeMixRGB"); blend.blend_type="MIX"
        blend.inputs[2].default_value=(.025,.021,.017,1)
        gain = nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY"
        gain.name = "ReferenceRunoffGain"; gain.inputs[1].default_value=1.0
        links.new(tex.outputs["Color"],gain.inputs[0]); links.new(gain.outputs[0],blend.inputs[0])
        links.new(source,blend.inputs[1]); links.new(blend.outputs[0],color)
        controls.append(gain)
    return {"schema":1,"offline_only":True,"openings":len(openings),"atlas_size":[w,h],"pixels_per_m":layout[-1],"mask_sha256":sha256(pixels).hexdigest(),"mask_png_sha256":sha256(png).hexdigest(),"original_material_uv_preserved":True,"materials":sorted(materials)},controls
