extends Node3D
const Route = preload("res://engine/camera/camera_route.gd")
const StreetRoute = preload("res://engine/camera/street_route.gd")
const Layout = preload("res://city/district_layout.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
@onready var camera: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = $Sun
@onready var environment: Environment = $WorldEnvironment.environment
@onready var district = $District
var route_time: float = 0.0
var refresh_time: float = 0.0
var preview_hour: float = -1.0
var camera_paused: bool = false
var camera_mode: int = 0 # orbit, street, hero
var hero_center: Vector3 = Vector3.ZERO
var storm_time: float = 0.0
var base_sun_energy: float = 0.18
var sky_material: ShaderMaterial
var lightning_enabled: bool = false
var benchmark_start_ms: int = -1
var benchmark_frames: int = 0
const BENCHMARK_MS: int = 15000
const PREVIEW_FPS: int = 30

func _ready() -> void:
	Engine.max_fps = PREVIEW_FPS
	sky_material = ShaderMaterial.new()
	sky_material.shader = preload("res://shaders/storm_sky.gdshader")
	var sky_resource := Sky.new()
	sky_resource.sky_material = sky_material
	environment.sky = sky_resource
	environment.background_mode = Environment.BG_SKY
	$StormOverlay.route_requested.connect(_toggle_route)
	$StormOverlay.material_requested.connect(_toggle_material)
	$StormOverlay.pause_requested.connect(_toggle_camera_pause)
	$StormOverlay.benchmark_requested.connect(_start_benchmark)
	$StormOverlay.set_material_state(district.pbr_enabled, district.pbr_available)
	for b: Dictionary in Layout.buildings():
		if b["id"]=="old_01":
			hero_center=Vector3(float(b["x"]),0.0,float(b["z"]))
			break
	if ResourceLoader.exists("res://assets/generated/old_01.glb"):
		camera_mode=2
	$StormOverlay.set_camera_mode(camera_mode)
	_update_camera()
	_update_lighting()

func _process(delta: float) -> void:
	if not camera_paused:
		route_time += delta
		_update_camera()
	_tick_benchmark()
	storm_time += delta
	var phase: float = fposmod(storm_time, 37.0)
	var flash: float = maxf(0.0, 1.0 - absf(phase - 30.0) / 0.14) if lightning_enabled else 0.0
	sun.light_energy = base_sun_energy + flash * 1.8
	refresh_time += delta
	if refresh_time >= 5.0:
		refresh_time = 0.0
		_update_lighting()

func _notification(what: int) -> void:
	# Desktop preview only; WallpaperService visibility is a separate integration.
	if what == NOTIFICATION_APPLICATION_PAUSED:
		if benchmark_start_ms >= 0:
			_finish_benchmark(true)
		set_process(false)
	elif what == NOTIFICATION_APPLICATION_RESUMED:
		set_process(true)
		if is_node_ready():
			_update_lighting()

func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey:
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo or benchmark_start_ms >= 0:
		return
	match key.keycode:
		KEY_0: preview_hour = -1.0
		KEY_1: preview_hour = 6.0
		KEY_2: preview_hour = 12.0
		KEY_3: preview_hour = 18.0
		KEY_4: preview_hour = 0.0
		KEY_SPACE: _toggle_camera_pause()
		KEY_L: lightning_enabled = not lightning_enabled
		KEY_C: _toggle_route()
		KEY_M: _toggle_material()
		KEY_B: _start_benchmark()
		_: return
	_update_lighting()

func _toggle_material() -> void:
	if benchmark_start_ms >= 0:
		return
	district.set_pbr_enabled(not district.pbr_enabled)
	$StormOverlay.set_material_state(district.pbr_enabled, district.pbr_available)

func _toggle_camera_pause() -> void:
	if benchmark_start_ms >= 0:
		return
	camera_paused = not camera_paused
	$StormOverlay.set_paused(camera_paused)

func _start_benchmark() -> void:
	if benchmark_start_ms >= 0:
		return
	benchmark_frames = 0
	benchmark_start_ms = Time.get_ticks_msec()
	Engine.max_fps = 0
	$StormOverlay.set_benchmark_status(true, "Uncapped test (VSync retained)")

func _tick_benchmark() -> void:
	if benchmark_start_ms < 0:
		return
	benchmark_frames += 1
	if Time.get_ticks_msec() - benchmark_start_ms >= BENCHMARK_MS:
		_finish_benchmark(false)

func _finish_benchmark(cancelled: bool) -> void:
	var duration_ms: float = float(Time.get_ticks_msec() - benchmark_start_ms)
	benchmark_start_ms = -1
	Engine.max_fps = PREVIEW_FPS
	if cancelled or duration_ms <= 0.0 or benchmark_frames <= 0:
		$StormOverlay.set_benchmark_status(false, "Test cancelled; 30 FPS limit")
		return
	var fps: float = float(benchmark_frames) * 1000.0 / duration_ms
	var interval: float = duration_ms / float(benchmark_frames)
	$StormOverlay.set_benchmark_status(false, "Test: %.1f FPS | %.1f ms avg" % [fps, interval])

func _exit_tree() -> void:
	Engine.max_fps = PREVIEW_FPS

func _toggle_route() -> void:
	if benchmark_start_ms >= 0:
		return
	camera_mode = (camera_mode+1)%3
	route_time = 0.0
	$StormOverlay.set_camera_mode(camera_mode)
	_update_camera()

func _update_camera() -> void:
	if camera_mode==2:
		camera.fov=49.0
		camera.position=Route.hero_position_at(route_time,hero_center)
		camera.look_at(Route.hero_target(hero_center),Vector3.UP)
		return
	camera.fov=70.0
	camera.position=StreetRoute.position_at(route_time) if camera_mode==1 else Route.position_at(route_time)
	var target: Vector3=StreetRoute.target_at(route_time) if camera_mode==1 else Route.target_at(route_time)
	camera.look_at(target,Vector3.UP)

func _update_lighting() -> void:
	var hour: float = preview_hour if preview_hour >= 0.0 else Clock.local_hour()
	var day: float = Clock.daylight(hour)
	var dusk: float = Clock.twilight(hour)
	var sky: Color = Color("#101d35").lerp(Color("#849aaf"), day)
	sky = sky.lerp(Color("#73576a"), dusk * 0.48)
	environment.background_color = sky
	sky_material.set_shader_parameter("horizon", sky)
	sky_material.set_shader_parameter("zenith", sky.darkened(0.65))
	sky_material.set_shader_parameter("daylight", day)
	environment.ambient_light_color = Color("#536887").lerp(Color("#c5d0db"), day)
	environment.ambient_light_energy = lerpf(0.43, 0.68, day)
	environment.fog_light_color = sky
	environment.fog_density = lerpf(0.0014, 0.0018, day)
	base_sun_energy = lerpf(0.32, 1.1, day)
	sun.light_energy = base_sun_energy
	sun.light_color = Color("#8caaff").lerp(Color("#fff2db"), day).lerp(Color("#ffb47d"), dusk * 0.6)
	sun.rotation_degrees = Vector3(-lerpf(28.0, 58.0, day), hour * 15.0, 0)
	district.set_daylight(day, hour)
	$Horizon.set_daylight(day)

# Tap the preview to cycle time-of-day presets on a phone.
func _unhandled_input(event: InputEvent) -> void:
	if benchmark_start_ms >= 0:
		return
	if event is InputEventScreenTouch and event.pressed:
		if preview_hour < 0.0:
			preview_hour = 6.0
		elif preview_hour == 6.0:
			preview_hour = 12.0
		elif preview_hour == 12.0:
			preview_hour = 18.0
		elif preview_hour == 18.0:
			preview_hour = 0.0
		else:
			preview_hour = -1.0
		_update_lighting()
