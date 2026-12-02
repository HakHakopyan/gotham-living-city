extends RefCounted
## Lab-only virtual room behind existing planar glass quads.
const SHADER = preload("res://tools/visual/glazing_depth.gdshader")
const GROUPS: Array[String] = ["WarmWindows","CoolWindows","UnlitWindows"]

# A shared ray box is valid only for coplanar edge-connected rectangles.
# The tolerances are in metres, not normalized UV. Never bridge solid piers.
const APERTURE_EPS: float = 0.0001

static func _adjacent(a: Dictionary, b: Dictionary) -> bool:
	var an: Vector3 = a["normal"]
	var bn: Vector3 = b["normal"]
	if an.distance_to(bn) > APERTURE_EPS or absf(float(a["plane"]) - float(b["plane"])) > APERTURE_EPS:
		return false
	var alo: Vector2 = a["lo"]
	var ahi: Vector2 = a["hi"]
	var blo: Vector2 = b["lo"]
	var bhi: Vector2 = b["hi"]
	for axis: int in range(2):
		var other: int = 1 - axis
		if (absf(ahi[axis] - blo[axis]) <= APERTURE_EPS or absf(bhi[axis] - alo[axis]) <= APERTURE_EPS) and minf(ahi[other], bhi[other]) - maxf(alo[other], blo[other]) > APERTURE_EPS:
			return true
	return false

static func _partition(panes: Array[Dictionary]) -> Array:
	var remaining: Array[int] = []
	for i: int in range(panes.size()):
		remaining.append(i)
	var rooms: Array = []
	while not remaining.is_empty():
		var members: Array[int] = []
		members.append(remaining.pop_front())
		var cursor: int = 0
		while cursor < members.size():
			var a: Dictionary = panes[members[cursor]]
			# Remove connected panes in reverse index order, not while traversing members.
			for j: int in range(remaining.size() - 1, -1, -1):
				if _adjacent(a, panes[remaining[j]]):
					members.append(remaining[j])
					remaining.remove_at(j)
			cursor += 1
		members.sort()
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		var total: float = 0.0
		var overlap: bool = false
		for i: int in range(members.size()):
			var a: Dictionary = panes[members[i]]
			var alo: Vector2 = a["lo"]
			var ahi: Vector2 = a["hi"]
			lo = lo.min(alo)
			hi = hi.max(ahi)
			total += (ahi.x - alo.x) * (ahi.y - alo.y)
			for j: int in range(i + 1, members.size()):
				var b: Dictionary = panes[members[j]]
				var blo: Vector2 = b["lo"]
				var bhi: Vector2 = b["hi"]
				var intersection: Vector2 = ahi.min(bhi) - alo.max(blo)
				if intersection.x > APERTURE_EPS and intersection.y > APERTURE_EPS:
					overlap = true
		var size: Vector2 = hi - lo
		var area: float = size.x * size.y
		# COLOR.rg encodes size / 5 in the existing shader contract.
		if overlap or absf(total - area) > APERTURE_EPS * maxf(1.0, area) or size.x > 5.0 or size.y > 5.0:
			for i: int in members:
				rooms.append({"members":[i], "lo":panes[i]["lo"], "hi":panes[i]["hi"]})
		else:
			rooms.append({"members":members, "lo":lo, "hi":hi})
	return rooms

static func self_check() -> bool:
	var panes: Array[Dictionary] = [
		{"normal":Vector3.FORWARD,"plane":1.0,"lo":Vector2(0,0),"hi":Vector2(2,2)},
		{"normal":Vector3.FORWARD,"plane":1.0,"lo":Vector2(2,0),"hi":Vector2(4,2)},
		{"normal":Vector3.FORWARD,"plane":1.0,"lo":Vector2(0,2),"hi":Vector2(4,3)},
		{"normal":Vector3.FORWARD,"plane":1.0,"lo":Vector2(4.3,0),"hi":Vector2(5,2)},
		{"normal":Vector3.FORWARD,"plane":2.0,"lo":Vector2(4,0),"hi":Vector2(5,2)}
	]
	var rooms: Array = _partition(panes)
	if rooms.size() != 3 or rooms[0]["members"].size() != 3 or rooms[0]["hi"] != Vector2(4,3):
		return false
	panes[2]["hi"] = Vector2(3,3)
	# L-shaped opening must not invent a rectangular room through opaque wall.
	return _partition(panes).size() == 5

