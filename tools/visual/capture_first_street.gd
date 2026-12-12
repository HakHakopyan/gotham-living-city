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

# A continuous diagnostic turn, derived from an injected alley declaration.
# No placement, building, or runtime camera route is modified.
static func _passage_position(distance: float, center: float, side: float, sidewalk_z: float, radius: float, height: float) -> Vector3:
	if distance<=4.0:
		return Vector3(center-radius-4.0+distance,height,side*sidewalk_z)
	var arc := PI*radius*0.5
	if distance<=4.0+arc:
		var angle := (distance-4.0)/radius
		return Vector3(center-radius+radius*sin(angle),height,side*(sidewalk_z+radius*(1.0-cos(angle))))
	return Vector3(center,height,side*(sidewalk_z+radius+distance-4.0-arc))

static func _passage_views(layout: Dictionary, passage_id: String) -> Array:
	var selected: Dictionary = {}
	for alley: Dictionary in layout.get("alleyways",[]):
		if alley.get("id")==passage_id and alley.get("through",false):
			selected=alley
	if selected.is_empty() or not selected["side"] in ["north","south"]:
		return []
	var center := float(selected["center_x"])
	var side := -1.0 if selected["side"]=="north" else 1.0
	var radius := minf(3.8,float(selected["width_m"])/3.0)
	var sidewalk_z := float(layout["road_width_m"])*0.5+float(layout["sidewalk_width_m"])*0.55
	if radius<1.0 or not is_finite(center) or not is_finite(sidewalk_z):
		return []
	var length := 9.0+PI*radius*0.5
	var samples := int(ceil(length/3.0*8.0))+1
	var rows: Array = []
	for i: int in samples:
		var t := float(i)/8.0
		var d := minf(t*3.0,length)
		var pos := _passage_position(d,center,side,sidewalk_z,radius,2.1)
		var aim := _passage_position(d+2.0,center,side,sidewalk_z,radius,2.3)
		rows.append({"id":"passage_%03d"%i,"position":[pos.x,pos.y,pos.z],"target":[aim.x,aim.y,aim.z],"fov":64.0,"time_seconds":t,"passage_sample":i,"weather_step_seconds":1.0 if i==0 else 0.125})
	return rows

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
	var surface_treatment: String = "baseline"
	var tone_review: bool = args.has("--tone-review")
	var presentation_path: String = ""
	var authoring_path: String = ""
	var presentation: Dictionary = {}
	var authoring: Dictionary = {}
	var passage_id: String = ""
	var review_views: String = ""
	var review_conditions: String = ""
	var walk_samples: int = 0
	var output_dir: String = base+"/frames"
	for arg: String in args:
		if arg.begins_with("--review-views="):
			review_views=arg.trim_prefix("--review-views=")
		elif arg.begins_with("--review-conditions="):
			review_conditions=arg.trim_prefix("--review-conditions=")
		elif arg.begins_with("--surface-treatment="):
			surface_treatment=arg.trim_prefix("--surface-treatment=")
		elif arg.begins_with("--presentation-profile="):
			presentation_path=arg.trim_prefix("--presentation-profile=")
		elif arg.begins_with("--authoring-profile="):
			authoring_path=arg.trim_prefix("--authoring-profile=")
		elif arg.begins_with("--review-passage="):
			passage_id=arg.trim_prefix("--review-passage=")
		elif arg.begins_with("--review-dir="):
			output_dir=arg.trim_prefix("--review-dir=")
		elif arg.begins_with("--review-walk-samples="):
			var value := arg.trim_prefix("--review-walk-samples=")
			if not value.is_valid_int() or int(value)<2 or int(value)>240:
				_fail("review walk needs 2 to 240 samples")
				return
			walk_samples=int(value)
	var profile_review: bool = not presentation_path.is_empty() or not authoring_path.is_empty()
	var modes: Array = ["baseline","profile_material","profile_lighting","profile_full"] if profile_review else ["baseline","tones","tones_wet"]
	if (not surface_treatment in modes) or (tone_review and (not quick or not cinema or noir_art_review)) or (not tone_review and (surface_treatment!="baseline" or not passage_id.is_empty() or profile_review)):
		_fail("invalid isolated tonal treatment")
		return
	if profile_review:
		if presentation_path.is_empty() or authoring_path.is_empty() or compat:
			_fail("both profile inputs and Mobile renderer required")
			return
		var p: Variant = JSON.parse_string(FileAccess.get_file_as_string(presentation_path))
		var a: Variant = JSON.parse_string(FileAccess.get_file_as_string(authoring_path))
		if not p is Dictionary or not a is Dictionary or p.get("schema")!=1 or a.get("schema")!=1 or a.get("view_independent")!=true or p.get("art_profile_sha256")!=FileAccess.get_sha256(authoring_path):
			_fail("invalid or stale presentation profile")
			return
		presentation=p
		authoring=a
	if quick and (review_views.is_empty() or review_conditions.is_empty() or output_dir==base+"/frames" or DirAccess.dir_exists_absolute(ProjectSettings.globalize_path(output_dir))):
		_fail("quick comparison needs explicit views, conditions and a new review directory")
		return
	if not quick and (not review_views.is_empty() or not review_conditions.is_empty() or output_dir!=base+"/frames" or walk_samples>0):
		_fail("selection only allowed for explicitly diagnostic quick review")
		return
	var vp := SubViewport.new()
	vp.size=Vector2i(768,432) if quick and (not tone_review or compat) else Vector2i(1280,720)
	vp.own_world_3d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	vp.msaa_3d=Viewport.MSAA_2X
	root.add_child(vp)
	var street := StreetWorld.new()
	street.noir_art_review = noir_art_review
	street.surface_treatment=surface_treatment
	street.presentation_profile=presentation
	street.authoring_profile=authoring
	vp.add_child(street)
	if not street.build(layout_path,style_path,base,cinema,args.has("--draft-geometry")):
		_fail("shared world construction failed")
		return
	if street.layout.has("presentation"):
		surface_treatment=street.surface_treatment
		presentation_path=base+"/street-presentation.json"
		authoring_path=base+"/art-direction.json"
		profile_review=true
	var layout: Dictionary = street.layout
	var selected_views: Array = _selected(layout["views"],review_views)
	var selected_conditions: Array = _selected(layout["conditions"],review_conditions)
	if selected_views.is_empty() or selected_conditions.is_empty():
		_fail("unknown or empty quick selection")
		return
	if not passage_id.is_empty():
		var passage_views := _passage_views(layout,passage_id)
		if passage_views.is_empty():
			_fail("unknown or invalid through-passage")
			return
		selected_views=selected_views.duplicate(true)
		selected_views.append_array(passage_views)
	if walk_samples>0:
		if not layout.has("walk_route"):
			_fail("selected layout has no walk route")
			return
		selected_views=selected_views.duplicate(true)
		var length := float(street.walk_route_length_m())
		for i: int in walk_samples:
			var distance := length*float(i)/float(walk_samples-1)
			selected_views.append({"id":"walk_%03d"%i,"walk_distance_m":distance,
				"time_seconds":distance/float(layout["walk_route"]["speed_mps"]),"weather_step_seconds":0.18})
	var sig: String = street._signature()
	var frames: Dictionary = {}
	var actor_frame_positions: Dictionary = {}
	var weather_states: Dictionary = {}
	var camera_frames: Dictionary = {}
	var post_step_weather: Dictionary = {}
	var simulation_seconds: float = 0.0
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output_dir))!=OK:
		_fail("cannot create frames")
		return
	for condition: Dictionary in selected_conditions:
		street.apply_condition(condition)
		weather_states[condition["id"]]=street.weather_snapshot()
		for view: Dictionary in selected_views:
			if view.has("walk_distance_m"):
				street.camera.fov=65.0
				street.set_walk_route(float(view["walk_distance_m"]))
			else:
				street.apply_view(view)
			street._advance_actors(float(view.get("time_seconds",0.0)))
			var weather_seconds := float(view.get("weather_step_seconds",1.0))
			var steps := int(ceil(weather_seconds/0.05))
			var dt := weather_seconds/float(steps)
			for j: int in steps:
				street.advance_weather(dt)
				simulation_seconds+=dt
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
			var p := street.camera.global_position
			var b := street.camera.global_basis
			camera_frames[name]={"position":[p.x,p.y,p.z],"basis":[[b.x.x,b.x.y,b.x.z],[b.y.x,b.y.y,b.y.z],[b.z.x,b.z.y,b.z.z]],"fov":street.camera.fov}
			post_step_weather[name]={"weather":street.weather_snapshot(),"precipitation_clock_seconds":simulation_seconds}
	var metadata := FileAccess.open(output_dir+"/metadata.json",FileAccess.WRITE)
	if metadata==null:
		_fail("cannot write metadata")
		return
	metadata.store_string(JSON.stringify({"scope":"diagnostic_only","selection":"quick" if quick else "full","noir_art_review":noir_art_review,"surface_treatment":surface_treatment,"presentation_profile_sha256":FileAccess.get_sha256(presentation_path) if profile_review else "","authoring_profile_sha256":FileAccess.get_sha256(authoring_path) if profile_review else "","camera_frames":camera_frames,"post_step_weather":post_step_weather,"resolution":[vp.size.x,vp.size.y],"cinematic":cinema,"light_field_sha256":FileAccess.get_sha256(base+"/light-field.json") if cinema else "","definition_sha256":FileAccess.get_sha256(layout_path),"style_sha256":FileAccess.get_sha256(style_path),"geometry_signature":sig,"assets":street.geometry,"building_count":street.entity_counts.get("building",0),"entity_counts":street.entity_counts,"factory_mode":street.factory_mode,"factory_batches":street.factory_batches.size(),"actor_count":street.actor_definitions.size(),"actor_frames":actor_frame_positions,"weather_states":weather_states,"surface_pack_sha256":FileAccess.get_sha256(street.pack_dir+"/manifest.json") if not street.surface_pack.is_empty() else "","renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"frames":frames,"views":selected_views,"conditions":selected_conditions},"\t"))
	metadata.close()
	quit(0)
