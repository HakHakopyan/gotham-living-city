class_name WeatherCycleTimeline
extends RefCounted
const FPS: int = 15
const FRAMES: int = 900
const PHYSICAL_SECONDS_PER_FRAME: float = 96.0
const LABELS: Array[String] = ["SNOWFALL","SNOW REMAINS","THAW","RESIDUAL WATER"]

static func phase(frame: int) -> int:
	return clampi(int(float(frame) / 225.0),0,3)

static func apply(state: WeatherState, frame: int) -> void:
	var p := phase(frame)
	state.air_temperature_c = [-5.0,-3.0,4.0,7.0][p]
	state.snow_rate_mm_s = [0.0007,0.0,0.0,0.0][p]
	state.rain_rate_mm_s = 0.0
	state.intensity = [0.75,0.0,0.0,0.0][p]
