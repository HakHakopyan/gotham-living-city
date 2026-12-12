extends Node3D
# Prepared world renderer shared by capture and runtime.
const SHADER = preload("res://shaders/stylized_noir.gdshader")
const Clock = preload("res://engine/lighting/day_cycle.gd")
const AvenueRoute = preload("res://engine/camera/avenue_route.gd")
var stage: Node3D
var env: Environment
var sun: DirectionalLight3D
var camera: Camera3D
var lamps: Array[OmniLight3D] = []
var road: ShaderMaterial
var materials: Dictionary = {}
var meshes: Array[MeshInstance3D] = []
var geometry: Dictionary = {}
var entity_counts: Dictionary = {}
var factory_batches: Array[MultiMeshInstance3D] = []
var factory_emissive: Array[Dictionary] = []
var factory_mode: bool = false
var surface_pack: Dictionary = {}
var tile_materials: Array[ShaderMaterial] = []
var geography_materials: Array[ShaderMaterial] = []
var texture_cache: Dictionary = {}
var pack_dir: String = ""
var street_probes: Array[ReflectionProbe] = []
var cinema: bool = false
# Opt-in comparison only; the normal runtime keeps the existing look.
var noir_art_review: bool = false
# Candidate only; normal runtime keeps the established material path.
var surface_treatment: String = "baseline"
var presentation_profile: Dictionary = {}
var authoring_profile: Dictionary = {}
var light_field: Dictionary = {}
var sky_material: ProceduralSkyMaterial
var weather_sky: ShaderMaterial
var weather_base_sun_energy := 0.0
var weather_base_sun_color := Color.WHITE
var weather_base_ambient_energy := 0.0
var weather_last_flash := 0.0
var precipitation: Node3D
const WeatherModel = preload("res://weather-studio/addons/weather_studio/core/city_weather.gd")
var weather_model = WeatherModel.new()
var weather_live := false
var weather_material_clock := 0.0
var actor_definitions: Dictionary = {}
var dynamic_batches: Dictionary = {}
var vehicle_spots: Dictionary = {}
var actor_clock: float = 0.0
# Dynamic contact shadow is auxiliary lighting, never a replacement for prepared meshes.
var contact_rows: Array[Dictionary] = []
var contact_batch: MultiMeshInstance3D
var contact_material: ShaderMaterial
var apron_material: StandardMaterial3D
var contact_visibility: Dictionary = {}
var layout: Dictionary = {}
var length_m: float = 0.0
var current_daylight: float = 1.0
var last_probe_day: float = -1.0
var last_probe_wet: float = -1.0

func _actor_position(e: Dictionary, seconds: float) -> Vector3:
	var pos := _v(e["position"])
	var a: Dictionary = actor_definitions.get(e["parent"],{})
	if a.get("motion")=="lane":
		var bounds: Array = a["bounds_x"]
		var direction: float = 1.0 if int(e["quarter_turns"])==1 else -1.0
		pos.x=float(bounds[0])+fposmod(pos.x-float(bounds[0])+direction*seconds*float(a["speed_mps"]),float(bounds[1])-float(bounds[0]))
	return pos

func _actor_visible(a: Dictionary) -> bool:
	return a.get("weather")!="rain" or (weather_model.phase=="rain" and weather_model.state.intensity>0.0)

func _contact_transform(row: Dictionary, seconds: float) -> Transform3D:
	var e: Dictionary = row["entry"]
	var pos := _actor_position(e,seconds)
	var basis := Basis(Vector3.UP,float(e["quarter_turns"])*PI/2.0)
	pos += basis*row["center"]
	# The road is y=0 and the raised pavement is y=.12. The prepared
	# placement is anchored to its supporting surface, not the camera.
	pos.y=float(row["ground_y"])+0.006
	return Transform3D(basis.scaled_local(Vector3(row["size"].x,1.0,row["size"].y)),pos)

func _build_contact_shadows() -> void:
	if contact_rows.is_empty():
		return
	var plane := PlaneMesh.new()
	plane.size=Vector2.ONE
	var shader := Shader.new()
	shader.code="""shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;
uniform float strength = 0.60;
varying float actor_visibility;
void vertex() { actor_visibility = COLOR.a; }
void fragment() {
    vec2 p = abs(UV * 2.0 - 1.0);
    vec2 p2 = p*p;
    float r = sqrt(sqrt(dot(p2,p2)));
    ALBEDO = vec3(0.018,0.024,0.032);
    ALPHA = strength * actor_visibility * (1.0-smoothstep(0.42,1.0,r));
}"""
	contact_material=ShaderMaterial.new()
	contact_material.shader=shader
	var mm := MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.use_colors=true
	mm.mesh=plane
	mm.instance_count=contact_rows.size()
	mm.custom_aabb=AABB(Vector3(-length_m/2.0-3.0,-0.1,-12.0),Vector3(length_m+6.0,1.0,24.0))
	contact_batch=MultiMeshInstance3D.new()
	contact_batch.name="actor_contact_shadows"
	contact_batch.multimesh=mm
	contact_batch.material_override=contact_material
	contact_batch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stage.add_child(contact_batch)
	_update_contact_shadows(0.0)

func _update_contact_shadows(seconds: float) -> void:
	if contact_batch==null:
		return
	for i: int in range(contact_rows.size()):
		var row: Dictionary = contact_rows[i]
		var entry: Dictionary = row["entry"]
		var actor: Dictionary = actor_definitions[entry["parent"]]
		var visible := _actor_visible(actor)
		if not contact_visibility.has(i) or actor.get("motion")=="lane":
			contact_batch.multimesh.set_instance_transform(i,_contact_transform(row,seconds))
		if not contact_visibility.has(i) or contact_visibility[i]!=visible:
			contact_batch.multimesh.set_instance_color(i,Color(1.0,1.0,1.0,1.0 if visible else 0.0))
			contact_visibility[i]=visible

func _advance_actors(seconds: float) -> void:
	actor_clock=seconds
	for batch: MultiMeshInstance3D in dynamic_batches:
		var rows: Array = dynamic_batches[batch]
		var show_batch: bool = true
		for i: int in range(rows.size()):
			var e: Dictionary = rows[i]
			var a: Dictionary = actor_definitions.get(e["parent"],{})
			var pos := _actor_position(e,seconds)
			var basis := Basis(Vector3.UP,float(e["quarter_turns"])*PI/2.0)
			if a.get("motion")=="lane":
				batch.multimesh.set_instance_transform(i,Transform3D(basis,pos))
			if a.get("weather")=="rain":
				show_batch=_actor_visible(a)
			if vehicle_spots.has(e["parent"]):
				var spot: SpotLight3D = vehicle_spots[e["parent"]]
				spot.position=pos+basis*Vector3(0,0.94,1.9)
				spot.look_at(spot.position+basis*Vector3(0,-0.17,8),Vector3.UP)
				spot.light_energy=(1.0-current_daylight)*1.6
		batch.visible=show_batch
	_update_contact_shadows(seconds)

