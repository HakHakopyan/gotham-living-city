extends Node3D
## Load the same visual fixture onto the renderer and Godot's static collision world.

var path := PackedVector3Array()
var mesh_count := 0

static func load_model(file: String) -> Node3D:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(file, state) != OK:
		return null
	return document.generate_scene(state) as Node3D

func configure(scene: Node3D, route: Array, fixture: Dictionary) -> bool:
	var nearby := AABB()
	for i in route.size():
		var vertex: Variant = route[i]
		if not vertex is Array or vertex.size() != 3:
			return false
		for component: Variant in vertex:
			if not (component is float or component is int) or not is_finite(float(component)):
				return false
		var point := Vector3(vertex[0], vertex[2], -vertex[1])
		nearby = AABB(point, Vector3.ZERO) if i == 0 else nearby.expand(point)
		path.append(point)
	if path.size() < 3:
		return false

	add_child(scene)
	nearby = nearby.grow(3.0).expand(nearby.position + Vector3.UP * 4.0)
	for node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh.mesh == null or not nearby.intersects(mesh.global_transform * mesh.get_aabb()):
			continue
		var shape := mesh.mesh.create_trimesh_shape()
		if shape == null:
			continue
		var body := StaticBody3D.new()
		body.set_meta("surface", String(mesh.name))
		mesh.add_child(body)
		var collider := CollisionShape3D.new()
		collider.shape = shape
		body.add_child(collider)
		mesh_count += 1
	if DisplayServer.get_name() != "headless":
		add_lighting(fixture.get("lights", []))
	return mesh_count > 0

func add_lighting(lamps: Array) -> void:
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#353454")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#a3a9dc")
	environment.ambient_light_energy = .66
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.fog_enabled = true
	environment.fog_light_color = Color("#514879")
	environment.fog_density = .009
	lighting.environment = environment
	add_child(lighting)

	var dusk := DirectionalLight3D.new()
	dusk.rotation_degrees = Vector3(-42.0, -30.0, 0.0)
	dusk.light_energy = .98
	dusk.light_color = Color("#aab8f0")
	dusk.shadow_enabled = true
	add_child(dusk)
	for lamp: Dictionary in lamps:
		var light := OmniLight3D.new()
		add_child(light)
		var point: Array = lamp.position
		light.position = Vector3(point[0], point[1], point[2])
		light.light_color = Color(lamp.color)
		light.light_energy = lamp.energy
		light.omni_range = lamp.range
