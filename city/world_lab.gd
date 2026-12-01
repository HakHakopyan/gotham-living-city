extends Node3D
## Isolated S01 rendering probe. Context props are original diagnostic proxies,
## not production asset recipes. Main city, hero captures and camera-independent
## world lighting remain unchanged.
const DEF = "res://world-definition/world-lab.json"
const ASSET = "res://assets/generated/old_01.glb"
const Hero = preload("res://city/hero_materials.gd")
const PBR = preload("res://city/pbr_materials.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
var ready_ok: bool = false
var camera: Camera3D
var environment: Environment
var sun: DirectionalLight3D
var lamp: OmniLight3D
var road: StandardMaterial3D
var glazing: Dictionary = {}
var person: Node3D
var legs: Array[Node3D] = []
var signal_materials: Array[StandardMaterial3D] = []
var elapsed: float = 0.0
var hour: float = 18.5
var wetness: float = 0.0
var person_origin: Vector3
var entities: Dictionary = {}
var lamp_glass: StandardMaterial3D
var interactive: bool = true
# False by default: retired content is loaded only by explicit legacy capture.
var require_prepared_asset: bool = false
# Independent visual switches; no camera-dependent illumination.
var cin_light: bool = true
var cin_reflections: bool = true
var cin_atmosphere: bool = true
var cin_optics: bool = true
var sky_material: ProceduralSkyMaterial
var probe: ReflectionProbe
var car_paint: StandardMaterial3D
var car_glass: StandardMaterial3D
var road_dry_color: Color
var road_dry_normal: float
var surface_response: Array[StandardMaterial3D] = []

func _ready() -> void:
	if not ready_ok and not setup(require_prepared_asset):
		push_error("World Lab: missing prepared building or invalid definition")
		set_process(false)

func _mat(c: String, rough: float = .85, metal: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c)
	m.roughness = rough
	m.metallic = metal
	return m

func _mesh(parent: Node3D, mesh: Mesh, p: Vector3, m: Material) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	parent.add_child(n)
	n.position = p
	return n

func _box(parent: Node3D, p: Vector3, size: Vector3, m: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _mesh(parent, mesh, p, m)

func _sphere(parent: Node3D, p: Vector3, scale_value: Vector3, m: Material) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radial_segments = 12
	mesh.rings = 6
	var n := _mesh(parent, mesh, p, m)
	n.scale = scale_value
	return n

func _cylinder(parent: Node3D, p: Vector3, radius: float, height: float, m: Material, top: float = -1.0) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.bottom_radius = radius
	mesh.top_radius = radius if top < 0.0 else top
	mesh.height = height
	mesh.radial_segments = 12
	return _mesh(parent, mesh, p, m)

func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]), float(v[1]), float(v[2]))

func setup(require_asset: bool = true) -> bool:
	# Historical diagnostic entrypoint. New callers inject the full scene and data.
	var packed: PackedScene = null
	if require_asset and ResourceLoader.exists(ASSET):
		packed = load(ASSET) as PackedScene
	return setup_scene(JSON.parse_string(FileAccess.get_file_as_string(DEF)), packed, require_asset, Hero.read_catalog() if packed != null else {}, Hero.LABELS if packed != null else [])

