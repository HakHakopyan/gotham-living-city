class_name WeatherContactGrid
extends RefCounted
## Transient index for one synchronous batch; no physical state.
const CELL: float = 4.0
const MAX_CELLS: int = 64
const MAX_ENTRIES: int = 1024
var _cells: Dictionary = {}
var _large: Array[int] = []
var _batch: Array[Dictionary] = []

func _cell(p: Vector3) -> Vector3i:
	return Vector3i(floori(p.x/CELL),floori(p.y/CELL),floori(p.z/CELL))

func _bounded(a: Vector3i,b: Vector3i) -> bool:
	var n := b-a+Vector3i.ONE
	return n.x > 0 and n.y > 0 and n.z > 0 and n.x <= MAX_CELLS and n.y <= MAX_CELLS and n.z <= MAX_CELLS and n.x*n.y*n.z <= MAX_CELLS

func build(batch: Array[Dictionary]) -> bool:
	_cells.clear()
	_large.clear()
	_batch = batch
	if batch.size() > MAX_ENTRIES:
		return false
	for i in batch.size():
		var box: AABB = batch[i]["bounds"]
		if not box.position.is_finite() or not box.end.is_finite():
			_large.append(i)
			continue
		if box.position.abs().length() > 1000000.0 or box.end.abs().length() > 1000000.0:
			_large.append(i)
			continue
		var a := _cell(box.position)
		var b := _cell(box.end)
		if not _bounded(a,b):
			_large.append(i)
			continue
		for x in range(a.x,b.x+1):
			for y in range(a.y,b.y+1):
				for z in range(a.z,b.z+1):
					var key := Vector3i(x,y,z)
					if not _cells.has(key):
						_cells[key] = []
					_cells[key].append(i)
	return true

func candidates(from: Vector3,to: Vector3) -> Array[Dictionary]:
	if not from.is_finite() or not to.is_finite() or from.length() > 1000000.0 or to.length() > 1000000.0 or _batch.size() > MAX_ENTRIES:
		return _batch
	var a := _cell(from.min(to))
	var b := _cell(from.max(to))
	if not _bounded(a,b):
		return _batch
	var seen: Dictionary = {}
	for i in _large:
		seen[i] = true
	for x in range(a.x,b.x+1):
		for y in range(a.y,b.y+1):
			for z in range(a.z,b.z+1):
				for i in _cells.get(Vector3i(x,y,z),[]):
					seen[i] = true
	var result: Array[Dictionary] = []
	for i in seen:
		result.append(_batch[i])
	return result
