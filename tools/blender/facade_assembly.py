"""Portable façade assembly contract v1: profiles, sockets and snap placement.

Pure Python: no Blender/Godot dependency. A sink (Architecture or compatible)
receives material-grouped mesh geometry; sockets are deterministic metadata,
not extra meshes/draw calls. Building-specific recipes remain separate.
"""
from copy import deepcopy
from dataclasses import asdict
from inspect import signature
import json
from math import isfinite
from pathlib import Path
import re

from facade_kit import MODULES, WindowDetail, compose

PROFILE_PATH = Path(__file__).with_name("facade_profiles.json")
IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
SIDE_NORMALS = ((0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0))
SCHEMA = 1
EPS = 1e-8


def _finite(value):
    return type(value) in (int, float) and isfinite(value)


def _side(value):
    if type(value) is not int or value not in range(4):
        raise ValueError("side must be integer 0..3")
    return value


def load_profiles(path=PROFILE_PATH):
    """Read a versioned profile catalog; no project paths embedded in the kit."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_profiles(raw)
    return raw


def validate_profiles(doc):
    if not isinstance(doc, dict) or set(doc) != {"schema", "profiles"} or doc["schema"] != SCHEMA:
        raise ValueError("invalid facade profile schema")
    entries = doc["profiles"]
    if not isinstance(entries, dict) or not entries:
        raise ValueError("empty facade profiles")
    for profile_id, entry in entries.items():
        if not isinstance(profile_id, str) or not IDENTIFIER.fullmatch(profile_id):
            raise ValueError("invalid facade profile ID")
        if not isinstance(entry, dict) or set(entry) != {"type", "version", "params"}:
            raise ValueError("invalid facade profile fields")
        kind, version, defaults = entry["type"], entry["version"], entry["params"]
        if kind not in MODULES or type(version) is not int or version < 1:
            raise ValueError("invalid facade profile type/version")
        if not isinstance(defaults, dict) or not all(isinstance(k, str) for k in defaults):
            raise ValueError("invalid facade profile defaults")
        # Partial binding rejects unsupported keys; required placement may be
        # supplied by each building recipe.
        try:
            signature(MODULES[kind]).bind_partial(None, **_normalize_params(kind, defaults))
        except (TypeError, ValueError) as exc:
            raise ValueError("facade profile has unknown parameters") from exc
    return len(entries)


def _normalize_params(kind, params):
    params = deepcopy(params)
    if kind == "window_row" and "detail" in params and isinstance(params["detail"], dict):
        try:
            params["detail"] = WindowDetail(**params["detail"])
        except TypeError as exc:
            raise ValueError("unknown window detail parameter") from exc
    return params


def _anchor(kind, params):
    """Local facade (side,u,z,depth) placement of a module's mount socket."""
    if kind == "window_row":
        _side(params["side"])
        openings = params.get("openings")
        if not isinstance(openings, (list, tuple)) or not openings:
            raise ValueError("window row requires openings")
        # A row's mount follows the actual bays after snapping; it is not
        # permanently anchored to u=0 in an arbitrary building.
        center = sum(opening[0] for opening in openings) / len(openings)
        return params["side"], center, (params["low"] + params["high"]) / 2.0, 0.0
    if kind == "cornice_bands":
        if not params["bands"]:
            raise ValueError("empty cornice bands")
        return 0, 0.0, params["bands"][0][0], 0.0
    if kind == "vertical_rib":
        return _side(params["side"]), params["u"], params["z"], params.get("offset", .09)
    if kind == "stepped_parapet":
        return _side(params["side"]), 0.0, params.get("top", 28.76), -.18
    if kind == "entrance_portal":
        return _side(params.get("side", 0)), params.get("center", 0.0), params.get("pier_z", 2.44), .23
    if kind == "service_vent":
        return _side(params["side"]), params["u"], params.get("center_z", 4.01), .07
    raise ValueError("unsupported socket module")


def _translate(kind, params, du, dz):
    """Resolve a snap constraint into existing geometry function parameters."""
    result = deepcopy(params)
    if kind in ("cornice_bands", "stepped_parapet") and abs(du) > EPS:
        raise ValueError("full-width elements cannot shift horizontally")
    if kind == "window_row":
        result["low"] += dz
        result["high"] += dz
        result["openings"] = [
            (u + du, bottom + dz, width, height, glass)
            for u, bottom, width, height, glass in result["openings"]
        ]
    elif kind == "cornice_bands":
        result["bands"] = [(z + dz, projection, height)
                           for z, projection, height in result["bands"]]
    elif kind == "vertical_rib":
        result["u"] += du
        result["z"] += dz
    elif kind == "stepped_parapet":
        result["top"] = result.get("top", 28.76) + dz
    elif kind == "entrance_portal":
        result["center"] = result.get("center", 0.0) + du
        for field, default in (("pier_z", 2.44), ("lintel_z", 4.37), ("canopy_z", 3.86)):
            result[field] = result.get(field, default) + dz
    elif kind == "service_vent":
        result["u"] += du
        result["center_z"] = result.get("center_z", 4.01) + dz
    return result


