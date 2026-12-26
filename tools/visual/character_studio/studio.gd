extends SceneTree
## Character mode of the World Factory workbench.

const Bench = preload("bench.gd")
const CAPTURES := ["approach", "contact", "lift"]
const NAMES := ["Ходьба", "Приседание", "Прыжок", "Взять со стола", "Поднять с пола", "Сесть"]
const PROP_NAMES := ["Конверт", "Посылка", "Чашка"]
const PROP_IDS := ["envelope", "parcel", "cup"]
const VIEW_IDS := ["game", "side", "front", "hands"]

var bench: Bench
var frame_slider: HSlider
var status: Label
var play_button: Button
var ref_button: Button
var reference_layer: Control
var play := false
var time := 0.0
var frame_step := 1.0 / 30.0
var pace := 1.0
var capture_folder := ""
var report_path := ""
var ui_preview := ""
var clip_folder := ""
var clip_view := "side"
var controls: CanvasLayer

func _initialize() -> void:
	start.call_deferred()

func start() -> void:
	var profile_path := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--profile="):
			profile_path = arg.trim_prefix("--profile=")
		if arg.begins_with("--capture-dir="):
			capture_folder = arg.trim_prefix("--capture-dir=")
		if arg.begins_with("--report="):
			report_path = arg.trim_prefix("--report=")
		if arg.begins_with("--ui-preview="):
			ui_preview = arg.trim_prefix("--ui-preview=")
		if arg.begins_with("--clip-dir="):
			clip_folder = arg.trim_prefix("--clip-dir=")
		if arg.begins_with("--clip-view="):
			clip_view = arg.trim_prefix("--clip-view=")
	if clip_view not in VIEW_IDS:
		push_error("Character workbench clip view must be game, side, front or hands")
		quit(2)
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(profile_path)) if not profile_path.is_empty() else null
	if not data is Dictionary:
		push_error("Character workbench requires --profile=/absolute/path.json")
		quit(2)
		return
	root.content_scale_size = Vector2i(1280, 800)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.title = "World Factory | Студия персонажей"
	bench = Bench.new()
	root.add_child(bench)
	if not bench.setup(data, profile_path.get_base_dir()):
		push_error("Could not open character workbench profile.")
		quit(3)
		return
	if data.has("interaction"):
		bench.exercise = "stow"
		bench.reset()
	if not report_path.is_empty() or not capture_folder.is_empty() or not clip_folder.is_empty():
		await verify(data)
		return
	make_controls()
	update_scrub()
	if not ui_preview.is_empty():
		scrub(bench.frames_of_interest.contact)
		for index in range(3):
			await process_frame
			await RenderingServer.frame_post_draw
		var result := root.get_texture().get_image().save_png(ui_preview)
		quit(0 if result == OK else 5)
		return
	process_frame.connect(tick)

func set_label(parent: Control, title: String, size: int = 17) -> Label:
	var label := Label.new()
	label.text = title
	label.add_theme_font_size_override("font_size", size)
	parent.add_child(label)
	return label

func button(parent: Control, title: String, pressed: Callable) -> Button:
	var btn := Button.new()
	btn.text = title
	btn.custom_minimum_size = Vector2(70, 38)
	btn.pressed.connect(pressed)
	parent.add_child(btn)
	return btn

func options(parent: Control, values: Array, selected: int, change: Callable) -> OptionButton:
	var control := OptionButton.new()
	for name in values:
		control.add_item(name)
	control.select(selected)
	control.custom_minimum_size.y = 36
	control.item_selected.connect(change)
	parent.add_child(control)
	return control

