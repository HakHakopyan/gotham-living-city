class_name WeatherRuntimeComponent
extends RuntimeComponent

@export var state: WeatherState = WeatherState.new()
var _snow: WeatherSnow
var _memory: Dictionary = {}
var _generations: Dictionary = {}
const PHYSICAL_STEP: float = 0.1
var _physical_pending: float = 0.0
## Optional host-owned registry; no object-specific dependency.
var surfaces: WeatherSurfaceRegistry

func component_id() -> StringName:
	return &"weather"

func component_start(context: ComponentWorldContext, events: ComponentEventBus) -> bool:
	if state == null or not state.is_valid() or is_instance_valid(_snow):
		return false
	_snow = WeatherSnow.new()
	_snow.weather = state.duplicate(true) as WeatherState
	_snow.active = false
	_snow.surfaces = surfaces
	add_child(_snow)
	_snow.weather.intensity = state.intensity * context.quality_fraction
	_snow._draw()
	events.publish(&"weather.state", 1, {"intensity": state.intensity, "wind_mps": state.wind, "seed": state.seed})
	return true

func component_tick(delta: float, context: ComponentWorldContext) -> void:
	if not is_instance_valid(_snow) or state == null or not state.is_valid():
		return
	_snow.weather.wind = state.wind
	_snow.weather.intensity = state.intensity * context.quality_fraction
	_snow.step_reference(delta)
	# Host supplies bounded simulation time, independent of render quality.
	_physical_pending += delta
	while _physical_pending + 0.000000001 >= PHYSICAL_STEP:
		_step_surfaces(PHYSICAL_STEP)
		_physical_pending = maxf(0.0, _physical_pending - PHYSICAL_STEP)

func component_stop() -> void:
	_physical_pending = 0.0
	_memory.clear()
	_generations.clear()
	if is_instance_valid(_snow):
		remove_child(_snow)
		_snow.queue_free()
		_snow = null

func snapshot() -> PackedVector3Array:
	if not is_instance_valid(_snow):
		return PackedVector3Array()
	return _snow.snapshot()

func _step_surfaces(delta: float) -> void:
	if surfaces == null:
		_memory.clear()
		_generations.clear()
		return
	var live: Dictionary = {}
	for surface in surfaces.live_surfaces():
		var id := surface.surface_id
		var generation := surfaces.generation(id)
		live[id] = true
		if not _memory.has(id) or _generations.get(id) != generation:
			_memory[id] = SurfaceWeatherMemory.new()
			_generations[id] = generation
		var memory := _memory[id] as SurfaceWeatherMemory
		memory.advance(delta,state.snow_rate_mm_s,state.rain_rate_mm_s,state.air_temperature_c+surface.temperature_offset_c,surfaces.precipitation_exposure(surface),surface.upward_fraction(),surface.snow_retention,surface.water_absorption,surface.drainage_per_second)
	for id in _memory.keys():
		if not live.has(id):
			_memory.erase(id)
			_generations.erase(id)

func surface_snapshot(id: StringName) -> Dictionary:
	if surfaces == null or not _memory.has(id) or _generations.get(id) != surfaces.generation(id):
		return {}
	return (_memory[id] as SurfaceWeatherMemory).snapshot()

## Explicit host-driven physical-only stepping for diagnostic replay. Host must disable its automatic tick.
func advance_surface_time(seconds: float) -> bool:
	if not is_instance_valid(_snow) or state == null or not state.is_valid() or not is_finite(seconds) or seconds <= 0.0 or seconds > 120.0:
		return false
	var count := int(ceil(seconds / 0.1))
	var step := seconds / float(count)
	for i in count:
		_step_surfaces(step)
	return true

## Diagnostic playback advances only visual particles, not physical surface stores.
func advance_visual_time(seconds: float, quality: float) -> bool:
	if not is_instance_valid(_snow) or state == null or not state.is_valid() or not is_finite(seconds) or seconds <= 0.0 or seconds > 0.1 or not is_finite(quality) or quality < 0.0 or quality > 1.0:
		return false
	_snow.weather.wind = state.wind
	_snow.weather.intensity = state.intensity * quality
	_snow.step_reference(seconds)
	return true