func setup_scene(raw: Variant, packed: PackedScene, require_asset: bool, catalog: Dictionary, roles: Array) -> bool:
	if ready_ok:
		return false
	if not raw is Dictionary or raw.get("schema") != 1 or raw.get("scope") != "isolated_s01_diagnostic" or raw.get("units") != "m":
		return false
	var expected: Array[String] = ["building","road","sidewalk","vehicle","street_light","traffic_light","pedestrian","vegetation"]
	var rows: Array = raw.get("entities", [])
	if rows.size() != expected.size():
		return false
	var seen: Dictionary = {}
	var kinds: Dictionary = {}
	for row: Dictionary in rows:
		var id: String = row.get("id", "")
		var kind: String = row.get("kind", "")
		if id.is_empty() or not expected.has(kind) or kinds.has(kind) or seen.has(id):
			return false
		if not row.get("position") is Array or row["position"].size() != 3:
			return false
		if row["kind"] in ["road","sidewalk"] and (not row.get("size") is Array or row["size"].size() != 3):
			return false
		seen[id] = true
		kinds[kind] = true
	if require_asset and packed == null:
		return false
	var asphalt := _mat("#343b40", .88)
	road = PBR.make("road", Color("#7d8287"), Vector3(3,3,3)) if PBR.available() else asphalt
	road_dry_color = road.albedo_color
	road_dry_normal = road.normal_scale
	var stone := _mat("#777773", .89)
	var iron := _mat("#343b3c", .64, .55)
	var ground := _mat("#4c4a45", .94)
	_box(self, Vector3(-44,-.42,-42), Vector3(44,.55,52), ground)
	for row: Dictionary in rows:
		var n := Node3D.new()
		n.name = StringName(row["id"])
		add_child(n)
		n.position = _vec(row["position"])
		entities[row["id"]] = n
		match String(row["kind"]):
			"building":
				if packed != null:
					var building := packed.instantiate() as Node3D
					n.add_child(building)
					var labels: Array[String] = []
					labels.assign(roles)
					glazing = Hero.bind_roles(building, catalog, labels)
					if glazing.size() != labels.size():
						return false
			"road":
				_box(n, Vector3.ZERO, _vec(row["size"]), road)
				var paint := _mat("#b1a99a", .93)
				for i: int in range(-4,5):
					_box(n, Vector3(i*4.5,.155,0), Vector3(2.2,.012,.10), paint)
				for i: int in range(7):
					_box(n, Vector3(17,.157,-5.25+float(i)*.78), Vector3(2.5,.014,.37), paint)
			"sidewalk":
				_box(n,Vector3.ZERO,_vec(row["size"]),stone)
				_box(n,Vector3(0,.02,1.67),Vector3(44,.16,.16),_mat("#96928a"))
				for i: int in range(-10,11):
					_box(n,Vector3(i*2.0,.061,0),Vector3(.013,.005,3.3),ground)
			"vehicle": _car(n, iron)
			"street_light": _lamp(n, iron)
			"traffic_light": _traffic(n, iron)
			"pedestrian": _pedestrian(n)
			"vegetation": _tree(n)
	environment = Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.tonemap_exposure = 1.0
	environment.fog_enabled = true
	sky_material = ProceduralSkyMaterial.new()
	sky_material.sun_angle_max = 0.0
	var sky := Sky.new()
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.sky_material = sky_material
	environment.sky = sky
	environment.ambient_light_sky_contribution = 0.0
	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 75.0
	sun.shadow_bias = .04
	sun.shadow_normal_bias = .65
	add_child(sun)
	camera = Camera3D.new()
	camera.fov = 58.0
	camera.near = .1
	camera.far = 150.0
	add_child(camera)
	camera.position = Vector3(-27,4.2,-12)
	camera.transform.basis = Basis.looking_at(Vector3(-44,8,-39)-camera.position, Vector3.UP)
	if is_inside_tree():
		camera.current = true
	ready_ok = true
	set_conditions(hour, wetness)
	set_time(0.0)
	return true

func _car(n: Node3D, iron: Material) -> void:
	var paint := _mat("#3a484d", .34, .42)
	var glass := _mat("#293a43", .21, .0)
	car_paint = paint
	car_glass = glass
	var rubber := _mat("#17191a", .94)
	_box(n, Vector3(0,.55,0),Vector3(4.5,.64,1.78),paint)
	_box(n, Vector3(-.25,.99,0),Vector3(2.35,.44,1.55),glass)
	_box(n, Vector3(-.25,1.23,0),Vector3(2.15,.10,1.5),paint)
	for x: float in [-1.35,1.35]:
		for z: float in [-.84,.84]:
			var wheel := _cylinder(n,Vector3(x,.33,z),.33,.23,rubber)
			wheel.rotation_degrees.x = 90
			var hub := _cylinder(n,Vector3(x,.33,z*1.14),.19,.04,iron)
			hub.rotation_degrees.x = 90
	for z: float in [-.60,.60]:
		_box(n,Vector3(2.255,.61,z),Vector3(.03,.16,.38),_mat("#c6c6b6",.28))
		_box(n,Vector3(-2.255,.61,z),Vector3(.03,.15,.32),_mat("#772f29",.28))

