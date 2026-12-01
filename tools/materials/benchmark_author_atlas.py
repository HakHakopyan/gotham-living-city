"""Bounded same-input native pixel-kernel benchmark; never promote automatically.
Use the actual compiled mesh, appearance and decoded reference PNGs. Python
reference includes UV setup; Go includes raw output IO but not PNG or UV export.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image
from bake_author_weathering import bake

MAPS=("albedo","normal","orm","weather_masks")

def compare(raw,expected):
    if len(raw)!=len(expected):
        raise ValueError("atlas byte length mismatch")
    maximum=0
    count=0
    total=0
    for a,b in zip(raw,expected):
        d=abs(a-b)
        maximum=max(maximum,d)
        total+=d
        count+=int(d!=0)
    return {"bytes":len(raw),"different":count,"max_delta":maximum,
            "mean_delta":total/max(1,len(raw))}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("gotham",type=Path)
    p.add_argument("mesh",type=Path)
    p.add_argument("appearance",type=Path)
    p.add_argument("report",type=Path)
    a=p.parse_args()
    mesh=json.loads(a.mesh.read_bytes())
    appearance=json.loads(a.appearance.read_bytes())
    report={"scope":"native_atlas_candidate_only","mesh_sha256":hashlib.sha256(a.mesh.read_bytes()).hexdigest(),
            "appearance_sha256":hashlib.sha256(a.appearance.read_bytes()).hexdigest(),"faces":len(mesh["faces"]),
            "note":"Go times include process startup/raw output, Python raster includes UV setup. Single bounded runner comparison, not release benchmark.",
            "variants":{}}
    with tempfile.TemporaryDirectory(prefix="atlas-ab-") as directory:
        root=Path(directory)
        for variant in ("clean","aged"):
            t={}
            start=time.perf_counter()
            ref=root/(variant+"-python")
            r=bake(mesh,appearance,ref,variant=="aged",timing=t)
            t["total_ms"]=round((time.perf_counter()-start)*1000)
            expected={}
            for name in MAPS:
                with Image.open(ref/(name+".png")) as im:
                    expected[name]=im.tobytes()
            runs={}
            first={}
            for workers in (1,2):
                out=root/(variant+"-go-"+str(workers))
                start=time.perf_counter()
                proc=subprocess.run([str(a.gotham.resolve()),"bake-atlas",str(a.mesh.resolve()),str(a.appearance.resolve()),str(out),variant,str(workers)],check=True,capture_output=True,text=True,timeout=120)
                elapsed=round((time.perf_counter()-start)*1000)
                receipt=json.loads(proc.stdout)
                if receipt["side"]!=r["atlas_size"] or receipt["faces"]!=r["faces"]:
                    raise ValueError("Go atlas dimensions differ")
                differences={}
                for name in MAPS:
                    raw=(out/(name+".raw")).read_bytes()
                    differences[name]=compare(raw,expected[name])
                    h=hashlib.sha256(raw).hexdigest()
                    if workers==1:
                        first[name]=h
                    elif first[name]!=h:
                        raise ValueError("native worker determinism failed")
                runs[str(workers)]={"wall_ms":elapsed,"decoded_comparison":differences}
            parity=all(v["different"]==0 for run in runs.values() for v in run["decoded_comparison"].values())
            report["variants"][variant]={"python":t,"go":runs,"exact_decoded_parity":parity}
    report["disposition"]="EXACT_DECODED_PARITY" if all(x["exact_decoded_parity"] for x in report["variants"].values()) else "REWORK"
    a.report.parent.mkdir(parents=True,exist_ok=True)
    with a.report.open("x") as f:
        json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
