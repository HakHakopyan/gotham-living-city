"""Compare exact restored artwork against freshly generated outputs; never authorize reuse."""
import hashlib
import json
import sys
from pathlib import Path
from verify_components import ROOT,read_file
from package_artwork import journal_outputs

def compare(root, restored):
    j=json.loads(read_file(root,"build/pipeline/old_01-art.json"))
    out=journal_outputs(j)
    same,changed=[],[]
    for p,h in sorted(out.items()):
        actual=hashlib.sha256(read_file(restored,p)).hexdigest()
        (same if actual==h else changed).append(p)
    return {"schema":1,"scope":"diagnostic_only","execution_authorized":False,
            "identical":same,"different":changed,"all_identical":not changed}

if __name__=="__main__":
    print(json.dumps(compare(ROOT,Path(sys.argv[1])),indent=2))
