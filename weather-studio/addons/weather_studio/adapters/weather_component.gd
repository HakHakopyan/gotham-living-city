class_name WeatherRuntimeComponent
extends RuntimeComponent

@export var state: WeatherState = WeatherState.new()
var _snow: WeatherSnow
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
	if not is_instance_valid(_snow) or not state.is_valid():
		return
	_snow.weather.wind = state.wind
	_snow.weather.intensity = state.intensity * context.quality_fraction
	_snow.step_reference(delta)

func component_stop() -> void:
	if is_instance_valid(_snow):
		remove_child(_snow)
		_snow.queue_free()
		_snow = null

func snapshot() -> PackedVector3Array:
	if not is_instance_valid(_snow):
		return PackedVector3Array()
	return _snow.snapshot()
