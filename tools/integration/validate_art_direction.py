"""Concept Lock metadata admission checks; never infer artistic acceptance."""
import hashlib
import json
import re
from pathlib import Path
from verify_components import ROOT, read_file

HEX=re.compile(r"^[0-9a-f]{40}$")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def pinned(root,entry):
    require(set(entry)>={"path","git_blob"},"missing pinned input")
    raw=read_file(root,entry["path"])
    require(HEX.fullmatch(entry["git_blob"]) and blob(raw)==entry["git_blob"],"stale source pin")
    return json.loads(raw)
def validate(root,concept,registry):
    require(concept["schema"]==registry["schema"]==1 and registry["concept"]==concept["id"],"wrong concept version")
    require(registry["scope"]=="declared_candidate_library_only","wrong registry scope")
    refs={r["id"]:r for r in concept["references"]}
    require(len(refs)==3 and refs["R1"]["priority"]==1 and refs["R2"]["priority"]==2 and refs["R3"]["priority"]==3,"reference hierarchy")
    slots=concept["allowed_scope"]["slots"]
    require(concept["allowed_scope"]["stage"]=="S01","scope expansion")
    seen=set()
    accepted=0
    for a in registry["assets"]:
        label=a["id"]
        require(label not in seen and label==a["definition"]["ref"] and a["concept"]==concept["id"],"duplicate or mismatched asset")
        seen.add(label)
        require(a["placement"] in slots and a["kind"] in slots[a["placement"]],"unplanned or incompatible placement")
        require(isinstance(a["purpose"],str) and len(a["purpose"].strip())>=12,"missing purpose")
        require(a["references"],"missing reference binding")
        for r in a["references"]:
            require(r["id"] in refs and r["role"] in refs[r["id"]]["roles"],"reference used outside assigned role")
        require(any(r["id"]=="R1" for r in a["references"]),"missing primary style anchor")
        r=a["reuse"]
        require(r["decision"] in ("reuse","new") and len(r["reason"].strip())>=12,"reuse justification missing")
        require(r["decision"]!="reuse" or bool(r["refs"]),"missing reuse source")
        data=pinned(root,a["definition"])
        nodes={n["id"]+"@"+n["version"]:n for n in data["nodes"]}
        require(label in nodes and nodes[label]["kind"]==a["kind"],"missing versioned definition or wrong kind")
        if a["appearance"]:
            app=pinned(root,a["appearance"])
            require(app.get("asset_ref")==label,"appearance belongs to another geometry")
        require(a["status"] in ("REWORK","ACCEPTED"),"invalid art status")
        review=a["review"]
        if a["status"]=="ACCEPTED":
            require(review.get("status")=="OWNER_APPROVED","no owner review")
            require(isinstance(review.get("owner_approval"),str) and review["owner_approval"].strip(),"approval evidence absent")
            require(isinstance(review.get("prepared_sha256"),str) and re.fullmatch(r"[a-f0-9]{64}",review["prepared_sha256"]),"prepared bytes unpinned")
            require(set(x["mode"] for x in review["evidence"])==set(concept["review_modes"]),"missing actual review modes")
            for x in review["evidence"]:
                require(re.fullmatch(r"[a-f0-9]{64}",x["sha256"]) and x["source"] and x["finding"].strip(),"invalid review evidence")
            accepted+=1
        else:
            require(review.get("status")!="OWNER_APPROVED","unreconciled approval")
    return {"scope":registry["scope"],"concept":concept["id"],"candidates":len(seen),"accepted":accepted,"status":"METADATA_PASS","note":"No visual scoring or authentication of owner approval; review actual frames independently."}

def main():
    concept=json.loads(read_file(ROOT,"docs/examples/concept-lock-v1.json"))
    registry=json.loads(read_file(ROOT,"docs/examples/asset-art-passports.json"))
    print(json.dumps(validate(ROOT,concept,registry),ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