func _lamp(n: Node3D, iron: Material) -> void:
	_cylinder(n,Vector3(0,.18,0),.19,.36,iron,.13)
	_cylinder(n,Vector3(0,2.4,0),.09,4.6,iron,.055)
	_box(n,Vector3(0,4.65,.45),Vector3(.09,.10,.95),iron)
	lamp_glass = _mat("#d1b58b",.45)
	lamp_glass.emission_enabled = true
	lamp_glass.emission = Color("#ffd3a0")
	_box(n,Vector3(0,4.53,.85),Vector3(.40,.19,.52),lamp_glass)
	_box(n,Vector3(0,4.67,.85),Vector3(.50,.12,.62),iron)
	lamp = OmniLight3D.new()
	lamp.position = Vector3(0,4.35,.85)
	lamp.light_color = Color("#ffd3a0")
	lamp.omni_range = 10.0
	lamp.shadow_enabled = true
	n.add_child(lamp)

func _traffic(n: Node3D, iron: Material) -> void:
	_cylinder(n,Vector3(0,1.75,0),.065,3.5,iron)
	_box(n,Vector3(0,3.08,.12),Vector3(.32,.89,.23),iron)
	for i: int in range(3):
		var m := _mat(["#6e201e","#8a6325","#275a3a"][i],.38)
		m.emission_enabled = true
		m.emission = Color(["#f04332","#efb53d","#42cc6c"][i])
		var lens := _cylinder(n,Vector3(0,3.36-float(i)*.28,.25),.11,.055,m)
		lens.rotation_degrees.x = 90
		signal_materials.append(m)

func _pedestrian(n: Node3D) -> void:
	person = n
	person_origin = n.position
	var coat := _mat("#40464b",.90)
	var trousers := _mat("#303337",.91)
	var skin := _mat("#ad8c73",.83)
	_sphere(n,Vector3(0,1.21,0),Vector3(.46,.69,.27),coat)
	_sphere(n,Vector3(0,1.66,0),Vector3(.23,.27,.23),skin)
	for sign_value: float in [-1.0,1.0]:
		var pivot := Node3D.new()
		n.add_child(pivot)
		pivot.position = Vector3(sign_value*.105,.83,0)
		_cylinder(pivot,Vector3(0,-.34,0),.075,.68,trousers,.09)
		_box(pivot,Vector3(0,-.72,.035),Vector3(.16,.14,.26),trousers)
		legs.append(pivot)
		_cylinder(n,Vector3(sign_value*.26,1.15,0),.073,.55,coat,.09)

func _tree(n: Node3D) -> void:
	var bark := _mat("#5d4c3b",.96)
	var leaf := _mat("#414c3a",.95)
	surface_response.append(bark)
	surface_response.append(leaf)
	_cylinder(n,Vector3(0,1.8,0),.19,3.6,bark,.09)
	for offset: Vector3 in [Vector3(0,4,0),Vector3(.85,3.7,.3),Vector3(-.7,3.8,-.4),Vector3(.1,4.7,.2)]:
		_sphere(n,offset,Vector3(2.25,2.1,2.05),leaf)

func set_effects(lighting: bool, reflections: bool, atmosphere: bool, optics: bool) -> void:
	cin_light = lighting
	cin_reflections = reflections
	cin_atmosphere = atmosphere
	cin_optics = optics
	if ready_ok:
		set_conditions(hour, wetness)

func _refresh_probe() -> void:
	# World-fixed probe, refreshed on explicit condition change, not per frame.
	if is_instance_valid(probe):
		remove_child(probe)
		probe.free()
		probe = null
	if not cin_reflections:
		return
	probe = ReflectionProbe.new()
	probe.name = "StreetReflection"
	probe.position = Vector3(-44,5,-25)
	probe.size = Vector3(42,14,30)
	probe.max_distance = 58.0
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.ambient_mode = ReflectionProbe.AMBIENT_ENVIRONMENT
	probe.box_projection = false
	probe.cull_mask = 1
	add_child(probe)

func _exclude_moving_from_probe(node: Node) -> void:
	if node is VisualInstance3D:
		node.layers = 2
	for child in node.get_children():
		_exclude_moving_from_probe(child)

