# Object surface contract — mandatory research rules
Scope: Weather Studio; proposed common Blender → GLB → Godot contract, pending central adoption.
OBJ-01 Stable asset ID and asset-local surface ID; runtime instance ID + surface ID identifies physical state. Reject duplicate IDs per asset/instance.
OBJ-02 Use glTF Y-up meters, seconds; convert Blender Z-up and verify transformed proxy bounds. Local bounds follow host node transform.
OBJ-03 Geometry/proxy ownership belongs to architecture/asset producer; weather never changes host geometry or topology.
OBJ-04 Declare material ID, proxy and physical coefficients in validated metadata, not asset-specific scripts. Material IDs must resolve against approved catalog at integration.
OBJ-05 No car/building/kiosk-specific weather algorithms. Host supplies transforms, exposure and geometry; weather supplies contact and physical surface state.
OBJ-06 Lab and runtime use the same addon and adapter, exact version/blob pins at integration; no laboratory-only duplicate engine.
OBJ-07 Physical deposition, melt, absorption and drainage depend on precipitation flux, temperature, exposure and time, never visual particle counts or quality. Rendering only consumes state.
OBJ-08 Version contracts; reject unsupported schemas, duplicate IDs, unresolved nodes, invalid values and GLB hash mismatch before registration. No path traversal or arbitrary code.
OBJ-09 Optional weather module: assets remain functional when absent; materials default to dry/uncovered state. Unregister removed instances.
OBJ-10 Bounded proxies/particles, lifecycle pause, mobile profiling; technical PASS is not art/device acceptance.
## Metadata v1
Canonical shape: contracts/object_surface.schema.json. Required GLB SHA-256 is lowercase hex of actual exported bytes. Node path is relative to asset scene root, never an OS path. IDs are lowercase stable identifiers. Proxy is local AABB min and positive size in meters, not exact mesh collision. Snow retention and water absorption are dimensionless [0,1]; drainage_per_second is a provisional fractional coefficient [0,1] per second. These coefficients do not yet implement physical accumulation. Current reference registry allows 32 proxies total; schema caps per asset at 32, runtime must additionally enforce global budget. Temperature/exposure and state are runtime values, not frozen in source metadata.
## Verification before central adoption
Validate schema, actual GLB hash, unique surface IDs, relative node path resolution, material ID lookup, Blender coordinate conversion, two independent instances of one asset, moving transforms, unregister, absent weather, identical physical deposition across render quality, genuine render evidence, clean repeat and device gate. Schema alone cannot enforce all cross-field or runtime invariants. Exporter/importer not yet implemented. No claim of support for exact collisions or accumulation. 

## W01-OBJ02 prototype
Fixture exporter and offline schema validator now exist; host adapter consumes prevalidated metadata and verifies GLB hash again, resolves relative node paths and registers instance-specific proxies transactionally. Host must detach before freeing nodes. Lab material allowlist is not the central catalog. General Blender authoring/export and visual lab integration remain pending. CI tests actual GLB dimensions, two instances, moving transform, rejected hash and detach. No production adoption.

## Contact batch optimization
A contact batch is valid only within one synchronous particle step with unchanged host geometry/transforms/registrations. Conservative world AABB rejects misses before exact local proxy intersection; physical state and IDs unchanged. Linear first_hit remains reference. No new schema or increased surface cap.