func _actor_snapshot() -> Dictionary:
	var data: Dictionary = {}
	for batch: MultiMeshInstance3D in dynamic_batches:
		for e: Dictionary in dynamic_batches[batch]:
			data[e["parent"]]=str(_actor_position(e,actor_clock))
	return data


func _artifact_path(path: String) -> String:
	return path if FileAccess.file_exists(path) else path+".bin"

func _image_from_bytes(path: String) -> Image:
	var image := Image.new()
	if image.load_png_from_buffer(FileAccess.get_file_as_bytes(path))!=OK:
		return null
	return image

func _field_texture(base: String, key: String) -> Texture2D:
	var entry: Dictionary = light_field["files"][key]
	var path: String = _artifact_path(base+"/"+entry["file"])
	if FileAccess.get_sha256(path)!=entry["sha256"]:
		return null
	var image := _image_from_bytes(path)
	if image==null or image.is_empty():
		return null
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)

func _bind_light_field(base: String, layout_path: String, pavement: ShaderMaterial) -> bool:
	var path: String = base+"/light-field.json"
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not raw is Dictionary or raw.get("schema")!=1 or raw.get("layout_sha256")!=FileAccess.get_sha256(layout_path):
		return false
	light_field=raw
	for key: String in ["light_north","light_south","wet_mask"]:
		var tex := _field_texture(base,key)
		if tex==null:
			return false
		for m: ShaderMaterial in [road,pavement]:
			m.set_shader_parameter(key,tex)
	for m: ShaderMaterial in [road,pavement]:
		m.set_shader_parameter("use_light_field",true)
		m.set_shader_parameter("field_half_length",float(light_field["half_length_m"]))
		m.set_shader_parameter("field_plane_z",float(light_field["plane_z_m"]))
		m.set_shader_parameter("field_height",float(light_field["height_m"]))
	return true


func _pack_texture(record: Dictionary) -> Texture2D:
	var name: String = record["file"]
	if texture_cache.has(name):
		return texture_cache[name]
	var path: String = _artifact_path(pack_dir+"/"+name)
	if FileAccess.get_sha256(path)!=record["sha256"]:
		return null
	var image := _image_from_bytes(path)
	if image==null or image.is_empty():
		return null
	image.generate_mipmaps()
	var tex := ImageTexture.create_from_image(image)
	texture_cache[name]=tex
	return tex

func _apply_tile(m: ShaderMaterial, kind: String) -> bool:
	if surface_pack.is_empty():
		return true
	var item: Dictionary = surface_pack["tiles"][kind]
	for key: String in ["albedo","normal","orm"]:
		var tex := _pack_texture(item["maps"][key])
		if tex==null:
			return false
		m.set_shader_parameter("tile_"+key,tex)
	m.set_shader_parameter("tile_size_m",Vector2(float(item["size_m"][0]),float(item["size_m"][1])))
	m.set_shader_parameter("use_surface_pack",true)
	m.set_shader_parameter("noir_art_review",noir_art_review)
	tile_materials.append(m)
	return true


func _fail(msg: String) -> void:
	push_error("Prepared street: "+msg)

func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]),float(a[1]),float(a[2]))

func _presentation_enabled() -> bool:
	return surface_treatment in ["profile_material", "profile_lighting", "profile_full"]

func _presentation_light_enabled() -> bool:
	return surface_treatment in ["profile_lighting", "profile_full"]

func _load_packaged_presentation(base: String, entry: Variant) -> bool:
	if not entry is Dictionary:
		return false
	var author_path := base + "/art-direction.json"
	var profile_path := base + "/street-presentation.json"
	var author_sha := FileAccess.get_sha256(author_path)
	var profile_sha := FileAccess.get_sha256(profile_path)
	if author_sha.length()!=64 or profile_sha.length()!=64 or author_sha!=entry.get("authoring_sha256") or profile_sha!=entry.get("profile_sha256"):
		return false
	var author: Variant = JSON.parse_string(FileAccess.get_file_as_string(author_path))
	var profile: Variant = JSON.parse_string(FileAccess.get_file_as_string(profile_path))
	if not author is Dictionary or not profile is Dictionary or author.get("schema")!=1 or author.get("view_independent")!=true or profile.get("schema")!=1 or profile.get("art_profile_sha256")!=author_sha:
		return false
	var material: Variant = author.get("material")
	var authored_road: Variant = author.get("road")
	var authored_palette: Variant = material.get("palette") if material is Dictionary else null
	var policy: Variant = profile.get("material")
	var illumination: Variant = profile.get("light")
	var wet_response: Variant = profile.get("wet")
	if not _presentation_fields(authored_palette, ["stone","stone_base","metal"], []) or not _presentation_fields(material, [], ["palette_mix"]) or not _presentation_fields(authored_road, ["color"], []):
		return false
	if not _presentation_fields(policy, ["masonry_warm","masonry_cool","ground_cool"], ["prepared_mix","mass_strength","mass_size_m","normal_scale","specular_scale"]):
		return false
	if not _presentation_fields(illumination, ["shadow","half_tone","night_ambient","day_ambient","night_horizon","day_horizon","dusk_horizon","night_sky","day_sky","dusk_sky"], ["night_fill","day_fill","night_fog_density","day_fog_density","practical_energy_scale","emission_scale"]):
		return false
	for field: String in ["night_fog_color", "day_fog_color", "dusk_fog_color"]:
		if illumination.has(field) and not _presentation_fields(illumination, [field], []):
			return false
	if illumination.has("practical_attenuation") and not _presentation_fields(illumination, [], ["practical_attenuation"]):
		return false
	if not _presentation_fields(wet_response, [], ["patch_size_m","peak","gap","specular_scale","roughness"]):
		return false
	surface_treatment="profile_full"
	presentation_profile=profile
	authoring_profile=author
	return true

func _presentation_fields(data: Variant, colors: Array, numbers: Array) -> bool:
	if not data is Dictionary:
		return false
	for field: String in colors:
		var color: Variant = data.get(field)
		if not color is String or not Color.html_is_valid(color):
			return false
	for field: String in numbers:
		if not _geography_number(data.get(field)) or float(data[field]) < 0.0:
			return false
	return true

