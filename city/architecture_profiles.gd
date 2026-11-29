extends RefCounted
## Stable visual identities; canonical footprint, location and main height stay in district_layout.
const PROFILES: Dictionary = {
	"old_01": {"style": "mansard", "stone": "#77716a", "width": 1.15, "height": 0.48},
	"clock_tower": {"style": "clock", "stone": "#686b70", "width": 1.30, "height": 0.56},
	"old_02": {"style": "gabled", "stone": "#74645a", "width": 0.85, "height": 0.37},
	"west_01": {"style": "stepped", "stone": "#656a70", "width": 1.2, "height": 0.52},
	"central_tower": {"style": "crown", "stone": "#5d6570", "width": 1.35, "height": 0.6},
	"east_01": {"style": "stepped", "stone": "#78716c", "width": 1.25, "height": 0.5},
	"south_01": {"style": "gabled", "stone": "#76635b", "width": 0.75, "height": 0.32},
	"south_02": {"style": "mansard", "stone": "#6d7277", "width": 1.2, "height": 0.48},
	"south_03": {"style": "flat", "stone": "#64686b", "width": 0.95, "height": 0.42}
}

static func profile(id: String) -> Dictionary:
	return PROFILES.get(id, {}).duplicate(true)

static func skyline() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for x: int in range(-6, 7):
		for z: int in range(-6, 7):
			var center := Vector2(float(x) * 44.0, float(z) * 44.0)
			if center.length() < 154.0 or center.length() > 350.0:
				continue
			var key: int = posmod(x * 83 + z * 47 + x * z * 13, 97)
			if key % 6 == 0:
				continue
			result.append({"id": "horizon_%d_%d" % [x, z], "x": center.x, "z": center.y, "w": 16.0 + float(key % 13), "d": 16.0 + float((key * 3) % 13), "h": 18.0 + float((key * 7) % 60)})
	return result
