extends CanvasLayer
signal route_requested
var route_button: Button
var rain: ColorRect
var stats: Label
var elapsed: float = 0.0
var show_stats: bool = true

func _ready() -> void:
	layer = 5
	rain = ColorRect.new()
	rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rain)
	rain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/storm_rain.gdshader")
	rain.material = mat
	stats = Label.new()
	stats.position = Vector2(16.0, 48.0)
	stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stats.add_theme_font_size_override("font_size", 20)
	stats.add_theme_color_override("font_outline_color", Color.BLACK)
	stats.add_theme_constant_override("outline_size", 5)
	add_child(stats)
	route_button = Button.new()
	route_button.text = "Camera: orbit"
	route_button.position = Vector2(16.0, 142.0)
	route_button.custom_minimum_size = Vector2(170.0, 55.0)
	route_button.pressed.connect(func() -> void: route_requested.emit())
	add_child(route_button)
	_refresh()

func set_street_mode(street: bool) -> void:
	route_button.text = "Camera: street" if street else "Camera: orbit"

func _process(delta: float) -> void:
	elapsed += delta
	if elapsed >= 1.0:
		elapsed = 0.0
		_refresh()

func _refresh() -> void:
	stats.visible = show_stats
	stats.text = "CINEMATIC DISTRICT  |  %d FPS\n%.0f MiB static memory\nTap: time of day" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0]
