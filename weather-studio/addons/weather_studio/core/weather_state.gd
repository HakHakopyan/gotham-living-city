class_name WeatherState
extends Resource
## Schema 1; meters, seconds, Y-up, wind in m/s.
@export_range(0.0, 1.0) var intensity: float = 0.65
@export var wind: Vector3 = Vector3(0.35, 0.0, 0.12)
@export var seed: int = 1701
## Independent physical forcing; visual intensity is not precipitation flux.
@export var snow_rate_mm_s: float = 0.002
@export var rain_rate_mm_s: float = 0.0
@export var air_temperature_c: float = -5.0
func is_valid() -> bool:
	return is_finite(snow_rate_mm_s) and snow_rate_mm_s >= 0.0 and snow_rate_mm_s <= 1.0 and is_finite(rain_rate_mm_s) and rain_rate_mm_s >= 0.0 and rain_rate_mm_s <= 1.0 and is_finite(air_temperature_c) and absf(air_temperature_c) <= 50.0 and is_finite(intensity) and intensity >= 0.0 and intensity <= 1.0 and wind.is_finite() and wind.length() <= 30.0
