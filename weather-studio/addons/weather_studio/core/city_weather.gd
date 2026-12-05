extends RefCounted
## Host-facing weather adapter; reuses WeatherState and SurfaceWeatherMemory.
## Surface stores describe one representative exposed ground patch, not each object.
const State = preload("weather_state.gd")
const Memory = preload("surface_weather_memory.gd")
const STEP := 0.1
const WATER_AT_FULL_WETNESS_MM := 1.0
const SNOW_AT_FULL_COVER_MM := 10.0
var state = State.new()
var memory = Memory.new()
var phase: String = "clear"
var cloud_cover: float = 0.0
var fog_strength: float = 0.0
var configured := false
var _pending := 0.0

func configure(condition: Dictionary, reset_surface: bool = false) -> bool:
	var next_phase := str(condition.get("precipitation", "clear"))
	if next_phase.is_empty():
		next_phase = "clear"
	if not next_phase in ["clear", "rain", "snow"]:
		return false
	var next = State.new()
	next.intensity = float(condition.get("weather_intensity", 0.0))
	next.air_temperature_c = float(condition.get("temperature_c", -5.0 if next_phase == "snow" else 12.0))
	# Rates are independent physical inputs; defaults are illustrative m/s-independent mm/s.
	next.rain_rate_mm_s = float(condition.get("rain_rate_mm_s", next.intensity * 0.004 if next_phase == "rain" else 0.0))
	next.snow_rate_mm_s = float(condition.get("snow_rate_mm_s", next.intensity * 0.002 if next_phase == "snow" else 0.0))
	var wind: Variant = condition.get("wind_mps", [0.6, 0.0, 0.2])
	if not wind is Array or wind.size() != 3:
		return false
	for value: Variant in wind:
		if not (value is float or value is int):
			return false
	next.wind = Vector3(float(wind[0]), float(wind[1]), float(wind[2]))
	var wet := float(condition.get("wetness", 0.0))
	var snow := float(condition.get("snow_cover", 0.64 if next_phase == "snow" else 0.0))
	var clouds := float(condition.get("cloud_cover", 0.0))
	var fog := float(condition.get("fog_strength", next.intensity))
	for value: float in [wet, snow, clouds, fog]:
		if not is_finite(value) or value < 0.0 or value > 1.0:
			return false
	if not next.is_valid() or (next_phase == "clear" and (next.intensity != 0.0 or next.rain_rate_mm_s != 0.0 or next.snow_rate_mm_s != 0.0)):
		return false
	if (next_phase == "rain" and next.snow_rate_mm_s != 0.0) or (next_phase == "snow" and next.rain_rate_mm_s != 0.0):
		return false
	if reset_surface or not configured:
		memory = Memory.new()
		memory.water_mm = wet * WATER_AT_FULL_WETNESS_MM
		memory.snow_mm = snow * SNOW_AT_FULL_COVER_MM
		memory.received_mm = memory.water_mm + memory.snow_mm
		_pending = 0.0
	elif _pending > 0.0 and (state.snow_rate_mm_s != next.snow_rate_mm_s or state.rain_rate_mm_s != next.rain_rate_mm_s or state.air_temperature_c != next.air_temperature_c):
		# Elapsed time before a physical forcing change belongs to the old state.
		# A visual-only refresh leaves the fixed-step accumulator untouched.
		if not memory.advance(_pending, state.snow_rate_mm_s, state.rain_rate_mm_s, state.air_temperature_c, 1.0, 1.0, 1.0, 0.0, 0.002):
			return false
		_pending = 0.0
	state = next
	phase = next_phase
	cloud_cover = clouds
	fog_strength = fog
	configured = true
	return true

func advance(delta: float) -> bool:
	if not configured or not is_finite(delta) or delta < 0.0 or delta > 0.1:
		return false
	_pending += delta
	while _pending + 0.000000001 >= STEP:
		# One bounded physical step, independent of render quality and frame subdivision.
		if not memory.advance(STEP, state.snow_rate_mm_s, state.rain_rate_mm_s, state.air_temperature_c, 1.0, 1.0, 1.0, 0.0, 0.002):
			return false
		_pending = maxf(0.0, _pending - STEP)
	return true

func wetness() -> float:
	return clampf(memory.water_mm / WATER_AT_FULL_WETNESS_MM, 0.0, 1.0)

func snow_cover() -> float:
	return clampf(memory.snow_mm / SNOW_AT_FULL_COVER_MM, 0.0, 1.0)

func snapshot() -> Dictionary:
	return {"schema": 1, "surface_scope": "representative_exposed_ground", "precipitation": phase, "intensity": state.intensity, "wind_mps": [state.wind.x, state.wind.y, state.wind.z], "temperature_c": state.air_temperature_c, "rain_rate_mm_s": state.rain_rate_mm_s, "snow_rate_mm_s": state.snow_rate_mm_s, "cloud_cover": cloud_cover, "fog_strength": fog_strength, "wetness": wetness(), "snow_cover": snow_cover(), "surface_memory": memory.snapshot()}
