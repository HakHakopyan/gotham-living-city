extends CharacterBody3D
## The manual and scripted runs share this controller and the same InputMap.

const SPEED := 1.65
const ACCELERATION := 6.0
const IDLE := "idle"

var heading := Vector3.LEFT
var animation: AnimationPlayer
var clips: Dictionary
var playing := ""

func setup(model: Node3D, animation_clips: Dictionary) -> bool:
	add_child(model)
	clips = animation_clips
	var players := model.find_children("*", "AnimationPlayer", true, false)
	if players.size() != 1:
		return false
	animation = players[0] as AnimationPlayer
	for role: String in [IDLE, "walk"]:
		var clip := str(clips.get(role, ""))
		if not animation.has_animation(clip):
			return false
		animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR

	var capsule := CapsuleShape3D.new()
	capsule.radius = .23
	capsule.height = 1.68
	var collider := CollisionShape3D.new()
	collider.shape = capsule
	collider.position.y = capsule.height * .5
	add_child(collider)
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = .20
	floor_max_angle = deg_to_rad(43.0)
	play(IDLE)
	return true

func face(direction: Vector3, weight: float) -> void:
	var yaw := atan2(-direction.x, -direction.z)
	rotation.y = lerp_angle(rotation.y, yaw, weight)
	heading = -transform.basis.z

func play(role: String) -> void:
	if role != playing:
		animation.play(clips[role], .20)
		playing = role

func _physics_process(delta: float) -> void:
	var direction := Input.get_vector("walk_left", "walk_right", "walk_up", "walk_down")
	var target := Vector3(direction.x, 0.0, direction.y) * SPEED
	velocity.x = move_toward(velocity.x, target.x, ACCELERATION * delta)
	velocity.z = move_toward(velocity.z, target.z, ACCELERATION * delta)
	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity += get_gravity() * delta
	if direction.length_squared() > .001:
		face(target, 1.0 - exp(-10.0 * delta))
	move_and_slide()
	var pace := Vector2(get_real_velocity().x, get_real_velocity().z).length()
	play("walk" if pace > .12 else IDLE)
	animation.speed_scale = clampf(pace / 1.32, .55, 1.3) if playing == "walk" else 1.0
