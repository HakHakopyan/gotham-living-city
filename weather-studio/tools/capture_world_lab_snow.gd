extends SceneTree
# Diagnostic host of the shared Weather Studio effect on the existing World Lab.
func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	if DisplayServer.get_name() == "headless":
		quit(1)
		return
	var vp := SubViewport.new()
	vp.size = Vector2i(1280,720)
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var scene := load("res://city/world_lab.tscn") as PackedScene
	if scene == null:
		quit(2)
		return
	var lab = scene.instantiate()
	lab.interactive = false
	lab.require_prepared_asset = true
	vp.add_child(lab)
	if not lab.ready_ok:
		quit(3)
		return
	lab.set_conditions(0.0,0.0)
	lab.set_time(2.0)
	var snow := CinematicSnow.new()
	lab.add_child(snow)
	snow.configure(1977,lab.lamp.global_position)
	for child in snow.get_children():
		if child is VisualInstance3D:
			child.layers = 2
	var out := ProjectSettings.globalize_path("res://build/world-lab-snow")
	if DirAccess.make_dir_recursive_absolute(out) != OK:
		quit(4)
		return
	var views: Array[Vector3] = [Vector3(-27,4.2,-12),Vector3(-61,2.0,-20),Vector3(-47,12,-10)]
	var target := Vector3(-44,6,-36)
	var hashes: Dictionary = {}
	var counts: Dictionary = {}
	var wind := Vector3(0.6,0.0,-0.2)
	for i in range(views.size()):
		lab.camera.position = views[i]
		lab.camera.look_at(target,Vector3.UP)
		if not snow.set_volume_anchor(_anchor(lab.camera)):
			quit(5)
			return
		for mode in ["clear","snow"]:
			var intensity := 0.0 if mode == "clear" else 0.8
			snow.advance(0.0,intensity,wind,0.75)
			var name := "%s_%d.png" % [mode,i+1]
			if not await _frame(vp,out,name,24,hashes):
				quit(6)
				return
			counts[name] = snow.visible_flakes()
	# Moving camera, same world lamp and seeded effect. Explicit fixed clock.
	for i in range(24):
		lab.camera.position = views[0].lerp(Vector3(-35,3.8,-18),float(i)/23.0)
		lab.camera.look_at(target,Vector3.UP)
		lab.set_time(2.0+float(i)/15.0)
		if not snow.set_volume_anchor(_anchor(lab.camera)):
			quit(7)
			return
		snow.advance(1.0/15.0,0.8,wind,0.75)
		var name := "motion_%03d.png" % i
		if not await _frame(vp,out,name,1,hashes):
			quit(8)
			return
		counts[name] = snow.visible_flakes()
	var file := FileAccess.open(out.path_join("metadata.json"),FileAccess.WRITE)
	if file == null:
		quit(9)
		return
	file.store_string(JSON.stringify({"scope":"diagnostic_only","asset_sha256":FileAccess.get_sha256("res://assets/generated/old_01.glb"),"definition_sha256":FileAccess.get_sha256("res://world-definition/world-lab.json"),"snow_script_sha256":FileAccess.get_sha256("res://addons/weather_studio/effects/cinematic_snow.gd"),"snow_shader_sha256":FileAccess.get_sha256("res://addons/weather_studio/shaders/cinematic_snow.gdshader"),"renderer":RenderingServer.get_current_rendering_method(),"resolution":[1280,720],"fps":15,"frames":hashes,"visible_flakes":counts,"intensity":0.8,"quality":0.75,"seed":1977,"wind_mps":[0.6,0,-0.2],"lamp_position":lab.lamp.global_position,"limitations":"airborne snow only; no roof collision or accumulation; proxy props"}, "\t"))
	file.close()
	quit(0)

func _anchor(camera: Camera3D) -> Vector3:
	var p := camera.global_position - camera.global_basis.z * 6.0
	return Vector3(p.x,maxf(0.0,camera.global_position.y-3.0),p.z+5.0)

func _frame(vp: SubViewport, out: String, name: String, settle: int, hashes: Dictionary) -> bool:
	for i in range(settle):
		await process_frame
		await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	if img == null or img.is_empty() or img.get_size() != Vector2i(1280,720) or img.save_png(out.path_join(name)) != OK:
		return false
	hashes[name] = FileAccess.get_sha256(out.path_join(name))
	return true
