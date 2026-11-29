extends CanvasLayer
signal route_requested
signal material_requested
signal pause_requested
signal benchmark_requested

var route_button: Button
var material_button: Button
var pause_button: Button
var benchmark_button: Button
var rain: ColorRect
var stats: Label
var elapsed: float = 0.0
var benchmark_text: String = "30 FPS limit"
var material_text: String = "Loading materials"

func _ready() -> void:
	layer = 5
	rain = ColorRect.new()
	rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rain)
	rain.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/storm_rain.gdshader")
	rain.material = mat

	var panel := VBoxContainer.new()
	panel.position = Vector2(16.0, 48.0)
	panel.add_theme_constant_override("separation", 6)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	stats = Label.new()
	stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stats.add_theme_font_size_override("font_size", 20)
	stats.add_theme_color_override("font_outline_color", Color.BLACK)
	stats.add_theme_constant_override("outline_size", 5)
	panel.add_child(stats)

	var row := HBoxContainer.new()
	panel.add_child(row)
	route_button = _button(row, "Camera: orbit", func() -> void: route_requested.emit())
	pause_button = _button(row, "Pause", func() -> void: pause_requested.emit())
	var row2 := HBoxContainer.new()
	panel.add_child(row2)
	material_button = _button(row2, "Materials", func() -> void: material_requested.emit())
	benchmark_button = _button(row2, "Benchmark 15s", func() -> void: benchmark_requested.emit())
	_refresh()

func _button(parent: Control, title: String, callback: Callable) -> Button:
	var b := Button.new()
	b.text = title
	b.custom_minimum_size = Vector2(125.0, 48.0)
	b.add_theme_font_size_override("font_size", 18)
	b.pressed.connect(callback)
	parent.add_child(b)
	return b

func set_street_mode(street: bool) -> void:
	route_button.text = "Camera: street" if street else "Camera: orbit"

func set_paused(paused: bool) -> void:
	pause_button.text = "Resume" if paused else "Pause"

func set_material_state(enabled: bool, available: bool) -> void:
	material_text = "PBR: CC0 maps" if enabled else "Procedural materials"
	material_button.text = "Use procedural" if enabled else "Use PBR"
	material_button.disabled = not available
	if not available:
		material_text = "PBR maps absent (local fallback)"
	_refresh()

func set_benchmark_status(active: bool, message: String) -> void:
	benchmark_button.text = "Testing..." if active else "Benchmark 15s"
	benchmark_button.disabled = active
	route_button.disabled = active
	pause_button.disabled = active
	var root := get_tree().current_scene
	if root != null and not active:
		material_button.disabled = not root.get_node("District").pbr_available
	elif active:
		material_button.disabled = true
	benchmark_text = message
	_refresh()

func _process(delta: float) -> void:
	elapsed += delta
	if elapsed >= 0.5:
		elapsed = 0.0
		_refresh()

func _refresh() -> void:
	stats.text = "PBR STREET  |  %d FPS\n%.0f MiB static memory\n%s\n%s\nTap scene: time of day" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, material_text, benchmark_text]