static func prepare(building: Node3D, glazing: Dictionary) -> Dictionary:
	var result: Dictionary = {}
	var panes: Array[Dictionary] = []
	var batches: Dictionary = {}
	var common_transform := Transform3D.IDENTITY
	var first_batch: bool = true
	if not self_check():
		return {}
	for label: String in GROUPS:
		var node := building.find_child(label, true, false) as MeshInstance3D
		if node == null or node.mesh == null or node.mesh.get_surface_count() != 1 or not glazing.has(label):
			return {}
		# All panes must be expressed in one coordinate system before comparing planes.
		if first_batch:
			common_transform = node.global_transform
			first_batch = false
		elif not node.global_transform.is_equal_approx(common_transform):
			return {}
		var original: Mesh = node.mesh
		var arrays: Array = original.surface_get_arrays(0)
		var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		if positions.is_empty() or positions.size() % 4 != 0 or normals.size() != positions.size() or indices.size() != positions.size() / 4 * 6:
			return {}
		var uv := PackedVector2Array()
		var attributes := PackedColorArray()
		uv.resize(positions.size())
		attributes.resize(positions.size())
		for i: int in range(0, positions.size(), 4):
			var n: Vector3 = normals[i].normalized()
			if absf(n.y) > 0.001 or absf(n.length_squared() - 1.0) > 0.001:
				return {}
			var right: Vector3 = Vector3.UP.cross(n).normalized()
			var lo := Vector2(INF, INF)
			var hi := Vector2(-INF, -INF)
			var center := Vector3.ZERO
			for j: int in range(i, i + 4):
				if normals[j].distance_to(n) > 0.001 or absf((positions[j] - positions[i]).dot(n)) > 0.001:
					return {}
				var p := Vector2(positions[j].dot(right), positions[j].y)
				lo = lo.min(p)
				hi = hi.max(p)
				center += positions[j] * 0.25
			var dimensions: Vector2 = hi - lo
			if dimensions.x <= 0.01 or dimensions.y <= 0.01 or dimensions.x > 5.0 or dimensions.y > 5.0:
				return {}
			var corner_set: Dictionary = {}
			for j: int in range(i, i + 4):
				var p := Vector2(positions[j].dot(right), positions[j].y)
				var local: Vector2 = (p - lo) / dimensions
				var corner := Vector2(roundf(local.x), roundf(local.y))
				if local.distance_to(corner) > 0.001 or corner_set.has(corner):
					return {}
				corner_set[corner] = true
			var seen: Dictionary = {}
			for k: int in range(i / 4 * 6, i / 4 * 6 + 6):
				var idx: int = indices[k]
				if idx < i or idx >= i + 4:
					return {}
				seen[idx] = true
			if seen.size() != 4:
				return {}
			panes.append({"label":label,"offset":i,"normal":n,"right":right,"plane":center.dot(n),"lo":lo,"hi":hi})
		batches[label] = {"node":node,"original":original,"arrays":arrays,"uv":uv,"attributes":attributes,"rooms":0,"multi_rooms":0}
	var rooms: Array = _partition(panes)
	var assigned: Dictionary = {}
	for room: Dictionary in rooms:
		var members: Array = room["members"]
		var lo: Vector2 = room["lo"]
		var hi: Vector2 = room["hi"]
		var dimensions: Vector2 = hi - lo
		var first: Dictionary = panes[members[0]]
		var owner: Dictionary = batches[first["label"]]
		owner["rooms"] = int(owner["rooms"]) + 1
		if members.size() > 1:
			owner["multi_rooms"] = int(owner["multi_rooms"]) + 1
		var n: Vector3 = first["normal"]
		var right: Vector3 = first["right"]
		var midpoint: Vector2 = (lo + hi) * 0.5
		var center: Vector3 = n * float(first["plane"]) + right * midpoint.x + Vector3.UP * midpoint.y
		var seed: float = float(absi(hash(Vector3i(roundi(center.x*100.0), roundi(center.y*100.0), roundi(center.z*100.0)))) % 997) / 996.0
		for pane_index: int in members:
			if assigned.has(pane_index):
				return {}
			assigned[pane_index] = true
			var pane: Dictionary = panes[pane_index]
			var batch: Dictionary = batches[pane["label"]]
			var arrays: Array = batch["arrays"]
			var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var uv: PackedVector2Array = batch["uv"]
			var attributes: PackedColorArray = batch["attributes"]
			var offset: int = pane["offset"]
			for j: int in range(offset, offset + 4):
				var p := Vector2(positions[j].dot(right), positions[j].y)
				var local: Vector2 = (p - lo) / dimensions
				if local.x < -0.001 or local.y < -0.001 or local.x > 1.001 or local.y > 1.001:
					return {}
				uv[j] = local.clamp(Vector2.ZERO, Vector2.ONE)
				attributes[j] = Color(dimensions.x / 5.0, dimensions.y / 5.0, seed, 1.0)
			batch["uv"] = uv
			batch["attributes"] = attributes
	if assigned.size() != panes.size():
		return {}
	for label: String in GROUPS:
		var batch: Dictionary = batches[label]
		var node: MeshInstance3D = batch["node"]
		var original: Mesh = batch["original"]
		var arrays: Array = batch["arrays"]
		var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		arrays[Mesh.ARRAY_TEX_UV2] = batch["uv"]
		arrays[Mesh.ARRAY_COLOR] = batch["attributes"]
		var candidate := ArrayMesh.new()
		candidate.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		if candidate.get_surface_count() != 1 or candidate.surface_get_array_len(0) != positions.size() or candidate.surface_get_array_index_len(0) != indices.size():
			return {}
		var baseline: StandardMaterial3D = glazing[label]
		var mat := ShaderMaterial.new()
		mat.shader = SHADER
		mat.set_shader_parameter("pane_color", baseline.albedo_color)
		mat.set_shader_parameter("lamp_color", baseline.emission)
		result[label] = {"node":node,"original":original,"override":node.material_override,"mesh":candidate,"material":mat,"count":int(positions.size()/4),"baseline":baseline,"rooms":batch["rooms"],"multi_rooms":batch["multi_rooms"]}
	return result

static func set_active(prepared: Dictionary, active: bool, day: bool) -> void:
	for label: String in GROUPS:
		var entry: Dictionary = prepared[label]
		var node: MeshInstance3D = entry["node"]
		var mat: ShaderMaterial = entry["material"]
		var baseline: StandardMaterial3D = entry["baseline"]
		mat.set_shader_parameter("energy", baseline.emission_energy_multiplier if baseline.emission_enabled and not day else 0.0)
		mat.set_shader_parameter("daylight", 1.0 if day else 0.0)
		node.mesh = entry["mesh"] if active else entry["original"]
		node.material_override = mat if active else entry["override"]