func panel(parent: Control, anchors: Array[float], offsets: Array[float]) -> PanelContainer:
	var host := PanelContainer.new()
	parent.add_child(host)
	host.set_anchor(SIDE_LEFT, anchors[0])
	host.set_anchor(SIDE_TOP, anchors[1])
	host.set_anchor(SIDE_RIGHT, anchors[2])
	host.set_anchor(SIDE_BOTTOM, anchors[3])
	host.offset_left = offsets[0]
	host.offset_top = offsets[1]
	host.offset_right = offsets[2]
	host.offset_bottom = offsets[3]
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("#192734ed")
	bg.set_corner_radius_all(12)
	bg.content_margin_left = 16
	bg.content_margin_right = 16
	bg.content_margin_top = 12
	bg.content_margin_bottom = 12
	host.add_theme_stylebox_override("panel", bg)
	return host

func make_controls() -> void:
	controls = CanvasLayer.new()
	root.add_child(controls)
	var frame := Control.new()
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	controls.add_child(frame)

	var settings := panel(frame, [0.0, 0.0, 0.0, 0.0], [20.0, 20.0, 275.0, 390.0])
	var stack := VBoxContainer.new()
	settings.add_child(stack)
	stack.add_theme_constant_override("separation", 6)
	set_label(stack, "Студия персонажей", 20)
	set_label(stack, bench.subject, 15)
	set_label(stack, "Действие")
	var actions_list := NAMES.duplicate()
	var exercise_ids := bench.EXERCISES.duplicate()
	if bench.stow != null:
		actions_list.append("Убрать в сумку")
		exercise_ids.append("stow")
	var initial := exercise_ids.find(bench.exercise)
	options(stack, actions_list, initial, func(index):
		bench.exercise = exercise_ids[index]
		reset()
	)
	set_label(stack, "Предмет")
	options(stack, PROP_NAMES, 0, func(index):
		bench.prop_kind = PROP_IDS[index]
		reset()
	)
	set_label(stack, "Высота стола, м")
	var height := SpinBox.new()
	height.min_value = .58
	height.max_value = 1.14
	height.step = .01
	height.value = bench.table_height
	height.value_changed.connect(func(value):
		bench.table_height = value
		reset()
	)
	stack.add_child(height)
	set_label(stack, "Манера движения")
	options(stack, ["Быстрый подход", "С паузой перед захватом", "Осторожный подход"], bench.behavior, func(index):
		bench.behavior = index
		reset()
	)

	var cameras := panel(frame, [1.0, 0.0, 1.0, 0.0], [-330.0, 20.0, -20.0, 146.0])
	var camera_stack := VBoxContainer.new()
	cameras.add_child(camera_stack)
	set_label(camera_stack, "Камера")
	options(camera_stack, ["Игровая", "Сбоку", "Спереди", "Кисти и предметы"], 0, func(index): bench.set_view(VIEW_IDS[index]))
	var actions := HBoxContainer.new()
	camera_stack.add_child(actions)
	ref_button = button(actions, "Референс", toggle_reference)
	ref_button.disabled = not FileAccess.file_exists(bench.reference_path)
	var markers := CheckButton.new()
	markers.text = "Точки контакта"
	markers.toggled.connect(bench.set_markers)
	actions.add_child(markers)

	var timeline := panel(frame, [0.0, 1.0, 1.0, 1.0], [20.0, -140.0, -20.0, -20.0])
	var top := VBoxContainer.new()
	timeline.add_child(top)
	status = set_label(top, "")
	frame_slider = HSlider.new()
	frame_slider.custom_minimum_size.y = 30
	frame_slider.step = 0.0
	frame_slider.value_changed.connect(func(value):
		time = value
		update_scrub()
	)
	top.add_child(frame_slider)
	var row := HBoxContainer.new()
	top.add_child(row)
	play_button = button(row, "Старт", toggle_play)
	button(row, "В начало", func(): scrub(0.0))
	button(row, "−1 кадр", func(): scrub(time - frame_step))
	button(row, "+1 кадр", func(): scrub(time + frame_step))
	button(row, "К захвату", func(): scrub(bench.frames_of_interest.get("contact", 0.0)))
	options(row, ["×1", "×0,5", "×0,25"], 0, func(index): pace = [1.0, .5, .25][index])

