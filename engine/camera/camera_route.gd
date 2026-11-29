extends RefCounted
## Closed, continuous exterior orbit; keeps camera outside building footprints.
const DURATION: float = 96.0

static func position_at(seconds: float) -> Vector3:
	var t: float = fposmod(seconds, DURATION) / DURATION * TAU
	var radius: float = 112.0 + 8.0 * sin(t * 2.0)
	var altitude: float = 52.0 + 23.0 * sin(t - 0.8)
	return Vector3(cos(t) * radius, altitude, sin(t) * radius)

static func target_at(seconds: float) -> Vector3:
	var t: float = fposmod(seconds, DURATION) / DURATION * TAU
	return Vector3(12.0 * sin(t), 24.0 + 8.0 * cos(t * 2.0), 10.0 * cos(t))
