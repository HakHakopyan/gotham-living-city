extends SceneTree
const Route=preload("res://engine/camera/avenue_route.gd")
func _initialize() -> void:
	var total: float=Route.length_m(150.0,2.8)
	var last: Vector3=Route.position_at(0.0,150.0,2.8,2.55)
	for i in range(1,4001):
		var p: Vector3=Route.position_at(total*float(i)/4000.0,150.0,2.8,2.55)
		if absf(p.x)>71.001 or absf(p.z)>2.801 or p.distance_to(last)>total/4000.0+0.001:
			push_error("route discontinuity or road boundary violation")
			quit(1)
			return
		last=p
	if last.distance_to(Route.position_at(0.0,150.0,2.8,2.55))>0.001:
		quit(1)
		return
	# Independent route framing on a second synthetic avenue, including the loop seam.
	var length: float = Route.length_m(90.0,2.4)
	var start: Vector3 = (Route.target_at(0.0,90.0,2.4,1.8,9.0,-0.2,18.0,65.0)-Route.position_at(0.0,90.0,2.4,1.8)).normalized()
	var previous := start
	for i in range(1,4001):
		var d: float = length*float(i)/4000.0
		var direction: Vector3 = Route.target_at(d,90.0,2.4,1.8,9.0,-0.2,18.0,65.0)-Route.position_at(d,90.0,2.4,1.8)
		if not direction.is_finite() or direction.length()<0.1 or previous.dot(direction.normalized())<0.98:
			push_error("route aim discontinuity")
			quit(1)
			return
		previous=direction.normalized()
	if previous.dot(start)<0.99999:
		push_error("route loop aim seam")
		quit(1)
		return
	# Terminal framing on a second avenue must look toward an existing side,
	# not alter the route position. Mid-street keeps the ordinary framing.
	var pos := Route.position_at(54.0,90.0,2.4,1.8)
	var plain := (Route.target_at(54.0,90.0,2.4,1.8,9.0,-0.2,18.0)-pos).normalized()
	var terminal := (Route.target_at(54.0,90.0,2.4,1.8,9.0,-0.2,18.0,65.0)-pos).normalized()
	if absf(terminal.z)<=absf(plain.z):
		push_error("terminal framing does not turn toward facade")
		quit(1)
		return
	print("AVENUE_ROUTE_PASS: 4000 continuous position and 4000 independent aim samples")
	quit(0)
