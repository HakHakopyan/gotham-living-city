extends Node3D
## Repeatable character exercises. All dimensions use metres.

const Puppet = preload("puppet.gd")
const Stow = preload("stow_interaction.gd")
const EXERCISES := ["walk", "crouch", "jump", "table", "floor", "sit"]
const PROPS := {
	"envelope": Vector3(.20, .012, .105),
	"parcel": Vector3(.18, .10, .135),
	"cup": Vector3(.082, .105, .082),
}
const VIEW_OFFSETS := {
	"game": Vector3(2.55, 1.65, -4.25),
	"side": Vector3(-4.6, .9, .15),
	"front": Vector3(.2, 1.05, 4.8),
	"hands": Vector3(1.65, .61, 1.08),
}
const ENTER := 1.65
const HANDLE_LIMIT := .028
enum PickupStyle { QUICK, PAUSED, CAREFUL }

var actor: Puppet
var stow: Stow
var stow_reachable := false
var camera: Camera3D
var table: Node3D
var counter: MeshInstance3D
var table_legs: Array[MeshInstance3D] = []
var seat: Node3D
var prop: MeshInstance3D
var grip_marker: MeshInstance3D
var target_marker: MeshInstance3D
var subject := ""
var reference_path := ""
var exercise := "table"
var prop_kind := "envelope"
var behavior := PickupStyle.QUICK
var table_height := .87
var table_edge := .22
var reach_x := -.19
var reach_z := .34
var floor_z := .35
var floor_x := -.30
var prop_position := Vector3.ZERO
var grab_phase := .45
var reachable := false
var metrics := {}
var frames_of_interest := {}

func setup(profile: Dictionary, base: String) -> bool:
	if profile.get("schema") != 1 or not profile.get("bones") is Dictionary or not profile.get("clips") is Dictionary:
		push_error("Character workbench profile must map bones and clips")
		return false
	var characters: Variant = profile.get("character")
	if not characters is Dictionary:
		return false
	subject = str(characters.get("title", ""))
	if characters.get("pickup_style") == "careful":
		behavior = PickupStyle.CAREFUL
	reference_path = resolve(base, str(characters.get("reference", "")))
	var glb := resolve(base, str(characters.get("model", "")))
	if glb.is_empty() or not FileAccess.file_exists(glb):
		push_error("Missing rigged GLB from workbench profile")
		return false
	var dimensions: Dictionary = profile.get("fixtures", {})
	table_height = float(dimensions.get("table_height_m", table_height))
	table_edge = float(dimensions.get("table_edge_m", table_edge))
	reach_x = float(dimensions.get("target_x_m", reach_x))
	reach_z = float(dimensions.get("target_z_m", reach_z))
	floor_z = float(dimensions.get("floor_target_z_m", floor_z))
	floor_x = float(dimensions.get("floor_target_x_m", floor_x))
	if table_height < .50 or table_height > 1.25 or reach_z <= table_edge:
		return false
	actor = Puppet.new()
	add_child(actor)
	if not actor.configure(glb, profile.clips, profile.bones):
		return false
	actor.scale = Vector3.ONE * clampf(float(characters.get("scale", 1.0)), .5, 1.35)
	if profile.has("interaction"):
		var interaction: Variant = profile.interaction
		if not interaction is Dictionary or not actor.joints.has_all(["free_shoulder", "free_elbow", "free_wrist", "free_finger"]):
			push_error("Character workbench stow needs a definition, model and free-hand bone map.")
			return false
		var definition := resolve(base, str(interaction.get("definition", "")))
		stow = Stow.new()
		add_child(stow)
		if definition.is_empty() or not stow.configure(JSON.parse_string(FileAccess.get_file_as_string(definition)),
			resolve(base, str(interaction.get("model", "")))):
			return false
	add_stage()
	reset()
	return true

func resolve(base: String, path: String) -> String:
	if path.is_empty():
		return ""
	return path if path.is_absolute_path() else base.path_join(path).simplify_path()

func material(color: String, roughness := .76) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color)
	mat.roughness = roughness
	return mat

