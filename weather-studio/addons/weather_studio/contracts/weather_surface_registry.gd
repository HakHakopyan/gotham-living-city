class_name WeatherSurfaceRegistry
extends RefCounted
const MAX_SURFACES: int = 32
var _surfaces: Dictionary = {}
var _generation: Dictionary = {}
var _serial: int = 0
var _shelters: Array[AABB] = []

func set_shelters(boxes: Array[AABB]) -> bool:
	if not WeatherState.valid_shelters(boxes):
		return false
	_shelters.assign(boxes)
	return true

func precipitation_exposure(surface: WeatherSurfaceProxy) -> float:
	var sample := surface.to_global(surface.bounds.get_center())
	for box in _shelters:
		if box.has_point(sample):
			return 0.0
	return surface.exposure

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

## Batch-scoped conservative broadphase. Rebuild once per synchronous particle step.
## Never use a snapshot across host transform/registration changes.
func contact_batch() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for surface in live_surfaces():
		var transform := surface.global_transform
		if not transform.is_finite() or is_zero_approx(transform.basis.determinant()):
			continue
		var box: AABB = transform * surface.bounds
		# Local slab epsilon transformed into a conservative world margin.
		var margin := 0.00001 * (transform.basis.x.length() + transform.basis.y.length() + transform.basis.z.length() + 1.0)
		result.append({"surface":surface,"bounds":box.grow(margin)})
	return result

func first_hit_batch(from: Vector3, to: Vector3, batch: Array[Dictionary]) -> float:
	if not from.is_finite() or not to.is_finite():
		return -1.0
	var lo := from.min(to)
	var hi := from.max(to)
	var nearest: float = -1.0
	for entry in batch:
		var box: AABB = entry["bounds"]
		if hi.x < box.position.x or lo.x > box.end.x or hi.y < box.position.y or lo.y > box.end.y or hi.z < box.position.z or lo.z > box.end.z:
			continue
		var surface := entry["surface"] as WeatherSurfaceProxy
		if not is_instance_valid(surface):
			continue
		var hit := surface.hit_fraction(from,to)
		if hit >= 0.0 and (nearest < 0.0 or hit < nearest):
			nearest = hit
	return nearest
