"""Offline v1 surface metadata aggregation. Explicit zones, not inferred physics."""
import math
import re
from collections import defaultdict

ID = re.compile(r"^[a-z][a-z0-9_.-]{0,95}$")
FIELDS = ("node_path", "material_id", "snow_retention", "water_absorption", "drainage_per_second")

def aggregate(rows):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        zone, element = row["zone_id"], row["element_id"]
        if not ID.fullmatch(zone) or not ID.fullmatch(element) or element in seen:
            raise ValueError("invalid or duplicate authoring identity")
        seen.add(element)
        lo, size = row["min_m"], row["size_m"]
        if len(lo) != 3 or len(size) != 3 or not all(math.isfinite(x) for x in (*lo, *size)) or min(size) <= 0:
            raise ValueError("invalid local bounds")
        if not all(math.isfinite(row[k]) and 0 <= row[k] <= 1 for k in FIELDS[2:]):
            raise ValueError("invalid physical coefficients")
        if not ID.fullmatch(row["material_id"]) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", row["node_path"]):
            raise ValueError("invalid target")
        groups[zone].append(row)
    if not 1 <= len(groups) <= 32:
        raise ValueError("physical zone budget exceeded or empty")
    result = []
    for zone, members in sorted(groups.items()):
        first = members[0]
        if any(any(m[k] != first[k] for k in FIELDS) for m in members):
            raise ValueError("incompatible zone members")
        lo = [min(m["min_m"][i] for m in members) for i in range(3)]
        hi = [max(m["min_m"][i] + m["size_m"][i] for m in members) for i in range(3)]
        size = [b-a for a,b in zip(lo,hi)]
        if any(abs(x)>100000 for x in lo) or any(not 0<x<=100000 for x in size):
            raise ValueError("zone outside v1 bounds")
        result.append({"id":zone, **{k:first[k] for k in FIELDS}, "proxy":{"kind":"local_aabb","min_m":lo,"size_m":size}})
    return result
