class_name ComponentWorldContext
extends RefCounted

var simulation_seconds: float = 0.0
var visible: bool = true
var quality_fraction: float = 1.0

func set_quality(value: float) -> bool:
	if not is_finite(value) or value < 0.0 or value > 1.0:
		return false
	quality_fraction = value
	return true
