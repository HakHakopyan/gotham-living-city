class_name WeatherSurfaceRegistry
extends RefCounted
const MAX_SURFACES: int = 32
var _surfaces: Dictionary = {}
var _generation: Dictionary = {}
var _serial: int = 0

func register_surface(surface: WeatherSurfaceProxy) -> bool:
	if not is_instance_valid(surface) or not surface.is_inside_tree() or not surface.is_valid_surface() or _surfaces.has(surface.surface_id) or _surfaces.size() >= MAX_SURFACES:
		return false
	_surfaces[surface.surface_id] = surface
	_serial += 1
	_generation[surface.surface_id] = _serial
	return true

func unregister_surface(id: StringName) -> bool:
	_generation.erase(id)
	return _surfaces.erase(id)

func first_hit(from: Vector3, to: Vector3) -> float:
	var nearest: float = -1.0
	for id in _surfaces:
		var surface := _surfaces[id] as WeatherSurfaceProxy
		if not is_instance_valid(surface) or surface.surface_id != id:
			continue
		var hit := surface.hit_fraction(from, to)
		if hit >= 0.0 and (nearest < 0.0 or hit < nearest):
			nearest = hit
	return nearest

## Snapshot of live host-owned registrations, used only by weather simulation.
func live_surfaces() -> Array[WeatherSurfaceProxy]:
	var result: Array[WeatherSurfaceProxy] = []
	for id in _surfaces:
		var surface := _surfaces[id] as WeatherSurfaceProxy
		if is_instance_valid(surface) and surface.is_inside_tree() and surface.surface_id == id and surface.is_valid_surface():
			result.append(surface)
	return result

func generation(id: StringName) -> int:
	return int(_generation.get(id,0))
