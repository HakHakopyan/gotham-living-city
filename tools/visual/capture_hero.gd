extends SceneTree
# Real Mobile/Vulkan rendering under Xvfb; no dummy renderer.
const SIZE := Vector2i(720, 960)
const WARMUP_FRAMES := 24
const STABILITY_LIMIT := 0.5
const PBR = preload("res://city/pbr_materials.gd")
const HeroMaterials = preload("res://city/hero_materials.gd")
const HeroPractical = preload("res://engine/lighting/hero_practical.gd")
const GlazingDepth = preload("res://tools/visual/glazing_depth.gd")

func _initialize() -> void:
	call_deferred("_capture")

func _fail(message: String) -> void:
	push_error(message)
	quit(1)

func _vec(values: Array) -> Vector3:
	# Blender Z-up to glTF/Godot Y-up.
	return Vector3(float(values[0]), float(values[2]), -float(values[1]))

func _frame_difference(a: Image, b: Image) -> float:
	var aa := a.duplicate() as Image
	var bb := b.duplicate() as Image
	aa.resize(90,120,Image.INTERPOLATE_BILINEAR)
	bb.resize(90,120,Image.INTERPOLATE_BILINEAR)
	aa.convert(Image.FORMAT_RGB8)
	bb.convert(Image.FORMAT_RGB8)
	var x: PackedByteArray = aa.get_data()
	var y: PackedByteArray = bb.get_data()
	var total: float = 0.0
	for i: int in range(x.size()):
		total += absf(float(x[i])-float(y[i]))
	return total/float(x.size())

# Lab-only, shared periodic emission texture. The GLB uses tiled metric UVs,
# not normalized UVs per pane. Smooth periodic components avoid hard tile seams.
func _radiance_mask() -> Image:
	var mask := Image.create_empty(64,64,false,Image.FORMAT_RGB8)
	for y: int in range(64):
		for x: int in range(64):
			var u: float = TAU * float(x) / 64.0
			var v: float = TAU * float(y) / 64.0
			var value: float = 0.64 + 0.20*cos(v) + 0.10*cos(u+v) + 0.06*cos(2.0*u-v)
			mask.set_pixel(x,y,Color(value,value,value,1.0))
	return mask

