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
    canonical = {}
    for line in layout.splitlines():
        if line.strip().startswith('{"id":'):
            row=json.loads(line.strip().rstrip(","))
            require(row["id"] not in canonical,"duplicate canonical placement")
            canonical[row["id"]]=row
    registered={a["id"]:a for a in registry["assets"]}
    for entity in d["entities"]:
        if entity["kind"]!="building":
            continue
        key=entity["id"]
        require(key in canonical and key in registered,"building requires explicit placement and registry entry")
        row=canonical[key]
        require(not row.get("retired",False),"retired placement")
        require(entity["position"]==[row["x"],0,row["z"]],"canonical position changed")
        require(entity["dimensions"]==[row[k] for k in ("w","d","h")],"canonical dimensions changed")
        require(entity["dimensions"]==registered[key]["dimensions_m"],"registry dimensions differ")
    centers = re.search(r'const ROAD_CENTERS: Array\[float\] = (\[[^\n]+\])',layout)
    width = re.search(r'const ROAD_WIDTH: float = ([0-9.]+)',layout)
    require(centers is not None and width is not None,"canonical road data missing")
    require(street["axis"] == "x" and street["center_z"] in json.loads(centers.group(1)) and street["width"] == float(width.group(1)), "canonical road differs")
    return {"schema":1,"status":"DESIGN_FIXTURE_VALIDATED","entities":sorted(ids),"runtime_activation":False,"preset_resolution":False}

def run(root=ROOT, registry=None):
    d=json.loads((root/"docs/examples/world-definition-s01.json").read_text())
    return validate(d,(root/"city/district_layout.gd").read_text(),registry if registry is not None else {"assets":[]})

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))