func set_conditions(new_hour: float, wet: float) -> void:
	hour = fposmod(new_hour,24.0)
	wetness = clampf(wet,0.0,1.0)
	var day := Clock.daylight(hour)
	var dusk := Clock.twilight(hour)
	var horizon := Color("#182435").lerp(Color("#8498a7"),day)
	horizon = horizon.lerp(Color("#756b69"),dusk*.25)
	environment.background_color = horizon
	sky_material.sky_horizon_color = horizon
	sky_material.sky_top_color = horizon.darkened(.48)
	sky_material.ground_horizon_color = horizon.darkened(.32)
	sky_material.ground_bottom_color = Color("#171c22").lerp(Color("#77736b"),day)
	environment.background_mode = Environment.BG_SKY if cin_light else Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY if cin_light else Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_sky_contribution = .32 if cin_light else 0.0
	environment.ambient_light_color = Color("#70849d").lerp(Color("#c5d0dc"),day)
	environment.ambient_light_energy = lerpf(.30,.72,day)
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY if cin_reflections else Environment.REFLECTION_SOURCE_DISABLED
	environment.fog_enabled = cin_atmosphere
	environment.fog_light_color = horizon
	environment.fog_density = lerpf(.0015,.008,wetness)
	environment.fog_height = 2.0
	environment.fog_height_density = .035*wetness
	sun.rotation_degrees = Vector3(-lerpf(25.0,52.0,day),hour*15.0,0)
	sun.light_color = Color("#91aada").lerp(Color("#fff1dc"),day)
	sun.light_energy = lerpf(.12,1.05,day)
	sun.shadow_enabled = cin_light
	lamp.light_energy = lerpf(1.7,0.0,day)
	lamp.shadow_enabled = cin_light
	lamp_glass.emission_energy_multiplier = lerpf(1.1,0.0,day)
	var surface_wet := wetness if cin_atmosphere else 0.0
	road.roughness = lerpf(.88,.31,surface_wet)
	road.albedo_color = road_dry_color.lerp(road_dry_color.darkened(.30),surface_wet)
	road.normal_scale = road_dry_normal*lerpf(1.0,.62,surface_wet)
	car_paint.roughness = lerpf(.34,.24,surface_wet)
	car_glass.roughness = lerpf(.21,.15,surface_wet)
	for material in surface_response:
		material.roughness = lerpf(.95,.76,surface_wet)
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC if cin_optics else Environment.TONE_MAPPER_LINEAR
	environment.tonemap_exposure = lerpf(1.04,.96,day) if cin_optics else 1.0
	environment.adjustment_enabled = cin_optics
	environment.adjustment_saturation = .87 if cin_optics else 1.0
	environment.adjustment_contrast = 1.035 if cin_optics else 1.0
	Hero.set_daylight(glazing,day)
	_exclude_moving_from_probe(person)
	_refresh_probe()

func set_time(seconds: float) -> void:
	elapsed = maxf(0.0,seconds)
	var t := fposmod(elapsed,16.0)
	var forward := t < 8.0
	person.position = person_origin + Vector3((t if forward else 16.0-t)*1.1-4.4,0,0)
	person.rotation_degrees.y = 90.0 if forward else -90.0
	for i: int in range(legs.size()):
		legs[i].rotation_degrees.x = sin(elapsed*8.0+float(i)*PI)*24.0
	var phase := fposmod(elapsed,18.0)
	var active := 0 if phase < 8.0 else (2 if phase < 16.0 else 1)
	for i: int in range(signal_materials.size()):
		signal_materials[i].emission_energy_multiplier = 1.25 if i == active else 0.0

func _process(delta: float) -> void:
	if not ready_ok or not interactive:
		return
	set_time(elapsed+delta)
	var motion := Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W): motion.z -= 1
	if Input.is_physical_key_pressed(KEY_S): motion.z += 1
	if Input.is_physical_key_pressed(KEY_A): motion.x -= 1
	if Input.is_physical_key_pressed(KEY_D): motion.x += 1
	if Input.is_physical_key_pressed(KEY_E): motion.y += 1
	if Input.is_physical_key_pressed(KEY_Q): motion.y -= 1
	var next := camera.position + camera.basis * motion.normalized() * delta * 6.0
	next.x = clampf(next.x,-65.0,-23.0)
	next.y = clampf(next.y,1.0,25.0)
	next.z = clampf(next.z,-31.0,-9.0)
	camera.position = next

func _unhandled_input(event: InputEvent) -> void:
	if not ready_ok or not interactive:
		return
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		camera.rotation.y -= event.relative.x*.003
		camera.rotation.x = clampf(camera.rotation.x-event.relative.y*.003,-1.45,1.45)
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1: set_conditions(12.0,0.0)
			KEY_2: set_conditions(18.5,0.0)
			KEY_3: set_conditions(0.0,0.0)
			KEY_4: set_conditions(0.0,1.0)