func _bind_presentation(m: ShaderMaterial, kind: int, prepared: bool = false) -> void:
	if not _presentation_enabled():
		return
	var policy: Dictionary = presentation_profile["material"]
	var author: Dictionary = authoring_profile["material"]
	var palette: Dictionary = author["palette"]
	var warm := Color(palette["stone"])
	var cool := Color(palette["stone_base"])
	if kind == 1:
		warm=Color(policy["masonry_warm"])
		cool=Color(policy["masonry_cool"])
	elif kind == 2:
		warm=Color(palette["metal"])
		cool=Color(palette["stone_base"])
	elif kind == 4 or kind == 5:
		warm=Color(authoring_profile["road"]["color"])
		cool=Color(policy["ground_cool"])
	if prepared:
		# Prepared atlases are mixed semantic surfaces. Do not assign a wall
		# palette at full strength to coats, cars, doors or other details.
		warm=Color(policy["masonry_warm"])
		cool=Color(palette["stone_base"])
	m.set_shader_parameter("presentation_material",true)
	m.set_shader_parameter("presentation_lighting",_presentation_light_enabled())
	m.set_shader_parameter("presentation_wet",surface_treatment=="profile_full")
	m.set_shader_parameter("pigment_warm",warm)
	m.set_shader_parameter("pigment_cool",cool)
	m.set_shader_parameter("pigment_mix",float(policy["prepared_mix"]) if prepared else float(author["palette_mix"]))
	m.set_shader_parameter("pigment_mass_strength",float(policy["mass_strength"]))
	m.set_shader_parameter("pigment_mass_size_m",float(policy["mass_size_m"]))
	m.set_shader_parameter("presentation_normal_scale",float(policy["normal_scale"]))
	m.set_shader_parameter("presentation_specular_scale",float(policy["specular_scale"]))
	var light: Dictionary = presentation_profile["light"]
	m.set_shader_parameter("presentation_shadow",Color(light["shadow"]))
	m.set_shader_parameter("presentation_half_tone",Color(light["half_tone"]))
	var wet: Dictionary = presentation_profile["wet"]
	m.set_shader_parameter("wet_patch_size_m",float(wet["patch_size_m"]))
	m.set_shader_parameter("wet_peak",float(wet["peak"]))
	m.set_shader_parameter("wet_gap",float(wet["gap"]))
	m.set_shader_parameter("wet_specular_scale",float(wet["specular_scale"]))
	m.set_shader_parameter("wet_roughness",float(wet["roughness"]))

