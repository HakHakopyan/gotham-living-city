"""Validate material catalog independently of Blender and Godot."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ID = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
HASH = re.compile(r"^[0-9a-f]{64}$")
ROLES = {"albedo", "normal_gl", "roughness"}
GROUPS = {"Masonry","Stone","Roof","Metal","WarmWindows","CoolWindows","UnlitWindows"}
FIELDS = {"revision","state","name","maps","base_color","roughness","metallic","normal_strength","tile_m","emission_color","emission_strength"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def number(v, lo, hi):
    return type(v) in (float,int) and math.isfinite(v) and lo<=v<=hi

def validate(catalog, recipe):
    require(catalog["schema"]==1 and recipe["schema"]==1,"unsupported schema")
    materials=catalog["materials"]
    require(isinstance(materials,dict) and bool(materials),"empty material catalog")
    require(set(catalog["bindings"])==GROUPS,"incomplete building bindings")
    require(all(v in materials for v in catalog["bindings"].values()),"unknown material binding")
    for label, spec in recipe["materials"].items():
        require(ID.fullmatch(label) is not None, "invalid source map ID")
        require(set(spec["hashes"])==ROLES and all(HASH.fullmatch(v) for v in spec["hashes"].values()),"invalid source lock")
        require(len(spec["size"])==2 and all(type(v) is int and 1<=v<=4096 for v in spec["size"]),"invalid source dimensions")
        if "albedo_target" in spec:
            require(number(spec["albedo_target"],0,255) and number(spec["contrast"],0,2),"invalid albedo calibration")
            require(len(spec["tint"])==3 and all(number(v,0,2) for v in spec["tint"]),"invalid tint")
    for mid, spec in materials.items():
        require(ID.fullmatch(mid) is not None,"invalid material ID")
        require(set(spec)==FIELDS,f"invalid fields: {mid}")
        require(type(spec["revision"]) is int and spec["revision"]>0,f"invalid revision: {mid}")
        require(spec["state"] in ("REWORK","BLOCKED","CANDIDATE","APPROVED"),f"invalid state: {mid}")
        require(isinstance(spec["name"],str) and bool(spec["name"].strip()),f"empty name: {mid}")
        for key in ("base_color","emission_color"):
            require(HEX.fullmatch(spec[key]) is not None,f"invalid color: {mid}/{key}")
        for key in ("roughness","metallic"):
            require(number(spec[key],0,1),f"invalid {key}: {mid}")
        require(number(spec["normal_strength"],0,2) and number(spec["emission_strength"],0,16),f"invalid strength: {mid}")
        require(len(spec["tile_m"])==2 and all(number(v,.001,1000) for v in spec["tile_m"]),f"invalid UV scale: {mid}")
        if spec["maps"] is not None:
            require(spec["maps"] in recipe["materials"],f"unknown texture set: {mid}")
            require(spec["base_color"].lower()=="#ffffff" and spec["roughness"]==1,f"unsupported texture factor: {mid}")
    return len(materials)

def load():
    return (json.loads((ROOT/"assets/materials/catalog.json").read_text()),json.loads((ROOT/"tools/materials/recipe.json").read_text()))

def load_surface_profiles():
    return json.loads((ROOT/"assets/materials/surface_profiles.json").read_text())

def validate_surface_profiles(catalog, doc):
    require(type(doc) is dict and doc.get("schema")==1, "invalid response schema")
    profiles=doc.get("profiles")
    require(type(profiles) is dict and bool(profiles), "empty material responses")
    for mid, profile in profiles.items():
        require(ID.fullmatch(mid) is not None and mid in catalog["materials"], f"unknown response material: {mid}")
        require(type(profile) is dict and set(profile)=={"wet_albedo_factor","wet_roughness","wet_normal_factor"}, f"invalid response fields: {mid}")
        require(all(number(value,0,1) for value in profile.values()), f"invalid response range: {mid}")
    return len(profiles)

if __name__=="__main__":
    catalog,recipe=load()
    count=validate(catalog,recipe)
    profiles=validate_surface_profiles(catalog,load_surface_profiles())
    print(f"Validated {count} material definitions and {profiles} optical responses")
