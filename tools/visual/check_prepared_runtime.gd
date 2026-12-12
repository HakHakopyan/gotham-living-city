extends SceneTree
# Validate actual downloaded GLBs through Godot's runtime GLTF importer.
# No asset ID, catalog or scene placement is built into this adapter.
func _initialize() -> void:
	call_deferred("_run")

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _meshes(node: Node, result: Array[MeshInstance3D]) -> void:
	if node is MeshInstance3D:
		result.append(node as MeshInstance3D)
	for child: Node in node.get_children():
		_meshes(child,result)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		_fail("Expected handoff directory and checkout")
		return
	var folder: String = args[0]
	var raw: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("handoff.json")))
	if not raw is Dictionary or raw.get("schema") != 1 or raw.get("checkout") != args[1] or raw.get("release_authorized") != false:
		_fail("Invalid prepared runtime handoff")
		return
	var records: Array = raw.get("resources",[])
	if records.is_empty() or records.size() > 64:
		_fail("Invalid resource count")
		return
	var ids: Dictionary = {}
	var evidence: Array[Dictionary] = []
	for row: Dictionary in records:
		var id: String = row["id"]
		var file: String = row["file"]
		if ids.has(id) or file != id+".glb" or file.get_file()!=file:
			_fail("Unsafe resource identity")
			return
		ids[id]=true
		var path := folder.path_join(file)
		if FileAccess.get_sha256(path) != row["sha256"]:
			_fail("Resource hash mismatch")
			return
		var importer := GLTFDocument.new()
		var state := GLTFState.new()
		if importer.append_from_file(path,state) != OK:
			_fail("GLTF import failed: "+id)
			return
		var scene := importer.generate_scene(state) as Node3D
		if scene == null:
			_fail("Empty runtime scene: "+id)
			return
		root.add_child(scene)
		var meshes: Array[MeshInstance3D] = []
		_meshes(scene,meshes)
		if meshes.size() != int(row["meshes"]):
			_fail("Runtime mesh inventory mismatch: "+id)
			return
		var bounds := AABB()
		var surfaces := 0
		for node: MeshInstance3D in meshes:
			if node.mesh == null or node.mesh.get_surface_count() == 0:
				_fail("Empty runtime mesh")
				return
			var box: AABB = node.global_transform * node.get_aabb()
			bounds = box if surfaces==0 else bounds.merge(box)
			for i: int in range(node.mesh.get_surface_count()):
				var material := node.get_active_material(i) as StandardMaterial3D
				if material == null or material.albedo_texture == null or material.normal_texture == null or material.roughness_texture == null:
					_fail("Missing embedded PBR surface")
					return
				surfaces += 1
		if not bounds.size.is_finite() or bounds.size.x<=0 or bounds.size.y<=0 or bounds.size.z<=0:
			_fail("Invalid runtime 3D bounds")
			return
		evidence.append({"id":id,"sha256":row["sha256"],"meshes":meshes.size(),"surfaces":surfaces,"size_m":[bounds.size.x,bounds.size.y,bounds.size.z]})
		scene.free()
	var output := FileAccess.open(folder.path_join("runtime-evidence.json"),FileAccess.WRITE)
	if output == null:
		_fail("Cannot write runtime evidence")
		return
	output.store_string(JSON.stringify({"schema":1,"checkout":args[1],"resources":evidence,"release_authorized":false},"\t"))
	output.close()
	print("Prepared runtime handoff PASS: ",evidence.size())
	quit(0)