func _mat(c: Color, kind: int, rough: float, metal: float = 0.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("illustrated_tones",surface_treatment in ["tones", "tones_wet"])
	m.set_shader_parameter("illustrated_wet",surface_treatment=="tones_wet")
	_bind_presentation(m,kind)
	m.set_shader_parameter("base_tint",c)
	m.set_shader_parameter("surface_kind",kind)
	m.set_shader_parameter("roughness_value",rough)
	m.set_shader_parameter("metal_value",metal)
	return m

func _box(p: Vector3, size: Vector3, mat: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = mat
	stage.add_child(n)
	n.position = p
	meshes.append(n)

func _segments_intersect(a: Vector2, b: Vector2, c: Vector2, d: Vector2) -> bool:
	var ab_c := (b-a).cross(c-a)
	var ab_d := (b-a).cross(d-a)
	var cd_a := (d-c).cross(a-c)
	var cd_b := (d-c).cross(b-c)
	if ab_c * ab_d < 0.0 and cd_a * cd_b < 0.0:
		return true
	for item: Array in [[a,b,c,ab_c], [a,b,d,ab_d], [c,d,a,cd_a], [c,d,b,cd_b]]:
		var p: Vector2 = item[2]
		var x: Vector2 = item[0]
		var y: Vector2 = item[1]
		if absf(item[3]) < 0.00000001 and p.x >= minf(x.x,y.x) and p.x <= maxf(x.x,y.x) and p.y >= minf(x.y,y.y) and p.y <= maxf(x.y,y.y):
			return true
	return false

func _geography_number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and absf(float(value)) <= 100000.0

func _valid_walk_route(value: Variant) -> bool:
	if not value is Dictionary or not value.get("points") is Array:
		return false
	var points: Array = value["points"]
	if points.size() < 2 or points.size() > 1024:
		return false
	for key: String in ["speed_mps", "look_ahead_m"]:
		if not _geography_number(value.get(key)) or float(value[key]) <= 0.0:
			return false
	for i: int in points.size():
		var point: Variant = points[i]
		if not point is Array or point.size() != 3 or not point.all(_geography_number):
			return false
		if i > 0:
			var a := _v(points[i-1])
			var b := _v(point)
			if Vector2(a.x, a.z).distance_squared_to(Vector2(b.x, b.z)) < 1e-8:
				return false
	return true

func _walk_position(points: Array, distance: float) -> Vector3:
	var remaining := maxf(distance, 0.0)
	for i: int in range(1, points.size()):
		var a := _v(points[i-1])
		var b := _v(points[i])
		var segment := a.distance_to(b)
		if remaining < segment:
			return a.lerp(b, remaining / segment)
		remaining -= segment
	return _v(points.back())

func walk_route_length_m() -> float:
	var points: Array = layout["walk_route"]["points"]
	var total := 0.0
	for i: int in range(1, points.size()):
		total += _v(points[i-1]).distance_to(_v(points[i]))
	return total

func set_walk_route(distance_m: float) -> void:
	var route: Dictionary = layout["walk_route"]
	var points: Array = route["points"]
	var position := _walk_position(points, distance_m)
	var target := _walk_position(points, distance_m + float(route["look_ahead_m"]))
	if Vector2(position.x, position.z).distance_squared_to(Vector2(target.x, target.z)) < 1e-8:
		# At the endpoint or where a loop returns to the same horizontal position,
		# retain a valid horizontal viewing direction from the local segment.
		var previous := _walk_position(points, maxf(0.0, minf(distance_m, walk_route_length_m()) - 0.01))
		var direction := position - previous
		if Vector2(direction.x, direction.z).length_squared() < 1e-8:
			direction = _v(points[1]) - _v(points[0])
		target = position + direction
	camera.position = position
	camera.look_at(target, Vector3.UP)

func _valid_geography_views(views: Variant) -> bool:
	if not views is Array or views.is_empty() or views.size() > 64:
		return false
	var allowed_id := RegEx.create_from_string("^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
	var ids: Dictionary = {}
	for view: Variant in views:
		if not view is Dictionary or view.has("route_distance_m") or not view.get("id") is String or not allowed_id.search(view["id"]) or ids.has(view["id"]):
			return false
		ids[view["id"]] = true
		for key: String in ["position", "target"]:
			var point: Variant = view.get(key)
			if not point is Array or point.size() != 3 or not point.all(_geography_number):
				return false
		var fov: Variant = view.get("fov")
		if not _geography_number(fov) or float(fov) < 1.0 or float(fov) > 179.0:
			return false
		var position := _v(view["position"])
		var target := _v(view["target"])
		if Vector2(position.x,position.z).distance_squared_to(Vector2(target.x,target.z)) < 1e-8:
			return false
	return true

# Validate all geography before constructing any scene content. A repeated closing
# vertex, self-intersection or degenerate edge is not a valid polygon.
func _geography_triangles(value: Variant, style: Dictionary) -> Variant:
	if not value is Dictionary or value.get("schema") != 1 or not value.get("surfaces") is Array or value["surfaces"].is_empty() or value["surfaces"].size() > 512:
		return null
	var result: Array = []
	var ids: Dictionary = {}
	for surface: Variant in value["surfaces"]:
		if not surface is Dictionary or not surface.get("id") is String or surface["id"].is_empty() or surface["id"].length() > 128 or ids.has(surface["id"]):
			return null
		ids[surface["id"]] = true
		var slot: Variant = surface.get("material")
		if not slot is String or slot.is_empty() or slot.length() > 128 or (not slot in ["road", "pavement", "curb"] and not style.get("materials", {}).has(slot)):
			return null
		var elevation: Variant = surface.get("elevation_m")
		if not _geography_number(elevation):
			return null
		var input: Variant = surface.get("points")
		if not input is Array or input.size() < 3 or input.size() > 128:
			return null
		var points := PackedVector2Array()
		for point: Variant in input:
			if not point is Array or point.size() != 2 or not point.all(_geography_number):
				return null
			points.append(Vector2(float(point[0]), float(point[1])))
		for i: int in points.size():
			var a := points[i]
			var b := points[(i+1)%points.size()]
			if a.distance_squared_to(b) < 0.00000001:
				return null
			for j: int in range(i+1, points.size()):
				if j == i+1 or (i == 0 and j == points.size()-1):
					continue
				if _segments_intersect(a, b, points[j], points[(j+1)%points.size()]):
					return null
		var triangles := Geometry2D.triangulate_polygon(points)
		if triangles.size() != (points.size()-2)*3:
			return null
		result.append({"id": surface["id"], "material": slot, "elevation": float(elevation), "points": points, "triangles": triangles})
	return result

func _build_geography(rows: Array, surface_materials: Dictionary) -> void:
	for row: Dictionary in rows:
		var points: PackedVector2Array = row["points"]
		var triangles: PackedInt32Array = row["triangles"]
		var vertices := PackedVector3Array()
		var normals := PackedVector3Array()
		var uvs := PackedVector2Array()
		var tangents := PackedFloat32Array()
		for p: Vector2 in points:
			vertices.append(Vector3(p.x, row["elevation"], p.y))
			normals.append(Vector3.UP)
			uvs.append(p)
			tangents.append_array(PackedFloat32Array([1.0, 0.0, 0.0, -1.0]))
		# Godot uses clockwise front faces; normals remain explicitly +Y.
		for i: int in range(0, triangles.size(), 3):
			var a: Vector3 = vertices[triangles[i]]
			var b: Vector3 = vertices[triangles[i+1]]
			var c: Vector3 = vertices[triangles[i+2]]
			if (b-a).cross(c-a).y > 0.0:
				var swap := triangles[i+1]
				triangles[i+1] = triangles[i+2]
				triangles[i+2] = swap
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TANGENT] = tangents
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_INDEX] = triangles
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var node := MeshInstance3D.new()
		node.name = StringName(row["id"])
		node.mesh = mesh
		node.material_override = surface_materials[row["material"]]
		if not geography_materials.has(node.material_override):
			geography_materials.append(node.material_override)
		stage.add_child(node)
		meshes.append(node)

func _build_legacy_straight_layout(length: float, width: float, sidewalk: float, pavement: Material, curb: Material, paint: Material) -> void:
	# Keep the original paved parcel intact; a non-navigable matte underlay
	# removes the floating platform beyond it. No extrapolated city or roads.
	_box(Vector3(0,-0.27,0),Vector3(length+8,0.30,116),pavement)
	if cinema:
		apron_material=StandardMaterial3D.new()
		apron_material.albedo_color=Color("#606A70")
		apron_material.roughness=0.98
		_box(Vector3(0,-0.34,0),Vector3(740,0.30,740),apron_material)
	for side: float in [-1.0,1.0]:
		_box(Vector3(0,-0.02,side*(width/2+sidewalk+24.0)),Vector3(length+8,0.28,48.0),pavement)
	_box(Vector3(0,-0.15,0),Vector3(length,0.30,width),road)
	for sign_value: float in [-1.0,1.0]:
		_box(Vector3(0,0.06,sign_value*(width/2+sidewalk/2)),Vector3(length,0.12,sidewalk),pavement)
		_box(Vector3(0,0.07,sign_value*(width/2+0.08)),Vector3(length,0.14,0.16),curb)
	if surface_pack.is_empty():
		for i: int in range(-14,15):
			_box(Vector3(i*5,0.008,0),Vector3(2.5,0.016,0.10),paint)

func _bind(n: Node) -> bool:
	if n is MeshInstance3D:
		var mesh_node := n as MeshInstance3D
		for i: int in range(mesh_node.mesh.get_surface_count()):
			var mat := mesh_node.mesh.surface_get_material(i)
			if mat == null or not materials.has(mat.resource_name):
				return false
			mesh_node.set_surface_override_material(i,materials[mat.resource_name])
		meshes.append(mesh_node)
	for child: Node in n.get_children():
		if not _bind(child):
			return false
	return true

func _signature() -> String:
	var data: Array = []
	if layout.has("geography"):
		data.append(layout["geography"])
	for n: MeshInstance3D in meshes:
		data.append([str(n.get_path()),str(n.global_transform),str(n.get_aabb())])
	for batch: MultiMeshInstance3D in factory_batches:
		var instances: Array = []
		for i: int in range(batch.multimesh.instance_count):
			if dynamic_batches.has(batch):
				var actor_row: Dictionary = dynamic_batches[batch][i]
				instances.append([actor_row["parent"],actor_row["position"],actor_row["quarter_turns"]])
			else:
				instances.append(str(batch.multimesh.get_instance_transform(i)))
		data.append([str(batch.get_path()),str(batch.global_transform),str(batch.multimesh.mesh.get_aabb()),instances])
	return JSON.stringify(data).sha256_text()

func _conditions(hour: float) -> void:
	var day := Clock.daylight(hour)
	current_daylight=day
	if contact_material!=null:
		contact_material.set_shader_parameter("strength",lerpf(0.70,0.58,day))
	var twilight := Clock.twilight(hour)
	env.background_color = Color("#22383D").lerp(Color("#9BA9BA"),day).lerp(Color("#625C79"),twilight*0.35)
	env.ambient_light_color = Color("#8296AE").lerp(Color("#A9B6C7"),day)
	env.ambient_light_energy = lerpf(0.31,0.43,day)
	env.fog_light_color = env.background_color
	env.fog_density = lerpf(0.008,0.0025,day)
	sun.light_energy = lerpf(0.12,0.52,day)
	sun.light_color = Color("#96ABC9").lerp(Color("#F2E0C8"),day)
	for lamp: OmniLight3D in lamps:
		lamp.light_energy = (1.0-day)*4.0*float(lamp.get_meta("energy_scale",1.0))
	for slot: String in materials:
		var m: ShaderMaterial = materials[slot]
		m.set_shader_parameter("emission_value",(1.0-day)*(1.2 if slot=="warm_windows" else (0.32 if slot=="cool_windows" else 0.0)))
	for entry: Dictionary in factory_emissive:
		var material: ShaderMaterial = entry["material"]
		material.set_shader_parameter("emission_value",(1.0-day)*float(entry["strength"]))
	_apply_surface_weather()
	if cinema:
		env.ambient_light_energy=lerpf(0.25,0.34,day)
		env.fog_density=lerpf(0.0062+weather_model.fog_strength*0.002,0.0025,day)
		env.fog_light_color=Color("#354D58").lerp(Color("#ABB6C2"),day).lerp(Color("#8E737D"),twilight*0.50)
		sun.light_energy=lerpf(0.055,0.62,day)
		sky_material.sky_top_color=Color("#101D27").lerp(Color("#607EA2"),day).lerp(Color("#4D465F"),twilight*0.55)
		sky_material.sky_horizon_color=Color("#354D58").lerp(Color("#ABB6C2"),day).lerp(Color("#8E737D"),twilight*0.50)
		sky_material.ground_horizon_color=sky_material.sky_horizon_color
		if apron_material!=null:
			apron_material.albedo_color=Color("#303B42").lerp(Color("#606A70"),day)
		sky_material.ground_bottom_color=Color("#131B26").lerp(Color("#626A70"),day)
		for lamp: OmniLight3D in lamps:
			lamp.light_energy *= 1.16
		for entry: Dictionary in factory_emissive:
			var material: ShaderMaterial = entry["material"]
			material.set_shader_parameter("emission_value",(1.0-day)*float(entry["strength"])*2.8)
		sun.light_energy *= lerpf(1.0,0.65,weather_model.cloud_cover)
		if _presentation_light_enabled():
			var p: Dictionary = presentation_profile["light"]
			# Spatial illumination and depth, not a viewport color filter.
			var horizon := Color(p["night_horizon"]).lerp(Color(p["day_horizon"]),day).lerp(Color(p["dusk_horizon"]),twilight)
			var top := Color(p["night_sky"]).lerp(Color(p["day_sky"]),day).lerp(Color(p["dusk_sky"]),twilight)
			env.ambient_light_color=Color(p["night_ambient"]).lerp(Color(p["day_ambient"]),day)
			env.ambient_light_energy=lerpf(float(p["night_fill"]),float(p["day_fill"]),day)
			# Separate sky pigment from volume scattering; legacy profiles keep their original response.
			env.fog_light_color=Color(p.get("night_fog_color",p["night_horizon"])).lerp(Color(p.get("day_fog_color",p["day_horizon"])),day).lerp(Color(p.get("dusk_fog_color",p["dusk_horizon"])),twilight)
			env.fog_density=lerpf(float(p["night_fog_density"])+weather_model.fog_strength*0.002,float(p["day_fog_density"]),day)
			sky_material.sky_top_color=top
			sky_material.sky_horizon_color=horizon
			if layout.has("presentation"):
				for material: ShaderMaterial in geography_materials:
					material.set_shader_parameter("glass_sky",horizon)
			sky_material.ground_horizon_color=horizon
			for lamp: OmniLight3D in lamps:
				lamp.light_energy *= float(p["practical_energy_scale"])
				lamp.omni_attenuation = float(p.get("practical_attenuation",1.0))
			for entry: Dictionary in factory_emissive:
				var glow: ShaderMaterial = entry["material"]
				glow.set_shader_parameter("emission_value",(1.0-day)*float(entry["strength"])*2.8*float(p["emission_scale"]))
		if noir_art_review:
			var night := 1.0-day
			var neutral_haze := Color("#48555D")
			env.adjustment_enabled = true
			env.adjustment_saturation=lerpf(1.0,0.86,night)
			env.adjustment_contrast=lerpf(1.0,1.08,night)
			env.ambient_light_color=env.ambient_light_color.lerp(Color("#A1A7B0"),night*0.68)
			env.ambient_light_energy *= lerpf(1.0,0.73,night)
			env.fog_light_color=env.fog_light_color.lerp(neutral_haze,night*0.82)
			env.fog_density *= lerpf(1.0,0.74,night)
			sky_material.sky_top_color=sky_material.sky_top_color.lerp(Color("#222B34"),night*0.75)
			sky_material.sky_horizon_color=sky_material.sky_horizon_color.lerp(neutral_haze,night*0.82)
			sky_material.ground_horizon_color=sky_material.sky_horizon_color
			for lamp: OmniLight3D in lamps:
				lamp.light_energy *= lerpf(1.0,0.86,night)
			for entry: Dictionary in factory_emissive:
				var glow: ShaderMaterial = entry["material"]
				glow.set_shader_parameter("emission_value",night*float(entry["strength"])*2.1)

	_apply_atmosphere()

# Opt-in atmosphere uses world-space depth and the existing directional light.
# The four established presets keep their original shader and lighting response.
func _apply_atmosphere() -> void:
	var a: Dictionary = weather_model.atmosphere
	if not a.is_empty():
		env.fog_density=lerpf(env.fog_density,maxf(env.fog_density,float(a["fog_density_max"])),weather_model.fog_strength)
	if cinema and env.sky!=null:
		if a.get("cloud_layer",false):
			if weather_sky==null:
				weather_sky=ShaderMaterial.new()
				weather_sky.shader=preload("res://weather-studio/addons/weather_studio/shaders/atmosphere_sky.gdshader")
			weather_sky.set_shader_parameter("horizon",sky_material.sky_horizon_color)
			weather_sky.set_shader_parameter("zenith",sky_material.sky_top_color)
			weather_sky.set_shader_parameter("ground",sky_material.ground_bottom_color)
			weather_sky.set_shader_parameter("coverage",weather_model.cloud_cover)
			weather_sky.set_shader_parameter("daylight",current_daylight)
			if env.sky.sky_material!=weather_sky:
				env.sky.sky_material=weather_sky
		elif env.sky.sky_material!=sky_material:
			env.sky.sky_material=sky_material
	weather_base_sun_energy=sun.light_energy
	weather_base_sun_color=sun.light_color
	weather_base_ambient_energy=env.ambient_light_energy
	weather_last_flash=0.0
	_apply_weather_flash()

func _apply_weather_flash() -> void:
	var flash: float = weather_model.flash_energy()
	if flash==weather_last_flash:
		return
	weather_last_flash=flash
	sun.light_energy=weather_base_sun_energy+flash
	sun.light_color=weather_base_sun_color.lerp(Color("#CADBFF"),clampf(flash,0.0,1.0))
	env.ambient_light_energy=weather_base_ambient_energy+flash*0.18

func _apply_surface_weather() -> void:
	var wet: float = weather_model.wetness()
	road.set_shader_parameter("wetness",wet)
	for material: ShaderMaterial in geography_materials:
		material.set_shader_parameter("wetness",wet)
	if absf(current_daylight-last_probe_day)>0.1 or absf(wet-last_probe_wet)>0.1:
		for probe: ReflectionProbe in street_probes:
			probe.visible=wet>0.0
			probe.update_mode=ReflectionProbe.UPDATE_ONCE
		last_probe_day=current_daylight
		last_probe_wet=wet
	for tile: ShaderMaterial in tile_materials:
		tile.set_shader_parameter("wetness",wet)
		if cinema:
			tile.set_shader_parameter("field_night",1.0-current_daylight)
			tile.set_shader_parameter("snow_cover",weather_model.snow_cover())


func _add_light(pos: Vector3, energy_scale: float = 1.0) -> void:
	var lamp := OmniLight3D.new()
	lamp.position=pos
	lamp.light_color=Color("#FFD0A0")
	lamp.omni_range=17.0
	lamp.shadow_enabled=false
	lamp.set_meta("energy_scale",energy_scale)
	stage.add_child(lamp)
	lamps.append(lamp)

func _factory_surfaces(node: Node, result: Array[MeshInstance3D]) -> void:
	if node is MeshInstance3D:
		result.append(node as MeshInstance3D)
	for child: Node in node.get_children():
		_factory_surfaces(child,result)

func _load_factory(layout: Dictionary, base: String) -> bool:
	var f: Dictionary = layout["factory"]
	if f.get("schema")!=1 or f.get("fallback_allowed")!=false or f.get("scope")!="prepared_diagnostic_candidate":
		return false
	var resources: Dictionary = f["resources"]
	for a: Dictionary in layout.get("actors",[]):
		if actor_definitions.has(a["id"]):
			return false
		actor_definitions[a["id"]]=a
	var groups: Dictionary = {}
	for e: Dictionary in f["instances"]:
		var asset: String = e["asset"]
		if not resources.has(asset):
			return false
		var lighting: String = e["lighting"]
		if lighting not in ["off","warm","cool"]:
			return false
		var key: String = asset+"/"+lighting
		if not groups.has(key):
			groups[key]=[]
		groups[key].append(e)
		if actor_definitions.get(e["parent"],{}).get("motion")=="lane" and not vehicle_spots.has(e["parent"]):
			var spot := SpotLight3D.new()
			spot.light_color=Color("#FFD3A0")
			spot.spot_range=14.0
			spot.spot_angle=28.0
			spot.light_energy=0.0
			spot.shadow_enabled=false
			stage.add_child(spot)
			vehicle_spots[e["parent"]]=spot
		if e.has("light_offsets_m"):
			var basis := Basis(Vector3.UP,float(e["quarter_turns"])*PI/2.0)
			var offsets: Array = e["light_offsets_m"]
			if offsets.is_empty():
				return false
			for offset: Array in offsets:
				_add_light(_v(e["position"])+basis*_v(offset),1.0/float(offsets.size()))
	for asset: String in resources:
		var path: String = _artifact_path(base+"/"+asset+".glb")
		var hash: String = FileAccess.get_sha256(path)
		if hash.is_empty() or hash!=resources[asset]["glb_sha256"]:
			return false
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(FileAccess.get_file_as_bytes(path),"",state)!=OK:
			return false
		var model := doc.generate_scene(state) as Node3D
		if model==null:
			return false
		var surfaces: Array[MeshInstance3D] = []
		_factory_surfaces(model,surfaces)
		if surfaces.size()!=int(resources[asset]["surfaces"]):
			model.free()
			return false
		geometry[asset]=hash
		for lighting: String in ["off","warm","cool"]:
			var key: String = asset+"/"+lighting
			if not groups.has(key):
				continue
			var entries: Array = groups[key]
			for surface: MeshInstance3D in surfaces:
				if surface.mesh==null or surface.mesh.get_surface_count()!=1:
					model.free()
					return false
				var baked := surface.mesh.surface_get_material(0) as StandardMaterial3D
				if baked==null or baked.albedo_texture==null or baked.normal_texture==null or baked.roughness_texture==null or baked.metallic_texture==null:
					model.free()
					return false
				var batch := MultiMeshInstance3D.new()
				batch.name=StringName("factory_batch_"+str(factory_batches.size()))
				var mm := MultiMesh.new()
				mm.transform_format=MultiMesh.TRANSFORM_3D
				mm.mesh=surface.mesh
				mm.instance_count=entries.size()
				for i: int in range(entries.size()):
					var e: Dictionary = entries[i]
					var basis := Basis(Vector3.UP,float(e["quarter_turns"])*PI/2.0)
					mm.set_instance_transform(i,Transform3D(basis,_v(e["position"])))
				batch.multimesh=mm
				# Use the same baked-map profile as the reference asset capture, not default PBR.
				if baked.roughness_texture != baked.metallic_texture or baked.roughness_texture_channel != BaseMaterial3D.TEXTURE_CHANNEL_GREEN or baked.metallic_texture_channel != BaseMaterial3D.TEXTURE_CHANNEL_BLUE:
					model.free()
					return false
				var noir := ShaderMaterial.new()
				noir.shader=SHADER
				var semantic := String(surface.name)
				var opaque := not (semantic.begins_with("glass") or semantic.begins_with("display_") or semantic.begins_with("sign_face") or semantic=="tail_red")
				noir.set_shader_parameter("illustrated_tones",surface_treatment in ["tones", "tones_wet"])
				_bind_presentation(noir,0,true)
				noir.set_shader_parameter("illustrated_opaque",opaque)
				noir.set_shader_parameter("use_baked_maps",true)
				noir.set_shader_parameter("baked_albedo",baked.albedo_texture)
				noir.set_shader_parameter("baked_normal",baked.normal_texture)
				noir.set_shader_parameter("baked_orm",baked.roughness_texture)
				noir.set_shader_parameter("stylize_light",0.85)
				noir.set_shader_parameter("shadow_tint",Color("#9BA9BD"))
				batch.material_override=noir
				if String(surface.name).begins_with("sign_face"):
					var member: String = resources[asset]["binding"]["name"]
					if not surface_pack.get("signs",{}).has(member):
						model.free()
						return false
					var sign_art: Dictionary = surface_pack["signs"][member]
					var sign_tex := _pack_texture(sign_art)
					if sign_tex==null:
						model.free()
						return false
					noir.set_shader_parameter("use_panel_art",true)
					noir.set_shader_parameter("panel_art",sign_tex)
					noir.set_shader_parameter("panel_size_m",Vector2(float(sign_art["width_cm"]),float(sign_art["height_cm"]))/100.0)
					noir.set_shader_parameter("panel_center_y",float(sign_art["center_z_cm"])/100.0)
					noir.set_shader_parameter("panel_double_sided",bool(sign_art.get("double_sided",false)))
					factory_emissive.append({"material":noir,"strength":1.15 if bool(sign_art.get("double_sided",false)) else 0.95})
				# The display cabinet is opaque geometry. Only its seated pane is transparent;
				# it must not enter the emissive-window path or cast a solid shadow.
				if String(surface.name).begins_with("display_glazing"):
					var pane := StandardMaterial3D.new()
					pane.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
					pane.albedo_color=Color(0.78,0.87,0.90,0.095)
					pane.albedo_texture=baked.albedo_texture
					pane.normal_enabled=true
					pane.normal_texture=baked.normal_texture
					pane.normal_scale=0.16
					pane.roughness=0.32
					batch.material_override=pane
					batch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				elif String(surface.name).begins_with("display_interior") or String(surface.name).begins_with("display_luminaire"):
					noir.set_shader_parameter("baked_emission_from_albedo",true)
					if lighting!="off":
						factory_emissive.append({"material":noir,"strength":1.10 if String(surface.name).begins_with("display_luminaire") else 0.68})
				if String(surface.name)=="glass_headlamp" and lighting!="off":
					noir.set_shader_parameter("baked_emission_tint",Color("#FFD2A0"))
					factory_emissive.append({"material":noir,"strength":0.85})
				elif String(surface.name)=="tail_red" and lighting!="off":
					noir.set_shader_parameter("baked_emission_tint",Color("#E33E24"))
					factory_emissive.append({"material":noir,"strength":0.46})
				elif String(surface.name)=="glass" and lighting!="off":
					noir.set_shader_parameter("vary_window_glow",true)
					noir.set_shader_parameter("baked_emission_tint",Color("#FFD0A0") if lighting=="warm" else Color("#9DBBDB"))
					factory_emissive.append({"material":noir,"strength":0.46 if lighting=="warm" else 0.18})
				stage.add_child(batch)
				factory_batches.append(batch)
				if actor_definitions.has(entries[0]["parent"]):
					dynamic_batches[batch]=entries
					# The opaque prepared surface includes the wheels/body or coat.
					# One footprint per actor, not one shadow per material surface.
					if String(surface.name)=="opaque":
						var bounds := surface.mesh.get_aabb()
						for e: Dictionary in entries:
							var a: Dictionary = actor_definitions[e["parent"]]
							var vehicle: bool = a["kind"]=="vehicle"
							var center := bounds.get_center()
							center.y=0.0
							var size := Vector2(bounds.size.x+0.28,bounds.size.z+0.38) if vehicle else Vector2(0.76,0.68)
							contact_rows.append({"entry":e,"center":center if vehicle else Vector3.ZERO,"size":size,"ground_y":0.0 if vehicle else 0.12})
		model.free()
	entity_counts["prepared_instances"]=f["instances"].size()
	return not factory_batches.is_empty() or (layout.has("geography") and resources.is_empty() and groups.is_empty())


func build(layout_path: String, style_path: String, base: String, cinematic: bool, draft: bool = false) -> bool:
	cinema=cinematic
	if _presentation_enabled() and (not cinema or presentation_profile.is_empty() or authoring_profile.is_empty()):
		_fail("explicit validated presentation inputs required")
		return false
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(layout_path))
	var style: Variant = JSON.parse_string(FileAccess.get_file_as_string(style_path))
	if not raw is Dictionary or not style is Dictionary or raw.get("units")!="m":
		_fail("invalid definition")
		return false
	layout = raw
	if layout.has("walk_route") and not _valid_walk_route(layout["walk_route"]):
		_fail("invalid walk route")
		return false
	var geography: Variant = null
	if layout.has("geography"):
		geography = _geography_triangles(layout["geography"], style)
		if geography == null:
			_fail("invalid geography")
			return false
		if not _valid_geography_views(layout.get("views")):
			_fail("geography requires valid fixed views")
			return false
	if layout.has("presentation") and (not cinema or not _load_packaged_presentation(base,layout["presentation"])):
		_fail("invalid packaged presentation")
		return false
	factory_mode=layout.has("factory")
	if layout.has("surface_pack"):
		pack_dir=base+"/surface-pack"
		var pack_raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(pack_dir+"/manifest.json"))
		if not pack_raw is Dictionary or pack_raw.get("recipe_sha256")!=layout["surface_pack"]["recipe_sha256"] or pack_raw.get("producer_sha256")!=layout["surface_pack"]["producer_sha256"]:
			_fail("BLOCKED_ASSET: surface pack missing or stale")
			return false
		surface_pack=pack_raw
	if not factory_mode and not draft:
		_fail("BLOCKED_ASSET: prepared Asset Factory layout required; draft is explicit")
		return false
	if factory_mode and draft:
		_fail("factory layout cannot use draft fallback")
		return false
	for slot: String in style["materials"]:
		var s: Dictionary = style["materials"][slot]
		var kind: int = 0
		if slot.begins_with("masonry"):
			kind=1
		elif slot=="metal" or slot=="roof":
			kind=2
		elif slot=="water":
			kind=6
		elif "windows" in slot or slot=="glass":
			kind=3
		materials[slot]=_mat(Color(s["preview_color"]),kind,float(s["roughness"]),float(s["metallic"]))
		if (slot=="stone" or slot.begins_with("masonry")) and not _apply_tile(materials[slot],slot):
			_fail("BLOCKED_ASSET: missing facade texture")
			return false
	stage=self
	var packed: Dictionary = {}
	for asset: String in layout["roots"]:
		var path: String = _artifact_path(base+"/"+asset+".glb")
		if factory_mode and FileAccess.get_sha256(path)!=layout["factory"]["residual_glbs"].get(asset,""):
			_fail("BLOCKED_ASSET: residual digest mismatch "+asset)
			return false
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(FileAccess.get_file_as_bytes(path),"",state)!=OK:
			_fail("missing or invalid GLB "+asset)
			return false
		var model := doc.generate_scene(state) as Node3D
		if model==null:
			_fail("empty GLB "+asset)
			return false
		packed[asset]=model
		geometry[asset]=FileAccess.get_sha256(path)
	for e: Dictionary in layout["entities"]:
		var kind: String = e["kind"]
		entity_counts[kind] = int(entity_counts.get(kind,0))+1
		var source: Node3D = packed[e["asset"]]
		var model := source.duplicate() as Node3D
		model.name=StringName(e["id"])
		stage.add_child(model)
		model.position=_v(e["position"])
		model.rotation.y=float(e["quarter_turns"])*PI/2.0
		if not _bind(model):
			_fail("unbound imported material")
			return false
	for model: Node3D in packed.values():
		model.free()
	if factory_mode and not _load_factory(layout,base):
		_fail("BLOCKED_ASSET: missing or invalid prepared resource")
		return false
	var length: float = float(layout["length_m"]) if geography == null else 0.0
	length_m=length
	if geography == null:
		_build_contact_shadows()
	var width: float = float(layout["road_width_m"]) if geography == null else 0.0
	var sidewalk: float = float(layout["sidewalk_width_m"]) if geography == null else 0.0
	road=_mat(Color("#34404A"),4,0.85)
	var pavement := _mat(Color("#77736C"),5,0.88)
	var surface_slots: Array = []
	if geography != null:
		for row: Dictionary in geography:
			surface_slots.append(row["material"])
	if (geography == null or "road" in surface_slots) and not _apply_tile(road,"road") or (geography == null or "pavement" in surface_slots) and not _apply_tile(pavement,"pavement"):
		_fail("BLOCKED_ASSET: missing ground texture")
		return false
	if cinema and geography == null and not _bind_light_field(base,layout_path,pavement):
		_fail("BLOCKED_ASSET: missing or stale baked light field")
		return false
	for shop: Dictionary in layout.get("commercial_lights",[]):
		_add_light(_v(shop["position"]),float(shop["energy_scale"]))
		lamps[-1].omni_range=float(shop["range"])
	var curb := _mat(Color("#A6A09A"),0,0.85)
	var iron := _mat(Color("#34445F"),2,0.62,0.4)
	var paint := _mat(Color("#A9A69A"),5,0.88)
	var lamp_glass := _mat(Color("#FFD0A0"),3,0.4)
	materials["lamp_glass"]=lamp_glass
	if geography != null:
		var surface_materials := materials.duplicate()
		# The built-in surface slots preserve the established tiled weather path.
		surface_materials["road"] = road
		surface_materials["pavement"] = pavement
		surface_materials["curb"] = curb
		_build_geography(geography, surface_materials)
	else:
		_build_legacy_straight_layout(length, width, sidewalk, pavement, curb, paint)
	if not factory_mode:
		for p: Array in layout.get("lights", []):
			var pos := _v(p)
			_box(pos+Vector3(0,2.3,0),Vector3(0.13,4.6,0.13),iron)
			_box(pos+Vector3(0,4.55,0),Vector3(0.48,0.16,0.48),iron)
			_box(pos+Vector3(0,4.40,0),Vector3(0.38,0.13,0.38),lamp_glass)
			_add_light(pos+Vector3(0,4.30,0))
	env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.fog_enabled=true
	if cinema:
		sky_material=ProceduralSkyMaterial.new()
		sky_material.sun_angle_max=0.0
		var sky := Sky.new()
		sky.sky_material=sky_material
		env.sky=sky
		env.background_mode=Environment.BG_SKY
		env.glow_enabled=true
		env.glow_intensity=0.22
		env.fog_sky_affect=0.35
		env.glow_bloom=0.06
		var weather_script := load("res://weather-studio/addons/weather_studio/effects/cinematic_snow.gd")
		if weather_script==null:
			_fail("weather effect unavailable")
			return false
		precipitation=weather_script.new()
		stage.add_child(precipitation)
		precipitation.call("configure",1701,Vector3(-60,5,-7.7))
	var world := WorldEnvironment.new()
	world.environment=env
	stage.add_child(world)
	sun=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-42,-32,0)
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=145.0
	stage.add_child(sun)
	if geography == null and not surface_pack.is_empty():
		for x: float in [-38.0,38.0]:
			var probe := ReflectionProbe.new()
			probe.position=Vector3(x,3.8,0)
			probe.size=Vector3(76,12,23)
			probe.max_distance=68.0
			probe.update_mode=ReflectionProbe.UPDATE_ONCE
			probe.ambient_mode=ReflectionProbe.AMBIENT_DISABLED
			probe.intensity=0.8
			probe.box_projection=true
			probe.visible=false
			stage.add_child(probe)
			street_probes.append(probe)
	camera=Camera3D.new()
	camera.near=0.1
	camera.far=350.0
	stage.add_child(camera)
	camera.current=true
	return true