def _socket(arch, name, kind, side, u, z, depth):
    _side(side)
    if not all(_finite(v) for v in (u, z, depth)):
        raise ValueError("nonfinite facade socket")
    world = arch.face_point(side, u, depth, z)
    return {"name": name, "kind": kind, "side": side,
            "u": float(u), "z": float(z), "depth": float(depth),
            "position_m": [float(x) for x in world],
            "normal": list(SIDE_NORMALS[side])}


def _sockets(arch, kind, params):
    side, u, z, depth = _anchor(kind, params)
    sockets = {"mount": _socket(arch, "mount", "facade", side, u, z, depth)}
    if kind == "entrance_portal":
        sockets["lintel_top"] = _socket(arch, "lintel_top", "facade", side, u,
                                         params.get("lintel_z", 4.37) + .19, .30)
        sockets["canopy_under"] = _socket(arch, "canopy_under", "fixture", side, u,
                                            params.get("canopy_z", 3.86) - .07, .64)
    elif kind == "window_row":
        for i, (window_u, bottom, width, height, _) in enumerate(params["openings"]):
            sockets["opening_" + str(i)] = _socket(
                arch, "opening_" + str(i), "opening", side, window_u,
                bottom + height / 2.0, params.get("detail", WindowDetail()).glass_depth)
    elif kind == "cornice_bands":
        for s in range(4):
            sockets["face_" + str(s)] = _socket(
                arch, "face_" + str(s), "facade", s, 0, z, 0)
    elif kind == "vertical_rib":
        sockets["top"] = _socket(arch, "top", "facade", side, u,
                                 z + params.get("height", 20.06) / 2.0, depth)
    elif kind == "stepped_parapet":
        sockets["top"] = _socket(arch, "top", "facade", side, u, z + .24, depth)
    return sockets


def assemble(arch, elements, profiles):
    """Compile and emit a portable facade assembly with validated named sockets.

    Element: {id, profile, params[, attach]}.
    attach: {to, socket[, offset_u, offset_z]}.
    Source socket must be a facade mount on the same side as the new element.
    The destination is the new element's 'mount'. No arbitrary code imports.
    """
    validate_profiles(profiles)
    if not isinstance(elements, (list, tuple)) or not 1 <= len(elements) <= 1024:
        raise ValueError("invalid facade elements")
    compiled, seen = [], {}
    for item in elements:
        if not isinstance(item, dict) or set(item) not in (
            {"id", "profile", "params"},
            {"id", "profile", "params", "attach"},
        ):
            raise ValueError("invalid facade element descriptor")
        element_id, profile_id = item["id"], item["profile"]
        if not isinstance(element_id, str) or not IDENTIFIER.fullmatch(element_id) or element_id in seen:
            raise ValueError("invalid or duplicate facade element ID")
        if not isinstance(profile_id, str) or profile_id not in profiles["profiles"]:
            raise ValueError("unknown facade profile")
        if not isinstance(item["params"], dict) or not all(isinstance(k, str) for k in item["params"]):
            raise ValueError("invalid facade element parameters")
        entry = profiles["profiles"][profile_id]
        kind = entry["type"]
        merged = deepcopy(entry["params"])
        merged.update(deepcopy(item["params"]))
        params = _normalize_params(kind, merged)
        try:
            signature(MODULES[kind]).bind(arch, **params)
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid facade module parameters") from exc
        side, u, z, _ = _anchor(kind, params)
        if not all(_finite(v) for v in (u, z)):
            raise ValueError("nonfinite facade placement")
        attachment = item.get("attach")
        if attachment is not None:
            if not isinstance(attachment, dict) or not {"to", "socket"} <= set(attachment) or not set(attachment) <= {"to", "socket", "offset_u", "offset_z"}:
                raise ValueError("invalid facade attachment")
            if not isinstance(attachment["to"], str) or not isinstance(attachment["socket"], str):
                raise ValueError("facade attachment target/socket must be IDs")
            parent = seen.get(attachment["to"])
            if parent is None:
                raise ValueError("unknown or forward facade socket reference")
            target = parent["sockets"].get(attachment["socket"])
            if target is None or target["kind"] != "facade" or target["side"] != side:
                raise ValueError("incompatible facade socket/side")
            offset_u, offset_z = attachment.get("offset_u", 0.0), attachment.get("offset_z", 0.0)
            if not _finite(offset_u) or not _finite(offset_z):
                raise ValueError("invalid socket offset")
            params = _translate(kind, params,
                                target["u"] + offset_u - u,
                                target["z"] + offset_z - z)
        sockets = _sockets(arch, kind, params)
        public_params = deepcopy(params)
        if isinstance(public_params.get("detail"), WindowDetail):
            public_params["detail"] = asdict(public_params["detail"])
        descriptor = {"id": element_id, "profile": profile_id,
                      "profile_version": entry["version"],
                      "type": kind, "params": public_params,
                      "sockets": sockets}
        compiled.append((kind, params, descriptor))
        seen[element_id] = descriptor
    # Validation of all references and basic signatures precedes mesh writes.
    compose(arch, [{"type": kind, "params": params} for kind, params, _ in compiled])
    return {"schema": SCHEMA, "units": "m", "elements": [d for _, _, d in compiled]}
