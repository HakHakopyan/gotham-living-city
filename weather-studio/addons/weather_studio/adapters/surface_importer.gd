class_name WeatherSurfaceImporter
extends RefCounted
## Host adapter for prevalidated v1 metadata. No global scene discovery.
var _owned: Dictionary = {}
var _registry: WeatherSurfaceRegistry

func _init(registry: WeatherSurfaceRegistry) -> void:
	_registry = registry

func _vector(value: Variant) -> Vector3:
	if not value is Array or value.size() != 3:
		return Vector3(INF, INF, INF)
	for number in value:
		if not (number is float or number is int):
			return Vector3(INF, INF, INF)
	return Vector3(value[0],value[1],value[2])

func attach(root: Node3D, instance_id: String, data: Dictionary, glb_path: String, materials: Array[String]) -> bool:
	if not is_instance_valid(root) or not root.is_inside_tree() or _registry == null or _owned.has(instance_id):
		return false
	var id_pattern := RegEx.new()
	id_pattern.compile("^[a-z][a-z0-9_.-]{0,95}$")
	if id_pattern.search(instance_id) == null or data.get("schema_version") != 1 or data.get("coordinate_system") != "gltf_y_up_meters":
		return false
	if not FileAccess.file_exists(glb_path) or FileAccess.get_sha256(glb_path) != data.get("glb_sha256"):
		return false
	var rows: Variant = data.get("surfaces")
	if not rows is Array or rows.is_empty() or rows.size() > 32:
		return false
	var path_pattern := RegEx.new()
	path_pattern.compile("^[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*$")
	var prepared: Array[Dictionary] = []
	var seen: Dictionary = {}
	for row in rows:
		if not row is Dictionary:
			return false
		var sid: Variant = row.get("id")
		var path: Variant = row.get("node_path")
		if not sid is String or not path is String or id_pattern.search(sid) == null or path_pattern.search(path) == null or seen.has(sid) or not materials.has(row.get("material_id")):
			return false
		seen[sid] = true
		var target := root.get_node_or_null(NodePath(path)) as Node3D
		var proxy: Variant = row.get("proxy")
		if target == null or not proxy is Dictionary or proxy.get("kind") != "local_aabb":
			return false
		var low := _vector(proxy.get("min_m"))
		var size := _vector(proxy.get("size_m"))
		if not low.is_finite() or not size.is_finite() or size.x <= 0.0 or size.y <= 0.0 or size.z <= 0.0:
			return false
		for field in ["snow_retention","water_absorption","drainage_per_second"]:
			var n: Variant = row.get(field)
			if not (n is float or n is int) or not is_finite(float(n)) or n < 0 or n > 1:
				return false
		prepared.append({"target":target,"id":StringName(instance_id + "/" + sid),"bounds":AABB(low,size),"retention":row["snow_retention"],"absorption":row["water_absorption"],"drainage":row["drainage_per_second"]})
	var added: Array[WeatherSurfaceProxy] = []
	for row in prepared:
		var surface := WeatherSurfaceProxy.new()
		surface.surface_id = row["id"]
		surface.bounds = row["bounds"]
		surface.snow_retention = row["retention"]
		surface.water_absorption = row["absorption"]
		surface.drainage_per_second = row["drainage"]
		row["target"].add_child(surface)
		if not _registry.register_surface(surface):
			surface.free()
			_release(added)
			return false
		added.append(surface)
	_owned[instance_id] = added
	return true

func detach(instance_id: String) -> bool:
	if not _owned.has(instance_id):
		return false
	_release(_owned[instance_id])
	_owned.erase(instance_id)
	return true

func _release(nodes: Array[WeatherSurfaceProxy]) -> void:
	for node in nodes:
		if is_instance_valid(node):
			_registry.unregister_surface(node.surface_id)
			node.free()
