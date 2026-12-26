# Noir_01 vehicle bake pilot — REWORK

Owner-requested isolated experiment, 2026-12-03. No production placement, runtime, old asset migration or APK change. Exact compiler source: `431c3310362e63ab09cad697b7721778b45916be`, SDK run 47157068126, source artifact 15750278883 (archive SHA-256 5c6957f331a7e434a92fbebb5625412ab12ddea37c97415ae9cd3e5fe79544c8). Go 1.23.2 Linux amd64. Native GRAC author, material-bake, prepared build and export-compiled unchanged. This fixture only emits typed catalog, appearance and proposed part metadata; it is not a geometry compiler. Copy recipe.py to an isolated build directory inside exact checkout and run there. It writes the declarative inputs beside itself. Reference source hashes actually inspected: primary 10fb375f3395f3a7a99c1d19f1490fab90d74799a6b4ac917c2d513f1dae10b1; parent vehicles 7d2c31838e274e7867fd9913096607ff0571c3e1c265caf9f3d7fe44e66aeb53; tracked tractor candidate d3e0928e3e3be7e46a324b61d70a0c8a99eaed454869b693b02c11479bc9f451. Motorcycle has no independent reference: technical topology pilot only, BLOCKED_REFERENCE. Neither has a fully approved chain.

## Reproduction and evidence

Copy recipe.py into an explicit new authoring build directory. Run it, build the existing SDK, then use gotham author CATALOG RAW_CAS NEW_OUT ASSET_REF for the ten roots (eight independent part types, two diagnostic whole assemblies). Use material-bake MESH APPEARANCE BAKE_CAS NEW_OUT aged 2 for the eight part meshes. Export their validated prepared.json via gotham grac export-compiled. For the static closed assembly, replace the original part refs with immutable prepared leaf refs, preserve local placements and call the existing prepared build. The recipe published here corrects only the proposed left/right door angle signs in the metadata; regenerated catalog, appearance and parts JSON match the delivered final bytes. It does not implement door motion. The existing GRAC author and material-bake gates are not modified.

Exact reproduced input SHA-256: catalog 3a862c66b430bf9c907baf7adcfe9d911a76a6e01bd2fcc4968a5c9037e344f8; appearance b48643acbba8e7c41ba6d7d698e4c91924970de027e31ae7c6bf831def84e04c; proposed parts 7aaa1f69b875c18ed6ecabf0b1b376c488b4e81eebf70f0c0db0eb3a30e65aa8; corrected recipe 2b08db69dc0864321ba41b668600ea0d2ddd968e1325f626dd12f7f805aa1c06. Prepared closed-assembly catalog SHA-256 73294c4352340f6501441b28639c8d759864ca81b3a364ad9d4a46867b867368.

| Part | Faces before triangulation | Prepared SHA-256 |
|---|---:|---|
| tractor_body | 750 | 897765cddd9e1d37072395f9ed85f79ec40a1f5ba92d970107f11118fdcfc90a |
| tractor_door | 82 | b3cdb502565d4cf885d796573ff296da248ea9017f5df1af426d4c099939e6e2 |
| tractor_belt | 400 | 0df8e78c5eb5d70772bf5fe09b4a67a6243a0f73161fff8de239e0eaed19e4a6 |
| tractor_roller | 110 | 5eacc736a9cc2c39fe9c2c22dd53748d8b43d48afd19ee7a6e2d604cce68943b |
| tractor_small_roller | 102 | 55d8b0e691644bfe183f6f17d05c2481a4852e1b82ee8cf786b23e73f394f008 |
| bike_body | 306 | a8f8fcbe55c63b76ca2ce075634257d9d2b7fbaf1ab842950ce73cd6a7626d96 |
| bike_wheel | 222 | 5f09c55f422f792b11c90d1d142c190f294dcd3b736c6c52d720fe700519bc73 |
| bike_steering | 270 | 6aec0edc0bcb0c7074b2a6c9e243b6d96fba3924852e3f7c07bbdf23c1eb5361 |

All 32 map hashes checked and images decoded; all eight prepared leaves verified; 8/8 aged bake warm HIT with byte-identical prepared data. Prepared assembly cold built 10/shared 13; warm built 0/reused 2. Whole GLBs byte-identical cold/warm: tractor d5bf9ffb6e44bc3bfc4b9b5e254681d4ccc16b42ac925f9c4f2d4a5134c8d65c (5,260 triangles), motorcycle 302989fa0a7fd1b2f9df60c4e547331ec01e4f24626ee5a93370607f5e792750 (1,528 triangles). Actual VTK 9.6.2 EGL imports inspected in oblique view, not Godot Mobile. Static whole assembly is not animation-ready by itself. Independent GLBs and proposed local anchor metadata remain separate. Motion, articulation, actual seat contact, Godot, device and weather matrix NOT_RUN.

## Observed gaps and next actions

- Tractor: cab/hood lack the target rounded weighted form; opaque glass, small door/roof gaps and plain track return. Need reusable ring/arc profile, true continuous track outline with meaningful tread phase and clear supports, fitted cabin/door frame with depth. Lamp is colored material, not working emission.
- Motorcycle: seat, grips/headstock, rear fender and frame supports visually disconnect; solid-disc tires/rims lack a readable hole/spokes silhouette. Need coherent connected frame members, ring/rim family, curved fenders, steering yoke and support points. Reserve seat/hand/foot anchors, then validate with a neutral human proxy; no claim of rider animation. Author a dedicated leaf sheet before production.
- Both: broad pigment and bevels look flat/angular, insufficient painterly mass and contrast; tune reusable material bake inputs and normals rather than adding tiny details. Current native prepared material limitation is opaque glass/no true AO. Test in real Godot lighting before deciding on shader changes.
- Keep minimal part separation and reuse. No simulated full mechanics. Add capability only for observed gap. Preserve world geometry and reference approvals; S01 REWORK.

Delivered private diagnostic ZIP SHA-256 3ade92fc9cafd6286472b4e8355df080b84af89180e66326fabc591d6f88424b, 96 payload files with verified inventory/CRC; visual comparison PNG SHA-256 8a72ae9bfe358909d29d1dc6832e085b7ca2742d854e9b6a284a6513108cba4d. These binaries are not published to public Git. Exact source recipe and technical receipt are retained here. The original source recipe in ZIP had the metadata sign correction applied separately to parts.json; the checked-in recipe reproduces all final declarative bytes directly.
