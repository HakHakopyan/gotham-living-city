extends RefCounted
## Canonical, versioned district layout. Coordinates are in meters.
const REVISION: int = 2
const BUILDINGS: Array[Dictionary] = [
	{"id": "old_01", "x": -44.0, "z": -44.0, "w": 23.0, "d": 25.0, "h": 29.0, "retired": true},
	{"id": "clock_tower", "x": 0.0, "z": -44.0, "w": 23.0, "d": 24.0, "h": 62.0},
	{"id": "old_02", "x": 44.0, "z": -44.0, "w": 24.0, "d": 23.0, "h": 36.0},
	{"id": "west_01", "x": -44.0, "z": 0.0, "w": 24.0, "d": 24.0, "h": 43.0},
	{"id": "central_tower", "x": 0.0, "z": 0.0, "w": 25.0, "d": 25.0, "h": 79.0},
	{"id": "east_01", "x": 44.0, "z": 0.0, "w": 24.0, "d": 25.0, "h": 46.0},
	{"id": "south_01", "x": -44.0, "z": 44.0, "w": 24.0, "d": 23.0, "h": 22.0},
	{"id": "south_02", "x": 0.0, "z": 44.0, "w": 23.0, "d": 24.0, "h": 35.0},
	{"id": "south_03", "x": 44.0, "z": 44.0, "w": 25.0, "d": 24.0, "h": 31.0}
]
const ROAD_CENTERS: Array[float] = [-66.0, -22.0, 22.0, 66.0]
const ROAD_WIDTH: float = 12.0

static func buildings() -> Array[Dictionary]:
	# Retired placements remain only in the legacy layout evidence until migration.
	var active: Array[Dictionary] = []
	for building: Dictionary in BUILDINGS:
		if not building.get("retired", false):
			active.append(building.duplicate(true))
	return active
