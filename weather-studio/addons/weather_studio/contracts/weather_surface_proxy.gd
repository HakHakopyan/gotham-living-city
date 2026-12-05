class_name WeatherSurfaceProxy
extends Node3D
## Host-owned approximate precipitation contact geometry; local meters.
@export var surface_id: StringName = &""
@export var bounds: AABB = AABB(Vector3(-0.5,-0.5,-0.5), Vector3.ONE)

## Representative patch, supplied by host. Exposure includes shelter; not inferred from AABB.
@export_range(0.0,1.0) var exposure: float = 1.0
@export var local_normal: Vector3 = Vector3.UP
@export_range(0.0,1.0) var snow_retention: float = 0.65
@export_range(0.0,1.0) var water_absorption: float = 0.0
@export_range(0.0,1.0) var drainage_per_second: float = 0.2
@export var temperature_offset_c: float = 0.0

func weather_parameters_valid() -> bool:
	for value in [exposure,snow_retention,water_absorption,drainage_per_second]:
		if not is_finite(value) or value < 0.0 or value > 1.0:
			return false
	return local_normal.is_finite() and local_normal.length_squared() > 0.000001 and is_finite(temperature_offset_c) and absf(temperature_offset_c) <= 50.0

func upward_fraction() -> float:
	var basis := global_transform.basis
	if not basis.is_finite() or is_zero_approx(basis.determinant()):
		return 0.0
	return clampf((basis.inverse().transposed()*local_normal).normalized().dot(Vector3.UP),0.0,1.0)

func is_valid_surface() -> bool:
	return weather_parameters_valid() and surface_id != &"" and bounds.position.is_finite() and bounds.size.is_finite() and bounds.size.x > 0.0 and bounds.size.y > 0.0 and bounds.size.z > 0.0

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
