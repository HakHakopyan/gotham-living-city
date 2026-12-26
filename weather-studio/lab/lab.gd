extends Node3D
func _ready() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.025,0.04,0.07)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.35,0.45,0.65)
	env.ambient_light_energy = 0.25
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0,2.1,7)
	camera.look_at(Vector3(0,2,-3))
	camera.current = true
	var light := OmniLight3D.new()
	light.position = Vector3(1.7,4.0,-2)
	light.light_color = Color(1.0,0.74,0.42)
	light.light_energy = 4.0
	light.omni_range = 9.0
	add_child(light)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30,30)
	floor_mesh.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.07,0.09,0.12)
	floor_mesh.material_override = mat
	add_child(floor_mesh)
	var pole := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.1,4,0.1)
	pole.mesh = box
	pole.position = Vector3(1.7,2,-2)
	add_child(pole)
	var lamp := MeshInstance3D.new()
	var globe := SphereMesh.new()
	globe.radius = 0.14
	globe.height = 0.28
	lamp.mesh = globe
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = Color(1,0.78,0.45)
	lamp.material_override = glow
	lamp.position = light.position
	add_child(lamp)
	var surfaces := WeatherSurfaceRegistry.new()
	var ground := WeatherSurfaceProxy.new()
	ground.surface_id = &"lab.ground"
	ground.bounds = AABB(Vector3(-15,-0.1,-15),Vector3(30,0.1,30))
	add_child(ground)
	if not surfaces.register_surface(ground):
		push_error("Ground registration failed")
	var sample := MeshInstance3D.new()
	var sample_mesh := BoxMesh.new()
	sample_mesh.size = Vector3(2.4,1.8,1.8)
	sample.mesh = sample_mesh
	sample.material_override = mat
	sample.position = Vector3(-1.6,0.9,-2.5)
	add_child(sample)
	var roof := WeatherSurfaceProxy.new()
	roof.surface_id = &"lab.sample"
	roof.bounds = AABB(-sample_mesh.size * 0.5,sample_mesh.size)
	sample.add_child(roof)
	if not surfaces.register_surface(roof):
		push_error("Sample registration failed")
	var host := RuntimeComponentHost.new()
	add_child(host)
	var weather := WeatherRuntimeComponent.new()
	weather.surfaces = surfaces
	if not host.register_component(weather) or not host.start():
		push_error("Weather component startup failed")
