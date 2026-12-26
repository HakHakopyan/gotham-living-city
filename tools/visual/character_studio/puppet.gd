extends Node3D
## Poses a mapped armature and provides the hand contact used by the workbench.

var skeleton: Skeleton3D
var player: AnimationPlayer
var joints := {}
var clips := {}
var rig_scene: Node3D

func configure(file: String, role_clips: Dictionary, bone_names: Dictionary) -> bool:
	var loader := GLTFDocument.new()
	var state := GLTFState.new()
	if loader.append_from_file(file, state) != OK:
		return false
	rig_scene = loader.generate_scene(state) as Node3D
	if rig_scene == null:
		return false
	add_child(rig_scene)
	var skeletons := rig_scene.find_children("*", "Skeleton3D", true, false)
	var players := rig_scene.find_children("*", "AnimationPlayer", true, false)
	if skeletons.size() != 1 or players.size() != 1:
		return false
	skeleton = skeletons[0]
	player = players[0]
	for role: String in ["shoulder", "elbow", "wrist", "finger", "spine", "pelvis", "left_foot", "right_foot"]:
		var index := skeleton.find_bone(str(bone_names.get(role, "")))
		if index < 0:
			push_error("Missing mapped bone: " + role)
			return false
		joints[role] = index
	for role: String in ["head", "free_shoulder", "free_elbow", "free_wrist", "free_finger"]:
		if bone_names.has(role):
			var index := skeleton.find_bone(str(bone_names[role]))
			if index < 0:
				push_error("Missing mapped bone: " + role)
				return false
			joints[role] = index
	for role: String in ["idle", "walk", "carry", "crouch", "crouch_idle", "rise", "jump", "land", "table", "floor", "sit", "seat", "stand"]:
		var clip := str(role_clips.get(role, ""))
		if not player.has_animation(clip):
			push_error("Missing mapped animation: " + role + " (" + clip + ")")
			return false
		clips[role] = clip
	return true

func duration(role: String) -> float:
	return player.get_animation(clips[role]).length

func sample(role: String, seconds: float, loop := false) -> void:
	var length := duration(role)
	var time := fposmod(seconds, length) if loop else clampf(seconds, 0.0, length - .0001)
	skeleton.reset_bone_poses()
	player.play(clips[role])
	player.seek(time, true)
	player.advance(0.0)
	player.pause()
	skeleton.force_update_all_bone_transforms()

func blend(from_role: String, from_s: float, to_role: String, to_s: float, amount: float) -> void:
	sample(from_role, from_s)
	var poses: Array[Transform3D] = []
	for i in skeleton.get_bone_count():
		poses.append(skeleton.get_bone_pose(i))
	sample(to_role, to_s)
	for i in skeleton.get_bone_count():
		skeleton.set_bone_pose(i, poses[i].interpolate_with(skeleton.get_bone_pose(i), amount))
	skeleton.force_update_all_bone_transforms()

func joint(role: String) -> Transform3D:
	return skeleton.get_bone_global_pose(joints[role])

func position_of(role: String) -> Vector3:
	return skeleton.to_global(joint(role).origin)

func grip_frame(prefix := "") -> Transform3D:
	var hand := joint(prefix + "wrist")
	hand.origin = hand.origin.lerp(joint(prefix + "finger").origin, .86)
	return skeleton.global_transform * hand

func lean(radians: float) -> void:
	var pose := joint("spine")
	pose.basis = Basis(Vector3.RIGHT, radians) * pose.basis
	skeleton.set_bone_global_pose(joints.spine, pose)
	skeleton.force_update_all_bone_transforms()

func lower_gaze(radians: float) -> void:
	if not joints.has("head"):
		return
	var head := joint("head")
	head.basis = Basis(Vector3.RIGHT, radians) * head.basis
	skeleton.set_bone_global_pose(joints.head, head)
	skeleton.force_update_all_bone_transforms()

func reach_to(world_target: Vector3, weight: float, prefix := "") -> void:
	if weight <= 0.0:
		return
	var shoulder := joint(prefix + "shoulder")
	var elbow := joint(prefix + "elbow")
	var wrist := joint(prefix + "wrist")
	var finger := joint(prefix + "finger")
	var grip_offset := (finger.origin - wrist.origin) * .86
	var desired := wrist.origin.lerp(skeleton.to_local(world_target) - grip_offset, weight)
	var upper := elbow.origin - shoulder.origin
	var lower := wrist.origin - elbow.origin
	var a := upper.length()
	var b := lower.length()
	var displacement := desired - shoulder.origin
	if displacement.length_squared() < .000001 or minf(a, b) < .001:
		return
	var axis := displacement.normalized()
	var distance := clampf(displacement.length(), absf(a - b) + .001, a + b - .001)
	var projection := (a*a - b*b + distance*distance) / (2.0 * distance)
	var bend := upper - axis * upper.dot(axis)
	if bend.length_squared() < .000001:
		bend = axis.cross(Vector3.BACK)
	if bend.length_squared() < .000001:
		bend = axis.cross(Vector3.UP)
	var new_elbow := shoulder.origin + axis * projection + bend.normalized() * sqrt(maxf(a*a - projection*projection, 0.0))
	var new_wrist := shoulder.origin + axis * distance
	shoulder.basis = Basis(Quaternion(upper.normalized(), (new_elbow - shoulder.origin).normalized())) * shoulder.basis
	elbow.basis = Basis(Quaternion(lower.normalized(), (new_wrist - new_elbow).normalized())) * elbow.basis
	elbow.origin = new_elbow
	wrist.origin = new_wrist
	skeleton.set_bone_global_pose(joints[prefix + "shoulder"], shoulder)
	skeleton.set_bone_global_pose(joints[prefix + "elbow"], elbow)
	skeleton.set_bone_global_pose(joints[prefix + "wrist"], wrist)
	skeleton.force_update_all_bone_transforms()
