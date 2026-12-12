"""Summarize actual task wall durations from current pipeline journals."""
import datetime
import json
import sys
from pathlib import Path

def summarize(j):
    rows=[]
    for name,t in sorted(j["tasks"].items()):
        start,end=t.get("started"),t.get("finished")
        seconds=None
        if start and end:
            seconds=(datetime.datetime.fromisoformat(end.replace("Z","+00:00"))-datetime.datetime.fromisoformat(start.replace("Z","+00:00"))).total_seconds()
            if seconds<0:
                raise ValueError("negative task duration")
        rows.append({"task":name,"status":t["status"],"seconds":seconds})
    return {"mode":j["mode"],"state":j["state"],"tasks":rows,
            "task_seconds_sum":sum(r["seconds"] or 0 for r in rows),
            "note":"Task duration sum is not workflow wall time; parallel tasks may overlap."}

if __name__=="__main__":
    print(json.dumps({"schema":1,"journals":[summarize(json.loads(Path(p).read_text())) for p in sys.argv[1:]]},indent=2))
