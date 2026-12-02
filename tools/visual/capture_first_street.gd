extends SceneTree
const StreetWorld = preload("res://city/first_street_world.gd")
func _initialize() -> void:
	call_deferred("_capture")

func _fail(msg: String) -> void:
	push_error("Street capture: "+msg)
	quit(1)

# Fast local comparison only. Full CI capture remains unchanged.
func _selected(rows: Array, requested: String) -> Array:
	if requested.is_empty():
		return rows
	var ids := requested.split(",",false)
	var selected: Array = []
	for row: Dictionary in rows:
		if ids.has(row["id"]):
			selected.append(row)
	return selected if selected.size()==ids.size() else []

func _capture() -> void:
	var args := OS.get_cmdline_user_args()
	var compat: bool = args.has("--diagnostic-compat")
	var cinema: bool = args.has("--cinematic")
	var expected_renderer: String = "gl_compatibility" if compat else "mobile"
	if args.size()<3 or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!=expected_renderer:
		_fail("expected layout, style and output root; requested renderer required")
		return
	var layout_path: String = args[0]
	var style_path: String = args[1]
	var base: String = args[2]
	var quick: bool = args.has("--review-quick")
	var noir_art_review: bool = args.has("--noir-art-review")
	if noir_art_review and (not quick or not cinema or compat):
		_fail("Noir art comparison requires quick cinematic Mobile capture")
		return
	var review_views: String = ""
	var review_conditions: String = ""
	var output_dir: String = base+"/frames"
	for arg: String in args:
		if arg.begins_with("--review-views="):
			review_views=arg.trim_prefix("--review-views=")
		elif arg.begins_with("--review-conditions="):
			review_conditions=arg.trim_prefix("--review-conditions=")
		elif arg.begins_with("--review-dir="):
			output_dir=arg.trim_prefix("--review-dir=")
	if quick and (review_views.is_empty() or review_conditions.is_empty() or output_dir==base+"/frames" or DirAccess.dir_exists_absolute(ProjectSettings.globalize_path(output_dir))):
		_fail("quick comparison needs explicit views, conditions and a new review directory")
		return
	if not quick and (not review_views.is_empty() or not review_conditions.is_empty() or output_dir!=base+"/frames"):
		_fail("selection only allowed for explicitly diagnostic quick review")
		return
	var vp := SubViewport.new()
	vp.size=Vector2i(768,432) if quick else Vector2i(1280,720)
	vp.own_world_3d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	vp.msaa_3d=Viewport.MSAA_2X
	root.add_child(vp)
	var street := StreetWorld.new()
	street.noir_art_review = noir_art_review
	vp.add_child(street)
	if not street.build(layout_path,style_path,base,cinema,args.has("--draft-geometry")):
		_fail("shared world construction failed")
		return
	var layout: Dictionary = street.layout
	var selected_views: Array = _selected(layout["views"],review_views)
	var selected_conditions: Array = _selected(layout["conditions"],review_conditions)
	if selected_views.is_empty() or selected_conditions.is_empty():
		_fail("unknown or empty quick selection")
		return
	var sig: String = street._signature()
	var frames: Dictionary = {}
	var actor_frame_positions: Dictionary = {}
	var weather_states: Dictionary = {}
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output_dir))!=OK:
		_fail("cannot create frames")
		return
	for condition: Dictionary in selected_conditions:
		street.apply_condition(condition)
		weather_states[condition["id"]]=street.weather_snapshot()
		for view: Dictionary in selected_views:
			street.apply_view(view)
			street._advance_actors(float(view.get("time_seconds",0.0)))
			for j: int in range(20):
				street.advance_weather(0.05)
			for i: int in range(3 if quick else (5 if compat else 12)):
				await process_frame
				await RenderingServer.frame_post_draw
			if street._signature()!=sig:
				_fail("geometry changed during capture")
				return
			var name: String = condition["id"]+"_"+view["id"]+".png"
			var path: String = output_dir+"/"+name
			var im := vp.get_texture().get_image()
			if im.is_empty() or im.save_png(path)!=OK:
				_fail("cannot save frame")
				return
			frames[name]=FileAccess.get_sha256(path)
			actor_frame_positions[name]=street._actor_snapshot()
	var metadata := FileAccess.open(output_dir+"/metadata.json",FileAccess.WRITE)
	if metadata==null:
		_fail("cannot write metadata")
		return
	metadata.store_string(JSON.stringify({"scope":"diagnostic_only","selection":"quick" if quick else "full","noir_art_review":noir_art_review,"resolution":[vp.size.x,vp.size.y],"cinematic":cinema,"light_field_sha256":FileAccess.get_sha256(base+"/light-field.json") if cinema else "","definition_sha256":FileAccess.get_sha256(layout_path),"style_sha256":FileAccess.get_sha256(style_path),"geometry_signature":sig,"assets":street.geometry,"building_count":street.entity_counts.get("building",0),"entity_counts":street.entity_counts,"factory_mode":street.factory_mode,"factory_batches":street.factory_batches.size(),"actor_count":street.actor_definitions.size(),"actor_frames":actor_frame_positions,"weather_states":weather_states,"surface_pack_sha256":FileAccess.get_sha256(street.pack_dir+"/manifest.json") if not street.surface_pack.is_empty() else "","renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"frames":frames,"views":selected_views,"conditions":selected_conditions},"\t"))
	metadata.close()
	quit(0)