func toggle_reference() -> void:
	if is_instance_valid(reference_layer):
		reference_layer.queue_free()
		reference_layer = null
		return
	var portrait := Image.load_from_file(bench.reference_path)
	if portrait == null:
		return
	play = false
	play_button.text = "Старт"
	reference_layer = Control.new()
	reference_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	controls.add_child(reference_layer)
	var overlay := panel(reference_layer, [0.0, 0.0, 1.0, 1.0], [25.0, 22.0, -25.0, -22.0])
	var column := VBoxContainer.new()
	overlay.add_child(column)
	var picture := TextureRect.new()
	picture.texture = ImageTexture.create_from_image(portrait)
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(picture)
	button(column, "Вернуться к сцене", toggle_reference)

func reset() -> void:
	bench.reset()
	scrub(0.0)

func toggle_play() -> void:
	if time >= bench.total_time() - .01:
		time = 0.0
	play = not play
	play_button.text = "Пауза" if play else "Старт"

func scrub(value: float) -> void:
	play = false
	play_button.text = "Старт"
	time = clampf(value, 0.0, bench.total_time())
	update_scrub()

func tick() -> void:
	if not play:
		return
	time = minf(time + root.get_process_delta_time()*pace, bench.total_time())
	update_scrub()
	if time >= bench.total_time():
		play = false
		play_button.text = "Старт"

func update_scrub() -> void:
	bench.update_pose(time)
	frame_slider.max_value = bench.total_time()
	frame_slider.set_value_no_signal(time)
	var label := "%0.2f / %0.2f с    Кадр %d" % [time, bench.total_time(), roundi(time / frame_step)]
	if bench.exercise == "stow":
		var states := {"stowed": "Конверт в сумке", "does_not_fit": "Конверт шире отверстия",
			"unreachable": "Конверт вне досягаемости", "blocked_at_opening": "Горловина вне досягаемости",
			"open": "Открывает сумку", "insert": "Кладёт конверт"}
		label += "    " + str(states.get(bench.metrics.stage, "Подходит к столу"))
	elif bench.exercise in ["table", "floor"]:
		if bench.metrics.attached:
			label += "    Предмет в руке"
		elif not bench.reachable:
			label += "    Предмет вне досягаемости"
		else:
			label += "    Предмет на опоре"
	status.text = label

func verify(profile: Dictionary) -> void:
	var checks := {}
	for exercise: String in bench.EXERCISES:
		bench.exercise = exercise
		bench.prop_kind = "parcel" if exercise == "floor" else "envelope"
		bench.reset()
		var poses := []
		for i in range(61):
			bench.update_pose(float(i) / 60.0 * bench.total_time())
			poses.append(bench.metrics.duplicate(true))
		checks[exercise] = poses
	for name: String in bench.PROPS:
		bench.exercise = "table"
		bench.prop_kind = name
		bench.reset()
		var shots := {}
		for key: String in ["before", "contact", "lift", "depart"]:
			bench.update_pose(bench.frames_of_interest[key])
			shots[key] = bench.metrics.duplicate(true)
		bench.update_pose(bench.frames_of_interest.contact)
		shots["repeat_equal"] = bench.metrics == shots.contact
		checks[name] = shots
	if bench.stow != null:
		checks["stow"] = verify_stow()
	bench.exercise = "table" if bench.stow == null else "stow"
	bench.prop_kind = "envelope"
	bench.reset()
	if not capture_folder.is_empty():
		if DirAccess.make_dir_recursive_absolute(capture_folder) != OK:
			push_error("Cannot create capture directory: " + capture_folder)
			quit(5)
			return
		for view: String in (["game", "side"] if bench.stow == null else ["game", "hands"]):
			bench.set_view(view)
			bench.set_markers(view == "side")
			var shots: Array = CAPTURES if bench.stow == null else ["contact", "open", "insert", "closed"]
			for key: String in shots:
				bench.update_pose(bench.frames_of_interest[key])
				await process_frame
				await RenderingServer.frame_post_draw
				var path := capture_folder.path_join("%s-%s.png" % [view, key])
				if root.get_texture().get_image().save_png(path) != OK:
					push_error("Cannot save capture: " + path)
					quit(5)
					return
	if not clip_folder.is_empty():
		if DirAccess.make_dir_recursive_absolute(clip_folder) != OK:
			push_error("Cannot create clip directory: " + clip_folder)
			quit(5)
			return
		bench.set_view(clip_view)
		bench.set_markers(false)
		for index in range(ceili(24.0*bench.total_time())):
			bench.update_pose(index/24.0)
			await process_frame
			await RenderingServer.frame_post_draw
			var result := root.get_texture().get_image().save_png(clip_folder.path_join("frame-%04d.png" % index))
			if result != OK:
				quit(5)
				return
	checks["fit_variants"] = exercise_fit_variants()
	var output := {"schema": 1, "profile": profile.character.title, "checks": checks}
	if not report_path.is_empty():
		var file := FileAccess.open(report_path, FileAccess.WRITE)
		if file == null:
			quit(4)
			return
		file.store_string(JSON.stringify(output, "  ") + "\n")
	print("CHARACTER_STUDIO_REVIEW_WRITTEN")
	quit()

