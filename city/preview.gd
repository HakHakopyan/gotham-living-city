extends Node3D
const Route = preload("res://engine/camera/camera_route.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
@onready var camera: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = $Sun
@onready var environment: Environment = $WorldEnvironment.environment
@onready var district = $District
var route_time: float = 0.0
var refresh_time: float = 0.0
var preview_hour: float = -1.0
var camera_paused: bool = false

func _ready() -> void:
	Engine.max_fps = 30
	_update_camera()
	_update_lighting()

func _process(delta: float) -> void:
	if not camera_paused:
		route_time += delta
		_update_camera()
	refresh_time += delta
	if refresh_time >= 5.0:
		refresh_time = 0.0
		_update_lighting()

func _notification(what: int) -> void:
	# Desktop preview only; WallpaperService visibility is a separate integration.
	if what == NOTIFICATION_APPLICATION_PAUSED:
		set_process(false)
	elif what == NOTIFICATION_APPLICATION_RESUMED:
		set_process(true)

func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey:
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_0: preview_hour = -1.0
		KEY_1: preview_hour = 6.0
		KEY_2: preview_hour = 12.0
		KEY_3: preview_hour = 18.0
		KEY_4: preview_hour = 0.0
		KEY_SPACE: camera_paused = not camera_paused
		_: return
	_update_lighting()

func _update_camera() -> void:
	camera.position = Route.position_at(route_time)
	camera.look_at(Route.target_at(route_time), Vector3.UP)

func _update_lighting() -> void:
	var hour: float = preview_hour if preview_hour >= 0.0 else Clock.local_hour()
	var day: float = Clock.daylight(hour)
	var dusk: float = Clock.twilight(hour)
	var sky: Color = Color("#101d35").lerp(Color("#849aaf"), day)
	sky = sky.lerp(Color("#73576a"), dusk * 0.48)
	environment.background_color = sky
	environment.ambient_light_color = Color("#536887").lerp(Color("#c5d0db"), day)
	environment.ambient_light_energy = lerpf(0.3, 0.85, day)
	environment.fog_light_color = sky
	sun.light_energy = lerpf(0.18, 1.25, day)
	sun.light_color = Color("#8caaff").lerp(Color("#fff2db"), day).lerp(Color("#ffb47d"), dusk * 0.6)
	sun.rotation_degrees = Vector3(-lerpf(28.0, 58.0, day), hour * 15.0, 0)
	district.window_material.emission_energy_multiplier = lerpf(1.3, 0.04, day)

# Tap the preview to cycle time-of-day presets on a phone.
func _unhandled_input(event: InputEvent) -> void:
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
