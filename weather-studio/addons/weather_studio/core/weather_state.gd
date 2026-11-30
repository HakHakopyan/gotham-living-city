class_name WeatherState
extends Resource
## Schema 1; meters, seconds, Y-up, wind in m/s.
@export_range(0.0, 1.0) var intensity: float = 0.65
@export var wind: Vector3 = Vector3(0.35, 0.0, 0.12)
@export var seed: int = 1701
func is_valid() -> bool:
	return is_finite(intensity) and intensity >= 0.0 and intensity <= 1.0 and wind.is_finite() and wind.length() <= 30.0