func box(parent: Node3D, size: Vector3, location: Vector3, surface: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = surface
	var obj := MeshInstance3D.new()
	obj.mesh = mesh
	obj.position = location
	parent.add_child(obj)
	return obj

func add_stage() -> void:
	var ground := material("#3b4c5f")
	box(self, Vector3(24, .12, 24), Vector3(0, -.06, 0), ground)
	var line := material("#4e6072")
	for i in range(-9, 10):
		box(self, Vector3(9, .002, .005), Vector3(0, .001, i*.5), line)
		box(self, Vector3(.005, .002, 9), Vector3(i*.5, .001, 0), line)
	var wood := material("#594031")
	var metal := material("#213540")
	table = Node3D.new()
	add_child(table)
	counter = box(table, Vector3(.88, .04, .63), Vector3(0, 0, table_edge + .315), wood)
	for x: float in [-.36, .36]:
		for z: float in [.08, .55]:
			table_legs.append(box(table, Vector3(.035, 1, .035), Vector3(x, .50, table_edge + z), metal))
	seat = Node3D.new()
	add_child(seat)
	box(seat, Vector3(.43, .035, .43), Vector3(0, .435, -.31), wood)
	box(seat, Vector3(.43, .27, .034), Vector3(0, .70, -.52), wood)
	for x: float in [-.17, .17]:
		for z: float in [-.47, -.15]:
			box(seat, Vector3(.034, .416, .034), Vector3(x, .208, z), metal)
	prop = MeshInstance3D.new()
	add_child(prop)
	target_marker = dot("#447df7", .015)
	grip_marker = dot("#ffc574", .016)
	target_marker.hide()
	grip_marker.hide()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#192435")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#b5c6e6")
	env.ambient_light_energy = .60
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var key := DirectionalLight3D.new()
	key.light_color = Color("#ffd6aa")
	key.light_energy = 1.25
	key.shadow_enabled = true
	key.rotation_degrees = Vector3(-48, -32, 0)
	add_child(key)
	camera = Camera3D.new()
	camera.fov = 41
	add_child(camera)
	camera.current = true
	set_view("game")

func dot(color: String, radius: float) -> MeshInstance3D:
	var obj := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = radius
	ball.height = radius * 2
	obj.mesh = ball
	var ink := material(color)
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	obj.material_override = ink
	obj.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
	return obj

func set_view(choice: String) -> void:
	var focus := Vector3(.02, 1.04, .05) if choice == "hands" else Vector3(0, .91, -.42)
	camera.position = focus + VIEW_OFFSETS[choice]
	camera.look_at(focus)

func set_markers(visible: bool) -> void:
	target_marker.visible = visible and exercise in ["table", "floor", "stow"]
	grip_marker.visible = visible and exercise in ["table", "floor", "stow"]

func reset() -> void:
	table.visible = on_table()
	seat.visible = exercise == "sit"
	prop.visible = exercise in ["table", "floor", "stow"]
	var size: Vector3 = stow.item_size if exercise == "stow" else PROPS[prop_kind]
	if exercise != "stow" and prop_kind == "cup":
		var cup := CylinderMesh.new()
		cup.top_radius = size.x * .50
		cup.bottom_radius = size.x * .39
		cup.height = size.y
		prop.mesh = cup
	else:
		var shape := BoxMesh.new()
		shape.size = size
		prop.mesh = shape
	prop.material_override = material("#dabc87" if prop_kind == "envelope" else "#aa743e")
	counter.position.y = table_height - .02
	for leg in table_legs:
		leg.scale.y = table_height - .04
		leg.position.y = (table_height - .04)*.5
	prop_position = Vector3(reach_x if on_table() else floor_x, size.y*.5 + (table_height if on_table() else 0.004),
		reach_z if on_table() else floor_z)
	reachable = false
	frames_of_interest.clear()
	if prop.visible:
		find_contact()
	if stow != null:
		stow.visible = exercise in ["stow", "walk", "crouch"]
		stow_reachable = false
		if exercise == "stow" and reachable and stow.fits():
			stow_reachable = check_stow_reach()
		if stow.visible:
			var anchors: Array[Vector3] = []
			for index in range(ceili(total_time() * 60.0) + 1):
				pose_actor(index / 60.0)
				anchors.append(actor.position_of("pelvis"))
			stow.cache_swing(anchors, 1.0 / 60.0)
	update_pose(0.0)

func on_table() -> bool:
	return exercise in ["table", "stow"]

func pickup_role() -> String:
	return "table" if exercise == "stow" else exercise

func stow_start() -> float:
	return approach_seconds() + pause_at_target() + minf(
		actor.duration("table"), grab_phase * actor.duration("table") + .36) / pickup_rate()

func pickup_target() -> Vector3:
	if exercise == "stow":
		return prop_position + stow.grip_m
	return prop_position + Vector3.UP * prop_grip_height()

func find_contact() -> void:
	actor.position = Vector3.ZERO
	actor.rotation.y = 0.0
	var best := INF
	var wanted := pickup_target()
	# Resolve contact at a reachable frame while favouring the authored hand path.
	for i in range(12, 45):
		var phase := i / 64.0
		actor.sample(pickup_role(), phase * actor.duration(pickup_role()))
		actor.lean(pickup_lean())
		var original := actor.grip_frame().origin.distance_to(wanted)
		actor.reach_to(wanted, 1.0)
		var residual := actor.grip_frame().origin.distance_to(wanted)
		var crossing := maxf(-table_clearance(), 0.0) if on_table() else 0.0
		var cost := residual * 32.0 + crossing * 12.0 + original + absf(phase-.48)*.2
		if cost < best:
			best = cost
			grab_phase = phase
	var grab := grab_phase * actor.duration(pickup_role())
	actor.sample(pickup_role(), grab)
	actor.lean(pickup_lean())
	actor.reach_to(wanted, 1.0)
	reachable = actor.grip_frame().origin.distance_to(wanted) <= HANDLE_LIMIT
	var from := approach_seconds() + pause_at_target()
	var rate := pickup_rate()
	frames_of_interest = {"approach": approach_seconds() * .45, "before": from + (grab - .12) / rate,
		"contact": from + grab / rate, "lift": from + (grab + .21) / rate, "depart": total_time() - .56}
	if exercise == "stow":
		frames_of_interest["open"] = stow_start() + Stow.OPEN_END
		frames_of_interest["insert"] = stow_start() + Stow.INSERT_END
		frames_of_interest["closed"] = stow_start() + Stow.CLOSE_END

func pickup_lean() -> float:
	return .43 if exercise == "floor" else clampf(.85 - .55 * table_height, .20, .52)

func prop_grip_height() -> float:
	return float(PROPS[prop_kind].y) * .5 + .012

func pause_at_target() -> float:
	return [.12, .62, .68][behavior]

func approach_seconds() -> float:
	return 2.40 if behavior == PickupStyle.CAREFUL else ENTER

func pickup_rate() -> float:
	return .74 if behavior == PickupStyle.CAREFUL else 1.0

func total_time() -> float:
	match exercise:
		"walk": return actor.duration("walk") * 2
		"crouch": return actor.duration("crouch") + .78 + actor.duration("rise")
		"jump": return .4 + actor.duration("jump") + actor.duration("land")
		"sit": return actor.duration("sit") + 1.05 + actor.duration("stand")
		"stow": return stow_start() + Stow.DURATION
		_:
			var depart_seconds := 2.25 if behavior == PickupStyle.CAREFUL else 1.50
			return approach_seconds() + pause_at_target() + actor.duration(exercise) / pickup_rate() + depart_seconds

func pose_actor(time: float) -> void:
	actor.position = Vector3.ZERO
	actor.rotation.y = 0.0
	if exercise == "stow" and time >= stow_start():
		var final_pickup_time := (stow_start() - approach_seconds() - pause_at_target()) * pickup_rate()
		var t := time - stow_start()
		actor.position.z = -.16 * smoothstep(.06, .46, t)
		actor.blend("table", final_pickup_time, "idle", 0.0, smoothstep(0.0, .28, t))
		guide_hand(final_pickup_time, grab_phase * actor.duration("table"))
	elif prop.visible:
		play_pickup(time)
	else:
		play_movement(time)

func update_pose(seconds: float) -> void:
	var time := clampf(seconds, 0.0, total_time())
	pose_actor(time)
	if stow != null and stow.visible:
		var spring := stow.swing_at(time * 60.0)
		var stage_time := maxf(time - stow_start(), 0.0) if exercise == "stow" and stow_reachable else 0.0
		stow.carry_at(actor, actor.position_of("pelvis"), stage_time, spring)
		if exercise == "stow" and time >= stow_start():
			update_stow(stage_time)
		metrics["satchel_swing_m"] = spring.length()
		if exercise == "stow":
			metrics["satchel_touches_table"] = stow.touches(counter.global_transform * counter.get_aabb())
	var hand := actor.grip_frame()
	grip_marker.position = hand.origin
	target_marker.position = pickup_target()
	metrics["hand_position_m"] = array(hand.origin)
	metrics["hip_y_m"] = actor.position_of("pelvis").y
	metrics["foot_y_m"] = minf(actor.position_of("left_foot").y, actor.position_of("right_foot").y)
	metrics["prop_position_m"] = array(prop.position)
	metrics["hand_to_target_m"] = hand.origin.distance_to(target_marker.position)
	metrics["reachable"] = reachable

func play_movement(time: float) -> void:
	metrics = {"stage": exercise, "attached": false}
	match exercise:
		"walk":
			actor.position.z = -1.5 + time * .98
			actor.sample("walk", time, true)
		"crouch":
			play_hold(time, "crouch", "crouch_idle", .78, "rise")
		"jump":
			if time < .4:
				actor.blend("idle", 0.0, "jump", 0.0, time / .4)
			elif time < .4 + actor.duration("jump"):
				var airtime := time - .4
				var progress := clampf((airtime / actor.duration("jump") - .08) / .86, 0.0, 1.0)
				actor.position.y = .28 * sin(PI * progress)
				actor.sample("jump", airtime)
			else:
				actor.sample("land", time - .4 - actor.duration("jump"))
		"sit":
			play_hold(time, "sit", "seat", 1.05, "stand")

func play_hold(time: float, enter: String, hold: String, seconds: float, exit: String) -> void:
	var after := time - actor.duration(enter)
	if after <= 0:
		actor.sample(enter, time)
	elif after < seconds:
		actor.sample(hold, after, true)
	else:
		actor.sample(exit, after - seconds)

func play_pickup(time: float) -> void:
	var careful := behavior == PickupStyle.CAREFUL
	var arrive := approach_seconds()
	var pickup_start := arrive + pause_at_target()
	var clip_time := (time - pickup_start) * pickup_rate()
	var length := actor.duration(pickup_role())
	var grab_time := grab_phase * length
	var attached := reachable and clip_time >= grab_time - .00001
	var stage := "reach"
	prop.transform = Transform3D(Basis.IDENTITY, prop_position)
	if time < arrive:
		stage = "approach"
		var distance := 1.26 if careful else 1.38
		actor.position.z = -distance * (1.0 - smoothstep(0.0, arrive, time))
		if careful:
			var stride := smoothstep(0.0, .35, time) * (1.0 - smoothstep(arrive-.57, arrive, time))
			sample_soft_walk(time, stride * .62)
		elif time > ENTER - .26:
			actor.blend("walk", fposmod(time, actor.duration("walk")), "idle", 0.0, smoothstep(ENTER-.26, ENTER, time))
		else:
			actor.sample("walk", time, true)
	elif time < pickup_start:
		stage = "pause"
		var wait := time - arrive
		actor.sample("idle", 0.0 if careful else wait)
		if careful:
			var check_target := sin(PI * wait / pause_at_target())
			actor.lean(.055 * check_target)
			actor.lower_gaze(.16 * check_target)
	elif clip_time <= length:
		if careful and clip_time < .11:
			actor.blend("idle", 0.0, pickup_role(), clip_time, smoothstep(0.0, .11, clip_time))
		else:
			actor.sample(pickup_role(), clip_time)
		guide_hand(clip_time, grab_time)
	else:
		stage = "depart"
		var depart := (clip_time - length) / pickup_rate()
		if careful:
			play_careful_departure(depart, length, attached)
		else:
			actor.position.z = -.37 * smoothstep(0.0, .30, depart) - maxf(depart-.59, 0.0)*.91
			actor.rotation.y = PI * smoothstep(.26, .62, depart)
			if depart < .40:
				actor.blend(pickup_role(), length, "carry", .04, smoothstep(0.0, .40, depart))
			else:
				actor.sample("carry", depart-.40, true)
	if attached:
		prop.position = actor.grip_frame().origin - (stow.grip_m if exercise == "stow" else Vector3.UP * prop_grip_height())
	metrics = {"stage": stage, "attached": attached,
		"clearance_m": table_clearance() if on_table() else 0.0}

func sample_soft_walk(time: float, stride: float) -> void:
	var step := fposmod(time * .82, actor.duration("walk"))
	actor.blend("idle", 0.0, "walk", step, stride)

func play_careful_departure(time: float, reach_length: float, attached: bool) -> void:
	actor.position.z = -.36 * smoothstep(.12, .61, time) - .88 * smoothstep(.86, 2.25, time)
	actor.position.x = -.20 * smoothstep(.45, 1.24, time)
	actor.rotation.y = PI * smoothstep(.39, 1.14, time)
	if time < .32:
		actor.blend(pickup_role(), reach_length, "idle", 0.0, smoothstep(0.0, .32, time))
	else:
		sample_soft_walk(time - .32, .62 * smoothstep(.32, .76, time))
	if attached:
		var carry_point := actor.to_global(Vector3(-.25, 1.04, .11))
		actor.reach_to(carry_point, smoothstep(.15, .55, time))

func guide_hand(clip_time: float, grab_time: float) -> void:
	if not reachable:
		return
	var contact := pickup_target()
	var active := smoothstep(grab_time - .38, grab_time - .12, clip_time)
	if clip_time <= grab_time:
		var close := smoothstep(grab_time - .20, grab_time, clip_time)
		actor.lean(pickup_lean() * active)
		actor.reach_to(contact + Vector3.UP*.15*(1.0-close), active)
	else:
		var lift := smoothstep(grab_time, grab_time + .11, clip_time)
		var back := smoothstep(grab_time + .07, grab_time + .27, clip_time)
		var release := 1.0 - smoothstep(grab_time + .24, grab_time + .39, clip_time)
		var target := contact + Vector3(0, .13*lift, -.26*back)
		actor.lean(pickup_lean() * release)
		actor.reach_to(target, release)

func table_clearance() -> float:
	var result := 1.0
	var points := [actor.position_of("elbow"), actor.position_of("wrist"), actor.grip_frame().origin]
	for i in range(points.size()-1):
		for step in range(9):
			var point: Vector3 = points[i].lerp(points[i+1], step / 8.0)
			if absf(point.x) <= .44 and point.z >= table_edge and point.z <= table_edge + .63:
				result = minf(result, point.y - table_height)
	return result

func array(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

func check_stow_reach() -> bool:
	for moment: float in [Stow.OPEN_START, Stow.OPEN_END, Stow.INSERT_START, Stow.INSERT_END]:
		pose_actor(stow_start() + moment)
		stow.carry_at(actor, actor.position_of("pelvis"), moment)
		var flap_grip := stow.handle_world()
		for _pass in range(2):
			actor.reach_to(flap_grip, 1.0, "free_")
		if actor.grip_frame("free_").origin.distance_to(flap_grip) > Stow.MAX_CONTACT_ERROR_M:
			return false
		if moment >= Stow.INSERT_START:
			var target := stow_target(moment) * stow.grip_m
			for _pass in range(2):
				actor.reach_to(target, 1.0)
			if actor.grip_frame().origin.distance_to(target) > Stow.MAX_CONTACT_ERROR_M:
				return false
	return true

func stow_target(time: float) -> Transform3D:
	var vertical := Basis(Vector3.RIGHT, PI / 2.0)
	var above := stow.to_global(stow.mouth + Vector3.UP * (stow.item_size.z * .5 + .032))
	var release := stow.to_global(stow.mouth - Vector3.UP * .020)
	var inside := stow.to_global(stow.mouth - Vector3.UP * (stow.item_size.z * .5 + .018))
	var put := smoothstep(Stow.INSERT_START, Stow.INSERT_END, time)
	var drop := clampf((time - Stow.INSERT_END) / .16, 0.0, 1.0)
	var basis := Basis.IDENTITY.slerp(stow.global_basis * vertical, smoothstep(.56, Stow.INSERT_START, time))
	return Transform3D(basis, above.lerp(release, put).lerp(inside, drop * drop))

func update_stow(time: float) -> void:
	var fits := stow.fits()
	metrics = {"stage": "open", "attached": reachable, "clearance_m": table_clearance(),
		"fits": fits, "stowed": false, "flap_degrees": rad_to_deg(stow.angle())}
	prop.transform = Transform3D(Basis.IDENTITY, prop_position)
	if not reachable:
		metrics["stage"] = "unreachable"
		return
	prop.position = actor.grip_frame().origin - stow.grip_m
	if not fits or not stow_reachable:
		metrics["stage"] = "blocked_at_opening" if fits else "does_not_fit"
		return
	var hold := smoothstep(.23, Stow.OPEN_START, time) * (1.0 - smoothstep(Stow.CLOSE_END, Stow.DURATION, time))
	var handle := stow.handle_world()
	for _pass in range(2):
		actor.reach_to(handle, hold, "free_")
	metrics["free_hand_error_m"] = actor.grip_frame("free_").origin.distance_to(handle)
	var target := stow_target(time)
	var wanted_grip := stow_target(minf(time, Stow.INSERT_END)) * stow.grip_m
	var reach := smoothstep(.67, Stow.INSERT_START, time) * (1.0 - smoothstep(Stow.INSERT_END+.05, Stow.CLOSE_END, time))
	for _pass in range(2):
		actor.reach_to(wanted_grip, reach)
	if time < Stow.INSERT_END - .000001:
		metrics["stage"] = "insert" if time >= Stow.INSERT_START else "open"
		metrics["stow_alignment_error_m"] = actor.grip_frame().origin.distance_to(wanted_grip)
		prop.transform = Transform3D(target.basis, actor.grip_frame().origin - target.basis * stow.grip_m)
	else:
		metrics["stage"] = "stowed"
		metrics["stowed"] = true
		metrics["attached"] = false
		prop.transform = target
	var center_local := stow.to_local(prop.global_position) - stow.mouth
	metrics["item_in_satchel_m"] = array(center_local)