# Fixed diagnostic presets reset surfaces; live selection and clock refresh preserve them.
func apply_condition(condition: Dictionary, diagnostic: bool = true, reset_surface: bool = true) -> void:
	if not weather_model.configure(condition, reset_surface):
		push_error("Invalid weather condition")
		return
	weather_live=not diagnostic
	_conditions(float(condition["hour"]))
	if cinema and precipitation!=null:
		precipitation.call("set_rain_mode",weather_model.phase!="snow")
	materials["lamp_glass"].set_shader_parameter("emission_value",(1.0-Clock.daylight(float(condition["hour"])))*2.0)

func weather_snapshot() -> Dictionary:
	return weather_model.snapshot()

func apply_view(view: Dictionary) -> void:
	if layout.has("geography") and view.has("route_distance_m"):
		_fail("geography requires fixed views")
		return
	camera.position=_v(view["position"])
	camera.look_at(_v(view["target"]),Vector3.UP)
	camera.fov=float(view["fov"])
	if view.has("route_distance_m"):
		set_route(float(view["route_distance_m"]))

func set_route(distance_m: float) -> void:
	if layout.has("geography"):
		_fail("legacy route unavailable for geography")
		return
	var route: Dictionary = layout.get("cinematic_route",{})
	var radius: float = float(route.get("radius_m",2.8))
	var height: float = float(route.get("height_m",2.55))
	camera.position=AvenueRoute.position_at(distance_m,length_m,radius,height)
	camera.look_at(AvenueRoute.target_at(distance_m,length_m,radius,height,float(route.get("look_ahead_m",7.0)),float(route.get("aim_height_offset_m",0.85)),float(route.get("facade_look_degrees",0.0)),float(route.get("terminal_look_degrees",0.0))),Vector3.UP)

func advance_weather(delta: float) -> void:
	if not is_finite(delta) or delta<=0.0:
		return
	var step := minf(delta,0.1)
	if weather_model.advance_visual(step):
		_apply_weather_flash()
	if weather_live and weather_model.advance(step):
		weather_material_clock += step
		if weather_material_clock>=0.5:
			weather_material_clock=0.0
			_apply_surface_weather()
	if cinema and precipitation!=null:
		var anchor := camera.position-camera.global_basis.z*8.0
		anchor.y=0.5
		precipitation.call("set_volume_anchor",anchor)
		precipitation.call("advance",step,weather_model.state.intensity,weather_model.state.wind,0.7)
