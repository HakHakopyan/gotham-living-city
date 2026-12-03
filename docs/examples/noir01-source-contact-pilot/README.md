# Noir_01 source-first motorcycle — isolated contact diagnostic

Status 2026-12-03: CANDIDATE / prepared handoff BLOCKED_CAPABILITY; static rider fit audited offline, remaining contacts REWORK; artistic and physical acceptance NOT_RUN. The initial no-rider Godot diagnostic below is historical; see [RECOMPOSITION](RECOMPOSITION.md) for the later actual skin-only snapshots, corrected source attributes and new limitations. Latest private v2 fit and independent measured grip clearance: [GRIP_CLEARANCE](GRIP_CLEARANCE.md); use this instead of the older v1 skin snapshots. This is not a production asset or a separate compiler. Source-first policy is published at 48d73f35283be8f2fc417687f38ac3b00a1dc148. No production scene, geometry, runtime, registry, release, or APK changes.

## Inputs and provenance

- Exact adapted Vintage Motorcycle by vinish.dev, CC BY 4.0: https://vinish.dev/free-3d-models/motorcycles and https://creativecommons.org/licenses/by/4.0/. Original GLB SHA256 d94001d4b671af76964b0a06b66b389b1b71d42865509900d4f1a65c07876cb3; existing adapted GLB SHA256 a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134. Blender adaptation already performed, not repeated: palette, removal of paint-overlay shells, per-part decimation. Preserve source credit and license with every derivative. Private input package SHA256 ed2f1b3fbb68ca984add9f4dee6dfbb94bd5f6c58d00d741d7e95de581c1ae36; no source model bytes committed.
- Real skinned diagnostic character source: Quaternius Universal Base Characters Standard, CC0 1.0 (https://quaternius.com/packs/universalbasecharacters.html). The source mirror GLB is pinned to programasweights/avatar a488723e3a93d73d5c562d88f8a85353c37bc721; exact 741320 bytes read through GitHub, SHA256 d6f3b64cab629f6ddca9ba063811aeffd3663a8a4e49ade47cd9505dc2bbd70f, 65 skin joints. The mirrored version has matte material; it is a diagnostic human, not a costume candidate. See rig_rest.json for source links, license blob, exact extracted rest joint positions. Original GLB was not transferred into the isolated Godot process: the sandbox's network could not resolve the host and the binary transport was unavailable. No claim of posed skin, no publication of model.
- Local source snapshot 431c331 was used only for the existing prepared contract check: all eight relevant file blob identities matched 48d73f35283be8f2fc417687f38ac3b00a1dc148. Toolchain: Godot 4.5.1 stable official f62fdbde15035c5576dad93e586201f4d41ef0cb, matching pinned Linux engine version; actual desktop Compatibility OpenGL 4.5, Mesa 25.0.7-2 llvmpipe LLVM 19.1.7. Not Mobile/Vulkan or Android.

## Executed evidence

The actual source GLB has 25,091 triangles, 5 named groups, 23 surfaces, 8 materials, all double-sided; 2 stand surfaces lack authored UV; zero embedded images. Actual mesh intersection and grip geometry sampling:

| Anchor | Parent | Local position, metres |
|---|---|---|
| Seat | Body | (0, 0.7855394326, -0.255) |
| Foot left | Body | (0.219, 0.2379200015, 0.1) |
| Foot right | Body | (-0.219, 0.2379200015, 0.1) |
| Grip left | Fork | (0.3427734077, 0.3370372355, -0.1471425593) |
| Grip right | Fork | (-0.3427734077, 0.3370372355, -0.1471425593) |

Seat/foot heights are actual vertical intersections; grip centers are local vertex-envelope estimates. Source local x signs define left/right. The source GLB was loaded directly into an isolated Godot scene, not through the unsupported prepared handoff. 49 poses from -15 to +15 degrees steering, independent wheel spin, 25 fixed-camera motion captures plus side/rear = 27 actual 960x640 PNG. All decoded, nonuniform, distinct SHA; zero capture script failures; seat and foot anchors unchanged in every pose. Two ordinary views inspected. Model silhouette is much closer to a coherent vintage motorcycle than the rejected primitive pilot; tank/stand details and spokes remain rough under diagnostic light. No artistic acceptance. Stationary mechanical demo is not road motion.

Necessary-condition distance audit against the actual 65-joint rig's rest lengths (no scaling): with explicit assumed pelvis clearance 0.12m, forward 0.015m, wrist setback 0.085m and height 0.018m, sole-to-ball 0.025m, all 49 poses admit two-bone distance solutions over pitch 3..30 degrees (tested range 0..30). At 17 degrees pitch, symmetric arm reach 0.385598..0.401427m, elbow bend 71.5357..77.5914 degrees; leg reach 0.632070m, knee bend 89.2491 degrees. This is NOT a solved IK pose or visual proof of grasp, foot orientation, collision-free knees, or seat clearance.

The unchanged actual tools/integration/prepared_runtime_handoff.py glb_contract rejected the exact GLB with "prepared material payload missing". The compiled static PBR schema/export cannot preserve doubleSided; stand UV absent; flattened whole-mesh assembly cannot preserve arbitrary angled steering hierarchy. Do not invent textures/UVs or silently discard sidedness/rig. Next: explicitly supported prepared source contract (separate immutable groups plus parent transforms, material semantics, and existing exact-hash handoff validation), then actual rider skin pose/contact/clearance and fixed Godot frames. Missing suitable type reference/approved chain still blocks production promotion. No primitive substitutes.

## Reproduce

Run these exact tested scripts in a private disposable directory. Python NumPy needed. Copy the already adapted model as candidate.glb (exact SHA required). No Blender bake or source download repeated.

    python contact_audit.py candidate.glb contact.json
    mkdir captures
    xvfb-run -a -s '-screen 0 1280x800x24' godot --path "$PWD" --resolution 960x640 --rendering-method gl_compatibility --audio-driver Dummy -s capture_source.gd -- "$PWD/candidate.glb" "$PWD/contact.json" "$PWD/captures"
    python reach_audit.py captures/capture.json rig_rest.json reach.json

No new workflow, no CI gate change. The data-dependent diagnostic is limited to this exact private candidate; do not mistake it for a generic GLB importer. Actual archive local/conversation output: gotham-noir01-source-contact-diagnostic.zip, 2,612,066 bytes, SHA256 76da1fb31c8f79938849cec52b01b35a91a3e3a804ee0a1fbf1cbcaad9a4f7f5, CRC pass, 39 members. Library upload denied; do not claim durable private library copy. Source assets not included. Individual tested outputs: contact.json SHA256 66e4c7ae754c4750d784796f902c8b47eb23cbb962143fbfcc32f933b3647697; capture.json 219a2f9a1da70b24df2d1773ebd7915210a2d2e190f50840fac22dacff3d3958; reach.json de9e5a6579956a6a488121dbc49fa481d43db916652e07ffb0b31a06e11faa9c; image_inventory.json 5430d11740b4953b42833e62e91df721781ffe6fa3b3b4afd85642ad2877efb5; steering.mp4 d26f0a58fa0d1fc1eb6142f7b6d1425d9cf8e890dfaa3526f314747851270504. Tested script bytes are in this directory; exact blob identity checked before commit.
