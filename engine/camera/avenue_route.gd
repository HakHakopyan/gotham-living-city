extends RefCounted
## Continuous capsule route within a straight avenue, in world metres.
## The caller supplies dimensions; there are no building or product IDs here.
static func length_m(avenue_length: float, lane_radius: float) -> float:
	return 2.0*(avenue_length-2.0*(lane_radius+4.0))+TAU*lane_radius

static func position_at(distance_m: float, avenue_length: float, lane_radius: float, height_m: float) -> Vector3:
	var end_x := avenue_length*0.5-lane_radius-4.0
	var straight := 2.0*end_x
	var arc := PI*lane_radius
	var d := fposmod(distance_m,2.0*straight+2.0*arc)
	if d<straight:
		return Vector3(-end_x+d,height_m,lane_radius)
	if d<straight+arc:
		var a := (d-straight)/lane_radius
		return Vector3(end_x+lane_radius*sin(a),height_m,lane_radius*cos(a))
	if d<2.0*straight+arc:
		return Vector3(end_x-(d-straight-arc),height_m,-lane_radius)
	var a := (d-2.0*straight-arc)/lane_radius
	return Vector3(-end_x-lane_radius*sin(a),height_m,-lane_radius*cos(a))

static func target_at(distance_m: float, avenue_length: float, lane_radius: float, height_m: float, look_ahead_m: float = 7.0, aim_height_offset_m: float = 0.85, facade_look_degrees: float = 0.0, terminal_look_degrees: float = 0.0) -> Vector3:
	var target := position_at(distance_m+look_ahead_m,avenue_length,lane_radius,height_m)
	# Periodic view bias; the position and geographic route are unchanged.
	# Looking left on each carriageway reveals opposite facades on the return.
	var origin := position_at(distance_m,avenue_length,lane_radius,height_m)
	var phase := TAU*fposmod(distance_m,length_m(avenue_length,lane_radius))/length_m(avenue_length,lane_radius)
	var angle_degrees := clampf(facade_look_degrees,-30.0,30.0)*(0.78+0.22*cos(2.0*phase))
	# Turn the gaze towards the actual street wall during the approach, not the
	# unmodelled boundary. Ease out before each arc; no changes to world geometry.
	# Distances scale for short synthetic avenues and never overlap the arcs.
	var straight := avenue_length-2.0*(lane_radius+4.0)
	var half_loop := straight+PI*lane_radius
	var local_d := fposmod(distance_m,half_loop)
	if terminal_look_degrees!=0.0 and local_d<straight:
		var remaining := straight-local_d
		var approach := minf(45.0,straight*0.36)
		var hold := approach*0.53
		var release := approach*0.25
		var weight := (1.0-smoothstep(hold,approach,remaining))*smoothstep(0.0,release,remaining)
		angle_degrees=lerpf(angle_degrees,clampf(terminal_look_degrees,-65.0,65.0),weight)
	var angle := deg_to_rad(angle_degrees)
	target=origin+(target-origin).rotated(Vector3.UP,angle)
	target.y+=aim_height_offset_m
	return target
