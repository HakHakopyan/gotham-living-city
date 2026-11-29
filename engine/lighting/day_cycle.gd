extends RefCounted
## Pure time functions; callers can inject an hour for tests or previews.
static func local_hour() -> float:
	var now: Dictionary = Time.get_datetime_dict_from_system()
	return float(now["hour"]) + float(now["minute"]) / 60.0 + float(now["second"]) / 3600.0

static func daylight(hour: float) -> float:
	var h: float = fposmod(hour, 24.0)
	return smoothstep(-0.15, 0.35, sin((h - 6.0) / 24.0 * TAU))

static func twilight(hour: float) -> float:
	var h: float = fposmod(hour, 24.0)
	return maxf(0.0, 1.0 - minf(absf(h - 6.0), absf(h - 18.0)) / 2.0)
