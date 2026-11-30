"""CI verification of the existing World Definition design fixture, not runtime resolution."""
import json
import math
import re
from pathlib import Path
from verify_components import ROOT

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate(d, layout, registry):
    require(d["schema_version"] == "0.1-draft" and d["status"] == "design_fixture_not_runtime", "unexpected fixture schema/status")
    require(d["units"] == "m" and d["coordinate_system"] == "Godot Y-up", "coordinate contract")
    c, district, street = (d[k] for k in ("city","district","street"))
    require(district["city_id"] == c["id"] and street["district_id"] == district["id"], "broken parent reference")
    ids = set()
    for e in d["entities"]:
        require(isinstance(e["id"],str) and re.fullmatch(r"[a-z][a-z0-9_]*",e["id"]) and e["id"] not in ids, "invalid or duplicate entity ID")
        ids.add(e["id"])
        require(e["street_id"] == street["id"], "broken street reference")
        require(e["kind"] in {"building","vehicle","street_light","pedestrian","vegetation"}, "unsupported entity kind")
        require(len(e["position"]) == 3 and all(type(v) in (int,float) and math.isfinite(v) for v in e["position"]), "invalid position")
        require(isinstance(e["preset"],str) and bool(e["preset"]), "missing preset reference")
    hero = next(e for e in d["entities"] if e["id"] == "old_01")
    line = re.search(r'\{"id": "old_01"[^\n]+?\}',layout)
    require(line is not None,"canonical building missing")
    canonical = json.loads(line.group())
    require(hero["position"] == [canonical["x"],0,canonical["z"]], "canonical position changed")
    require(hero["dimensions"] == [canonical[k] for k in ("w","d","h")], "canonical dimensions changed")
    require(hero["dimensions"] == next(a["dimensions_m"] for a in registry["assets"] if a["id"]=="old_01"),"registry dimensions differ")
    centers = re.search(r'const ROAD_CENTERS: Array\[float\] = (\[[^\n]+\])',layout)
    width = re.search(r'const ROAD_WIDTH: float = ([0-9.]+)',layout)
    require(centers is not None and width is not None,"canonical road data missing")
    require(street["axis"] == "x" and street["center_z"] in json.loads(centers.group(1)) and street["width"] == float(width.group(1)), "canonical road differs")
    return {"schema":1,"status":"DESIGN_FIXTURE_VALIDATED","entities":sorted(ids),"runtime_activation":False,"preset_resolution":False}

def run(root=ROOT):
    d=json.loads((root/"docs/examples/world-definition-s01.json").read_text())
    return validate(d,(root/"city/district_layout.gd").read_text(),json.loads((root/"sdk/registry.json").read_text()))

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))
