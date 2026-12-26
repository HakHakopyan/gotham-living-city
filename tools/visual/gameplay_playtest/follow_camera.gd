extends Camera3D
## Follow the actual body. A shape sweep pulls the camera in near walls.

const Walker := preload("walker.gd")

var actor: Walker
var direction := Vector3.LEFT
var distance := 4.4
var min_clearance := INF
var limited_ticks := 0
var lens_clearance := SphereShape3D.new()

func setup(target: Walker, forward: Vector3) -> void:
	actor = target
	direction = forward
	lens_clearance.radius = .18
	fov = 56.0
	near = .08

func _physics_process(delta: float) -> void:
	direction = direction.slerp(actor.heading, 1.0 - exp(-3.2 * delta)).normalized()
	var chest := actor.global_position + Vector3.UP * 1.38
	var offset := -direction * 4.25 + Vector3.UP * 1.18
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = lens_clearance
	query.transform.origin = chest
	query.motion = offset
	query.collision_mask = 1
	var distances := get_world_3d().direct_space_state.cast_motion(query)
	var available := offset.length() * distances[0]
	min_clearance = minf(min_clearance, available)
	if distances[0] < .999:
		limited_ticks += 1
	distance = clampf(move_toward(distance, available, 5.0 * delta), .38, maxf(available, .38))
	position = chest + offset.normalized() * distance
	look_at(chest + direction * 1.27)
