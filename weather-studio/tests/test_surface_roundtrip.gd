extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _require(ok: bool, code: int) -> bool:
	if not ok:
		push_error("Roundtrip assertion %d" % code)
		quit(code)
	return ok

func _load_asset(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path,state) != OK:
		return null
	return doc.generate_scene(state) as Node3D

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if not _require(args.size() == 1,1):
		return
	var glb := args[0].path_join("sample.glb")
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("sample.surface.json")))
	if not _require(data is Dictionary,2):
		return
	var a := _load_asset(glb)
	var b := _load_asset(glb)
	if not _require(a != null and b != null,3):
		return
	root.add_child(a)
	root.add_child(b)
	b.position.x = 5.0
	var mesh := a.get_node_or_null("Sample") as MeshInstance3D
	if not _require(mesh != null,4):
		return
	var bounds := mesh.get_aabb()
	if not _require(bounds.size.is_equal_approx(Vector3(2.4,1.2,1.8)),5):
		return
	var registry := WeatherSurfaceRegistry.new()
	var importer := WeatherSurfaceImporter.new(registry)
	var materials: Array[String] = ["lab.metal"]
	var corrupt: Dictionary = data.duplicate(true)
	corrupt["glb_sha256"] = "0".repeat(64)
	if not _require(not importer.attach(a,"a",corrupt,glb,materials),6):
		return
	if not _require(importer.attach(a,"a",data,glb,materials) and importer.attach(b,"b",data,glb,materials),7):
		return
	if not _require(not importer.attach(a,"a",data,glb,materials),8):
		return
	if not _require(is_equal_approx(registry.first_hit(Vector3(0,2,0),Vector3(0,-2,0)),0.35),9):
		return
	if not _require(is_equal_approx(registry.first_hit(Vector3(5,2,0),Vector3(5,-2,0)),0.35),10):
		return
	b.position.x = 8.0
	if not _require(registry.first_hit(Vector3(5,2,0),Vector3(5,-2,0)) < 0 and registry.first_hit(Vector3(8,2,0),Vector3(8,-2,0)) >= 0,11):
		return
	if not _require(importer.detach("a") and registry.first_hit(Vector3(0,2,0),Vector3(0,-2,0)) < 0 and importer.detach("b"),12):
		return
	print("Blender GLB surface roundtrip PASS")
	quit(0)
