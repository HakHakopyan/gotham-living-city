"""CP04: actual committed narrow diff in a disposable local clone, no remote write."""
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def run(*args, cwd=ROOT, env=None):
    try:
        return subprocess.check_output(args,cwd=cwd,env=env,text=True,stderr=subprocess.STDOUT)
    except subprocess.CalledProcessError as exc:
        # Keep the actual failing validator/test output before the temp clone is removed.
        print(exc.output or "", flush=True)
        if env and "RUNNER_TEMP" in env:
            report=Path(os.environ["RUNNER_TEMP"])/"cp04-report"
            report.mkdir(exist_ok=True)
            (report/"failed-command.log").write_text(exc.output or "")
            route=Path(env["RUNNER_TEMP"])/"gotham-profile/route.json"
            if route.is_file():
                (report/"failed-route.json").write_bytes(route.read_bytes())
        raise
def bump(s):
    a,b,c=map(int,s.split("."));return f"{a}.{b}.{c+1}"
def update(path, obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n")
def main():
    report=Path(os.environ["RUNNER_TEMP"])/"cp04-report"
    report.mkdir()
    with tempfile.TemporaryDirectory(prefix="cp04-") as tmp:
        clone=Path(tmp)/"repo"
        run("git","clone","--quiet","--no-hardlinks","--local",str(ROOT),str(clone))
        base=run("git","rev-parse","HEAD",cwd=clone).strip()
        p="sdk/cmd/gotham/grac/build_test.go"
        path=clone/p
        path.write_bytes(path.read_bytes()+b"\nfunc TestCP04RecipeKeyStable(t *testing.T){ r:=Recipe{Schema:2,Compiler:\"box/v1\",Output:\"mesh\"}; a,e:=RecipeKey(r);if e!=nil{t.Fatal(e)};b,e:=RecipeKey(r);if e!=nil||a!=b{t.Fatal(\"unstable recipe key\")} }\n")
        data=path.read_bytes()
        pin=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        lock=clone/"components.lock.json"
        l=json.loads(lock.read_text())
        core=next(c for c in l["components"] if c["id"]=="core")
        core["version"]=bump(core["version"]);core["source"]["base_commit"]=base;core["files"][p]=pin
        update(lock,l)
        sub=clone/"docs/examples/submodules.lock.json"
        s=json.loads(sub.read_text())
        by={u["id"]:u for u in s["units"]}
        g=by["core.grac"];g["version"]=bump(g["version"])
        c=by["core.sdk"];c["version"]=bump(c["version"]);c["dependencies"][g["id"]]=g["version"]
        update(sub,s)
        run("git","add",p,"components.lock.json","docs/examples/submodules.lock.json",cwd=clone)
        run("git","-c","user.name=CP04 fixture","-c","user.email=fixture@example.invalid","commit","-qm","controlled cache-only fixture",cwd=clone)
        head=run("git","rev-parse","HEAD",cwd=clone).strip()
        # A synthetic proof is admitted only inside this disposable contract probe.
        bin=Path(tmp)/"proof-sdk"
        run("go","build","-trimpath","-o",str(bin),"./cmd/gotham",cwd=clone/"sdk")
        fixture="sdk/cmd/gotham/testdata/grac-contract.assets.json"
        meshes=Path(tmp)/"proof-meshes"
        run(str(bin),"grac","build",fixture,str(Path(tmp)/"proof-cas"),str(meshes),cwd=clone)
        mesh,=meshes.glob("*.mesh.json")
        raw=mesh.read_bytes();doc=json.loads(raw)
        update(clone/"probe-baseline.json",{"schema":1,"asset":"fixture","mesh_schema":2,"units":"cm","mesh_sha256":hashlib.sha256(raw).hexdigest(),"faces":len(doc["faces"]),"material_groups":sorted({face["slot"] for face in doc["faces"]})})
        update(clone/"probe-content-proof.json",{"schema":1,"catalog":fixture,"baseline":"probe-baseline.json"})
        # Untracked fixture inputs must not invalidate the committed route probe.
        with (clone/".git/info/exclude").open("a") as stream:
            stream.write("\n/probe-baseline.json\n/probe-content-proof.json\n")
        env=dict(os.environ,REQUESTED_PROFILE="auto",BASE_SHA=base,RUNNER_TEMP=tmp,GOTHAM_CI_PROOF="probe-content-proof.json",
                 GITHUB_OUTPUT=str(report/"output.txt"),GITHUB_STEP_SUMMARY=str(report/"summary.txt"))
        run("bash","tools/integration/select_ci_profile.sh",cwd=clone,env=env)
        route=json.loads((Path(tmp)/"gotham-profile/route.json").read_text())
        proof=json.loads((Path(tmp)/"gotham-profile/asset-proof.json").read_text())
        if route["profile"]!="asset-build" or "profile=asset-build" not in (report/"output.txt").read_text() or proof["blender_invocations"] or proof["godot_invocations"]:
            raise ValueError("CP04 did not select verified Go-only route")
        update(report/"result.json",{"schema":1,"base":base,"fixture_head":head,"route":route,"proof":proof,
               "scope":"local_committed_fixture_not_actual_pr","no_graphics_provisioning":True})
        # Change actual runtime source in a second committed fixture: must return FULL without compiling.
        p=clone/"city/preview.gd"
        p.write_bytes(p.read_bytes()+b"\n# CP04 mixed diff fixture\n")
        run("git","add","city/preview.gd",cwd=clone)
        run("git","-c","user.name=CP04 fixture","-c","user.email=fixture@example.invalid","commit","-qm","controlled mixed fixture",cwd=clone)
        mixed=Path(tmp)/"mixed";mixed.mkdir()
        env.update(RUNNER_TEMP=str(mixed),GITHUB_OUTPUT=str(report/"mixed-output.txt"))
        run("bash","tools/integration/select_ci_profile.sh",cwd=clone,env=env)
        route=json.loads((mixed/"gotham-profile/route.json").read_text())
        if route["profile"]!="full" or (mixed/"gotham-profile/gotham").exists():
            raise ValueError("mixed diff not rejected by cheap prefilter")
        update(report/"mixed.json",route)
    print((report/"result.json").read_text())
if __name__=="__main__":
    main()
