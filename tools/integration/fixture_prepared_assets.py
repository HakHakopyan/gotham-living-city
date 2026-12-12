"""Small EC19 functional fixture. Two prepared leaves, one assembly; no load test."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--no-sources",action="store_true")
    p.add_argument("--changed",action="store_true")
    a=p.parse_args()
    base=ROOT/"build/ec19-fixture"
    base.mkdir(parents=True,exist_ok=True)
    leaves=base/"leaves"
    if not a.no_sources:leaves.mkdir(exist_ok=True)
    nodes=[]
    for name,height in (("window",100),("door",200)):
        asset={"schema":1,"units":"cm","materials":{"stone":{"base_color_linear":[1,1,1,1],"metallic":0,"roughness":1,"emissive_linear":[0,0,0]}},
               "surfaces":[{"name":name,"material":"stone","vertices":[
                   {"position_cm":[0,0,0],"normal":[0,0,1],"uv":[0,0]},
                   {"position_cm":[100,0,0],"normal":[0,0,1],"uv":[1,0]},
                   {"position_cm":[0,height,0],"normal":[0,0,1],"uv":[0,1]}],"indices":[0,1,2]}]}
        data=canonical(asset);digest=hashlib.sha256(data).hexdigest()
        if not a.no_sources:(leaves/(digest+".json")).write_bytes(data)
        nodes.append({"id":name,"version":"1.0.0","kind":"element","compiler":"prepared/"+digest,"output":"prepared"})
    nodes.append({"id":"facade","version":"1.0.0","kind":"assembly","compiler":"prepared-assembly/v1","output":"prepared",
                  "parts":[{"role":"window","ref":"window@1.0.0","transform":{"translation_cm":[0,0,0]},"repeat":{"count":2,"step_cm":[300,0,0]}},
                           {"role":"door","ref":"door@1.0.0","transform":{"translation_cm":[700 if a.changed else 600,0,0],"quarter_turns":1}}]})
    (base/("changed.json" if a.changed else "catalog.json")).write_bytes(canonical({"schema":2,"units":"cm","nodes":nodes,"roots":["facade@1.0.0"]}))
if __name__=="__main__":main()
