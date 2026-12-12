extends SceneTree
const StreetWorld = preload("res://city/first_street_world.gd")
func _initialize() -> void:
	call_deferred("_test")
func _require(ok: bool, message: String) -> bool:
	if not ok:
		push_error(message)
		quit(1)
	return ok
func _test() -> void:
	var args := OS.get_cmdline_user_args()
	if not _require(args.size()==3,"expected layout, style and prepared base"): return
	var street := StreetWorld.new()
	root.add_child(street)
	if not _require(street.build(args[0],args[1],args[2],true),"prepared world failed"): return
	var mm: MultiMesh = street.contact_batch.multimesh
	if not _require(mm.instance_count==street.actor_definitions.size(),"one contact per actor required"): return
	var ids: Dictionary = {}
	var vehicles: int = 0
	var rainy: int = 0
	for time: float in [0.0,12.0,27.0,65.0]:
		for weather: Dictionary in street.layout["conditions"]:
			street.apply_condition(weather)
			street._advance_actors(time)
			for i: int in range(street.contact_rows.size()):
				var row: Dictionary = street.contact_rows[i]
				var entry: Dictionary = row["entry"]
				var actor: Dictionary = street.actor_definitions[entry["parent"]]
				var t := mm.get_instance_transform(i)
				var expect := street._contact_transform(row,time)
				if not _require(t.is_equal_approx(expect),"contact must follow exact actor transform"): return
				if not _require(absf(t.origin.y-(0.006 if actor["kind"]=="vehicle" else 0.126))<0.0001,"wrong supporting surface"): return
				var visible: bool = actor.get("weather")!="rain" or (weather.get("precipitation")=="rain" and float(weather["weather_intensity"])>0.0)
				if not _require(absf(mm.get_instance_color(i).a-(1.0 if visible else 0.0))<0.01,"weather visibility mismatch"): return
				if time==0.0 and weather["id"]=="day":
					if not _require(not ids.has(entry["parent"]),"duplicate contact"): return
					ids[entry["parent"]]=true
					vehicles+=1 if actor["kind"]=="vehicle" else 0
					rainy+=1 if actor.get("weather")=="rain" else 0
	if not _require(vehicles>0 and rainy>0,"fixture must exercise cars and rain-only actors"): return
	print("STREET_CONTACTS_PASS count=",mm.instance_count," vehicles=",vehicles," rain_only=",rainy," checks=",mm.instance_count*4*street.layout["conditions"].size())
	quit(0)
