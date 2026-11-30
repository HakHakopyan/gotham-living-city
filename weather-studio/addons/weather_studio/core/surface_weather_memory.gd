class_name SurfaceWeatherMemory
extends RefCounted
## Deterministic reference model; all stores are mm water equivalent per representative patch.
const MAX_STORE_MM: float = 1000.0
const MELT_MM_PER_DEGREE_SECOND: float = 0.0001
var snow_mm: float = 0.0
var water_mm: float = 0.0
var removed_mm: float = 0.0
var received_mm: float = 0.0

func advance(dt: float, snow_rate: float, rain_rate: float, temperature: float, exposure: float, up: float, retention: float, absorption: float, drainage: float) -> bool:
	for value in [dt,snow_rate,rain_rate,temperature,exposure,up,retention,absorption,drainage]:
		if not is_finite(value):
			return false
	if dt <= 0.0 or dt > 0.1 or snow_rate < 0.0 or snow_rate > 1.0 or rain_rate < 0.0 or rain_rate > 1.0 or absf(temperature) > 100.0:
		return false
	for value in [exposure,up,retention,absorption,drainage]:
		if value < 0.0 or value > 1.0:
			return false
	var snow_input := snow_rate * dt * exposure * up * retention
	var rain_input := rain_rate * dt * exposure * up
	received_mm += snow_input + rain_input
	snow_mm += snow_input
	var melt := minf(snow_mm,maxf(temperature,0.0)*MELT_MM_PER_DEGREE_SECOND*dt)
	snow_mm -= melt
	water_mm += rain_input + melt
	var absorbed := water_mm * (1.0-exp(-absorption*dt))
	water_mm -= absorbed
	var drained := water_mm * (1.0-exp(-drainage*dt))
	water_mm -= drained
	removed_mm += absorbed + drained
	var overflow := maxf(snow_mm-MAX_STORE_MM,0.0)+maxf(water_mm-MAX_STORE_MM,0.0)
	removed_mm += overflow
	snow_mm = minf(snow_mm,MAX_STORE_MM)
	water_mm = minf(water_mm,MAX_STORE_MM)
	return true

func snapshot() -> Dictionary:
	return {"schema_version":1,"snow_water_equivalent_mm":snow_mm,"surface_water_mm":water_mm,"removed_mm":removed_mm,"received_mm":received_mm}
