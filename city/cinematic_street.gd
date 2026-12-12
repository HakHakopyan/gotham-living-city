extends Node3D
## Diagnostic runtime candidate. Android WallpaperService integration is separate.
const World = preload("res://city/first_street_world.gd")
const Clock = preload("res://engine/lighting/day_cycle.gd")
@export var package_root: String = "res://assets/generated/street"
var street: Node3D
var elapsed: float = 0.0
var light_refresh: float = 0.0
var condition: Dictionary = {}
var fixed_hour: float = -1.0
var smoke: bool = false
var smoke_frames: int = 0
var smoke_output: String = ""
var initial_signature: String = ""

func _ready() -> void:
	Engine.max_fps=30
	var args := OS.get_cmdline_user_args()
	var renderer: String = RenderingServer.get_current_rendering_method()
	if renderer!="mobile" and not (renderer=="gl_compatibility" and args.has("--diagnostic-compat")):
		push_error("Prepared street requires Mobile; Compatibility is explicit diagnostic only")
		get_tree().quit(1)
		return
	for arg: String in args:
		if arg.begins_with("--smoke-output="):
			smoke=true
			smoke_output=arg.trim_prefix("--smoke-output=")
	street=World.new()
	add_child(street)
	if not street.build(package_root+"/runtime-layout.json",package_root+"/style.json",package_root,true):
		get_tree().quit(1)
		return
	condition=street.layout["conditions"][0].duplicate(true)
	for row: Dictionary in street.layout["conditions"]:
		if row["id"]=="wet_night":
			condition=row.duplicate(true)
			break
	if smoke:
		fixed_hour=0.0
	if street.layout.has("walk_route"):
		street.apply_view(street.layout["views"][0])
		street.set_walk_route(0.0)
	elif street.layout.has("geography"):
		street.apply_view(street.layout["views"][0])
	else:
		street.camera.fov=58.0
		street.set_route(0.0)
	_refresh_light()
	street._advance_actors(0.0)
	initial_signature=street._signature()
	print("STREET_RUNTIME_READY renderer=",renderer," resources=",street.geometry.size()," instances=",street.entity_counts.get("prepared_instances",0))

func _refresh_light() -> void:
	condition["hour"]=fixed_hour if fixed_hour>=0.0 else Clock.local_hour()
	street.apply_condition(condition, false, false)

func _process(delta: float) -> void:
	if street==null or street.camera==null:
		return
	elapsed+=minf(delta,0.1)
	if street.layout.has("walk_route"):
		street.set_walk_route(elapsed * float(street.layout["walk_route"]["speed_mps"]))
	elif not street.layout.has("geography"):
		street.set_route(elapsed*float(street.layout.get("cinematic_route",{}).get("speed_mps",3.0)))
	street._advance_actors(elapsed)
	street.advance_weather(delta)
	light_refresh+=delta
	if light_refresh>=15.0:
		light_refresh=0.0
		_refresh_light()
	if smoke:
		smoke_frames+=1
		if smoke_frames==4:
			set_process(false)
			await RenderingServer.frame_post_draw
			if initial_signature!=street._signature() or get_viewport().get_texture().get_image().save_png(smoke_output)!=OK:
				push_error("street runtime smoke failed")
				get_tree().quit(1)
				return
			print("STREET_RUNTIME_SMOKE_PASS frames=",smoke_frames," geometry=",initial_signature)
			get_tree().quit(0)

func _unhandled_key_input(event: InputEvent) -> void:
	if street==null or not event is InputEventKey or not event.pressed or event.echo:
		return
	var choice: String = ""
	match event.keycode:
		KEY_1: choice="day"
		KEY_2: choice="dusk"
		KEY_3: choice="wet_night"
		KEY_4: choice="snow_night"
		KEY_0: fixed_hour=-1.0
	for row: Dictionary in street.layout["conditions"]:
		if row["id"]==choice:
			condition=row.duplicate(true)
			fixed_hour=float(row["hour"])
			break
	_refresh_light()

func _notification(what: int) -> void:
	if what==NOTIFICATION_APPLICATION_PAUSED:
		set_process(false)
	elif what==NOTIFICATION_APPLICATION_RESUMED and street!=null and street.camera!=null:
		_refresh_light()
		set_process(true)
