extends SceneTree
## Desktop review entry point. Replay drives the same actions as the keyboard.

const Course := preload("course.gd")
const Walker := preload("walker.gd")
const FollowCamera := preload("follow_camera.gd")
const CONTROLS := {
	"walk_left": [KEY_A, KEY_LEFT],
	"walk_right": [KEY_D, KEY_RIGHT],
	"walk_up": [KEY_W, KEY_UP],
	"walk_down": [KEY_S, KEY_DOWN],
}

var viewport: SubViewport
var capture_dir := ""
var stills_dir := ""
var pending_stills: Array[String] = []
var follow: FollowCamera
var frames := 0
var title := ""
var goal_surface := ""
var input_hashes := {}
var course: Course
var walker: Walker
var hud: Label
var mode := "manual"
var stop_at := ""
var stopped_tick := 0
var report_path := ""
var started_ms: int
var start := Vector3.ZERO
var finish := Vector3.ZERO
var ticks := 0
var arrival_tick := 0
var grounded_ticks := 0
var wall_ticks := 0
var waypoint := 1
var next_checkpoint := 0
var checkpoints := PackedInt32Array()
var checkpoint_ids: Array[String] = []
var events: Array[Dictionary] = []
var completed: Array[int] = []
var last_position := Vector3.ZERO
var walked_m := 0.0
var support := ""
var obstacle_contact := false
var obstacle_position := Vector3.ZERO

func _initialize() -> void:
	started_ms = Time.get_ticks_msec()
	setup.call_deferred()

func setup() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=", true, 1)
		if pair.size() == 2:
			args[pair[0]] = pair[1]
	var fixture_file := str(args.get("--fixture", ""))
	mode = str(args.get("--mode", "manual"))
	stop_at = str(args.get("--stop-at", ""))
	report_path = str(args.get("--report", ""))
	capture_dir = str(args.get("--capture", ""))
	stills_dir = str(args.get("--stills", ""))
	if not capture_dir.is_empty() and not stills_dir.is_empty():
		fail("Choose full recording or checkpoint stills")
		return
	var media_dir := capture_dir if not capture_dir.is_empty() else stills_dir
	if not media_dir.is_empty() and (DisplayServer.get_name() == "headless" or
			DirAccess.make_dir_recursive_absolute(media_dir) != OK):
		fail("Capture needs graphical Godot and a writable directory")
		return
	if fixture_file.is_empty() or mode not in ["manual", "reference", "idle", "blocked"]:
		fail("Use --fixture=/path/to/fixture.json and optionally --mode=reference|idle|blocked")
		return
	var fixture: Variant = JSON.parse_string(FileAccess.get_file_as_string(fixture_file))
	if not fixture is Dictionary or fixture.get("schema") != 1:
		fail("Unreadable fixture schema: " + fixture_file)
		return

	title = str(fixture.get("title", "Gameplay review"))
	goal_surface = str(fixture.get("goal_surface", ""))
	if goal_surface.is_empty():
		fail("Fixture must name the goal surface")
		return
	var directory := fixture_file.get_base_dir()
	var route_file := directory.path_join(str(fixture.get("route", "")))
	var stage_file := directory.path_join(str(fixture.get("scene", "")))
	var character_file := directory.path_join(str(fixture.get("character", "")))
	var route: Variant = JSON.parse_string(FileAccess.get_file_as_string(route_file))
	if not route is Dictionary or route.get("schema") != 1 or not route.get("route_xyz_m") is Array:
		fail("Unreadable walk route")
		return
	var stage := Course.load_model(stage_file)
	var model := Course.load_model(character_file)
	if stage == null or model == null:
		fail("Could not import scene and character GLBs")
		return

	input_hashes = {
		"fixture": FileAccess.get_sha256(fixture_file),
		"scene": FileAccess.get_sha256(stage_file),
		"character": FileAccess.get_sha256(character_file),
		"route": FileAccess.get_sha256(route_file),
	}
	course = Course.new()
	if media_dir.is_empty():
		root.add_child(course)
	else:
		viewport = SubViewport.new()
		viewport.size = Vector2i(960, 600)
		viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(viewport)
		viewport.add_child(course)
		RenderingServer.render_loop_enabled = false
		process_frame.connect(draw_frame)
		RenderingServer.frame_post_draw.connect(capture_frame)
	if not course.configure(stage, route["route_xyz_m"], fixture):
		fail("Could not configure walk surface")
		return
	walker = Walker.new()
	course.add_child(walker)
	model.rotation_degrees.y = float(fixture.get("model_yaw_degrees", 0.0))
	if not walker.setup(model, fixture["clips"]):
		fail("Could not configure character animation")
		return

	start = course.path[0]
	finish = course.path[-1]
	last_position = start
	walker.position = start + Vector3.UP * .07
	var forward := planar_direction(course.path[1] - start).normalized()
	walker.face(forward, 1.0)
	if not load_checkpoints(fixture.get("checkpoints", [
		{"id": "checkpoint-1", "fraction": .32},
		{"id": "checkpoint-2", "fraction": .62},
		{"id": "checkpoint-3", "fraction": .85},
	])):
		fail("Checkpoints need unique safe IDs and increasing interior route fractions")
		return
	var known_stop := stop_at in ["start", "finish"] or stop_at in checkpoint_ids
	if not stop_at.is_empty() and (mode != "reference" or not known_stop):
		fail("--stop-at needs reference mode and a known checkpoint")
		return
	bind_controls()
	if mode == "blocked":
		add_obstacle()
	add_camera(forward)
	physics_frame.connect(tick)