func _capture() -> void:
	if DisplayServer.get_name() == "headless" or RenderingServer.get_current_rendering_method() != "mobile" or RenderingServer.get_current_rendering_driver_name() != "vulkan":
		_fail("Capture requires a real rendering device")
		return
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://assets/generated/manifest.json"))
	if not manifest is Dictionary or not manifest.has("views"):
		_fail("Missing shared camera manifest")
		return
	var packed := load("res://assets/generated/old_01.glb") as PackedScene
	if packed == null:
		_fail("Missing imported hero asset")
		return
	var viewport := SubViewport.new()
	viewport.size = SIZE
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.scaling_3d_scale = 1.0
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var stage := Node3D.new()
	viewport.add_child(stage)
	var building := packed.instantiate() as Node3D
	stage.add_child(building)
	var entry_practical: SpotLight3D = HeroPractical.create(stage)
	var glazing: Dictionary = HeroMaterials.bind(building)
	var surfaces: Dictionary = HeroMaterials.bind_surfaces(building)
	if surfaces.size() != 2:
		_fail("Incomplete stone/metal surface bindings")
		return
	if glazing.size()!=3:
		_fail("Incomplete hero glazing")
		return
	var depth: Dictionary = GlazingDepth.prepare(building,glazing)
	if depth.size() != 3:
		_fail("Unsupported glazing quad layout")
		return
	var source_geometry: Dictionary = GlazingDepth.canonical_source("res://assets/generated/old_01.glb",str(manifest["glb_sha256"]))
	if source_geometry.size() != GlazingDepth.GROUPS.size():
		_fail("Missing exact canonical glazing source")
		return
	const DARK_TRANSMISSION := 0.25
	var canonical: Dictionary = GlazingDepth.prepare(building,glazing,DARK_TRANSMISSION,source_geometry)
	if canonical.size() != GlazingDepth.GROUPS.size():
		_fail("Canonical glazing source mapping rejected")
		return
	var pane_counts: Dictionary = {}
	for label: String in GlazingDepth.GROUPS:
		pane_counts[label] = depth[label]["count"]
	var aperture_count: int = 0
	var multi_aperture_count: int = 0
	for label: String in GlazingDepth.GROUPS:
		aperture_count += int(depth[label]["rooms"])
		multi_aperture_count += int(depth[label]["multi_rooms"])
	var canonical_count: int = 0
	var canonical_multi: int = 0
	for label: String in GlazingDepth.GROUPS:
		if canonical[label]["count"] != pane_counts[label]:
			_fail("Canonical glazing pane count mismatch")
			return
		canonical_count += int(canonical[label]["rooms"])
		canonical_multi += int(canonical[label]["multi_rooms"])
	var depth_ab: Dictionary = {"schema":4,"view":2,"groups":pane_counts,"method":"metric_canonical_aperture_shared_radiance","aperture_count":aperture_count,"multi_aperture_count":multi_aperture_count,"canonical_aperture_count":canonical_count,"canonical_multi_aperture_count":canonical_multi,"source_glb_sha256":manifest["glb_sha256"],"dark_transmission":DARK_TRANSMISSION,"cases":{}}
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.tonemap_white = 1.0
	env.ambient_light_sky_contribution = 0.0
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(150,150)
	ground.mesh = plane
	ground.material_override = HeroMaterials.reference_ground()
	if ground.material_override == null:
		_fail("Missing reference ground material")
		return
	stage.add_child(ground)
	var moon := DirectionalLight3D.new()
	moon.shadow_enabled = true
	moon.rotation_degrees = Vector3(-48,-35,0)
	stage.add_child(moon)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-10,8,19)
	fill.omni_range = 40
	fill.light_color = Color("#ffc18c")
	stage.add_child(fill)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-30,145,0)
	stage.add_child(rim)
	var camera := Camera3D.new()
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.fov = float(manifest["vertical_fov_degrees"])
	camera.near = 0.1
	camera.far = 220
	stage.add_child(camera)
	camera.current = true
	var out: String = ProjectSettings.globalize_path("res://build/godot-review")
	DirAccess.make_dir_recursive_absolute(out)
	var info: Dictionary = {"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"engine":Engine.get_version_info(),"resolution":[720,960],"views":manifest["views"],"vertical_fov_degrees":camera.fov,"asset_sha256":manifest["glb_sha256"],"note":"Isolated hero scene; software Vulkan CI, not Android GPU. Lighting approximates offline rig; not equivalent GI.","tonemap":"filmic","asset_revision":manifest.get("revision",""),"night_window_scale":manifest.get("night_window_scale",1.0)}
	info["gpu_name"] = RenderingServer.get_video_adapter_name()
	info["gpu_api"] = RenderingServer.get_video_adapter_api_version()
	info["warmup_frames"] = WARMUP_FRAMES
	info["stability_limit_rgb_255"] = STABILITY_LIMIT
	var stability: Dictionary = {}
	var settings: Dictionary = {}
	var frame_hashes: Dictionary = {}
	var clay := StandardMaterial3D.new()
	clay.albedo_color = Color("#a0a0a0")
	clay.roughness = 1.0
	var overrides: Dictionary = {}
	for child: Node in building.find_children("*","MeshInstance3D",true,false):
		var mesh := child as MeshInstance3D
		overrides[mesh] = mesh.material_override
	if overrides.is_empty():
		_fail("Missing hero mesh instances")
		return
	var ground_original: Material = ground.material_override
	info["source_sha"] = FileAccess.get_file_as_string("res://build/artwork/source-commit.txt").strip_edges()
	info["manifest_sha256"] = FileAccess.get_sha256("res://assets/generated/manifest.json")
	info["actual_glb_sha256"] = FileAccess.get_sha256("res://assets/generated/old_01.glb")
	if info["actual_glb_sha256"] != info["asset_sha256"]:
		_fail("Hero GLB hash mismatch")
		return
	info["layer_contract"] = {"schema":1,"A":"clay","B":"pbr_neutral","C":"day_night","D":"NOT_IMPLEMENTED","E":"NOT_IMPLEMENTED"}
	info["clay_color"] = clay.albedo_color.to_html()
	info["surface_response"] = {"schema":1,"wetness":HeroMaterials.REFERENCE_WETNESS,"groups":HeroMaterials.SURFACES,"mode":"uniform diagnostic; no wetness mask or dynamic weather"}
	# Capture C first: diagnostic lighting/shadow changes must never leak into C.
	for mode: String in ["night","day","a_geometry","b_materials"]:
		var diagnostic: bool = mode == "a_geometry" or mode == "b_materials"
		var day: bool = mode == "day" or diagnostic
		env.background_color = Color("#778b9c") if day else Color("#0c1726")
		env.ambient_light_color = Color("#a5bacd") if day else Color("#718cac")
		env.ambient_light_energy = 0.48 if day else 0.40
		moon.light_color = Color("#fff1da") if day else Color("#a6c5ff")
		moon.light_energy = 1.25 if day else 0.90
		fill.light_energy = 0.0 if day else 5.0
		rim.light_color = Color("#bdc9d8") if day else Color("#789dff")
		rim.light_energy = 0.28 if day else 0.42
		# Only the primary directional light casts directional shadows.
		rim.shadow_enabled = false
		HeroMaterials.set_surface_wetness(surfaces, 0.0 if diagnostic else HeroMaterials.REFERENCE_WETNESS)
		for node: Variant in overrides:
			var mesh := node as MeshInstance3D
			mesh.material_override = clay if mode == "a_geometry" else overrides[node]
		ground.material_override = clay if mode == "a_geometry" else ground_original
		if diagnostic:
			env.background_color = Color("#59616b")
			env.ambient_light_color = Color.WHITE
			# #85 retained the actual flat clay frames; two shadowed directional
			# lights produced poor relief. Use the existing single shadowed key
			# and a white nearby raking light (the positional light works in C).
			# Both diagnostics use exactly the same setup, after C is captured.
			env.ambient_light_energy = 0.30
			moon.light_color = Color.WHITE
			moon.light_energy = 1.35
			fill.position = Vector3(-13,15,20)
			fill.omni_range = 36.0
			fill.light_color = Color.WHITE
			fill.light_energy = 7.0
			rim.light_color = Color.WHITE
			rim.light_energy = 0.45
		HeroMaterials.set_daylight(glazing,1.0 if day else 0.0)
		HeroPractical.set_daylight(entry_practical,1.0 if day else 0.0)
		settings[mode] = {"ambient_energy":env.ambient_light_energy,"ambient_color":env.ambient_light_color.to_html(),"key_energy":moon.light_energy,"key_color":moon.light_color.to_html(),"fill_energy":fill.light_energy,"fill_color":fill.light_color.to_html(),"fill_position":[fill.position.x,fill.position.y,fill.position.z],"fill_range":fill.omni_range,"rim_energy":rim.light_energy,"rim_color":rim.light_color.to_html(),"rim_shadow":rim.shadow_enabled,"exposure":env.tonemap_exposure,"background":env.background_color.to_html(),"emission_daylight":1.0 if day else 0.0,"key_rotation":[moon.rotation_degrees.x,moon.rotation_degrees.y,moon.rotation_degrees.z],"rim_rotation":[rim.rotation_degrees.x,rim.rotation_degrees.y,rim.rotation_degrees.z]}
		settings[mode]["entry_practical"] = {"energy":entry_practical.light_energy,"visible":entry_practical.visible,"position":[entry_practical.position.x,entry_practical.position.y,entry_practical.position.z],"rotation":[entry_practical.rotation_degrees.x,entry_practical.rotation_degrees.y,entry_practical.rotation_degrees.z],"color":entry_practical.light_color.to_html(),"range":entry_practical.spot_range,"angle":entry_practical.spot_angle,"shadow":entry_practical.shadow_enabled}
		var views: Array = manifest["views"]
		for i: int in range(views.size()):
			camera.position = _vec(views[i]["position"])
			camera.look_at(_vec(views[i]["target"]),Vector3.UP)
			for frame: int in range(WARMUP_FRAMES):
				await process_frame
				await RenderingServer.frame_post_draw
			var im := viewport.get_texture().get_image()
			if im.is_empty():
				_fail("Empty render")
				return
			for frame: int in range(4):
				await process_frame
				await RenderingServer.frame_post_draw
			var second := viewport.get_texture().get_image()
			if second.is_empty():
				_fail("Empty repeat frame")
				return
			var difference: float = _frame_difference(im,second)
			var suffix: String = "" if i==0 else "_"+str(i+1)
			stability[mode+suffix] = difference
			if difference > STABILITY_LIMIT:
				_fail("Unstable frame "+mode+suffix+": "+str(difference))
				return
			if second.save_png(out+"/"+mode+suffix+".png") != OK:
				_fail("Failed writing screenshot")
				return
			frame_hashes[mode+suffix+".png"] = FileAccess.get_sha256(out+"/"+mode+suffix+".png")
			# S01 repeat diagnosis: isolate directional contributions, not a new art layer.
			if mode == "a_geometry" and i == 1:
				if not moon.shadow_enabled:
					_fail("Light probe expected canonical shadowed key")
					return
				var probe_key_energy: float = moon.light_energy
				var probe_rim_energy: float = rim.light_energy
				var probe_samples: Dictionary = {}
				var probe_restoration: float = 0.0
				for probe_state: String in ["key_off","shadow_off","rim_off","restore"]:
					moon.light_energy = 0.0 if probe_state == "key_off" else probe_key_energy
					moon.shadow_enabled = probe_state != "shadow_off"
					rim.light_energy = 0.0 if probe_state == "rim_off" else probe_rim_energy
					for frame: int in range(WARMUP_FRAMES):
						await process_frame
						await RenderingServer.frame_post_draw
					var probe_first := viewport.get_texture().get_image()
					for frame: int in range(4):
						await process_frame
						await RenderingServer.frame_post_draw
					var probe_last := viewport.get_texture().get_image()
					if probe_first.is_empty() or probe_last.is_empty():
						_fail("Empty light probe")
						return
					var probe_drift: float = _frame_difference(probe_first,probe_last)
					if probe_drift > STABILITY_LIMIT:
						_fail("Unstable light probe "+probe_state)
						return
					var probe_name: String = "light_probe_"+probe_state
					var probe_path: String = out+"/"+probe_name+".png"
					if probe_last.save_png(probe_path) != OK:
						_fail("Failed writing light probe")
						return
					probe_samples[probe_name] = {"sha256":FileAccess.get_sha256(probe_path),"key_energy":moon.light_energy,"rim_energy":rim.light_energy,"key_shadow":moon.shadow_enabled,"stability":probe_drift}
					if probe_state == "restore":
						probe_restoration = _frame_difference(second,probe_last)
						if probe_restoration > STABILITY_LIMIT:
							_fail("Light probe restoration failed: "+str(probe_restoration))
							return
				info["light_probe"] = {"schema":1,"view":2,"mode":"a_geometry","baseline_sha256":frame_hashes["a_geometry_2.png"],"samples":probe_samples,"restoration_drift":probe_restoration}
			# One controlled C-lighting experiment, not a new art layer. Capture the
			# old direction and then restore the candidate in the same process/view.
			if mode == "night" and i == 0:
				var candidate_rotation: Vector3 = entry_practical.rotation_degrees
				var evidence: Dictionary = {}
				for sample_name: String in ["practical_before","practical_recheck"]:
					entry_practical.rotation_degrees = Vector3(-65.0,0.0,0.0) if sample_name == "practical_before" else candidate_rotation
					for frame: int in range(WARMUP_FRAMES):
						await process_frame
						await RenderingServer.frame_post_draw
					var sample_first := viewport.get_texture().get_image()
					for frame: int in range(4):
						await process_frame
						await RenderingServer.frame_post_draw
					var sample_last := viewport.get_texture().get_image()
					if sample_first.is_empty() or sample_last.is_empty():
						_fail("Empty practical comparison frame")
						return
					var sample_drift: float = _frame_difference(sample_first,sample_last)
					if sample_drift > STABILITY_LIMIT:
						_fail("Unstable practical comparison "+sample_name)
						return
					var sample_path: String = out+"/"+sample_name+".png"
					if sample_last.save_png(sample_path) != OK:
						_fail("Cannot save practical comparison")
						return
					evidence[sample_name] = {"sha256":FileAccess.get_sha256(sample_path),"rotation":[entry_practical.rotation_degrees.x,entry_practical.rotation_degrees.y,entry_practical.rotation_degrees.z],"stability":sample_drift}
					if sample_name == "practical_recheck":
						var restoration_drift: float = _frame_difference(second,sample_last)
						if restoration_drift > STABILITY_LIMIT:
							_fail("Practical candidate did not restore: "+str(restoration_drift))
							return
						evidence["restoration_drift"] = restoration_drift
				info["practical_ab"] = {"schema":1,"view":1,"mode":"night","candidate_file":"night.png","candidate_sha256":frame_hashes["night.png"],"samples":evidence}
				# Fixed camera and lighting: dry -> rainy -> restored rainy.
				var surface_evidence: Dictionary = {}
				for surface_sample: String in ["surface_dry", "surface_recheck"]:
					var sample_wetness: float = 0.0 if surface_sample == "surface_dry" else HeroMaterials.REFERENCE_WETNESS
					HeroMaterials.set_surface_wetness(surfaces, sample_wetness)
					for frame: int in range(WARMUP_FRAMES):
						await process_frame
						await RenderingServer.frame_post_draw
					var sample_first := viewport.get_texture().get_image()
					for frame: int in range(4):
						await process_frame
						await RenderingServer.frame_post_draw
					var sample_last := viewport.get_texture().get_image()
					if sample_first.is_empty() or sample_last.is_empty():
						_fail("Empty surface sample")
						return
					var drift: float = _frame_difference(sample_first, sample_last)
					if drift > STABILITY_LIMIT:
						_fail("Unstable surface sample " + surface_sample)
						return
					var sample_path: String = out + "/" + surface_sample + ".png"
					if sample_last.save_png(sample_path) != OK:
						_fail("Cannot save surface comparison")
						return
					surface_evidence[surface_sample] = {"sha256":FileAccess.get_sha256(sample_path),"wetness":sample_wetness,"stability":drift}
					if surface_sample == "surface_recheck":
						var restoration: float = _frame_difference(second, sample_last)
						if restoration > STABILITY_LIMIT:
							_fail("Surface wet state failed restoration: " + str(restoration))
							return
						surface_evidence["restoration_drift"] = restoration
				info["surface_ab"] = {"schema":1,"view":1,"mode":"night","wet_sha256":frame_hashes["night.png"],"samples":surface_evidence}

			# Close-up C/night view 2, same process and fixed exposure. Keep canonical
			# C frames intact; no transfer to runtime, no change to daylight or occupancy.
			if mode == "night" and i == 1:
				var mask := _radiance_mask()
				var mask_path: String = out+"/glazing_mask.png"
				if mask.save_png(mask_path) != OK:
					_fail("Cannot save glazing mask")
					return
				var texture := ImageTexture.create_from_image(mask)
				var original: Dictionary = {}
				for label: String in ["WarmWindows","CoolWindows"]:
					var mat: StandardMaterial3D = glazing[label]
					original[label] = [mat.emission_texture,mat.emission_operator]
				var samples: Dictionary = {}
				for sample_name: String in ["glazing_candidate","glazing_recheck"]:
					var active: bool = sample_name == "glazing_candidate"
					for label: String in original:
						var mat: StandardMaterial3D = glazing[label]
						if active:
							mat.emission_texture = texture
							mat.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
						else:
							mat.emission_texture = original[label][0]
							mat.emission_operator = int(original[label][1])
					for frame: int in range(WARMUP_FRAMES):
						await process_frame
						await RenderingServer.frame_post_draw
					var first := viewport.get_texture().get_image()
					for frame: int in range(4):
						await process_frame
						await RenderingServer.frame_post_draw
					var last := viewport.get_texture().get_image()
					if first.is_empty() or last.is_empty():
						_fail("Empty glazing comparison")
						return
					var drift: float = _frame_difference(first,last)
					if drift > STABILITY_LIMIT:
						_fail("Unstable glazing sample "+sample_name)
						return
					var sample_path: String = out+"/"+sample_name+".png"
					if last.save_png(sample_path) != OK:
						_fail("Cannot save glazing comparison")
						return
					samples[sample_name] = {"sha256":FileAccess.get_sha256(sample_path),"mask_enabled":active,"stability":drift}
					if not active:
						var restored: float = _frame_difference(second,last)
						if restored > STABILITY_LIMIT:
							_fail("Glazing baseline failed restoration: "+str(restored))
							return
						samples["restoration_drift"] = restored
				info["glazing_ab"] = {"schema":1,"view":2,"mode":"night","baseline_sha256":frame_hashes["night_2.png"],"mask_sha256":FileAccess.get_sha256(mask_path),"mask_size":[64,64],"groups":["WarmWindows","CoolWindows"],"uv":"existing_metric_tiled","samples":samples}

			# Additional independent day/night experiment. Preserve earlier diagnostics.
			if (mode == "night" or mode == "day") and i == 1:
				var depth_samples: Dictionary = {}
				var depth_states: Array[String] = ["candidate","canonical","shared","shop","shared_recheck","recheck"]
				var shared_frame: Image
				for state: String in depth_states:
					var active: bool = state != "recheck"
					var use_canonical: bool = state in ["canonical","shared","shop","shared_recheck"]
					var shared: bool = state in ["shared","shop","shared_recheck"]
					var shop: bool = state == "shop"
					GlazingDepth.set_active(canonical if use_canonical else depth, active, day, shared, shop)
					var sample_name: String = "depth_"+mode+"_"+state
					for frame: int in range(WARMUP_FRAMES):
						await process_frame
						await RenderingServer.frame_post_draw
					var first := viewport.get_texture().get_image()
					for frame: int in range(4):
						await process_frame
						await RenderingServer.frame_post_draw
					var last := viewport.get_texture().get_image()
					if first.is_empty() or last.is_empty():
						_fail("Empty depth comparison")
						return
					var drift: float = _frame_difference(first,last)
					if drift > STABILITY_LIMIT:
						_fail("Unstable depth comparison "+sample_name)
						return
					var path: String = out+"/"+sample_name+".png"
					if last.save_png(path) != OK:
						_fail("Cannot save depth comparison")
						return
					depth_samples[sample_name] = {"sha256":FileAccess.get_sha256(path),"active":active,"canonical":use_canonical,"shared_lighting":shared,"shop_furnishing":shop,"stability":drift}
					if state == "shared":
						shared_frame = last
					if state == "shared_recheck":
						var shop_restored: float = _frame_difference(shared_frame,last)
						if shop_restored > STABILITY_LIMIT:
							_fail("Shop baseline failed restoration: "+str(shop_restored))
							return
						depth_samples["shop_restoration_drift"] = shop_restored
					if not active:
						var restored: float = _frame_difference(second,last)
						if restored > STABILITY_LIMIT:
							_fail("Depth baseline failed restoration: "+str(restored))
							return
						depth_samples["restoration_drift"] = restored
				depth_ab["cases"][mode] = {"baseline_sha256":frame_hashes[mode+"_2.png"],"samples":depth_samples}
	info["depth_ab"] = depth_ab
	info["frame_hashes"] = frame_hashes
	info["lighting"] = settings
	info["within_run_stability"] = stability
	var meta := FileAccess.open(out+"/metadata.json",FileAccess.WRITE)
	meta.store_string(JSON.stringify(info,"\t"))
	meta.close()
	quit(0)
