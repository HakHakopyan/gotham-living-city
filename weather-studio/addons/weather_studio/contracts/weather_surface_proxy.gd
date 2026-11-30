class_name WeatherSurfaceProxy
extends Node3D
## Host-owned approximate precipitation contact geometry; local meters.
@export var surface_id: StringName = &""
@export var bounds: AABB = AABB(Vector3(-0.5,-0.5,-0.5), Vector3.ONE)

func is_valid_surface() -> bool:
	return surface_id != &"" and bounds.position.is_finite() and bounds.size.is_finite() and bounds.size.x > 0.0 and bounds.size.y > 0.0 and bounds.size.z > 0.0

## Returns fraction of segment to first intersection, or -1 on miss.
func hit_fraction(from: Vector3, to: Vector3) -> float:
	if not is_inside_tree() or not is_valid_surface() or not from.is_finite() or not to.is_finite() or is_zero_approx(global_transform.basis.determinant()):
		return -1.0
	var a := to_local(from)
	var b := to_local(to)
	var d := b - a
	var lo: float = 0.0
	var hi: float = 1.0
	for axis in 3:
		if absf(d[axis]) < 0.000001:
			if a[axis] < bounds.position[axis] or a[axis] > bounds.end[axis]:
				return -1.0
			continue
		var t1: float = (bounds.position[axis] - a[axis]) / d[axis]
		var t2: float = (bounds.end[axis] - a[axis]) / d[axis]
		lo = maxf(lo, minf(t1,t2))
		hi = minf(hi, maxf(t1,t2))
		if lo > hi:
			return -1.0
	return lo
