extends SceneTree
# Diagnostic only: standalone real Godot viewport, no APK or baseline replacement.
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
		quit(1)
		return
	var lab = scene.instantiate()
	lab.interactive = false
	lab.require_prepared_asset = true
	vp.add_child(lab)
	if not lab.ready_ok:
		quit(1)
		return
	var out := ProjectSettings.globalize_path("res://build/world-lab")
	if DirAccess.make_dir_recursive_absolute(out) != OK:
		quit(1)
		return
	var cameras: Array[Vector3] = [Vector3(-27,4.2,-12),Vector3(-61,2.0,-20),Vector3(-47,12,-10)]
	var target := Vector3(-44,6,-36)
	var states: Array[Vector2] = [Vector2(12,0),Vector2(18.5,0),Vector2(0,0),Vector2(0,1)]
	var names: Array[String] = ["day","dusk","night","wet_night"]
	var hashes: Dictionary = {}
	lab.set_time(2.0)
	for i: int in range(states.size()):
		lab.set_conditions(states[i].x,states[i].y)
		for j: int in range(cameras.size()):
			lab.camera.position = cameras[j]
			lab.camera.look_at(target,Vector3.UP)
			for k: int in range(24):
				await process_frame
				await RenderingServer.frame_post_draw
			var image := vp.get_texture().get_image()
			var name := "%s_%d.png" % [names[i],j+1]
			if image.is_empty() or image.save_png(out+"/"+name) != OK:
				quit(1)
				return
			hashes[name] = FileAccess.get_sha256(out+"/"+name)
	# Same pose, hour and wetness; isolate each effect and restore all-on.
	lab.camera.position = cameras[0]
	lab.camera.look_at(target,Vector3.UP)
	var cases := [
		["all_on",true,true,true,true],
		["without_light",false,true,true,true],
		["without_reflections",true,false,true,true],
		["without_atmosphere",true,true,false,true],
		["without_optics",true,true,true,false],
		["all_on_repeat",true,true,true,true]
	]
	for effect_case: Array in cases:
		lab.set_effects(effect_case[1],effect_case[2],effect_case[3],effect_case[4])
		for k: int in range(32):
			await process_frame
			await RenderingServer.frame_post_draw
		var frame := vp.get_texture().get_image()
		var name := "ab_"+String(effect_case[0])+".png"
		if frame.is_empty() or frame.save_png(out+"/"+name) != OK:
			quit(1)
			return
		hashes[name] = FileAccess.get_sha256(out+"/"+name)
	var info := FileAccess.open(out+"/metadata.json",FileAccess.WRITE)
	if info == null:
		quit(1)
		return
	info.store_string(JSON.stringify({"scope":"diagnostic_only","asset_sha256":FileAccess.get_sha256("res://assets/generated/old_01.glb"),"definition_sha256":FileAccess.get_sha256("res://world-definition/world-lab.json"),"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"resolution":[1280,720],"views":cameras,"target":target,"states":states,"frames":hashes,"ablation":{"hour":0,"wetness":1,"camera":0,"cases":cases,"effects":["lighting","reflections","atmosphere","optics"]},"wetness":"surface response and fog only, no rain simulation","props":"diagnostic proxies"}, "\t"))
	info.close()
	quit(0)
