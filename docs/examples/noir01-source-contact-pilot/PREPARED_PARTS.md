# Prepared static groups — source-first roundtrip

Status: technical candidate; no production adoption, art acceptance, APK or device claim.

Base: `133e78cf062664ea3f2fb4b594dc3fab607d4870`. Actual exact SDK source archive from [SDK run 47206457222 / artifact 15775531636](https://github.com/HakHakopyan/gotham-living-city/actions/runs/47206457222/artifacts/15775531636), outer SHA-256 ed29a407e0951e25e1d36a5437936be8a9873918f7cbf26849f2759f76b1287d; CRC, inner SHA256SUMS and source commit verified. Existing private source-first archive SHA ed2f1b3fbb68ca984add9f4dee6dfbb94bd5f6c58d00d741d7e95de581c1ae36, adapted source SHA a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134. No new source download, model rebake or new primitive geometry. Vintage Motorcycle by vinish.dev, [source](https://vinish.dev/free-3d-models/motorcycles), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); adapted palette, removal of paint-overlay shells, per-part decimation. Preserve attribution; source and derived binaries remain private.

## Implemented and executed

The existing Go GRAC prepared compiler and exporter accept a new explicit static payload schema 2. Preserve sidedness and absent UV semantics, reject textured UV-absent materials and contradictory UV coordinates, including slot replacement. Legacy schema 1 and its public Go structs remain strict. No weakening of the existing textured district handoff. New capability is local static groups, not a new compiler or runtime hierarchy. No changes to Definition geography, S01 asset placement, scene, weather, APK, workflows or acceptance gates.

| Group | Triangles | Surfaces | UV absent |
|---|---:|---:|---:|
| Body | 12524 | 7 | 0 |
| Fork | 4955 | 6 | 0 |
| Side stand | 400 | 2 | 2 |
| Front wheel | 3366 | 4 | 0 |
| Rear wheel | 3846 | 4 | 0 |
| Total | 25091 | 23 | 2 |

Real exact-source data converted into five independent local-space prepared leaves and run through the existing `gotham prepared build` CLI, fresh CAS then warm CAS with absent input directory. Cold 5 built, warm 5 reused/0 built. All prepared payloads identical to input and all five cold/warm GLBs byte-identical. Independent accessor comparison with source: all ordered triangle position/normal/UV numeric values and PBR factors plus doubleSided unchanged; no invented images or UV channel. This is not a GPU pixel comparison. Exact [executed JSON receipt](prepared-parts-receipt.json) SHA-256 254f68ff782495b43654bf87fbd0cf4781360bbe41d4a26fe896ef56f0924801, [reproducer](prepared_part_roundtrip.py) SHA-256 912d683b28a1b1298a37f1675c8589c0dcbc7b12f6d14aba571acb8126499938. Source hierarchy in receipt is metadata, not an implemented articulated scene consumer.

Go 1.23.2 Linux amd64: full `go test -count=1 -race ./...` and `go vet ./...` PASS. Component verifier PASS with core 0.2.35, core.grac 0.2.25 and dependent core.sdk 0.2.33. Compared actual static public API/schema snapshots against exact source parent: 105 contracts before/after, zero differences. This is not the full historical compatibility gate; CI remains mandatory. Legacy fixture raw JSON SHA d07e29c83753799e927fd21a74aa37cefee758b77f803c2322e9c2233bbd939e and GLB SHA 997a02808e82236502d0531bd843531671f1c7747f2fc2c78e7486f3ee4220ac recorded before change and asserted afterward, including the prepared export. New synthetic tests exercise strict legacy metadata rejection, v2 attributes/sidedness, absent UV plus nonzero coordinates, all three texture slots, repeated and mixed-schema assembly, and textured replacement rejection.

## Whole-street regression gate

Fresh actual local preflight with the unchanged policy: 161 entities, all 16 evidence hashes identical to exact parent 133e78c. Inspected new clay and slot sheets; same building silhouettes, gaps, roof hierarchy, service depth and slot distribution. Only compiled.go and prepared.go input hashes changed. Geometry-only review READY and verify PASS, Go 1.23.2. Updated [receipt](../first-street-preflight.json) SHA-256 f1d48dd476b6a49eafc995094b6d94f5ea9e18530095b1055bd700c1331fa8aa. No art, runtime motion or device acceptance.

## Reproduce

From repository root, exact private adapted GLB and a new output directory under checkout:

    (cd sdk && go build -o /tmp/gotham-sdk-source-first ./cmd/gotham)
    OPENBLAS_NUM_THREADS=1 python docs/examples/noir01-source-contact-pilot/prepared_part_roundtrip.py PRIVATE/vinish-noir-candidate.glb /tmp/gotham-sdk-source-first "$PWD" "$PWD/build/source-part-proof-v2"

Requires the same NumPy/SciPy/VTK audit dependencies as the existing source diagnostic. Compiler identity includes source bytes, Go version and platform: exact recipe keys apply only to the recorded environment, not arbitrary future tools.

Next: bind the local group resources to the source hierarchy/pivots using the existing shared asset pipeline and verified consumer, with actual engine import and matched steering poses. No claim that current district handoff, runtime articulation, skinning, finger grasp, Mobile/Vulkan capture, registry publication or physical Android works for this candidate. S01 remains REWORK. No need to repeat the verified unchanged local roundtrip.
