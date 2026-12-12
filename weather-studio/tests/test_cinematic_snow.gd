extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func require(ok: bool, code: int) -> bool:
	if not ok:
		push_error("Cinematic snow assertion %d" % code)
		quit(code)
	return ok

func _run() -> void:
	var snow := CinematicSnow.new()
	root.add_child(snow)
	snow.configure(17,Vector3(1,4,0))
	if not require(snow.get_child_count()==3 and snow.visible_flakes()==0,1):
		return
	snow.configure(18,Vector3.ZERO)
	if not require(snow.get_child_count()==3,2):
		return
	snow.advance(0.1,1.0,Vector3(2,0,0),1.0)
	if not require(snow.visible_flakes()==804,3):
		return
	var node := snow.get_child(0) as MultiMeshInstance3D
	var mat := node.multimesh.mesh.material as ShaderMaterial
	var before: Vector2 = mat.get_shader_parameter("wind_offset_m")
	snow.advance(0.1,0.5,Vector3(0,0,0),0.5)
	if not require(snow.visible_flakes()==201 and mat.get_shader_parameter("wind_offset_m")==before,4):
		return
	if not require(snow.set_volume_anchor(Vector3(12,1,7)) and mat.get_shader_parameter("volume_origin")==Vector3(12,1,7) and mat.get_shader_parameter("phase_origin")==Vector3.ZERO,5):
		return
	snow.advance(0.1,0.0,Vector3.ZERO)
	if not require(snow.visible_flakes()==0,6):
		return
	snow.advance(0.1,1.0,Vector3.ZERO,0.0)
	if not require(snow.visible_flakes()==0,7):
		return
	var cover := AABB(Vector3(12,1,7),Vector3(2,3,2))
	if not require(snow.set_shelters([cover]) and mat.get_shader_parameter("shelter_count")==1,8):
		return
	var oversized: Array[AABB] = []
	oversized.resize(WeatherState.MAX_SHELTERS + 1)
	oversized.fill(cover)
	if not require(not snow.set_shelters(oversized) and not snow.set_shelters([AABB()]) and mat.get_shader_parameter("shelter_count")==1,9):
		return
	if not require(snow.set_volume_anchor(Vector3(200,1,7)) and mat.get_shader_parameter("shelter_count")==0,10):
		return
	if not require(snow.set_volume_anchor(Vector3(12,1,7)) and mat.get_shader_parameter("shelter_count")==1,11):
		return
	if not require(snow.set_shelters([]) and mat.get_shader_parameter("shelter_count")==0,12):
		return
	print("Cinematic snow budget tests PASS")
	quit(0)
