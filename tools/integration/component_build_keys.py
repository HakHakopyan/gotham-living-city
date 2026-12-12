"""Diagnostic build keys, not authorization for cache reuse."""
import hashlib
import json
import re
import sys
from pathlib import Path
from verify_components import ROOT, resolve, read_file

HEX=re.compile(r"^[0-9a-f]{64}$")
def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def keys(report, environment):
    if not environment or any(not isinstance(v,str) or not v for v in environment.values()):
        raise ValueError("missing environment identity")
    result={}
    for c in report["components"]:
        inputs={"schema":1,"id":c["id"],"version":c["version"],"contract":c["contract"],
                "source":c["sha256"],"dependency_keys":{dep:result[dep] for dep in c["dependencies"]},
                "environment":environment}
        result[c["id"]]=sha(canonical(inputs))
    return result

def model_diff(before,after):
    def index(r):
        if r["schema"]!=1:
            raise ValueError("unknown definition schema")
        out={}
        for m in r["models"]:
            if m["id"] in out or not HEX.fullmatch(m["definition_key"]):
                raise ValueError("invalid or duplicate model key")
            out[m["id"]]=m["definition_key"]
        return out
    a,b=index(before),index(after)
    return {"added":sorted(b.keys()-a.keys()),"removed":sorted(a.keys()-b.keys()),
            "changed":sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]),
            "unchanged":sorted(k for k in a.keys()&b.keys() if a[k]==b[k]),
            "execution_authorized":False}

if __name__=="__main__":
    env=json.loads(Path(sys.argv[1]).read_text())
    report=resolve(ROOT,json.loads(read_file(ROOT,"components.lock.json")))
    print(json.dumps({"schema":1,"scope":"diagnostic_only","execution_authorized":False,
                      "environment":env,"keys":keys(report,env)},sort_keys=True,indent=2))
