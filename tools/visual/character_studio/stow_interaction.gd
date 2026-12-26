extends Node3D
## Runs a pickup followed by an insertion into a named, articulated container.

const MAX_CONTACT_ERROR_M := .028
const OPEN_START := .48
const OPEN_END := 1.08
const INSERT_START := 1.33
const INSERT_END := 2.12
const CLOSE_END := 2.69
const DURATION := 3.05

var body: Node3D
var flap: Node3D
var grip_m: Vector3
var item_size: Vector3
var carry_offset: Vector3
var use_offset: Vector3
var mouth: Vector3
var handle: Vector3
var slot: Vector2
var interior: float
var opens: float
var spring_rate: float
var damping: float
var swing_limit: float
var flap_rest: Basis
var flap_angle: float
var spring_track: Array[Vector3] = []

func configure(spec: Variant, file: String) -> bool:
	if not spec is Dictionary or spec.get("schema") != 1:
		return invalid("expected an interaction with schema 1")
	var pickup: Variant = spec.get("pickup")
	var container: Variant = spec.get("satchel")
	if not pickup is Dictionary or not container is Dictionary:
		return invalid("expected pickup and satchel definitions")
	if not valid_vector(pickup.get("grip_m"), 3) or not valid_vector(pickup.get("size_m"), 3):
		return invalid("pickup requires a three-component grip and size")
	for key in ["closed_handle_m", "mouth_m", "carry_offset_m", "use_offset_m"]:
		if not valid_vector(container.get(key), 3):
			return invalid("expected three metre coordinates in " + key)
	if not valid_vector(container.get("opening_m"), 2):
		return invalid("expected width and depth in opening_m")
	for key in ["usable_depth_m", "opens_degrees", "spring_hz", "damping_ratio", "max_swing_m"]:
		if not valid_number(container.get(key)):
			return invalid("expected a finite number in " + key)
	item_size = vec(pickup.size_m)
	grip_m = vec(pickup.grip_m)
	carry_offset = vec(container.carry_offset_m)
	use_offset = vec(container.use_offset_m)
	mouth = vec(container.mouth_m)
	handle = vec(container.closed_handle_m)
	slot = Vector2(container.opening_m[0], container.opening_m[1])
	interior = float(container.usable_depth_m)
	opens = deg_to_rad(float(container.opens_degrees))
	spring_rate = TAU * float(container.spring_hz)
	damping = float(container.damping_ratio)
	swing_limit = float(container.max_swing_m)
	if minf(item_size.x, minf(item_size.y, item_size.z)) <= 0.0:
		return invalid("pickup dimensions must be positive")
	if minf(slot.x, slot.y) <= 0.0 or interior <= 0.0 or absf(opens) < PI / 2.0:
		return invalid("opening must be positive and the flap must open at least 90 degrees")
	if spring_rate <= 0.0 or spring_rate > 50.0 or damping <= 0.0 or damping > 2.0 or swing_limit <= 0.0:
		return invalid("spring and damping outside supported ranges")
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if not FileAccess.file_exists(file) or document.append_from_file(file, state) != OK:
		return invalid("could not load satchel model " + file)
	body = document.generate_scene(state) as Node3D
	if body == null:
		return invalid("satchel scene is empty")
	add_child(body)
	flap = body.find_child(str(container.get("flap_node", "")), true, false) as Node3D
	if flap == null:
		return invalid("satchel is missing the configured flap node")
	flap_rest = flap.basis
	return true

func invalid(hint: String) -> bool:
	push_error("Character workbench stow: " + hint)
	return false

func valid_number(value: Variant) -> bool:
	return (value is float or value is int) and is_finite(float(value))

func valid_vector(value: Variant, length: int) -> bool:
	if not value is Array or value.size() != length:
		return false
	for entry: Variant in value:
		if not valid_number(entry):
			return false
	return true

func vec(list: Array) -> Vector3:
	return Vector3(list[0], list[1], list[2])

func fits() -> bool:
	# The item enters upright, with its thin side across the depth of the opening.
	return item_size.x + .006 <= slot.x and item_size.y + .006 <= slot.y and item_size.z + .012 <= interior

func carry_at(actor: Node3D, pelvis: Vector3, time: float, swing: Vector3 = Vector3.ZERO) -> void:
	var turn := smoothstep(.05, OPEN_START, time)
	var release := smoothstep(CLOSE_END, DURATION, time)
	var use := turn * (1.0 - release)
	var hip_frame := actor.global_basis.orthonormalized()
	var lag := hip_frame.inverse() * swing * (1.0 - use)
	var tilt := Basis.from_euler(Vector3(lag.z * 1.8, 0.0, -lag.x * 2.8))
	global_transform = Transform3D(hip_frame * Basis(Vector3.UP, lerpf(-1.22, -.12, use)) * tilt,
		pelvis + hip_frame * carry_offset.lerp(use_offset, use) + hip_frame * lag)
	flap_angle = opens * smoothstep(OPEN_START, OPEN_END, time) * (1.0 - smoothstep(INSERT_END+.15, CLOSE_END, time))
	flap.basis = flap_rest * Basis(Vector3.RIGHT, flap_angle)

func touches(box: AABB) -> bool:
	for node in body.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if (part.global_transform * part.get_aabb()).intersects(box):
			return true
	return false

func angle() -> float:
	return absf(flap_angle)

func handle_world() -> Vector3:
	return flap.to_global(handle)

func cache_swing(anchors: Array[Vector3], dt: float) -> void:
	spring_track.clear()
	var bob := anchors[0]
	var velocity := Vector3.ZERO
	for anchor: Vector3 in anchors:
		for substep in range(2):
			velocity += ((anchor - bob) * spring_rate * spring_rate - velocity * 2.0 * spring_rate * damping) * dt * .5
			bob += velocity * dt * .5
		spring_track.append((bob - anchor).limit_length(swing_limit))

func swing_at(step: float) -> Vector3:
	if spring_track.is_empty():
		return Vector3.ZERO
	var i := mini(floori(step), spring_track.size() - 1)
	return spring_track[i].lerp(spring_track[mini(i+1, spring_track.size()-1)], fposmod(step, 1.0))
