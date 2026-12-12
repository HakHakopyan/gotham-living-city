"""Immutable local bake CAS for Material Studio, with fail-closed readback.

Only a missing key permits production. Cache is local/trusted runner storage;
a digest verifies consistency, not the identity of an untrusted publisher.
"""
import hashlib
import json
import os
import platform
import shutil
import stat
import sys
import tempfile
import zlib
from pathlib import Path
from PIL import __version__ as pillow_version, features

FILES=("albedo.png","normal.png","orm.png","weather_masks.png","prepared.json")
MAX_BYTES=64*1024*1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def regular(path):
    if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("unsafe bake cache file "+str(path))
    if path.stat().st_size>MAX_BYTES:
        raise ValueError("bake cache file too large")
    return path.read_bytes()

def identity(mesh_bytes,appearance_bytes,aged):
    folder=Path(__file__).resolve().parent
    return {"schema":1,"kind":"author-weathering-bake-v1",
            "mesh_sha256":digest(mesh_bytes),"appearance_sha256":digest(appearance_bytes),
            "variant":"aged" if aged else "clean",
            "sources":{name:digest(regular(folder/name)) for name in
                       ("author_bake_cache.py","bake_author_weathering.py")},
            "environment":{"python":sys.version,"implementation":platform.python_implementation(),
                "os":platform.system(),"machine":platform.machine(),
                "pillow":pillow_version,"zlib":zlib.ZLIB_RUNTIME_VERSION,
                "pillow_zlib":features.version_codec("zlib"),
                "libc":list(platform.libc_ver())}}

def verified(entry,expected):
    if entry.is_symlink() or not entry.is_dir():
        raise ValueError("invalid bake cache entry")
    if set(x.name for x in entry.iterdir())!=set(FILES)|{"manifest.json"}:
        raise ValueError("invalid bake cache inventory")
    manifest=json.loads(regular(entry/"manifest.json"))
    if set(manifest)!={"identity","files","record"} or manifest["identity"]!=expected:
        raise ValueError("invalid bake cache identity")
    if set(manifest["files"])!=set(FILES):
        raise ValueError("invalid bake cache manifest")
    total=0
    payload={}
    for name in FILES:
        raw=regular(entry/name)
        total+=len(raw)
        if total>MAX_BYTES or digest(raw)!=manifest["files"][name]:
            raise ValueError("corrupt bake cache "+name)
        payload[name]=raw
    record=manifest["record"]
    if (record.get("aged")!=(expected["variant"]=="aged") or
        record.get("maps")!={n[:-4]:manifest["files"][n] for n in FILES if n.endswith(".png")}):
        raise ValueError("invalid bake cache record")
    return record,payload

def cached_bake(mesh_bytes,appearance_bytes,out,aged,cache,bake):
    ident=identity(mesh_bytes,appearance_bytes,aged)
    key=digest(canonical(ident))
    cache=Path(cache)
    cache.mkdir(parents=True,exist_ok=True)
    if cache.is_symlink() or cache.resolve()!=cache.absolute():
        raise ValueError("unsafe bake cache root")
    out=Path(out)
    if out.exists() or out.is_symlink() or out.absolute().is_relative_to(cache.absolute()):
        raise ValueError("bake output must be new and outside CAS")
    entry=cache/key
    status="HIT"
    if not entry.exists() and not entry.is_symlink():
        status="BUILT"
        with tempfile.TemporaryDirectory(prefix=".staging-",dir=cache) as tmp:
            stage=Path(tmp)/"entry"
            record=bake(json.loads(mesh_bytes),json.loads(appearance_bytes),stage,aged)
            manifest={"identity":ident,"record":record,
                      "files":{name:digest(regular(stage/name)) for name in FILES}}
            (stage/"manifest.json").write_bytes(canonical(manifest))
            verified(stage,ident)
            try:
                os.rename(stage,entry)
            except OSError:
                # A concurrent producer must yield an identical verified entry.
                if not entry.exists():
                    raise
                old,bytes_=verified(entry,ident)
                if old!=record or any(digest(raw)!=manifest["files"][name] for name,raw in bytes_.items()):
                    raise ValueError("immutable bake cache conflict")
                status="HIT_CONCURRENT"
    record,payload=verified(entry,ident)
    out.mkdir(parents=True,exist_ok=False)
    try:
        for name,raw in payload.items():
            (out/name).write_bytes(raw)
    except BaseException:
        shutil.rmtree(out)
        raise
    return record,{"key":key,"status":status,"prepared_sha256":digest(payload["prepared.json"])}