func load_checkpoints(entries: Variant) -> bool:
	if not entries is Array or entries.is_empty() or entries.size() > 24:
		return false
	var pattern := RegEx.create_from_string("^[a-z][a-z0-9-]{0,43}$")
	var previous := 0
	for entry: Variant in entries:
		if not entry is Dictionary or not entry.get("id") is String or not entry.get("fraction") is float:
			return false
		var id: String = entry.id
		var fraction: float = entry.fraction
		var reserved := id in ["start", "finish", "obstacle"]
		if pattern.search(id) == null or id in checkpoint_ids or reserved:
			return false
		if not is_finite(fraction) or fraction <= 0.0 or fraction >= 1.0:
			return false
		var sample := roundi((course.path.size() - 1) * fraction)
		if sample <= previous or sample >= course.path.size() - 1:
			return false
		previous = sample
		checkpoints.append(sample)
		checkpoint_ids.append(id)
	return true

func bind_controls() -> void:
	for action: String in CONTROLS:
		InputMap.add_action(action, 0.0)
		for key: Key in CONTROLS[action]:
			var event := InputEventKey.new()
			event.physical_keycode = key
			InputMap.action_add_event(action, event)

func add_camera(forward: Vector3) -> void:
	follow = FollowCamera.new()
	course.add_child(follow)
	follow.setup(walker, forward)
	if DisplayServer.get_name() == "headless":
		return
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	follow.make_current()
	var overlay := CanvasLayer.new()
	if viewport == null:
		root.add_child(overlay)
	else:
		viewport.add_child(overlay)
	hud = Label.new()
	hud.position = Vector2(18, 12)
	hud.add_theme_font_size_override("font_size", 20)
	hud.add_theme_color_override("font_outline_color", Color("#151321"))
	hud.add_theme_constant_override("outline_size", 6)
	hud.text = title + ("    WASD / стрелки" if mode == "manual" else "")
	overlay.add_child(hud)

func add_obstacle() -> void:
	obstacle_position = course.path[mini(14, course.path.size() - 2)]
	var barrier := StaticBody3D.new()
	barrier.set_meta("surface", "test barrier")
	course.add_child(barrier)
	var forward := planar_direction(obstacle_position - start).normalized()
	barrier.position = obstacle_position + Vector3.UP * .84
	barrier.rotation.y = atan2(-forward.x, -forward.z)
	var box := BoxShape3D.new()
	box.size = Vector3(3.0, 1.7, .30)
	var collider := CollisionShape3D.new()
	collider.shape = box
	barrier.add_child(collider)

func planar_direction(vector: Vector3) -> Vector3:
	return Vector3(vector.x, 0.0, vector.z)

func set_direction(direction: Vector3) -> void:
	var strengths := [-direction.x, direction.x, -direction.z, direction.z]
	var index := 0
	for action: String in CONTROLS:
		var strength: float = strengths[index]
		if strength > .0001:
			Input.action_press(action, strength)
		else:
			Input.action_release(action)
		index += 1

func intended_direction() -> Vector3:
	while waypoint < course.path.size() - 1:
		var ahead := planar_direction(course.path[waypoint] - walker.position)
		if ahead.length() > .36:
			break
		waypoint += 1
	var offset := planar_direction(course.path[waypoint] - walker.position)
	var pace := clampf(offset.length() / .34, .18, 1.0) if waypoint == course.path.size() - 1 else 1.0
	return offset.normalized() * pace

func floor_name() -> String:
	var query := PhysicsRayQueryParameters3D.create(walker.position + Vector3.UP * .22,
		walker.position - Vector3.UP * .34, 1)
	var hit := course.get_world_3d().direct_space_state.intersect_ray(query)
	return str(hit.collider.get_meta("surface", "")) if not hit.is_empty() else ""