func exercise_fit_variants() -> Dictionary:
	var results := {}
	var original_height := bench.table_height
	var original_reach := bench.reach_z
	var original_style := bench.behavior
	bench.exercise = "table"
	bench.prop_kind = "envelope"
	for offset: float in [-.05, .06]:
		bench.table_height = original_height + offset
		bench.reset()
		bench.update_pose(bench.frames_of_interest.contact)
		results["%0.2f_m" % bench.table_height] = bench.metrics.duplicate(true)
		# Compare the per-frame approach and an authored pause at the same table.
		if offset > 0.0:
			bench.behavior = bench.PickupStyle.PAUSED
			bench.reset()
			bench.update_pose(bench.ENTER + .38)
			results["pause"] = bench.metrics.duplicate(true)
			bench.behavior = original_style
	bench.table_height = original_height
	bench.reach_z = bench.table_edge + .61
	bench.reset()
	bench.update_pose(bench.frames_of_interest.depart)
	results["out_of_reach"] = bench.metrics.duplicate(true)
	bench.reach_z = original_reach
	bench.reset()
	return results


func verify_stow() -> Dictionary:
	var measured := {}
	var original_height := bench.table_height
	var original_reach := bench.reach_z
	var original_size := bench.stow.item_size
	bench.exercise = "stow"
	for offset: float in [-.05, .06]:
		bench.table_height = original_height + offset
		bench.reset()
		var snapshots := {}
		for key: String in ["contact", "open", "insert", "closed"]:
			bench.update_pose(bench.frames_of_interest[key])
			snapshots[key] = bench.metrics.duplicate(true)
		bench.update_pose(bench.frames_of_interest.insert)
		snapshots["repeat_equal"] = bench.metrics == snapshots.insert
		bench.update_pose(bench.stow_start() + bench.Stow.INSERT_END - .01)
		snapshots["before_release"] = bench.metrics.duplicate(true)
		var crosses_table := false
		for i in range(ceili(bench.total_time()*30.0) + 1):
			bench.update_pose(i / 30.0)
			crosses_table = crosses_table or bench.metrics.satchel_touches_table
		snapshots["satchel_touches_table"] = crosses_table
		measured["%0.2f_m" % bench.table_height] = snapshots
	bench.table_height = original_height
	bench.reach_z = bench.table_edge + .61
	bench.reset()
	bench.update_pose(bench.frames_of_interest.closed)
	measured["unreachable"] = bench.metrics.duplicate(true)
	bench.reach_z = original_reach
	bench.stow.item_size.x = bench.stow.slot.x + .05
	bench.reset()
	bench.update_pose(bench.frames_of_interest.closed)
	measured["too_wide"] = bench.metrics.duplicate(true)
	bench.stow.item_size = original_size
	return measured
