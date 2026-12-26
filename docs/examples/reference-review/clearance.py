"""Surface clearance for world-space triangles, in metres.

This detects triangle surface crossings, contact, and gaps below a threshold.
It does not detect one closed shell contained inside another, or establish that
open shells bound a volume. The result applies only to the supplied geometry
and pose, not other poses or production readiness.
"""

import math

# Numerical contact tolerance, in metres; it is not a design clearance.
_EPS = 1e-9


def _segment_distance_squared(p, q, a, b):
    """Squared distance between two finite segments, including point segments."""
    u, v, w = q - p, b - a, p - a
    uu, uv, vv = u.dot(u), u.dot(v), v.dot(v)
    uw, vw = u.dot(w), v.dot(w)
    if uu == 0 and vv == 0:
        return w.dot(w)
    if uu == 0:
        s, t = 0.0, max(0.0, min(1.0, vw / vv))
    elif vv == 0:
        s, t = max(0.0, min(1.0, -uw / uu)), 0.0
    else:
        denominator = uu * vv - uv * uv
        s = max(0.0, min(1.0, (uv * vw - uw * vv) / denominator)) if denominator > 0 else 0.0
        t = (uv * s + vw) / vv
        if t < 0:
            t, s = 0.0, max(0.0, min(1.0, -uw / uu))
        elif t > 1:
            t, s = 1.0, max(0.0, min(1.0, (uv - uw) / uu))
    delta = w + s * u - t * v
    return delta.dot(delta)


def _point_face_distance_squared(point, triangle):
    a, b, c = triangle
    ab, ac, ap = b - a, c - a, point - a
    normal = ab.cross(ac)
    normal2 = normal.dot(normal)
    if normal2 == 0:
        return float('inf')
    # The orthogonal projection is inside iff all barycentric coordinates are nonnegative.
    d00, d01, d11 = ab.dot(ab), ab.dot(ac), ac.dot(ac)
    d20, d21 = ap.dot(ab), ap.dot(ac)
    denominator = d00 * d11 - d01 * d01
    if denominator <= 0:
        return float('inf')
    v = (d11 * d20 - d01 * d21) / denominator
    w = (d00 * d21 - d01 * d20) / denominator
    if v < 0 or w < 0 or v + w > 1:
        return float('inf')
    return ap.dot(normal) ** 2 / normal2


def _edge_crosses_face(p, q, triangle):
    a, b, c = triangle
    normal = (b - a).cross(c - a)
    direction = q - p
    denominator = normal.dot(direction)
    if denominator == 0:
        return False
    t = normal.dot(a - p) / denominator
    return 0 <= t <= 1 and math.isfinite(_point_face_distance_squared(p + t * direction, triangle))


def _triangle_distance_squared(first, second):
    first_edges = [(first[i], first[(i + 1) % 3]) for i in range(3)]
    second_edges = [(second[i], second[(i + 1) % 3]) for i in range(3)]
    if any(_edge_crosses_face(p, q, second) for p, q in first_edges) or any(
        _edge_crosses_face(p, q, first) for p, q in second_edges
    ):
        return 0.0
    return min(
        *(_point_face_distance_squared(p, second) for p in first),
        *(_point_face_distance_squared(p, first) for p in second),
        *(_segment_distance_squared(p, q, a, b) for p, q in first_edges for a, b in second_edges),
    )


def _prepare(triangles):
    result = []
    for triangle in triangles:
        if len(triangle) != 3 or any(len(vertex) != 3 or not all(math.isfinite(x) for x in vertex) for vertex in triangle):
            raise ValueError('each triangle must contain three finite 3D vectors')
        low = tuple(min(vertex[i] for vertex in triangle) for i in range(3))
        high = tuple(max(vertex[i] for vertex in triangle) for i in range(3))
        result.append((low, high, triangle))
    if not result:
        raise ValueError('each part must contain at least one triangle')
    return result


def check_clearance(first_triangles, second_triangles, minimum_mm):
    """Return a JSON-safe pass/fail for surface contact and clearance.

    A passing result means no surface pair is closer than minimum_mm. A failing
    distance is a witness, not necessarily the global minimum. Equality to the
    threshold passes, except numerical contact (within 1e-6 mm), which fails.
    """
    if not math.isfinite(minimum_mm) or minimum_mm < 0:
        raise ValueError('minimum_mm must be finite and nonnegative')
    first = _prepare(first_triangles)
    second = _prepare(second_triangles)
    threshold = minimum_mm / 1000.0
    radius = max(threshold, _EPS)
    whole_gaps = [max(min(item[0][axis] for item in first) - max(item[1][axis] for item in second),
                      min(item[0][axis] for item in second) - max(item[1][axis] for item in first), 0)
                  for axis in range(3)]
    # Whole-part AABBs give a proven minimum distance before triangle-pair checks.
    if math.hypot(*whole_gaps) > radius:
        return {'status': 'pass', 'reason': 'clear'}
    second.sort(key=lambda item: item[0][0])
    closest = None
    # Sweep on X, reject disjoint expanded AABBs on all axes before exact tests.
    for low, high, triangle in first:
        for other_low, other_high, other in second:
            if other_low[0] > high[0] + radius:
                break
            if any(other_high[i] < low[i] - radius or other_low[i] > high[i] + radius for i in range(3)):
                continue
            distance = math.sqrt(_triangle_distance_squared(triangle, other))
            if distance <= _EPS:
                return {'status': 'fail', 'reason': 'intersecting/touching', 'distance_mm': 0.0}
            if distance < threshold and (closest is None or distance < closest):
                closest = distance
    if closest is not None:
        return {'status': 'fail', 'reason': 'below_minimum', 'distance_mm': closest * 1000.0}
    return {'status': 'pass', 'reason': 'clear'}
