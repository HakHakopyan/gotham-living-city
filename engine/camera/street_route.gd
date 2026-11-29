extends RefCounted
## Rounded rectangular route through fixed roads x = +/-22 and z = +/-66.
const RADIUS: float = 4.0
const ARC: float = PI * RADIUS * 0.5
const SHORT: float = 36.0
const LONG: float = 124.0
const LENGTH: float = 2.0 * SHORT + 2.0 * LONG + 4.0 * ARC
const SPEED: float = 4.2

static func position_at(seconds: float) -> Vector3:
	var d: float = fposmod(seconds * SPEED, LENGTH)
	var p: Vector2
	if d < SHORT:
		p = Vector2(-18.0 + d, -66.0)
	elif d < SHORT + ARC:
		p = _arc(Vector2(18,-62), -PI * 0.5, d-SHORT)
	elif d < SHORT + ARC + LONG:
		p = Vector2(22, -62 + d-SHORT-ARC)
	elif d < SHORT + ARC*2 + LONG:
		p = _arc(Vector2(18,62), 0.0, d-SHORT-ARC-LONG)
	elif d < SHORT*2 + ARC*2 + LONG:
		p = Vector2(18 - (d-SHORT-ARC*2-LONG), 66)
	elif d < SHORT*2 + ARC*3 + LONG:
		p = _arc(Vector2(-18,62), PI*0.5, d-SHORT*2-ARC*2-LONG)
	elif d < SHORT*2 + ARC*3 + LONG*2:
		p = Vector2(-22,62-(d-SHORT*2-ARC*3-LONG))
	else:
		p = _arc(Vector2(-18,-62), PI, d-SHORT*2-ARC*3-LONG*2)
	return Vector3(p.x, 8.5, p.y)

static func target_at(seconds: float) -> Vector3:
	var p: Vector3 = position_at(seconds + 2.8)
	p.y += 6.5
	return p

static func _arc(center: Vector2, start: float, distance: float) -> Vector2:
	var a: float = start + distance / RADIUS
	return center + Vector2(cos(a),sin(a))*RADIUS