func tick() -> void:
	if stopped_tick > 0:
		set_direction(Vector3.ZERO)
		if pending_stills.is_empty():
			finish_test(true, "Stopped for checkpoint inspection")
		return
	ticks += 1
	var now := walker.position
	if not now.is_finite() or now.y < -1.0:
		if mode == "manual":
			walker.position = start + Vector3.UP * .07
			walker.velocity = Vector3.ZERO
			walker.face(planar_direction(course.path[1] - start).normalized(), 1.0)
		else:
			finish_test(false, "Character fell below the route or left finite coordinates")
		return
	walked_m += planar_direction(now - last_position).length()
	last_position = now
	if walker.is_on_floor():
		grounded_ticks += 1
		if grounded_ticks == 1:
			record_event("start")
	if walker.is_on_wall():
		wall_ticks += 1
		for i in walker.get_slide_collision_count():
			var collider := walker.get_slide_collision(i).get_collider()
			if collider != null and collider.get_meta("surface", "") == "test barrier" and not obstacle_contact:
				obstacle_contact = true
				record_event("obstacle")
	if next_checkpoint < checkpoints.size():
		var checkpoint := course.path[checkpoints[next_checkpoint]]
		if planar_direction(now - checkpoint).length() < .68 and walker.is_on_floor():
			completed.append(ticks)
			record_event(checkpoint_ids[next_checkpoint])
			next_checkpoint += 1
	if arrival_tick == 0 and planar_direction(now - finish).length() < .35 and walker.is_on_floor():
		var surface := floor_name()
		if surface == goal_surface:
			support = surface
			arrival_tick = ticks
			record_event("finish")
			if hud != null:
				hud.text = title + " · цель достигнута"
	match mode:
		"manual":
			if Input.is_physical_key_pressed(KEY_ESCAPE):
				quit()
		"reference":
			if arrival_tick > 0:
				set_direction(Vector3.ZERO)
				if ticks - arrival_tick >= 60:
					var success := completed.size() == checkpoints.size() and grounded_ticks > ticks * .94
					finish_test(success, "Checked ordered checkpoints, grounding and goal surface")
			elif ticks > 60 * 44:
				finish_test(false, "Timed out before reaching the goal surface")
			else:
				set_direction(intended_direction())
		"idle":
			if ticks == 180:
				finish_test(walked_m < .05 and arrival_tick == 0, "Character stayed at the start without input")
		"blocked":
			set_direction(planar_direction(obstacle_position - start).normalized())
			if ticks == 300:
				var axis := planar_direction(obstacle_position - start).normalized()
				var before_barrier := axis.dot(walker.position - obstacle_position) < -.23
				finish_test(walked_m > .7 and before_barrier and obstacle_contact and arrival_tick == 0,
					"Input reaches the test barrier and the capsule cannot cross it")

func coordinates(point: Vector3) -> Array[float]:
	return [snappedf(point.x, .001), snappedf(point.y, .001), snappedf(point.z, .001)]

func record_event(id: String) -> void:
	var event := {
		"id": id,
		"tick": ticks,
		"position_m": coordinates(walker.position),
		"velocity_m_s": coordinates(walker.get_real_velocity()),
		"animation": walker.playing,
		"surface": floor_name(),
		"camera_distance_m": snappedf(follow.distance, .001),
	}
	if not stills_dir.is_empty():
		event["still"] = id + ".jpg"
		pending_stills.append(id)
	events.append(event)
	if id == stop_at:
		stopped_tick = ticks

func draw_frame() -> void:
	if not capture_dir.is_empty() or not pending_stills.is_empty():
		RenderingServer.force_draw(false)

func capture_frame() -> void:
	var image := viewport.get_texture().get_image()
	if not stills_dir.is_empty():
		for id in pending_stills:
			if image.save_jpg(stills_dir.path_join(id + ".jpg"), .9) != OK:
				fail("Cannot save checkpoint: " + id)
				return
		pending_stills.clear()
		return
	if image.save_jpg(capture_dir.path_join("frame-%04d.jpg" % frames), .88) != OK:
		fail("Cannot save gameplay frame")
		return
	frames += 1

func fail(message: String) -> void:
	printerr(message)
	quit(2)

func finish_test(success: bool, message: String) -> void:
	set_direction(Vector3.ZERO)
	if viewport != null:
		process_frame.disconnect(draw_frame)
		RenderingServer.frame_post_draw.disconnect(capture_frame)
		if not capture_dir.is_empty() and absf(frames - ticks * .5) > 2.0:
			success = false
			message = "Capture did not cover the physics run at 30 FPS"

	var report := {
		"schema": 1,
		"scenario": mode,
		"stop_at": stop_at,
		"inputs_sha256": input_hashes,
		"pass": success,
		"reason": message,
		"physics_ticks": ticks,
		"capture_frames": frames,
		"arrived_tick": arrival_tick,
		"ordered_checkpoint_ticks": completed,
		"moved_m": snappedf(walked_m, .001),
		"horizontal_remaining_m": snappedf(planar_direction(walker.position - finish).length(), .001),
		"grounded_ticks": grounded_ticks,
		"wall_ticks": wall_ticks,
		"support_at_goal": support,
		"test_barrier_contact": obstacle_contact,
		"collision_meshes": course.mesh_count,
		"checkpoints": events,
		"camera": {
			"min_available_m": snappedf(follow.min_clearance, .001) if is_finite(follow.min_clearance) else null,
			"limited_ticks": follow.limited_ticks,
		},
		"elapsed_wall_ms": Time.get_ticks_msec() - started_ms,
	}
	var encoded := JSON.stringify(report, "\t")
	print(encoded)
	if not report_path.is_empty():
		var file := FileAccess.open(report_path, FileAccess.WRITE)
		if file == null:
			fail("Cannot write report: " + report_path)
			return
		file.store_line(encoded)
	quit(0 if success else 1)
